
from routers import tasks as tasks_router


# 1. 测试列表缓存 MISS → HIT
def test_task_list_cache_miss_then_hit(
    client,
    user_pair,
    test_redis,
    monkeypatch
):
    headers = user_pair["a"]["headers"]
    user_id = user_pair["a"]["id"]

    # 创建任务
    create_response = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Redis 列表缓存测试",
            "status": "pending"
        }
    )

    assert create_response.status_code == 201

    # 第一次查询：预期 MISS
    first_response = client.get(
        "/tasks",
        headers=headers
    )

    assert first_response.status_code == 200

    # 检查 Redis 是否真正写入缓存
    keys = list(
        test_redis.scan_iter(
            match=f"tasks:list:user_id={user_id}:*"
        )
    )

    assert len(keys) == 1

    cached_data = test_redis.get(keys[0])

    assert cached_data is not None

    # 禁止再次查询 MySQL
    # 如果第二次 GET 没有命中 Redis，测试就会失败
    def unexpected_db_query(*args, **kwargs):
        raise AssertionError("Cache HIT should not query MySQL")

    monkeypatch.setattr(
        tasks_router.task_service,
        "get_tasks",
        unexpected_db_query
    )

    # 第二次查询：预期 HIT
    second_response = client.get(
        "/tasks",
        headers=headers
    )

    assert second_response.status_code == 200

    assert second_response.json() == first_response.json()


# 2. 测试详情缓存和空值缓存
def test_task_detail_and_null_cache(
    client,
    user_pair,
    test_redis,
    monkeypatch
):
    headers = user_pair["a"]["headers"]
    user_id = user_pair["a"]["id"]

    # 创建任务
    create_response = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Redis 详情缓存测试",
            "status": "pending"
        }
    )

    assert create_response.status_code == 201

    task = create_response.json()

    task_id = task["id"]
    task_version = task["version"]

    # 第一次查询详情
    first_response = client.get(
        f"/tasks/{task_id}",
        headers=headers
    )

    assert first_response.status_code == 200

    detail_key = f"tasks:detail:{user_id}:{task_id}"

    # 确认详情已经写入 Redis
    assert test_redis.exists(detail_key) == 1

    # 查询一个不存在的任务
    missing_id = 999999999

    missing_response = client.get(
        f"/tasks/{missing_id}",
        headers=headers
    )

    assert missing_response.status_code == 404

    null_key = f"tasks:detail:{user_id}:{missing_id}"

    # 确认空值缓存写入成功
    assert test_redis.get(null_key) == "__NULL__"

    # 禁止再次查询 MySQL
    def unexpected_db_query(*args, **kwargs):
        raise AssertionError("Cache HIT should not query MySQL")

    monkeypatch.setattr(
        tasks_router.task_service,
        "get_task",
        unexpected_db_query
    )

    # 第二次查询正常任务：详情缓存 HIT
    second_response = client.get(
        f"/tasks/{task_id}",
        headers=headers
    )

    assert second_response.status_code == 200

    # 第二次查询不存在的任务：空值缓存 HIT
    second_missing = client.get(
        f"/tasks/{missing_id}",
        headers=headers
    )

    assert second_missing.status_code == 404


# 3. 测试缓存失效和用户隔离
def test_cache_invalidation_is_user_scoped(
    client,
    user_pair,
    test_redis
):
    headers_a = user_pair["a"]["headers"]
    headers_b = user_pair["b"]["headers"]

    user_a_id = user_pair["a"]["id"]
    user_b_id = user_pair["b"]["id"]

    # A 创建任务
    task_a = client.post(
        "/tasks",
        headers=headers_a,
        json={
            "title": "A的缓存测试",
            "status": "pending"
        }
    ).json()
    task_version = task_a["version"]

    # B 创建任务
    task_b = client.post(
        "/tasks",
        headers=headers_b,
        json={
            "title": "B的缓存测试",
            "status": "pending"
        }
    ).json()

    # 分别查询列表和详情，建立四个缓存
    for headers, task_id in [
        (headers_a, task_a["id"]),
        (headers_b, task_b["id"])
    ]:
        client.get("/tasks", headers=headers)

        client.get(
            f"/tasks/{task_id}",
            headers=headers
        )

    # 构造对应缓存 Key
    list_keys_a = list(
        test_redis.scan_iter(
            match=f"tasks:list:user_id={user_a_id}:*"
        )
    )

    list_keys_b = list(
        test_redis.scan_iter(
            match=f"tasks:list:user_id={user_b_id}:*"
        )
    )

    detail_key_a = f"tasks:detail:{user_a_id}:{task_a['id']}"
    detail_key_b = f"tasks:detail:{user_b_id}:{task_b['id']}"

    assert len(list_keys_a) == 1
    assert len(list_keys_b) == 1

    assert test_redis.exists(detail_key_a) == 1
    assert test_redis.exists(detail_key_b) == 1

    # A 修改自己的任务
    update_response = client.patch(
        f"/tasks/{task_a['id']}",
        headers=headers_a,
        json={
            "title": "A修改后的任务",
	    "expected_version": task_version
        }
    )

    assert update_response.status_code == 200

    # A 的列表和详情缓存应该被删除
    assert test_redis.exists(list_keys_a[0]) == 0
    assert test_redis.exists(detail_key_a) == 0

    # B 的列表和详情缓存应该保留
    assert test_redis.exists(list_keys_b[0]) == 1
    assert test_redis.exists(detail_key_b) == 1
