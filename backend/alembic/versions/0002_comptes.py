"""comptes, rôles, jetons de rafraîchissement, journal d'audit (SPEC F1)

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ROLES = (
    "etudiant",
    "delegue",
    "enseignant",
    "resp_filiere",
    "chef_departement",
    "scolarite",
    "admin",
)


def upgrade() -> None:
    role = op.create_table(
        "role",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
    )
    op.create_table(
        "utilisateur",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("matricule", sa.String(32), unique=True),
        sa.Column("email", sa.String(254), unique=True),
        sa.Column("nom", sa.String(100), nullable=False),
        sa.Column("prenom", sa.String(100), nullable=False),
        sa.Column("mot_de_passe_hash", sa.String(255), nullable=False),
        sa.Column("doit_changer_mdp", sa.Boolean(), nullable=False),
        sa.Column("actif", sa.Boolean(), nullable=False),
        sa.Column("echecs_connexion", sa.Integer(), nullable=False),
        sa.Column("verrouille_jusqua", sa.DateTime(timezone=True)),
        sa.Column("jetons_valides_apres", sa.DateTime(timezone=True)),
        sa.Column("cree_le", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "utilisateur_role",
        sa.Column(
            "utilisateur_id",
            sa.Integer(),
            sa.ForeignKey("utilisateur.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "role_id", sa.Integer(), sa.ForeignKey("role.id", ondelete="CASCADE"), primary_key=True
        ),
    )
    op.create_table(
        "jeton_rafraichissement",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "utilisateur_id",
            sa.Integer(),
            sa.ForeignKey("utilisateur.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("empreinte", sa.String(64), nullable=False, unique=True),
        sa.Column("famille", sa.String(64), nullable=False),
        sa.Column("cree_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expire_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoque_le", sa.DateTime(timezone=True)),
        sa.Column("motif", sa.String(16)),
    )
    op.create_index("ix_jeton_rafraichissement_famille", "jeton_rafraichissement", ["famille"])
    op.create_index(
        "ix_jeton_rafraichissement_utilisateur_id", "jeton_rafraichissement", ["utilisateur_id"]
    )
    op.create_table(
        "audit_log",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("acteur_id", sa.Integer(), sa.ForeignKey("utilisateur.id", ondelete="SET NULL")),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("objet_type", sa.String(32), nullable=False),
        sa.Column("objet_id", sa.String(64)),
        sa.Column("avant_json", sa.String()),
        sa.Column("apres_json", sa.String()),
        sa.Column("horodatage", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audit_log_action", "audit_log", ["action"])
    op.create_index("ix_audit_log_horodatage", "audit_log", ["horodatage"])
    op.bulk_insert(role, [{"code": c} for c in ROLES])


def downgrade() -> None:
    op.drop_table("audit_log")
    op.drop_table("jeton_rafraichissement")
    op.drop_table("utilisateur_role")
    op.drop_table("utilisateur")
    op.drop_table("role")
