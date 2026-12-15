"""Au plus une tentative en cours par étudiant et par CC (deux ouvertures simultanées)

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-15 10:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ux_tentative_en_cours",
        "tentative",
        ["evaluation_id", "etudiant_id"],
        unique=True,
        sqlite_where=sa.text("statut = 'en_cours'"),
        postgresql_where=sa.text("statut = 'en_cours'"),
    )


def downgrade() -> None:
    op.drop_index("ux_tentative_en_cours", table_name="tentative")
