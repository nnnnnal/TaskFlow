
from getpass import getpass

from sqlalchemy import URL, create_engine, select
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

    statement = (
        select(Task)
        .where(Task.status == "completed")
        .order_by(Task.id.desc())
        .limit(1)
        .offset(0)
    )

    tasks = session.scalars(statement).all()

    for task in tasks:
        print(task.id, task.title, task.status)

engine.dispose()
