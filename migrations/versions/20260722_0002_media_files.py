"""media files

Revision ID: 20260722_0002
Revises: 20260722_0001
Create Date: 2026-07-22
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260722_0002"
down_revision: Union[str, None] = "20260722_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "media_files",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_media_files_created_by_id"), "media_files", ["created_by_id"], unique=False)
    op.create_index(op.f("ix_media_files_id"), "media_files", ["id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_media_files_id"), table_name="media_files")
    op.drop_index(op.f("ix_media_files_created_by_id"), table_name="media_files")
    op.drop_table("media_files")
