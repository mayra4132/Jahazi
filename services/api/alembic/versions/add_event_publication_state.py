"""add event publication state

Revision ID: dae1f2b3c4d5
Revises: c9e0f1a2b3d4
Create Date: 2026-09-06 22:45:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "dae1f2b3c4d5"
down_revision: Union[str, Sequence[str], None] = "c9e0f1a2b3d4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Persist whether an event is visible through public discovery."""

    with op.batch_alter_table("events") as batch_op:
        # Existing events were already public before this migration, so preserve
        # that behavior while making newly-created events hidden by default.
        batch_op.add_column(
            sa.Column(
                "is_published",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )
        batch_op.create_index(
            "ix_events_is_published",
            ["is_published"],
        )
        batch_op.create_index(
            "ix_events_published_start",
            ["is_published", "start_at", "id"],
        )

    with op.batch_alter_table("events") as batch_op:
        batch_op.alter_column(
            "is_published",
            server_default=sa.false(),
        )


def downgrade() -> None:
    """Remove event publication state."""

    with op.batch_alter_table("events") as batch_op:
        batch_op.drop_index("ix_events_published_start")
        batch_op.drop_index("ix_events_is_published")
        batch_op.drop_column("is_published")
