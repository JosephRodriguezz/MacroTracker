"""Add Phase 7 admin action logs.

Revision ID: 0002_phase_7_admin_action_logs
Revises: 0001_phase_2_core_schema
Create Date: 2026-05-17 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_phase_7_admin_action_logs"
down_revision: str | None = "0001_phase_2_core_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ADMIN_ACTION_TYPES = ("edit", "approve", "reject")


def admin_action_type_enum() -> sa.Enum:
    return sa.Enum(
        *ADMIN_ACTION_TYPES,
        name="admin_action_type",
        native_enum=False,
        create_constraint=True,
        length=32,
    )


def timestamp_columns() -> tuple[sa.Column, sa.Column]:
    return (
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def upgrade() -> None:
    op.create_table(
        "admin_action_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("review_queue_item_id", sa.Uuid(), nullable=False),
        sa.Column("admin_user_id", sa.Uuid(), nullable=True),
        sa.Column("action", admin_action_type_enum(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        *timestamp_columns(),
        sa.CheckConstraint(
            "action IN ('edit', 'approve', 'reject')",
            name="ck_admin_action_logs_action",
        ),
        sa.ForeignKeyConstraint(["admin_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["review_queue_item_id"], ["review_queue.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_admin_action_logs_action", "admin_action_logs", ["action"])
    op.create_index("ix_admin_action_logs_admin_user_id", "admin_action_logs", ["admin_user_id"])
    op.create_index(
        "ix_admin_action_logs_review_queue_item_id",
        "admin_action_logs",
        ["review_queue_item_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_admin_action_logs_review_queue_item_id", table_name="admin_action_logs")
    op.drop_index("ix_admin_action_logs_admin_user_id", table_name="admin_action_logs")
    op.drop_index("ix_admin_action_logs_action", table_name="admin_action_logs")
    op.drop_table("admin_action_logs")
