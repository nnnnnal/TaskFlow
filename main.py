from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from routers.tasks import router as tasks_router
from services.task_service import (
    UserNotFoundError,
    TaskNotFoundError,
    NoFieldsProvidedError,
    InvalidTaskDataError
)


app = FastAPI(
    title="TaskFlow API",
    description="任务管理系统后端 API",
    version="1.0.0"
)


@app.get("/")
def read_root():
    return {"message": "Hello FastAPI"}


# 用户不存在
@app.exception_handler(UserNotFoundError)
async def user_not_found_handler(request: Request, exc: UserNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)}
    )


# 任务不存在
@app.exception_handler(TaskNotFoundError)
async def task_not_found_handler(request: Request, exc: TaskNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)}
    )


# 没有提交修改字段
@app.exception_handler(NoFieldsProvidedError)
async def no_fields_handler(request: Request, exc: NoFieldsProvidedError):
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)}
    )


# 修改字段不合法
@app.exception_handler(InvalidTaskDataError)
async def invalid_task_handler(request: Request, exc: InvalidTaskDataError):
    return JSONResponse(
        status_code=422,
        content={"detail": str(exc)}
    )


app.include_router(tasks_router)
