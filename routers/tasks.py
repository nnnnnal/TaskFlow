from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status, Query, Header
from sqlalchemy.orm import Session

from redis_client import redis_client
from database import get_db
from schemas import TaskCreate, TaskOut, TaskUpdate, TaskReplace, TaskPage
from services import task_service

from services.task_service import (
    UserNotFoundError,
    TaskNotFoundError,
    NoFieldsProvidedError,
    InvalidTaskDataError
)


router = APIRouter(
    prefix="/tasks",
    tags=["tasks"]
)


# 缓存空值标记
NULL_CACHE_VALUE = "__NULL__"


# 1. 清除任务列表缓存
def invalidate_task_list_cache():
    keys = list(
        redis_client.scan_iter(match="tasks:list:*")
    )

    print(f"找到的列表缓存：{keys}")

    if keys:
        deleted_count = redis_client.delete(*keys)
    else:
        deleted_count = 0

    print(f"Task List Cache INVALIDATED: {deleted_count} keys")


# 2. 清除指定任务的详情缓存
def invalidate_task_detail_cache(task_id: int):
    cache_key = f"tasks:detail:{task_id}"

    deleted_count = redis_client.delete(cache_key)

    print(f"Task Detail Cache INVALIDATED: {task_id}, {deleted_count} key")


# 3. 同时清除任务列表和详情缓存
def invalidate_task_cache(task_id: int):
    invalidate_task_list_cache()
    invalidate_task_detail_cache(task_id)


# GET：查询任务列表（Redis 缓存）
@router.get("", response_model=TaskPage)
def get_tasks(
    status: Literal["pending", "completed"] | None = None,
    user_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    sort_by: Literal["id", "created_at"] = "id",
    order: Literal["asc", "desc"] = "asc",
    db: Session = Depends(get_db)
):
    cache_key = (
        f"tasks:list:"
        f"status={status}:"
        f"user_id={user_id}:"
        f"skip={skip}:"
        f"limit={limit}:"
        f"sort_by={sort_by}:"
        f"order={order}"
    )

    cached_data = redis_client.get(cache_key)

    if cached_data is not None:
        print("Redis Cache HIT")
        return TaskPage.model_validate_json(cached_data)

    print("Redis Cache MISS")

    result = task_service.get_tasks(
        db=db,
        status=status,
        user_id=user_id,
        skip=skip,
        limit=limit,
        sort_by=sort_by,
        order=order
    )

    response = TaskPage.model_validate(result)

    redis_client.setex(
        cache_key,
        60,
        response.model_dump_json()
    )

    return response


# GET：查询任务详情（Redis 缓存）
@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    # 1. 生成详情缓存 Key
    cache_key = f"tasks:detail:{task_id}"

    # 2. 查询 Redis
    cached_data = redis_client.get(cache_key)

    # 3. 缓存命中
    if cached_data is not None:
        print("Task Detail Cache HIT")

        # 如果缓存的是空值，直接返回 404
        if cached_data == NULL_CACHE_VALUE:
            raise HTTPException(
                status_code=404,
                detail="Task not found"
            )

        # 如果缓存的是正常任务，转换为 Pydantic 模型
        return TaskOut.model_validate_json(cached_data)

    # 4. 缓存未命中，查询 MySQL
    print("Task Detail Cache MISS")

    try:
        task = task_service.get_task(db, task_id)

    except TaskNotFoundError:
        # 5. 数据不存在，缓存空值 30 秒
        redis_client.setex(
            cache_key,
            30,
            NULL_CACHE_VALUE
        )

        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    # 6. 数据存在，转换为 Pydantic 模型
    response = TaskOut.model_validate(task)

    # 7. 缓存正常数据 60 秒
    redis_client.setex(
        cache_key,
        60,
        response.model_dump_json()
    )

    return response


# POST：创建任务
@router.post(
    "",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED
)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db)
):
    try:
        task = task_service.create_task(db, task_data)

    except UserNotFoundError as exc:
        raise HTTPException(404, detail=str(exc))

    # 创建成功，清理相关缓存
    invalidate_task_cache(task.id)

    return task


# PATCH：部分更新
@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db)
):
    try:
        task = task_service.update_task(db, task_id, task_data)

    except TaskNotFoundError as exc:
        raise HTTPException(404, detail=str(exc))

    except NoFieldsProvidedError as exc:
        raise HTTPException(400, detail=str(exc))

    except InvalidTaskDataError as exc:
        raise HTTPException(422, detail=str(exc))

    # 更新成功，清理列表缓存和详情缓存
    invalidate_task_cache(task_id)

    return task


# PUT：完整更新
@router.put("/{task_id}", response_model=TaskOut)
def replace_task(
    task_id: int,
    task_data: TaskReplace,
    db: Session = Depends(get_db)
):
    task = task_service.replace_task(db, task_id, task_data)

    invalidate_task_list_cache()

    return task

# DELETE：删除任务
@router.delete("/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    try:
        result = task_service.delete_task(db, task_id)

    except TaskNotFoundError as exc:
        raise HTTPException(404, detail=str(exc))

    # 删除成功，清理列表缓存和详情缓存
    invalidate_task_cache(task_id)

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
