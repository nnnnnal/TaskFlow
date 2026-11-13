from pydantic import BaseModel


class TaskCreate(BaseModel):
    title: str
    description: str | None = None
    status: str = "pending"


task = TaskCreate(
    title="学习 FastAPI",
    description="学习请求参数和响应模型"
)

print(task.title)
print(task.status)
print(task.model_dump())
