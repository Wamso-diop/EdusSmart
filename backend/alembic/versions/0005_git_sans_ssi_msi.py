"""GIT : retrait des filières SSI et MSI (décision de Boris, 14/12/2026)

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-14

Le département GIT n'ouvre que Réseaux et télécommunications (RT) et Génie logiciel (GL).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RETIREES = [
    ("SSI", "Sécurité des systèmes d'information"),
    ("MSI", "Management des systèmes d'information"),
]


def upgrade() -> None:
    bind = op.get_bind()
    for sigle, _ in RETIREES:
        filiere = bind.execute(
            sa.text("SELECT id FROM filiere WHERE sigle = :s"), {"s": sigle}
        ).scalar()
        if filiere is None:
            continue
        inscrits = bind.execute(
            sa.text("SELECT count(*) FROM utilisateur WHERE filiere_id = :f"), {"f": filiere}
        ).scalar()
        if inscrits:  # jamais de suppression silencieuse de données d'étudiants
            raise RuntimeError(f"{inscrits} compte(s) inscrit(s) en {sigle} : à réaffecter d'abord")
        bind.execute(sa.text("DELETE FROM filiere WHERE id = :f"), {"f": filiere})


def downgrade() -> None:
    bind = op.get_bind()
    git = bind.execute(sa.text("SELECT id FROM departement WHERE sigle = 'GIT'")).scalar()
    for sigle, nom in RETIREES:
        bind.execute(
            sa.text("INSERT INTO filiere (departement_id, sigle, nom) VALUES (:d, :s, :n)"),
            {"d": git, "s": sigle, "n": nom},
        )
