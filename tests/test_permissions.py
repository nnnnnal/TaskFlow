
# 1. 用户 A 的任务不能被用户 B 访问和修改
def test_cross_user_crud_isolation(
    client,
    user_pair,
    test_redis
):

    headers_a = user_pair["a"]["headers"]
    headers_b = user_pair["b"]["headers"]

    # 用户 A 创建任务
    create_response = client.post(
        "/tasks",
        headers=headers_a,
        json={
            "title": "用户A的私人任务",
            "description": "不能被用户B访问",
            "status": "pending"
        }
    )
    assert create_response.status_code == 201

    task = create_response.json()

    task_id = task["id"]
    task_version = task["version"]


    # 用户 B GET
    get_response = client.get(
        f"/tasks/{task_id}",
        headers=headers_b
    )

    assert get_response.status_code == 404

    # 用户B尝试修改用户A的任务
    patch_response = client.patch(
        f"/tasks/{task_id}",
        headers=user_pair["b"]["headers"],
        json={
            "title": "用户B尝试修改用户A的任务",
            "expected_version": task_version
        }
    )

    assert patch_response.status_code == 404

    # 用户 B PUT
    put_response = client.put(
        f"/tasks/{task_id}",
        headers=user_pair["b"]["headers"],
        json={
            "title": "用户B尝试替换用户A的任务",
            "description": "越权操作",
            "status": "completed",
        "expected_version": task_version
        }
    )

    assert put_response.status_code == 404

    # 用户 B DELETE
    delete_response = client.delete(
        f"/tasks/{task_id}",
        headers=headers_b
    )

    assert delete_response.status_code == 404

    # 用户 A 再次查询自己的任务
    owner_response = client.get(
        f"/tasks/{task_id}",
        headers=headers_a
    )

    assert owner_response.status_code == 200

    assert owner_response.json()["title"] == "用户A的私人任务"
    assert owner_response.json()["user_id"] == user_pair["a"]["id"]


# 2. 两个用户的任务列表相互隔离
def test_task_list_isolation(
    client,
    user_pair,
    test_redis
):

    headers_a = user_pair["a"]["headers"]
    headers_b = user_pair["b"]["headers"]

    # 用户 A 创建任务
    task_a_response = client.post(
        "/tasks",
        headers=headers_a,
        json={
            "title": "A的任务",
            "status": "pending"
        }
    )

    # 用户 B 创建任务
    task_b_response = client.post(
        "/tasks",
        headers=headers_b,
        json={
            "title": "B的任务",
            "status": "pending"
        }
    )

    assert task_a_response.status_code == 201
    assert task_b_response.status_code == 201

    task_a_id = task_a_response.json()["id"]
    task_b_id = task_b_response.json()["id"]

    # 用户 A 查询列表
    list_a = client.get(
        "/tasks",
        headers=headers_a
    )

    # 用户 B 查询列表
    list_b = client.get(
        "/tasks",
        headers=headers_b
    )

    assert list_a.status_code == 200
    assert list_b.status_code == 200

    ids_a = {
        item["id"]
        for item in list_a.json()["items"]
    }

    ids_b = {
        item["id"]
        for item in list_b.json()["items"]
    }

    assert ids_a == {task_a_id}
    assert ids_b == {task_b_id}

    assert task_b_id not in ids_a
    assert task_a_id not in ids_b
