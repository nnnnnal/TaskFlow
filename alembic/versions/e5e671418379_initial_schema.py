
"""initial schema

Revision ID: e5e671418379
Revises:
Create Date: 2026-11-24
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


# revision identifiers
revision: str = "e5e671418379"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """创建 TaskFlow 初始数据库结构。"""

    # 1. 创建 users 表
    op.create_table(
        "users",

        sa.Column(
            "id",
            mysql.INTEGER(unsigned=True),
            autoincrement=True,
            nullable=False
        ),

        sa.Column(
            "username",
            sa.String(length=50),
            nullable=False
        ),

        sa.Column(
            "email",
            sa.String(length=100),
            nullable=False
        ),

        sa.Column(
            "hashed_password",
            sa.String(length=255),
            nullable=True
        ),

        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
        sa.UniqueConstraint("email"),

        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_0900_ai_ci"
    )

    # 2. 创建 tasks 表
    op.create_table(
        "tasks",

        sa.Column(
            "id",
            mysql.INTEGER(unsigned=True),
            autoincrement=True,
            nullable=False
        ),

        sa.Column(
            "title",
            sa.String(length=200),
            nullable=False
        ),

        sa.Column(
            "description",
            sa.Text(),
            nullable=True
        ),

        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'pending'"),
            nullable=False
        ),

        sa.Column(
            "created_at",
            mysql.TIMESTAMP(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True
        ),

        sa.Column(
            "user_id",
            mysql.INTEGER(unsigned=True),
            nullable=False
        ),

        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"]
        ),

        sa.PrimaryKeyConstraint("id"),

        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_0900_ai_ci"
    )


def downgrade() -> None:
    raise RuntimeError(
        "Initial schema is a protected baseline. "
        "Automatic downgrade is disabled to protect existing data."
    )
