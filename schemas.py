from typing import Literal
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: Literal["pending", "completed"] = "pending"

class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: str
    created_at: datetime | None
    user_id: int
    version: int

class TaskUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=200
    )

    description: str | None = None

    status: Literal["pending", "completed"] | None = None

    expected_version: int = Field(ge=1)

class TaskReplace(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None
    status: Literal["pending", "completed"]

    expected_version: int = Field(ge=1)

class TaskPage(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[TaskOut]
# 用户注册请求模型
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=8, max_length=128)


# 用户公开信息响应模型
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str

# 用户登录请求模型
class UserLogin(BaseModel):
    username: str
    password: str


# JWT Token 响应模型
class Token(BaseModel):
    access_token: str
    token_type: str
