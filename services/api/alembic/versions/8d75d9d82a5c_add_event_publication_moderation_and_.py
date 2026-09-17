"""add event publication moderation and user roles

Revision ID: 8d75d9d82a5c
Revises: dae1f2b3c4d5
Create Date: 2026-09-06 16:17:01.669220

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op



# Revision identifiers, used by Alembic.
revision: str = "8d75d9d82a5c"
down_revision: str | Sequence[str] | None = "dae1f2b3c4d5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add user roles and event publication/moderation fields."""

    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "role",
                sa.String(length=20),
                nullable=False,
                server_default="traveller",
            )
        )
        batch_op.create_check_constraint(
            "ck_users_role",
            "role IN ('traveller', 'vendor', 'admin')",
        )
        batch_op.create_index(
            "ix_users_role",
            ["role"],
        )

    with op.batch_alter_table("events") as batch_op:
        batch_op.add_column(
            sa.Column(
                "publication_status",
                sa.String(length=20),
                nullable=False,
                server_default="published",
            )
        )
        batch_op.add_column(
            sa.Column(
                "moderation_status",
                sa.String(length=20),
                nullable=False,
                server_default="approved",
            )
        )
        batch_op.add_column(
            sa.Column(
                "assigned_to",
                sa.String(length=36),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "updated_by",
                sa.String(length=36),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "published_at",
                sa.DateTime(),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "published_by",
                sa.String(length=36),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "moderated_at",
                sa.DateTime(),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "moderated_by",
                sa.String(length=36),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "moderation_note",
                sa.Text(),
                nullable=True,
            )
        )

        batch_op.create_check_constraint(
            "ck_events_publication_status",
            "publication_status IN ('published', 'unpublished')",
        )
        batch_op.create_check_constraint(
            "ck_events_moderation_status",
            "moderation_status IN ('pending', 'approved', 'rejected')",
        )

        batch_op.create_index(
            "ix_events_publication_status",
            ["publication_status"],
        )
        batch_op.create_index(
            "ix_events_moderation_status",
            ["moderation_status"],
        )
        batch_op.create_index(
            "ix_events_assigned_to",
            ["assigned_to"],
        )
        batch_op.create_index(
            "ix_events_updated_by",
            ["updated_by"],
        )
        batch_op.create_index(
            "ix_events_published_by",
            ["published_by"],
        )
        batch_op.create_index(
            "ix_events_moderated_by",
            ["moderated_by"],
        )
        batch_op.create_foreign_key(
            "fk_events_assigned_to_users",
            "users",
            ["assigned_to"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_events_updated_by_users",
            "users",
            ["updated_by"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_events_published_by_users",
            "users",
            ["published_by"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_events_moderated_by_users",
            "users",
            ["moderated_by"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    """Remove user roles and event publication/moderation fields."""

    with op.batch_alter_table("events") as batch_op:
        batch_op.drop_constraint(
            "fk_events_moderated_by_users",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_events_published_by_users",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_events_updated_by_users",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_events_assigned_to_users",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_events_moderated_by")
        batch_op.drop_index("ix_events_published_by")
        batch_op.drop_index("ix_events_updated_by")
        batch_op.drop_index("ix_events_assigned_to")
        batch_op.drop_index("ix_events_moderation_status")
        batch_op.drop_index("ix_events_publication_status")
        batch_op.drop_constraint(
            "ck_events_moderation_status",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_events_publication_status",
            type_="check",
        )
        batch_op.drop_column("moderation_note")
        batch_op.drop_column("moderated_by")
        batch_op.drop_column("moderated_at")
        batch_op.drop_column("published_by")
        batch_op.drop_column("published_at")
        batch_op.drop_column("updated_by")
        batch_op.drop_column("assigned_to")
        batch_op.drop_column("moderation_status")
        batch_op.drop_column("publication_status")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_role")
        batch_op.drop_constraint(
            "ck_users_role",
            type_="check",
        )
        batch_op.drop_column("role")
