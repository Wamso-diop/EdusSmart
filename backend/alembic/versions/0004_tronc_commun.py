"""tronc commun (niveaux 1 et 2) et niveaux ouverts par filière

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-14

Décision de Boris (14/12/2026) : les niveaux 1 et 2 ne sont pas en filière, c'est le tronc commun.
Les entrées « Cycle licence 1 » et « Cycle licence 2 » du tableau 1 (département ESTB) sont des
niveaux : elles deviennent une seule entrée « Tronc commun », niveaux 1 et 2. Les autres filières
sont ouvertes aux niveaux 3 à 5.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _id(nom: str) -> int | None:
    return (
        op.get_bind().execute(sa.text("SELECT id FROM filiere WHERE nom = :n"), {"n": nom}).scalar()
    )


def upgrade() -> None:
    with op.batch_alter_table("filiere") as t:
        t.add_column(sa.Column("niveau_min", sa.Integer(), nullable=False, server_default="3"))
        t.add_column(sa.Column("niveau_max", sa.Integer(), nullable=False, server_default="5"))
    tc, l2 = _id("Cycle licence 1"), _id("Cycle licence 2")
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE filiere SET nom = 'Tronc commun', niveau_min = 1, niveau_max = 2 WHERE id = :tc"
        ),
        {"tc": tc},
    )
    bind.execute(
        sa.text("UPDATE utilisateur SET filiere_id = :tc WHERE filiere_id = :l2"),
        {"tc": tc, "l2": l2},
    )
    bind.execute(
        sa.text("UPDATE responsable_filiere SET filiere_id = :tc WHERE filiere_id = :l2"),
        {"tc": tc, "l2": l2},
    )
    bind.execute(sa.text("DELETE FROM filiere WHERE id = :l2"), {"l2": l2})


def downgrade() -> None:
    bind = op.get_bind()
    tc = _id("Tronc commun")
    dep = bind.execute(
        sa.text("SELECT departement_id FROM filiere WHERE id = :tc"), {"tc": tc}
    ).scalar()
    bind.execute(sa.text("UPDATE filiere SET nom = 'Cycle licence 1' WHERE id = :tc"), {"tc": tc})
    bind.execute(
        sa.text(
            "INSERT INTO filiere (departement_id, sigle, nom) VALUES (:d, NULL, 'Cycle licence 2')"
        ),
        {"d": dep},
    )
    with op.batch_alter_table("filiere") as t:
        t.drop_column("niveau_max")
        t.drop_column("niveau_min")
