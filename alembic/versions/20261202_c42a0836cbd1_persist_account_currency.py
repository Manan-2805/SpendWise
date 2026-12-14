"""Persist the denomination of each account's existing and future amounts."""

import os
import re

import sqlalchemy as sa

from alembic import op

revision = "c42a0836cbd1"
down_revision = "b9f0e7a234c1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    historical = os.getenv("LEGACY_ACCOUNT_CURRENCY", "XXX")
    if not re.fullmatch(r"[A-Z]{3}", historical):
        raise ValueError(
            "LEGACY_ACCOUNT_CURRENCY must be a three-letter uppercase code"
        )
    op.add_column(
        "users",
        sa.Column("currency", sa.String(3), server_default=historical, nullable=False),
    )
    op.alter_column("users", "currency", server_default="XXX")
    op.create_check_constraint("ck_users_currency", "users", "currency ~ '^[A-Z]{3}$'")


def downgrade() -> None:
    op.drop_column("users", "currency")
