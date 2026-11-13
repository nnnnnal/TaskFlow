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

    new_task = Task(
        title="学习 SQLAlchemy",
        description="掌握 ORM 的基本操作",
        status="pending",
        user_id=1
    )

    session.add(new_task)
    session.commit()

    print("新增任务成功，ID：", new_task.id)

engine.dispose()
