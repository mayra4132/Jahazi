"""add m1 query constraints

Revision ID: f1a2b3c4d5e6
Revises: d23250b760c4
Create Date: 2026-08-08 15:45:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, Sequence[str], None] = "d23250b760c4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add constraints and indexes justified by M1 data/query patterns."""

    with op.batch_alter_table("attractions") as batch_op:
        batch_op.create_check_constraint(
            "ck_attractions_name_not_blank",
            "length(trim(name)) > 0",
        )
        batch_op.create_check_constraint(
            "ck_attractions_slug_not_blank",
            "length(trim(slug)) > 0",
        )
        batch_op.create_check_constraint(
            "ck_attractions_category_not_blank",
            "length(trim(category)) > 0",
        )
        batch_op.create_check_constraint(
            "ck_attractions_area_not_blank",
            "length(trim(area)) > 0",
        )
        batch_op.create_check_constraint(
            "ck_attractions_source_name_not_blank",
            (
                "source_name IS NULL "
                "OR length(trim(source_name)) > 0"
            ),
        )
        batch_op.create_check_constraint(
            "ck_attractions_source_identifier_not_blank",
            (
                "source_identifier IS NULL "
                "OR length(trim(source_identifier)) > 0"
            ),
        )
        batch_op.create_index(
            "ix_attractions_active_category_area_name",
            [
                "is_active",
                "category",
                "area",
                "name",
                "id",
            ],
        )

    with op.batch_alter_table("source_records") as batch_op:
        batch_op.create_check_constraint(
            "ck_source_records_entity_id_not_blank",
            "length(trim(entity_id)) > 0",
        )
        batch_op.create_check_constraint(
            "ck_source_records_source_name_not_blank",
            "length(trim(source_name)) > 0",
        )
        batch_op.create_check_constraint(
            "ck_source_records_source_identifier_not_blank",
            "length(trim(source_identifier)) > 0",
        )


def downgrade() -> None:
    """Remove M1 query constraints and indexes."""

    with op.batch_alter_table("source_records") as batch_op:
        batch_op.drop_constraint(
            "ck_source_records_source_identifier_not_blank",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_source_records_source_name_not_blank",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_source_records_entity_id_not_blank",
            type_="check",
        )

    with op.batch_alter_table("attractions") as batch_op:
        batch_op.drop_index(
            "ix_attractions_active_category_area_name"
        )
        batch_op.drop_constraint(
            "ck_attractions_source_identifier_not_blank",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_attractions_source_name_not_blank",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_attractions_area_not_blank",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_attractions_category_not_blank",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_attractions_slug_not_blank",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_attractions_name_not_blank",
            type_="check",
        )
