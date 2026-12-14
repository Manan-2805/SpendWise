"""Persist account email delivery requests alongside tokens."""

import sqlalchemy as sa

from alembic import op

revision = "b9f0e7a234c1"
down_revision = "a8b7e2d1c690"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "account_email_outbox",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("correlation_id", sa.String(36)),
        sa.CheckConstraint(
            "kind IN ('verify-email', 'reset-password')", name="ck_account_email_kind"
        ),
    )
    for column in ("user_id", "available_at", "expires_at"):
        op.create_index(
            f"ix_account_email_outbox_{column}", "account_email_outbox", [column]
        )


def downgrade() -> None:
    op.drop_table("account_email_outbox")
