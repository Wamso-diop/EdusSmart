"""Justificatifs d'absence (SPEC F5)

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "justificatif",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("seance_id", sa.Integer(), nullable=False),
        sa.Column("etudiant_id", sa.Integer(), nullable=False),
        sa.Column("fichier", sa.String(length=64), nullable=False),
        sa.Column("type_mime", sa.String(length=20), nullable=False),
        sa.Column("motif", sa.String(length=300), nullable=True),
        sa.Column("statut", sa.String(length=10), nullable=False),
        sa.Column("depose_le", sa.DateTime(), nullable=False),
        sa.Column("traite_par", sa.Integer(), nullable=True),
        sa.Column("traite_le", sa.DateTime(), nullable=True),
        sa.Column("commentaire", sa.String(length=300), nullable=True),
        sa.ForeignKeyConstraint(["seance_id"], ["seance.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["etudiant_id"], ["utilisateur.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["traite_par"], ["utilisateur.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_justificatif_seance_id"), "justificatif", ["seance_id"])
    op.create_index(op.f("ix_justificatif_etudiant_id"), "justificatif", ["etudiant_id"])
    op.create_index(op.f("ix_justificatif_statut"), "justificatif", ["statut"])


def downgrade() -> None:
    op.drop_table("justificatif")
