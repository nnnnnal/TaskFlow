
from __future__ import annotations

import os
import sys

from pathlib import Path
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv

from sqlalchemy import URL, create_engine, pool


# 1. 获取项目根目录
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# 2. 将项目根目录加入 Python 搜索路径
sys.path.insert(0, str(PROJECT_ROOT))

# 3. 读取项目根目录下的 .env
load_dotenv(PROJECT_ROOT / ".env")

# 4. 导入 ORM 元数据
from models import Base


# 5. 获取 Alembic 配置
config = context.config

# 6. 配置日志
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# 7. 构建数据库连接 URL
def get_database_url():
    required_vars = [
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
        "DB_NAME"
    ]

    missing_vars = [
        name for name in required_vars
        if os.getenv(name) is None
    ]

    if missing_vars:
        raise RuntimeError(
            f"Missing database environment variables: {missing_vars}"
        )

    return URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME")
    )


# 8. 告诉 Alembic 当前项目的 ORM 元数据
target_metadata = Base.metadata


# 9. 离线迁移模式
def run_migrations_offline():

    url = get_database_url()

    context.configure(
        url=url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True
    )

    with context.begin_transaction():
        context.run_migrations()


# 10. 在线迁移模式
def run_migrations_online():

    connectable = create_engine(
        get_database_url(),
        poolclass=pool.NullPool
    )

    try:
        with connectable.connect() as connection:

            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
                compare_server_default=True
            )

            with context.begin_transaction():
                context.run_migrations()

    finally:
        connectable.dispose()


# 11. 根据运行模式选择执行方式
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
