import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker


# 1. 读取 .env 文件
load_dotenv()

# 2. 获取数据库配置
database_url = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "3306")),
    database=os.getenv("DB_NAME")
)
# 3. 创建数据库引擎
engine = create_engine(database_url, echo=True)

# 4. 创建 Session 工厂
SessionLocal = sessionmaker(bind=engine)
# 5.管理session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
