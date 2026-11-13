from getpass import getpass
from sqlalchemy import URL, create_engine, text

# 1. 获取数据库密码
password = getpass("请输入 MySQL 密码: ")

# 2. 创建数据库连接地址
database_url = URL.create(
    drivername="mysql+pymysql",
    username="taskflow_app",
    password=password,
    host="127.0.0.1",
    port=3306,
    database="taskflow"
)

# 3. 创建数据库引擎
engine = create_engine(database_url)

# 4. 建立连接并执行 SQL
with engine.connect() as connection:

    result = connection.execute(
        text("""
            SELECT
                DATABASE() AS db,
                CURRENT_USER() AS account,
                VERSION() AS version
        """)
    )

    row = result.mappings().one()

    print("数据库连接成功！")
    print("当前数据库：", row["db"])
    print("当前账户：", row["account"])
    print("MySQL 版本：", row["version"])

# 5. 释放引擎资源
engine.dispose()
