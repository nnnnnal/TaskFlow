
"""add task version and title index

Revision ID: 2026112401
Revises: e5e671418379
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


# revision identifiers
revision: str = "2026112401"
down_revision: Union[str, Sequence[str], None] = "e5e671418379"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def normalize_default(value):
    """统一数据库默认值的表示形式。"""

    if value is None:
        return None

    value = str(value).strip()

    while value.startswith("(") and value.endswith(")"):
        value = value[1:-1].strip()

    return value.strip("'\"")


def upgrade() -> None:
    """统一 tasks 表的乐观锁字段和标题索引。"""

    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # 1. 检查必要的表是否存在
    tables = set(inspector.get_table_names())

    if not {"users", "tasks"}.issubset(tables):
        raise RuntimeError(
            "Expected users and tasks tables before migration."
        )

    # 2. 获取 tasks 当前字段
    columns = {
        column["name"]: column
        for column in inspector.get_columns("tasks")
    }

    # 3. 检查 version 字段
    if "version" not in columns:

        # 不存在：新增 version
        op.add_column(
            "tasks",
            sa.Column(
                "version",
                mysql.INTEGER(unsigned=True),
                nullable=False,
                server_default=sa.text("1")
            )
        )

    else:
        # 已存在：检查字段类型和约束
        version_column = columns["version"]
        current_type = version_column["type"]

        # 必须是整数类型
        if not isinstance(current_type, sa.Integer):
            raise RuntimeError(
                "version must use an integer type."
            )

        is_unsigned = getattr(
            current_type,
            "unsigned",
            False
        )

        normalized_default = normalize_default(
            version_column.get("default")
        )

        # 判断是否符合目标结构
        needs_alter = (
            not isinstance(current_type, mysql.INTEGER)
            or not is_unsigned
            or version_column["nullable"]
            or normalized_default != "1"
        )

        if needs_alter:

            # 检查 NULL
            null_count = bind.execute(
                sa.text(
                    "SELECT COUNT(*) FROM tasks "
                    "WHERE version IS NULL"
                )
            ).scalar_one()

            if null_count > 0:
                raise RuntimeError(
                    "version contains NULL values."
                )

            # 检查版本值范围
            invalid_count = bind.execute(
                sa.text(
                    "SELECT COUNT(*) FROM tasks "
                    "WHERE version < 1 "
                    "OR version > 4294967295"
                )
            ).scalar_one()

            if invalid_count > 0:
                raise RuntimeError(
                    "version contains values outside "
                    "the INT UNSIGNED range."
                )

            # 统一为 INT UNSIGNED NOT NULL DEFAULT 1
            op.alter_column(
                "tasks",
                "version",
                existing_type=current_type,
                type_=mysql.INTEGER(unsigned=True),
                existing_nullable=version_column["nullable"],
                nullable=False,
                existing_server_default=version_column.get("default"),
                server_default=sa.text("1")
            )

    # 4. 检查 idx_tasks_title 索引
    indexes = {
        index["name"]: index
        for index in sa.inspect(bind).get_indexes("tasks")
    }

    if "idx_tasks_title" not in indexes:

        # 不存在：创建标题索引
        op.create_index(
            "idx_tasks_title",
            "tasks",
            ["title"],
            unique=False
        )

    else:
        # 已存在：确认索引定义正确
        existing_index = indexes["idx_tasks_title"]

        if (
            existing_index.get("column_names") != ["title"]
            or existing_index.get("unique")
        ):
            raise RuntimeError(
                "idx_tasks_title exists but has an unexpected definition."
            )


def downgrade() -> None:
    """保护已有数据库结构，禁止自动回滚。"""

    raise RuntimeError(
        "This schema adoption migration is intentionally irreversible. "
        "Restore a verified database backup if rollback is required."
    )
