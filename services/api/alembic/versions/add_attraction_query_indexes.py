"""add attraction query indexes

Revision ID: a7c8d9e0f1b2
Revises: f1a2b3c4d5e6
Create Date: 2026-08-15 20:41:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "a7c8d9e0f1b2"
down_revision: Union[str, Sequence[str], None] = "f1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add indexes used by price and coordinate queries."""

    with op.batch_alter_table("attractions") as batch_op:
        batch_op.create_index(
            "ix_attractions_active_price_band",
            ["is_active", "price_band", "name", "id"],
        )
        batch_op.create_index(
            "ix_attractions_active_coordinates",
            ["is_active", "latitude", "longitude", "name", "id"],
        )


def downgrade() -> None:
    """Remove attraction query indexes."""

    with op.batch_alter_table("attractions") as batch_op:
        batch_op.drop_index("ix_attractions_active_coordinates")
        batch_op.drop_index("ix_attractions_active_price_band")
