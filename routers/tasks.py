from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status, Query, Header
from sqlalchemy.orm import Session

from redis_client import redis_client
from redis.exceptions import RedisError
from database import get_db
from schemas import TaskCreate, TaskOut, TaskUpdate, TaskReplace, TaskPage
from services import task_service
from models import User
from dependencies import get_current_user

from services.task_service import (
    TaskNotFoundError,
    NoFieldsProvidedError,
    InvalidTaskDataError,
    TaskVersionConflictError
)


router = APIRouter(
    prefix="/tasks",
    tags=["tasks"]
)


# 缓存空值标记
NULL_CACHE_VALUE = "__NULL__"


# 1. 清除指定用户的任务列表缓存
def invalidate_task_list_cache(user_id: int):
    try:
        keys = list(
            redis_client.scan_iter(
                match=f"tasks:list:user_id={user_id}:*"
            )
        )

        if keys:
            deleted_count = redis_client.delete(*keys)
        else:
            deleted_count = 0

        print(
            f"Task List Cache INVALIDATED: "
            f"user={user_id}, deleted={deleted_count}"
        )

        return True

    except RedisError as exc:
        print(
            f"Task List Cache INVALIDATION FAILED: "
            f"user={user_id}, error={exc}"
        )
        return False


# 2. 清除指定任务的详情缓存
def invalidate_task_detail_cache(task_id: int, user_id: int):
    try:
        cache_key = f"tasks:detail:{user_id}:{task_id}"

        deleted_count = redis_client.delete(cache_key)

        print(
            f"Task Detail Cache INVALIDATED: "
            f"{user_id}:{task_id}, deleted={deleted_count}"
        )

        return True

    except RedisError as exc:
        print(
            f"Task Detail Cache INVALIDATION FAILED: "
            f"{user_id}:{task_id}, error={exc}"
        )
        return False


# 3. 同时清除任务列表和详情缓存
def invalidate_task_cache(task_id: int, user_id: int):
    list_success = invalidate_task_list_cache(user_id)

    detail_success = invalidate_task_detail_cache(
        task_id,
        user_id
    )

    if not list_success or not detail_success:
        print(
            f"WARNING: Cache invalidation incomplete "
            f"for user={user_id}, task={task_id}"
        )



# GET：查询任务列表（Redis 缓存 + 故障降级）
@router.get("", response_model=TaskPage)
def get_tasks(
    status: Literal["pending", "completed"] | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    sort_by: Literal["id", "created_at"] = "id",
    order: Literal["asc", "desc"] = "asc",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cache_key = (
        f"tasks:list:"
        f"user_id={current_user.id}:"
        f"status={status}:"
        f"skip={skip}:"
        f"limit={limit}:"
        f"sort_by={sort_by}:"
        f"order={order}"
    )

    # 1. 默认 Redis 可用
    redis_available = True

    # 2. 尝试读取 Redis
    try:
        cached_data = redis_client.get(cache_key)

        if cached_data is not None:
            print("Redis Cache HIT")
            return TaskPage.model_validate_json(cached_data)

        print("Redis Cache MISS")

    except RedisError as exc:
        redis_available = False
        print(f"Redis GET FAILED, fallback to MySQL: {exc}")

    # 3. Redis MISS 或 Redis 不可用，查询 MySQL
    result = task_service.get_tasks(
        db=db,
        owner_id=current_user.id,
        status=status,
        skip=skip,
        limit=limit,
        sort_by=sort_by,
        order=order
    )

    response = TaskPage.model_validate(result)

    # 4. 只有 Redis 可用时才尝试回填缓存
    if redis_available:
        try:
            redis_client.set(
                cache_key,
                response.model_dump_json(),
                ex=60
            )
            print("Redis Cache SET")

        except RedisError as exc:
            print(f"Redis SETEX FAILED: {exc}")

    # 5. 返回结果
    return response


# GET：查询任务详情（Redis 缓存 + 故障降级）
@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cache_key = f"tasks:detail:{current_user.id}:{task_id}"

    redis_available = True

    # 1. 查询 Redis
    try:
        cached_data = redis_client.get(cache_key)

        if cached_data is not None:
            print("Task Detail Cache HIT")

            if cached_data == NULL_CACHE_VALUE:
                raise HTTPException(
                    status_code=404,
                    detail="Task not found"
                )

            return TaskOut.model_validate_json(cached_data)

        print("Task Detail Cache MISS")

    except RedisError as exc:
        redis_available = False
        print(f"Redis GET FAILED: {exc}")

    # 2. 查询 MySQL
    try:
        task = task_service.get_task(
            db,
            task_id,
            current_user.id
        )

    except TaskNotFoundError:
        # 3. 只有 Redis 可用时才缓存空值
        if redis_available:
            try:
                redis_client.set(
                    cache_key,
                    NULL_CACHE_VALUE,
                    ex=30
                )
            except RedisError as exc:
                print(f"Redis NULL CACHE FAILED: {exc}")

        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    response = TaskOut.model_validate(task)

    # 4. 只有 Redis 可用时才回填详情缓存
    if redis_available:
        try:
            redis_client.set(
                cache_key,
                response.model_dump_json(),
		ex=60
            )
            print("Task Detail Cache SET")

        except RedisError as exc:
            print(f"Redis SETEX FAILED: {exc}")

    return response




# POST：创建任务
@router.post(
    "",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED
)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    task = task_service.create_task(
        db,
        task_data,
        current_user.id
    )

    invalidate_task_cache(task.id, current_user.id)

    return task

# PATCH：部分更新
@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        task = task_service.update_task(
            db,
            task_id,
            task_data,
            current_user.id
        )

    except TaskNotFoundError as exc:
        raise HTTPException(404, detail=str(exc))

    except NoFieldsProvidedError as exc:
        raise HTTPException(400, detail=str(exc))

    except InvalidTaskDataError as exc:
        raise HTTPException(422, detail=str(exc))
    except TaskVersionConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    invalidate_task_cache(task_id, current_user.id)

    return task

# PUT：完整更新
@router.put("/{task_id}", response_model=TaskOut)
def replace_task(
    task_id: int,
    task_data: TaskReplace,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        task = task_service.replace_task(
            db,
            task_id,
            task_data,
            current_user.id
        )

    except TaskNotFoundError as exc:
        raise HTTPException(404, detail=str(exc))
    except TaskVersionConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    invalidate_task_cache(task_id, current_user.id)

    return task


# DELETE：删除任务
@router.delete("/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        result = task_service.delete_task(
            db,
            task_id,
            current_user.id
        )

    except TaskNotFoundError as exc:
        raise HTTPException(404, detail=str(exc))
    except TaskVersionConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )
    invalidate_task_cache(task_id, current_user.id)

    return result


# HTTP 参数综合测试
@router.post("/{task_id}/parameter-demo")
def parameter_demo(
    task_data: TaskUpdate,
    task_id: int,
    notify: bool = Query(default=False),
    x_token: str | None = Header(default=None)
):
    return {
        "task_id": task_id,
        "notify": notify,
        "x_token": x_token,
        "body": task_data.model_dump(exclude_unset=True)
    }

# Path Parameters 测试
@router.get("/{task_id}/path-demo")
def path_demo(task_id: int):
    return {
        "message": "Path parameter received",
        "task_id": task_id,
        "python_type": type(task_id).__name__
    }

# Headers 测试
@router.get("/headers/demo")
def header_demo(
    user_agent: str | None = Header(default=None),
    x_client_name: str | None = Header(default=None)
):
    return {
        "user_agent": user_agent,
        "x_client_name": x_client_name
    }
