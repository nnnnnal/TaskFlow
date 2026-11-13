from typing import Literal
from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: Literal["pending", "completed"] = "pending"


task = TaskCreate(
    title="学习 FastAPI",
    status="pending"
)

print(task.model_dump())
