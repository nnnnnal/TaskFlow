
# 1. 完整测试任务 CRUD 生命周期
def test_task_crud_lifecycle(client, user_pair, test_redis):

    headers = user_pair["a"]["headers"]

    # POST：创建任务
    create_response = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "pytest CRUD 测试",
            "description": "自动化测试任务",
            "status": "pending"
        }
    )

    assert create_response.status_code == 201

    task = create_response.json()

    task_id = task["id"]

    assert task["user_id"] == user_pair["a"]["id"]
    assert task["title"] == "pytest CRUD 测试"

    # GET：查询任务列表
    list_response = client.get(
        "/tasks",
        headers=headers
    )

    assert list_response.status_code == 200

    list_data = list_response.json()

    assert list_data["total"] == 1
    assert list_data["items"][0]["id"] == task_id

    # GET：查询任务详情
    detail_response = client.get(
        f"/tasks/{task_id}",
        headers=headers
    )

    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == task_id

    # PATCH：部分更新
    patch_response = client.patch(
        f"/tasks/{task_id}",
        headers=headers,
        json={
            "title": "pytest PATCH 测试"
        }
    )

    assert patch_response.status_code == 200

    assert patch_response.json()["title"] == "pytest PATCH 测试"

    # PUT：完整更新
    put_response = client.put(
        f"/tasks/{task_id}",
        headers=headers,
        json={
            "title": "pytest PUT 测试",
            "description": "完整替换任务内容",
            "status": "completed"
        }
    )

    assert put_response.status_code == 200

    assert put_response.json()["title"] == "pytest PUT 测试"
    assert put_response.json()["status"] == "completed"

    # DELETE：删除任务
    delete_response = client.delete(
        f"/tasks/{task_id}",
        headers=headers
    )

    assert delete_response.status_code == 200

    # 删除后再次查询
    missing_response = client.get(
        f"/tasks/{task_id}",
        headers=headers
    )

    assert missing_response.status_code == 404


# 2. 测试筛选、分页和数据校验
def test_task_filter_pagination_and_validation(
    client,
    user_pair,
    test_redis
):

    headers = user_pair["a"]["headers"]

    # 创建三个任务
    task_data = [
        {"title": "任务A", "status": "pending"},
        {"title": "任务B", "status": "completed"},
        {"title": "任务C", "status": "completed"}
    ]

    for data in task_data:

        response = client.post(
            "/tasks",
            headers=headers,
            json=data
        )

        assert response.status_code == 201

    # 筛选 completed，并限制只返回一条
    response = client.get(
        "/tasks?status=completed&skip=0&limit=1&sort_by=id&order=desc",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "completed"

    # 创建任务时 title 不能为空
    invalid_create = client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "",
            "status": "pending"
        }
    )

    assert invalid_create.status_code == 422

    # PATCH 不提供字段
    existing_task_id = data["items"][0]["id"]

    empty_patch = client.patch(
        f"/tasks/{existing_task_id}",
        headers=headers,
        json={}
    )

    assert empty_patch.status_code == 400

    # PATCH 不允许 title 为 null
    null_title_patch = client.patch(
        f"/tasks/{existing_task_id}",
        headers=headers,
        json={
            "title": None
        }
    )

    assert null_title_patch.status_code == 422

