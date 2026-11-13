from sqlalchemy import text
from database import engine

with engine.connect() as connection:

    result = connection.execute(
        text("SELECT DATABASE(), CURRENT_USER()")
    )

    print("数据库连接成功！")
    print("连接信息：", result.one())

engine.dispose()
