
from sqlalchemy import text


# 测试 1：检查 FastAPI 是否正常运行
def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200

    assert response.json() == {
        "message": "Hello FastAPI"
    }


# 测试 2：检查是否真正连接到了测试数据库
def test_database_is_test_database(db_session):
    result = db_session.execute(
        text("SELECT DATABASE()")
    ).scalar_one()

    assert result == "taskflow_test"
