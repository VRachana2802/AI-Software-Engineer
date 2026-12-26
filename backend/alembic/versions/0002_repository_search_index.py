"""search index metadata on repositories

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-26 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "repositories",
        sa.Column("index_status", sa.String(length=32), nullable=False, server_default="not_indexed"),
    )
    op.add_column("repositories", sa.Column("indexed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("repositories", sa.Column("chunk_count", sa.Integer(), nullable=True))
    op.add_column("repositories", sa.Column("embedding_model", sa.String(length=128), nullable=True))
    op.add_column("repositories", sa.Column("index_error", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("repositories") as batch:
        batch.drop_column("index_error")
        batch.drop_column("embedding_model")
        batch.drop_column("chunk_count")
        batch.drop_column("indexed_at")
        batch.drop_column("index_status")
