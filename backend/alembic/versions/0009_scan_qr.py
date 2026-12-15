"""Scan du QR code tournant des séances en salle (SPEC F5)

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "scan_qr",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("seance_id", sa.Integer(), nullable=False),
        sa.Column("etudiant_id", sa.Integer(), nullable=False),
        sa.Column("horodatage", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["seance_id"], ["seance.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["etudiant_id"], ["utilisateur.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("seance_id", "etudiant_id"),
    )
    op.create_index(op.f("ix_scan_qr_seance_id"), "scan_qr", ["seance_id"])


def downgrade() -> None:
    op.drop_table("scan_qr")
