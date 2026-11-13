from typing import Literal
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: Literal["pending", "completed"] = "pending"
    user_id: int
class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: str
    created_at: datetime | None
    user_id: int
class TaskUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=200
    )

    description: str | None = None

    status: Literal["pending", "completed"] | None = None
class TaskReplace(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None
    status: Literal["pending", "completed"]
class TaskPage(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[TaskOut]
