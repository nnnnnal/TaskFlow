
import uuid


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

    # 携带无效 Token
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )

    assert response.status_code == 401
