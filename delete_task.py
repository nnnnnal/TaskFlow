from getpass import getpass
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker
from models import Task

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
SessionLocal = sessionmaker(bind=engine)

with SessionLocal() as session:

    task = session.get(Task, 4)

    if task is not None:
        session.delete(task)
        session.commit()
        print("任务删除成功！")
    else:
        print("没有找到该任务")

engine.dispose()
