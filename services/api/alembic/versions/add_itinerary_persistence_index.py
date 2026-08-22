"""add itinerary persistence index

Revision ID: b8d9e0f1a2c3
Revises: a7c8d9e0f1b2
Create Date: 2026-08-22 15:20:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "b8d9e0f1a2c3"
down_revision: Union[str, Sequence[str], None] = "a7c8d9e0f1b2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Index ownership-scoped itinerary list/reopen queries."""

    with op.batch_alter_table("itineraries") as batch_op:
        batch_op.create_index(
            "ix_itineraries_user_updated_id",
            ["user_id", "updated_at", "id"],
        )


def downgrade() -> None:
    """Remove the itinerary persistence index."""

    with op.batch_alter_table("itineraries") as batch_op:
        batch_op.drop_index("ix_itineraries_user_updated_id")
