"""Supports de cours en PDF (SPEC F4)

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "support",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("ec_id", sa.Integer(), nullable=False),
        sa.Column("titre", sa.String(length=120), nullable=False),
        sa.Column("fichier", sa.String(length=64), nullable=False),
        sa.Column("taille", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("depose_par", sa.Integer(), nullable=False),
        sa.Column("depose_le", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["ec_id"], ["ec.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["depose_par"], ["utilisateur.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_support_ec_id"), "support", ["ec_id"])


def downgrade() -> None:
    op.drop_table("support")
