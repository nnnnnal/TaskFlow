import os
import uuid

import pytest
import redis

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import database_url, get_db
from main import app
from models import Base


# ==============================
# 1. 测试数据库配置
# ==============================

TEST_DATABASE_NAME = os.getenv(
    "TEST_DB_NAME",
    "taskflow_test"
)

test_database_url = database_url.set(
    database=TEST_DATABASE_NAME
)

test_engine = create_engine(
    test_database_url,
    echo=False,
    pool_pre_ping=True
)


TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    join_transaction_mode="create_savepoint"
)


# ==============================
# 2. 初始化测试数据库
# ==============================

@pytest.fixture(scope="session", autouse=True)
def prepare_test_database():

    Base.metadata.create_all(bind=test_engine)

    yield

    test_engine.dispose()


# ==============================
# 3. 测试数据库 Session
# ==============================

@pytest.fixture
def db_session(prepare_test_database):

    connection = test_engine.connect()

    outer_transaction = connection.begin()

    db = TestingSessionLocal(bind=connection)

    try:
        yield db

    finally:
        db.close()

        if outer_transaction.is_active:
            outer_transaction.rollback()

        connection.close()


# ==============================
# 4. FastAPI 测试客户端
# ==============================

@pytest.fixture
def client(db_session):

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)


# ==============================
# 5. 创建两个测试用户
# ==============================

@pytest.fixture
def user_pair(client):

    def create_user(label):

        suffix = uuid.uuid4().hex[:8]

        username = f"pytest_{label}_{suffix}"
        email = f"{username}@example.com"
        password = "TestPassword123!"

        # 注册
        register_response = client.post(
            "/auth/register",
            json={
                "username": username,
                "email": email,
                "password": password
            }
        )

        assert register_response.status_code == 201

        user_id = register_response.json()["id"]

        # 登录
        login_response = client.post(
            "/auth/login",
            json={
                "username": username,
                "password": password
            }
        )

        assert login_response.status_code == 200

        token = login_response.json()["access_token"]

        return {
            "id": user_id,
            "username": username,
            "password": password,
            "token": token,
            "headers": {
                "Authorization": f"Bearer {token}"
            }
        }

    return {
        "a": create_user("a"),
        "b": create_user("b")
    }


# ==============================
# 6. 独立 Redis 测试环境
# ==============================

@pytest.fixture
def test_redis(monkeypatch):

    from routers import tasks as tasks_router

    test_client = redis.Redis(
        host=os.getenv(
            "TEST_REDIS_HOST",
            os.getenv("REDIS_HOST", "127.0.0.1")
        ),
        port=int(os.getenv(
            "TEST_REDIS_PORT",
            os.getenv("REDIS_PORT", "6379")
        )),
        db=int(os.getenv("TEST_REDIS_DB", "1")),
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1
    )

    # 检查 Redis 是否可用
    test_client.ping()

    # 只清理 TaskFlow 测试命名空间
    def clear_task_keys():

        keys = list(
            test_client.scan_iter(match="tasks:*")
        )

        if keys:
            test_client.delete(*keys)

    clear_task_keys()

    # 替换 tasks.py 中使用的 Redis 客户端
    monkeypatch.setattr(
        tasks_router,
        "redis_client",
        test_client
    )

    try:
        yield test_client

    finally:
        clear_task_keys()
        test_client.close()
