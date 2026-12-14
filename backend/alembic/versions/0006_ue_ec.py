"""UE, EC et mutualisation (SPEC F2)

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _texte(n: int) -> sqlmodel.AutoString:
    return sqlmodel.sql.sqltypes.AutoString(length=n)


def upgrade() -> None:
    op.create_table(
        "ue",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("filiere_id", sa.Integer(), nullable=False),
        sa.Column("semestre", sa.Integer(), nullable=False),
        sa.Column("code", _texte(32), nullable=False),
        sa.Column("intitule", _texte(200), nullable=False),
        sa.Column("credits", sa.Float(), nullable=False),
        sa.Column("centre_interet", _texte(200), nullable=True),
        sa.ForeignKeyConstraint(["filiere_id"], ["filiere.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("filiere_id", "code"),
    )
    op.create_index(op.f("ix_ue_filiere_id"), "ue", ["filiere_id"])
    op.create_table(
        "ec",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", _texte(32), nullable=False),
        sa.Column("intitule", _texte(200), nullable=False),
        *(
            sa.Column(c, sa.Float(), nullable=False)
            for c in ("cm", "td", "tp", "tpe", "th", "credits")
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_table(
        "ue_ec",
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("ec_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["ue_id"], ["ue.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ec_id"], ["ec.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("ue_id", "ec_id"),
    )
    op.create_index(op.f("ix_ue_ec_ec_id"), "ue_ec", ["ec_id"])


def downgrade() -> None:
    op.drop_table("ue_ec")
    op.drop_table("ec")
    op.drop_table("ue")
