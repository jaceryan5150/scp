"""enrichment table

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-25
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "enrichment",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("signal_fingerprint", sa.String(200), nullable=False, index=True),
        sa.Column("classifier", sa.String(80), nullable=False),
        sa.Column("label", sa.String(40), nullable=False),
        sa.Column("confidence", sa.Float, nullable=False),
        sa.Column("rationale", sa.String(500), nullable=False),
        sa.Column("rung", sa.String(24), nullable=False, server_default="association"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_unique_constraint(
        "uq_enrichment_signal_classifier", "enrichment", ["signal_fingerprint", "classifier"]
    )


def downgrade() -> None:
    op.drop_table("enrichment")
