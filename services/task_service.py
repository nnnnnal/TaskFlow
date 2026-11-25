
from typing import Literal

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from models import Task
from schemas import TaskCreate, TaskUpdate, TaskReplace


# 自定义业务异常
class TaskNotFoundError(Exception):
    pass


class NoFieldsProvidedError(Exception):
    pass


class InvalidTaskDataError(Exception):
    pass

class TaskVersionConflictError(Exception):
    pass


# 统一处理数据库事务提交
def commit_or_rollback(db: Session):
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

def check_task_version(
    db: Session,
    task: Task,
    expected_version: int
):
    if task.version != expected_version:
        db.rollback()

        raise TaskVersionConflictError(
            "Task has been modified. Please reload and retry."
        )

def commit_with_version_check(db: Session):
    try:
        commit_or_rollback(db)

    except StaleDataError as exc:
        raise TaskVersionConflictError(
            "Task has been modified. Please reload and retry."
        ) from exc

# 1. 查询任务列表
def get_tasks(
    db: Session,
    owner_id: int,
    status: Literal["pending", "completed"] | None = None,
    skip: int = 0,
    limit: int = 10,
    sort_by: Literal["id", "created_at"] = "id",
    order: Literal["asc", "desc"] = "asc"
):
    # 1. 收集筛选条件
    filters = [Task.user_id == owner_id]

    if status is not None:
        filters.append(Task.status == status)

    # 2. 统计符合条件的总记录数
    total_statement = (
        select(func.count())
        .select_from(Task)
        .where(*filters)
    )

    total = db.scalar(total_statement)

    # 3. 查询任务
    statement = select(Task).where(*filters)

    # 4. 动态排序
    sort_columns = {
        "id": Task.id,
        "created_at": Task.created_at
    }

    sort_column = sort_columns[sort_by]

    if order == "asc":
        statement = statement.order_by(sort_column.asc())
    else:
        statement = statement.order_by(sort_column.desc())

    # 5. 分页
    statement = statement.offset(skip).limit(limit)

    # 6. 执行查询
    items = db.scalars(statement).all()

    # 7. 返回统一结构
    return {
        "total": total or 0,
        "skip": skip,
        "limit": limit,
        "items": items
    }


# 2. 查询单条任务（增加所有权检查）
def get_task(
    db: Session,
    task_id: int,
    owner_id: int
):
    task = db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.user_id == owner_id
        )
    )

    if task is None:
        raise TaskNotFoundError("Task not found")

    return task


# 3. 创建任务
def create_task(
    db: Session,
    task_data: TaskCreate,
    owner_id: int
):
    task = Task(
        title=task_data.title,
        description=task_data.description,
        status=task_data.status,
        user_id=owner_id
    )

    db.add(task)
    commit_or_rollback(db)
    db.refresh(task)

    return task

# 4. PATCH 部分更新
def update_task(
    db: Session,
    task_id: int,
    task_data: TaskUpdate,
    owner_id: int
):
    task = get_task(db, task_id, owner_id)

    update_data = task_data.model_dump(exclude_unset=True)

    expected_version = update_data.pop("expected_version")

    if not update_data:
        raise NoFieldsProvidedError("No fields provided")

    if update_data.get("title", "not_provided") is None:
        raise InvalidTaskDataError("Title cannot be null")

    if update_data.get("status", "not_provided") is None:
        raise InvalidTaskDataError("Status cannot be null")

    # 1. 检查客户端提交的版本
    check_task_version(
        db,
        task,
        expected_version
    )

    # 2. 修改任务属性
    for field, value in update_data.items():
        setattr(task, field, value)

    # 3. 提交，SQLAlchemy 再次检查数据库版本
    commit_with_version_check(db)

    db.refresh(task)

    return task


# 5. PUT 完整更新
def replace_task(
    db: Session,
    task_id: int,
    task_data: TaskReplace,
    owner_id: int
):
    task = get_task(db, task_id, owner_id)

    # 1. 检查客户端提交的版本
    check_task_version(
        db,
        task,
        task_data.expected_version
    )

    # 2. 完整替换任务属性
    task.title = task_data.title
    task.description = task_data.description
    task.status = task_data.status

    # 3. 提交
    commit_with_version_check(db)

    db.refresh(task)

    return task

# 6. 删除任务
def delete_task(
    db: Session,
    task_id: int,
    owner_id: int
):
    task = get_task(db, task_id, owner_id)

    db.delete(task)
    commit_with_version_check(db)
    return {"message": "Task deleted successfully"}
