"""Index category references for reassignment and foreign-key updates."""

from alembic import op

revision = "d0a54a2bfd92"
down_revision = "c42a0836cbd1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.create_index("ix_transactions_category_id", "transactions", ["category_id"])


def downgrade() -> None:
    op.drop_index("ix_transactions_category_id", table_name="transactions")
