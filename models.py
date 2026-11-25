
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    String,
    Text,
    ForeignKey,
    TIMESTAMP,
    text,
    Index
)
from sqlalchemy.dialects.mysql import INTEGER
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# 1. 定义 ORM 基类
class Base(DeclarativeBase):
    pass


# 2. 定义 User 模型
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    username: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True
    )

    email: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True
    )

    hashed_password: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    tasks: Mapped[list["Task"]] = relationship(
        back_populates="user"
    )


# 3. 定义 Task 模型
class Task(Base):
    __tablename__ = "tasks"

    __table_args__ = (
        Index("idx_tasks_title", "title"),
    )

    id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default=text("'pending'")
    )

    created_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP,
        nullable=True,
        server_default=text("CURRENT_TIMESTAMP")
    )

    user_id: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        ForeignKey("users.id"),
        nullable=False
    )

    version: Mapped[int] = mapped_column(
        INTEGER(unsigned=True),
        nullable=False,
        default=1,
        server_default=text("1")
    )

    user: Mapped["User"] = relationship(
        back_populates="tasks"
    )
    __mapper_args__ = {
        "version_id_col": version
    }
