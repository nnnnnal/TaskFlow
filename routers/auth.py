from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from schemas import UserCreate, UserOut, UserLogin, Token
from services import user_service
from security import create_access_token
from models import User
from dependencies import get_current_user

from services.user_service import (
    UsernameAlreadyExistsError,
    EmailAlreadyExistsError,
    InvalidCredentialsError
)


router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED
)
def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    try:
        user = user_service.create_user(db, user_data)

    except UsernameAlreadyExistsError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    return user

# 用户登录
@router.post(
    "/login",
    response_model=Token
)
def login(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    try:
        # 1. 验证用户名和密码
        user = user_service.authenticate_user(
            db,
            user_data.username,
            user_data.password
        )

    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"}
        )

    # 2. 生成 JWT
    access_token = create_access_token(
        data={"sub": str(user.id)}
    )

    # 3. 返回 Token
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

# 获取当前登录用户
@router.get("/me", response_model=UserOut)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user
