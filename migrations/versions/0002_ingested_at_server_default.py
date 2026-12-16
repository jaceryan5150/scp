"""ingested_at server default now()

Adds a server-side default to signal.ingested_at so non-ORM writers
(seed scripts, raw SQL, other languages, the FieldNode firmware) don't
hit a NOT NULL violation. ORM inserts continue to set it explicitly.

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-26
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("signal", "ingested_at", server_default=sa.text("now()"))


def downgrade() -> None:
    op.alter_column("signal", "ingested_at", server_default=None)
