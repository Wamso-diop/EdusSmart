"""Emploi du temps : classes, chefs de département, enseignements, séances (SPEC F3)

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _texte(n: int) -> sqlmodel.AutoString:
    return sqlmodel.sql.sqltypes.AutoString(length=n)


def upgrade() -> None:
    op.create_table(
        "classe",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("filiere_id", sa.Integer(), nullable=False),
        sa.Column("niveau", sa.Integer(), nullable=False),
        sa.Column("annee_academique", _texte(9), nullable=False),
        sa.ForeignKeyConstraint(["filiere_id"], ["filiere.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("filiere_id", "niveau", "annee_academique"),
    )
    op.create_index(op.f("ix_classe_filiere_id"), "classe", ["filiere_id"])
    op.create_table(
        "chef_departement",
        sa.Column("utilisateur_id", sa.Integer(), nullable=False),
        sa.Column("departement_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["utilisateur_id"], ["utilisateur.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["departement_id"], ["departement.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("utilisateur_id", "departement_id"),
    )
    op.create_table(
        "enseignement",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("enseignant_id", sa.Integer(), nullable=False),
        sa.Column("ec_id", sa.Integer(), nullable=False),
        sa.Column("classe_id", sa.Integer(), nullable=False),
        sa.Column("type", _texte(2), nullable=False),
        sa.ForeignKeyConstraint(["enseignant_id"], ["utilisateur.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ec_id"], ["ec.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["classe_id"], ["classe.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("enseignant_id", "ec_id", "classe_id", "type"),
    )
    for col in ("enseignant_id", "ec_id", "classe_id"):
        op.create_index(op.f(f"ix_enseignement_{col}"), "enseignement", [col])
    op.create_table(
        "seance",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ec_id", sa.Integer(), nullable=False),
        sa.Column("enseignant_id", sa.Integer(), nullable=False),
        sa.Column("type", _texte(2), nullable=False),
        sa.Column("debut_prevu", sa.DateTime(), nullable=False),
        sa.Column("fin_prevue", sa.DateTime(), nullable=False),
        sa.Column("debut_reel", sa.DateTime(), nullable=True),
        sa.Column("fin_reelle", sa.DateTime(), nullable=True),
        sa.Column("mode", _texte(8), nullable=False),
        sa.Column("salle", _texte(60), nullable=True),
        sa.Column("statut", _texte(10), nullable=False),
        sa.Column("motif", _texte(300), nullable=True),
        sa.Column("jitsi_room", _texte(80), nullable=True),
        sa.Column("cree_par", sa.Integer(), nullable=True),
        sa.Column("cree_le", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["ec_id"], ["ec.id"]),
        sa.ForeignKeyConstraint(["enseignant_id"], ["utilisateur.id"]),
        sa.ForeignKeyConstraint(["cree_par"], ["utilisateur.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    for col in ("ec_id", "enseignant_id", "debut_prevu"):
        op.create_index(op.f(f"ix_seance_{col}"), "seance", [col])
    op.create_table(
        "seance_classe",
        sa.Column("seance_id", sa.Integer(), nullable=False),
        sa.Column("classe_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["seance_id"], ["seance.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["classe_id"], ["classe.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("seance_id", "classe_id"),
    )
    op.create_index(op.f("ix_seance_classe_classe_id"), "seance_classe", ["classe_id"])


def downgrade() -> None:
    for table in ("seance_classe", "seance", "enseignement", "chef_departement", "classe"):
        op.drop_table(table)
