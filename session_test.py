from getpass import getpass

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from models import Task

# 1. 创建数据库连接
password = getpass("请输入 MySQL 密码: ")

database_url = URL.create(
    drivername="mysql+pymysql",
    username="taskflow_app",
    password=password,
    host="127.0.0.1",
    port=3306,
    database="taskflow"
)

engine = create_engine(database_url, echo=True)

# 2. 创建 Session 工厂
SessionLocal = sessionmaker(bind=engine)

# 3. 创建 Session 并查询任务
with SessionLocal() as session:

    task = session.get(Task, 1)

    if task is not None:
        print("任务名称：", task.title)
        print("任务状态：", task.status)
        print("所属用户：", task.user.username)
    else:
        print("没有找到该任务")

engine.dispose()

