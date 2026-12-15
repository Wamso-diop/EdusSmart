"""Segments de transcription des séances (SPEC F6)

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "transcript_segment",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("seance_id", sa.Integer(), nullable=False),
        sa.Column("debut_s", sa.Float(), nullable=False),
        sa.Column("fin_s", sa.Float(), nullable=False),
        sa.Column("texte", sa.String(length=2000), nullable=False),
        sa.ForeignKeyConstraint(["seance_id"], ["seance.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_transcript_segment_seance_id"), "transcript_segment", ["seance_id"])


def downgrade() -> None:
    op.drop_table("transcript_segment")
