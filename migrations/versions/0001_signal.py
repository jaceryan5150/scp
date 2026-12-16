"""signal table

Revision ID: 0001
Revises:
Create Date: 2026-05-26
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "signal",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("source", sa.String(40), nullable=False, index=True),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("family", sa.String(24), nullable=False, index=True),
        sa.Column("actor", sa.String(80), nullable=False, server_default="me"),
        sa.Column("node", sa.String(80), nullable=False),
        sa.Column("ts_start", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("ts_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lat", sa.Float, nullable=True),
        sa.Column("lng", sa.Float, nullable=True),
        sa.Column("payload", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("fingerprint", sa.String(200), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_unique_constraint("uq_signal_fingerprint", "signal", ["fingerprint"])


def downgrade() -> None:
    op.drop_table("signal")
