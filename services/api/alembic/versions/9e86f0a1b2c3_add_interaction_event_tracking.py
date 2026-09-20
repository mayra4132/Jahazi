"""Add interaction event tracking.

Revision ID: 9e86f0a1b2c3
Revises: 8d75d9d82a5c
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9e86f0a1b2c3"
down_revision: Union[str, Sequence[str], None] = "8d75d9d82a5c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "interaction_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("event_type", sa.String(length=20), nullable=False),
        sa.Column("entity_type", sa.String(length=30), nullable=True),
        sa.Column("entity_id", sa.String(length=36), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_interaction_events_user_id",
        "interaction_events",
        ["user_id"],
    )
    op.create_index(
        "ix_interaction_events_event_type",
        "interaction_events",
        ["event_type"],
    )
    op.create_index(
        "ix_interaction_events_created_at",
        "interaction_events",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_interaction_events_created_at",
        table_name="interaction_events",
    )
    op.drop_index(
        "ix_interaction_events_event_type",
        table_name="interaction_events",
    )
    op.drop_index(
        "ix_interaction_events_user_id",
        table_name="interaction_events",
    )
    op.drop_table("interaction_events")