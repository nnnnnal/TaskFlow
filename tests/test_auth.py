
import uuid
import pytest
from datetime import timedelta
from models import User
from security import create_access_token

def make_user_data():
    suffix = uuid.uuid4().hex[:8]

    return {
        "username": f"auth_test_{suffix}",
        "email": f"auth_test_{suffix}@example.com",
        "password": "TestPassword123!"
    }


# 1. 正常注册
def test_register_success(client):

    user_data = make_user_data()

    response = client.post(
        "/auth/register",
        json=user_data
    )

    assert response.status_code == 201

    data = response.json()

    assert data["username"] == user_data["username"]
    assert data["email"] == user_data["email"]

    # 不允许返回密码哈希
    assert "hashed_password" not in data


# 2. 重复用户名和重复邮箱
def test_register_duplicate_username_and_email(client):

    user_data = make_user_data()

    first_response = client.post(
        "/auth/register",
        json=user_data
    )

    assert first_response.status_code == 201

    # 重复用户名
    duplicate_username = {
        **user_data,
        "email": f"another_{user_data['email']}"
    }

    response = client.post(
        "/auth/register",
        json=duplicate_username
    )

    assert response.status_code == 409

    # 重复邮箱
    duplicate_email = {
        **user_data,
        "username": f"another_{user_data['username']}"
    }

    response = client.post(
        "/auth/register",
        json=duplicate_email
    )

    assert response.status_code == 409


# 3. 正常登录、错误密码
def test_login_success_and_wrong_password(client):

    user_data = make_user_data()

    client.post(
        "/auth/register",
        json=user_data
    )

    # 正确密码
    response = client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": user_data["password"]
        }
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    assert response.json()["token_type"] == "bearer"
    assert token

    # 使用 JWT 获取当前用户
    me_response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert me_response.status_code == 200
    assert me_response.json()["username"] == user_data["username"]

    # 错误密码
    wrong_response = client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": "WrongPassword123!"
        }
    )

    assert wrong_response.status_code == 401


# 4. 未携带 Token、无效 Token
def test_auth_rejects_missing_and_invalid_token(client):

    # 未携带 Token
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"

    # 携带无效 Token
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"

# 5. 测试过期 Token
def test_auth_rejects_expired_token(client):

    # 1. 生成一个已经过期的 JWT
    expired_token = create_access_token(
        data={"sub": "1"},
        expires_delta=timedelta(seconds=-1)
    )

    # 2. 使用过期 Token 请求接口
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {expired_token}"
        }
    )

    # 3. 验证结果
    assert response.status_code == 401

    assert response.json()["detail"] == "Invalid or expired token"

    assert response.headers["www-authenticate"] == "Bearer"

# 6. 测试用户删除后，原 JWT 失效
def test_auth_rejects_token_after_user_deleted(client, db_session):

    # 1. 注册用户
    user_data = make_user_data()

    register_response = client.post(
        "/auth/register",
        json=user_data
    )

    assert register_response.status_code == 201

    user_id = register_response.json()["id"]

    # 2. 用户登录，获取 JWT
    login_response = client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": user_data["password"]
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # 3. 确认用户存在，然后删除用户
    user = db_session.get(User, user_id)

    assert user is not None

    db_session.delete(user)
    db_session.flush()

    # 4. 使用原来的 JWT 请求接口
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    # 5. 验证用户已经不存在，认证失败
    assert response.status_code == 401

    assert response.json()["detail"] == "User not found"

    assert response.headers["www-authenticate"] == "Bearer"

# 7. 测试注册时发生数据库唯一约束冲突
@pytest.mark.parametrize(
    "duplicate_field",
    ["username", "email"]
)
def test_register_handles_concurrent_duplicate(
    client,
    db_session,
    monkeypatch,
    duplicate_field
):
    # 1. 先注册一个用户
    user_data = make_user_data()

    first_response = client.post(
        "/auth/register",
        json=user_data
    )

    assert first_response.status_code == 201

    # 2. 保存原始查询方法
    original_scalar = db_session.scalar

    # 3. 模拟并发场景：
    # 初始的用户名、邮箱检查均认为不存在
    call_count = 0

    def simulated_concurrent_query(statement, *args, **kwargs):
        nonlocal call_count
        call_count += 1

        if call_count <= 2:
            return None

        return original_scalar(statement, *args, **kwargs)

    monkeypatch.setattr(
        db_session,
        "scalar",
        simulated_concurrent_query
    )

    # 4. 构造重复注册请求
    duplicate_data = make_user_data()

    if duplicate_field == "username":
        duplicate_data["username"] = user_data["username"]

    else:
        duplicate_data["email"] = user_data["email"]

    # 5. 提交注册
    response = client.post(
        "/auth/register",
        json=duplicate_data
    )

    # 6. 验证数据库唯一约束冲突被正确处理
    assert response.status_code == 409

    if duplicate_field == "username":
        assert response.json()["detail"] == "Username already exists"
    else:
        assert response.json()["detail"] == "Email already exists"
