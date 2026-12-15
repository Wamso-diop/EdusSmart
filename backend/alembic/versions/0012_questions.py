"""Questions votées de la salle de cours (SPEC F4)

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "question_salle",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("seance_id", sa.Integer(), nullable=False),
        sa.Column("auteur_id", sa.Integer(), nullable=False),
        sa.Column("texte", sa.String(length=300), nullable=False),
        sa.Column("cree_le", sa.DateTime(), nullable=False),
        sa.Column("repondue_le", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["seance_id"], ["seance.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["auteur_id"], ["utilisateur.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_question_salle_seance_id"), "question_salle", ["seance_id"])
    op.create_table(
        "vote_question",
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("etudiant_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["question_id"], ["question_salle.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["etudiant_id"], ["utilisateur.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("question_id", "etudiant_id"),
    )


def downgrade() -> None:
    op.drop_table("vote_question")
    op.drop_table("question_salle")
