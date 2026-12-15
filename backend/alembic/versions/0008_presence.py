"""Présence automatique : signaux, « Je suis là », résultats (SPEC F5)

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _texte(n: int) -> sqlmodel.AutoString:
    return sqlmodel.sql.sqltypes.AutoString(length=n)


def _liens() -> list:
    return [
        sa.ForeignKeyConstraint(["seance_id"], ["seance.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["etudiant_id"], ["utilisateur.id"], ondelete="CASCADE"),
    ]


def upgrade() -> None:
    op.create_table(
        "heartbeat",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("seance_id", sa.Integer(), nullable=False),
        sa.Column("etudiant_id", sa.Integer(), nullable=False),
        sa.Column("horodatage", sa.DateTime(), nullable=False),
        sa.Column("visible", sa.Boolean(), nullable=False),
        *_liens(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_heartbeat_seance_etudiant", "heartbeat", ["seance_id", "etudiant_id"])
    op.create_table(
        "check_in",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("seance_id", sa.Integer(), nullable=False),
        sa.Column("etudiant_id", sa.Integer(), nullable=False),
        sa.Column("envoye_a", sa.DateTime(), nullable=False),
        sa.Column("repondu_a", sa.DateTime(), nullable=True),
        *_liens(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_check_in_seance_etudiant", "check_in", ["seance_id", "etudiant_id"])
    op.create_table(
        "presence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("seance_id", sa.Integer(), nullable=False),
        sa.Column("etudiant_id", sa.Integer(), nullable=False),
        sa.Column("minutes_actives", sa.Float(), nullable=False),
        sa.Column("taux", sa.Float(), nullable=False),
        sa.Column("statut", _texte(10), nullable=False),
        sa.Column("arrive_a", sa.DateTime(), nullable=True),
        sa.Column("valide_par", sa.Integer(), nullable=True),
        sa.Column("source", _texte(12), nullable=False),
        sa.Column("calcule_le", sa.DateTime(), nullable=False),
        *_liens(),
        sa.ForeignKeyConstraint(["valide_par"], ["utilisateur.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("seance_id", "etudiant_id"),
    )
    op.create_index(op.f("ix_presence_seance_id"), "presence", ["seance_id"])
    op.create_index(op.f("ix_presence_etudiant_id"), "presence", ["etudiant_id"])


def downgrade() -> None:
    op.drop_table("presence")
    op.drop_table("check_in")
    op.drop_table("heartbeat")
