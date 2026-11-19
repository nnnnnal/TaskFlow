
from redis.exceptions import RedisError

from routers import tasks as tasks_router


# 模拟发生故障的 Redis 客户端
class FakeRedis:

    def __init__(self, fail_get=False, fail_set=False):
        self.fail_get = fail_get
        self.fail_set = fail_set

        self.get_calls = []
        self.set_calls = []

    def get(self, key):

        self.get_calls.append(key)

        if self.fail_get:
            raise RedisError("Simulated Redis GET failure")

        return None

    def set(self, key, value, ex=None):

        self.set_calls.append((key, value, ex))

        if self.fail_set:
            raise RedisError("Simulated Redis SET failure")

        return True


# 1. Redis GET 故障：回源 MySQL，不再尝试写缓存
def test_redis_get_failure_fallback(
    client,
    user_pair,
    test_redis,
    monkeypatch
):

    headers = user_pair["a"]["headers"]

    # 先在正常情况下创建任务
    create_response = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Redis 故障降级测试",
            "status": "pending"
        }
    )

    assert create_response.status_code == 201

    task_id = create_response.json()["id"]

    # 模拟 Redis GET 故障
    fake_redis = FakeRedis(fail_get=True)

    monkeypatch.setattr(
        tasks_router,
        "redis_client",
        fake_redis
    )

    # 测试列表查询
    list_response = client.get(
        "/tasks",
        headers=headers
    )

    assert list_response.status_code == 200

    assert list_response.json()["total"] == 1

    # 测试详情查询
    detail_response = client.get(
        f"/tasks/{task_id}",
        headers=headers
    )

    assert detail_response.status_code == 200

    assert detail_response.json()["title"] == "Redis 故障降级测试"

    # 测试不存在的任务
    missing_response = client.get(
        "/tasks/999999999",
        headers=headers
    )

    assert missing_response.status_code == 404

    # Redis GET 失败后，不应该再尝试 SET
    assert fake_redis.get_calls
    assert fake_redis.set_calls == []


# 2. Redis SET 故障：不能影响正常业务响应
def test_redis_set_failure_does_not_break_api(
    client,
    user_pair,
    test_redis,
    monkeypatch
):

    headers = user_pair["a"]["headers"]

    # 先创建任务
    create_response = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Redis 写入失败测试",
            "status": "pending"
        }
    )

    assert create_response.status_code == 201

    task_id = create_response.json()["id"]

    # GET 正常返回 MISS，但 SET 会失败
    fake_redis = FakeRedis(fail_set=True)

    monkeypatch.setattr(
        tasks_router,
        "redis_client",
        fake_redis
    )

    # 列表查询
    list_response = client.get(
        "/tasks",
        headers=headers
    )

    assert list_response.status_code == 200

    # 详情查询
    detail_response = client.get(
        f"/tasks/{task_id}",
        headers=headers
    )

    assert detail_response.status_code == 200

    # 不存在的任务：空值缓存写入失败，但仍应返回 404
    missing_response = client.get(
        "/tasks/999999999",
        headers=headers
    )

    assert missing_response.status_code == 404

    # 三次缓存写入均被尝试
    assert len(fake_redis.set_calls) == 3
