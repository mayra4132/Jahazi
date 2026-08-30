"""add vendor application state and event category

Revision ID: c9e0f1a2b3d4
Revises: b8d9e0f1a2c3
Create Date: 2026-08-30 07:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "c9e0f1a2b3d4"
down_revision: Union[str, Sequence[str], None] = "b8d9e0f1a2c3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add fields and indexes required by vendor/event discovery APIs."""

    with op.batch_alter_table("vendors") as batch_op:
        batch_op.add_column(
            sa.Column(
                "application_status",
                sa.String(length=20),
                nullable=False,
                server_default="approved",
            )
        )
        batch_op.create_check_constraint(
            "ck_vendors_application_status",
            "application_status IN ('pending', 'approved', 'rejected')",
        )
        batch_op.create_index(
            "ix_vendors_application_status",
            ["application_status"],
        )
        batch_op.create_index(
            "ix_vendors_public_area_name",
            ["application_status", "area", "name", "id"],
        )

    with op.batch_alter_table("events") as batch_op:
        batch_op.add_column(
            sa.Column(
                "category",
                sa.String(length=150),
                nullable=False,
                server_default="General",
            )
        )
        batch_op.create_check_constraint(
            "ck_events_category_not_blank",
            "length(trim(category)) > 0",
        )
        batch_op.create_index("ix_events_category", ["category"])
        batch_op.create_index(
            "ix_events_category_start",
            ["category", "start_at", "id"],
        )


def downgrade() -> None:
    """Remove vendor/event API persistence fields."""

    with op.batch_alter_table("events") as batch_op:
        batch_op.drop_index("ix_events_category_start")
        batch_op.drop_index("ix_events_category")
        batch_op.drop_constraint(
            "ck_events_category_not_blank",
            type_="check",
        )
        batch_op.drop_column("category")

    with op.batch_alter_table("vendors") as batch_op:
        batch_op.drop_index("ix_vendors_public_area_name")
        batch_op.drop_index("ix_vendors_application_status")
        batch_op.drop_constraint(
            "ck_vendors_application_status",
            type_="check",
        )
        batch_op.drop_column("application_status")
