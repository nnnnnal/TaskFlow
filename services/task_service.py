from typing import Literal
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from models import Task, User
from schemas import TaskCreate, TaskUpdate, TaskReplace


# 自定义业务异常
class UserNotFoundError(Exception):
    pass


class TaskNotFoundError(Exception):
    pass


class NoFieldsProvidedError(Exception):
    pass


class InvalidTaskDataError(Exception):
    pass


# 1. 查询任务列表
def get_tasks(
    db: Session,
    status: Literal["pending", "completed"] | None = None,
    user_id: int | None = None,
    skip: int = 0,
    limit: int = 10,
    sort_by: Literal["id", "created_at"] = "id",
    order: Literal["asc", "desc"] = "asc"
):
    # 1. 收集筛选条件
    filters = []

    if status is not None:
        filters.append(Task.status == status)

    if user_id is not None:
        filters.append(Task.user_id == user_id)

    # 2. 统计符合条件的总记录数
    total_statement = select(func.count()).select_from(Task)

    if filters:
        total_statement = total_statement.where(*filters)

    total = db.scalar(total_statement)

    # 3. 查询任务数据
    statement = select(Task)

    if filters:
        statement = statement.where(*filters)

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

# 2. 查询单条任务
def get_task(db: Session, task_id: int):
    task = db.get(Task, task_id)

    if task is None:
        raise TaskNotFoundError("Task not found")

    return task


# 3. 创建任务
def create_task(db: Session, task_data: TaskCreate):
    user = db.get(User, task_data.user_id)

    if user is None:
        raise UserNotFoundError("User not found")

    task = Task(**task_data.model_dump())

    db.add(task)
    db.commit()
    db.refresh(task)

    return task


# 4. PATCH 部分更新
def update_task(
    db: Session,
    task_id: int,
    task_data: TaskUpdate
):
    task = get_task(db, task_id)

    update_data = task_data.model_dump(exclude_unset=True)

    if not update_data:
        raise NoFieldsProvidedError("No fields provided")

    if update_data.get("title", "not_provided") is None:
        raise InvalidTaskDataError("Title cannot be null")

    if update_data.get("status", "not_provided") is None:
        raise InvalidTaskDataError("Status cannot be null")

    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    return task


# 5. PUT 完整更新
def replace_task(
    db: Session,
    task_id: int,
    task_data: TaskReplace
):
    task = get_task(db, task_id)

    task.title = task_data.title
    task.description = task_data.description
    task.status = task_data.status

    db.commit()
    db.refresh(task)

    return task


# 6. 删除任务
def delete_task(db: Session, task_id: int):
    task = get_task(db, task_id)

    db.delete(task)
    db.commit()

    return {"message": "Task deleted successfully"}
