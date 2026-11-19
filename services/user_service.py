from sqlalchemy import select
from sqlalchemy.orm import Session

from models import User
from schemas import UserCreate
from security import hash_password, verify_password


# 自定义业务异常
class UsernameAlreadyExistsError(Exception):
    pass


class EmailAlreadyExistsError(Exception):
    pass

class InvalidCredentialsError(Exception):
    pass

# 用户注册
def create_user(db: Session, user_data: UserCreate):

    # 1. 检查用户名是否重复
    existing_user = db.scalar(
        select(User).where(User.username == user_data.username)
    )

    if existing_user is not None:
        raise UsernameAlreadyExistsError("Username already exists")

    # 2. 检查邮箱是否重复
    existing_email = db.scalar(
        select(User).where(User.email == user_data.email)
    )

    if existing_email is not None:
        raise EmailAlreadyExistsError("Email already exists")

    # 3. 密码哈希
    hashed_password = hash_password(user_data.password)

    # 4. 创建 User ORM 对象
    user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password
    )

    # 5. 保存到数据库
    db.add(user)
    db.commit()
    db.refresh(user)

    return user

# 用户登录验证
def authenticate_user(
    db: Session,
    username: str,
    password: str
):
    # 1. 根据用户名查询用户
    user = db.scalar(
        select(User).where(User.username == username)
    )

    # 2. 判断用户是否存在，以及密码是否正确
    if (
        user is None
        or user.hashed_password is None
        or not verify_password(password, user.hashed_password)
    ):
        raise InvalidCredentialsError(
            "Incorrect username or password"
        )

    # 3. 验证成功，返回用户对象
    return user
