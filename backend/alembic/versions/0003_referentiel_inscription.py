"""départements et filières (tableau 1 de la grille), inscription des étudiants

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14

Données : « Tableau 1 : Dénomination des Département et Filières » de
docs/referentiel/grilles-enseignements-enspd.pdf (p. 5), recopiées telles quelles ; les sigles ne
sont donnés que lorsque la grille les indique (aucun n'est inventé).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (sigle ou None, nom, cursus, [(sigle filière ou None, nom filière)])
REFERENTIEL = [
    (
        "GE",
        "Génie énergétique",
        "ingenieur",
        [
            ("IPME", "Ingénierie de la production et de la maîtrise de l'énergie"),
            ("GCF", "Génie climatique et frigorifique"),
        ],
    ),
    (
        "GMP",
        "Génie maritime et portuaire",
        "ingenieur",
        [
            (None, "Ingénierie des opérations (capitaine de pêche)"),
            ("EN", "Électromécanique navale"),
        ],
    ),
    (
        "GESI",
        "Génie électrique et systèmes intelligents",
        "ingenieur",
        [
            ("IEE", "Ingénierie de l'énergie électrique"),
            ("ISA", "Ingénierie des systèmes automatisés"),
        ],
    ),
    (
        "QHSEI",
        "Génie de la qualité, hygiène, sécurité et de l'environnement industriel",
        "ingenieur",
        [
            ("QN", "Qualité et normalisation"),
            ("HI", "Hygiène industrielle"),
            ("SI", "Sécurité industrielle"),
            ("EI", "Environnement industriel"),
        ],
    ),
    (
        "GM",
        "Génie mécanique",
        "ingenieur",
        [
            ("CMP", "Construction mécanique et productique"),
            ("CMPI", "Construction métallique et tuyauterie industrielle"),
        ],
    ),
    (
        "GC",
        "Génie civil",
        "ingenieur",
        [
            ("BCI", "Bâtiments et constructions industrielles"),
            ("TPO", "Travaux publics et ouvrages"),
        ],
    ),
    (
        "GIT",
        "Génie informatique et télécommunications",
        "ingenieur",
        [
            ("RT", "Réseaux et télécommunications"),
            ("GL", "Génie logiciel"),
            ("SSI", "Sécurité des systèmes d'information"),
            ("MSI", "Management des systèmes d'information"),
        ],
    ),
    (
        "ESTB",
        "Enseignements scientifiques et technologiques de base",
        "ingenieur",
        [
            (None, "Cycle licence 1"),
            (None, "Cycle licence 2"),
        ],
    ),
    (
        "GP",
        "Génie des procédés",
        "ingenieur",
        [
            (None, "Chimie industrielle"),
            (None, "Bioprocédés industriels"),
            (None, "Génie pharmaceutique"),
        ],
    ),
    (
        "GPTB",
        "Génie physique et technologies biomédicales",
        "ingenieur",
        [
            (None, "Capteurs, instrumentation et mesures"),
            (None, "Technologies biomédicales"),
        ],
    ),
    (
        "GAM",
        "Génie automobile et mécatronique",
        "ingenieur",
        [
            (None, "Ingénierie des systèmes mécatroniques"),
            (None, "Ingénierie des systèmes automobiles"),
        ],
    ),
    (
        None,
        "Département des sciences de l'ingénieur",
        "sciences_ingenieur",
        [
            ("MM", "Mécanique et matériaux"),
            ("EEA", "Électronique, énergie électrique et automatique"),
            ("GEE", "Géophysique, eaux et environnement"),
            ("E", "Énergie"),
            ("CA", "Chimie appliquée"),
            ("SDIA", "Sciences des données et intelligence artificielle"),
        ],
    ),
]


def upgrade() -> None:
    departement = op.create_table(
        "departement",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("sigle", sa.String(16), unique=True),
        sa.Column("nom", sa.String(150), nullable=False),
        sa.Column("cursus", sa.String(32), nullable=False),
    )
    filiere = op.create_table(
        "filiere",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "departement_id",
            sa.Integer(),
            sa.ForeignKey("departement.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sigle", sa.String(16)),
        sa.Column("nom", sa.String(150), nullable=False),
        sa.UniqueConstraint("departement_id", "nom"),
    )
    op.create_index("ix_filiere_departement_id", "filiere", ["departement_id"])
    op.create_table(
        "responsable_filiere",
        sa.Column(
            "utilisateur_id",
            sa.Integer(),
            sa.ForeignKey("utilisateur.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "filiere_id",
            sa.Integer(),
            sa.ForeignKey("filiere.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    with op.batch_alter_table("utilisateur") as t:
        t.add_column(sa.Column("inscription_statut", sa.String(16)))
        t.add_column(sa.Column("filiere_id", sa.Integer()))
        t.add_column(sa.Column("niveau", sa.Integer()))
        t.add_column(sa.Column("inscription_decidee_par", sa.Integer()))
        t.add_column(sa.Column("inscription_decidee_le", sa.DateTime(timezone=True)))
        t.add_column(sa.Column("motif_refus", sa.String(500)))
        t.create_foreign_key(
            "fk_utilisateur_filiere", "filiere", ["filiere_id"], ["id"], ondelete="SET NULL"
        )
        t.create_foreign_key(
            "fk_utilisateur_decideur",
            "utilisateur",
            ["inscription_decidee_par"],
            ["id"],
            ondelete="SET NULL",
        )

    lignes_dep, lignes_fil = [], []
    for i, (sigle, nom, cursus, filieres) in enumerate(REFERENTIEL, start=1):
        lignes_dep.append({"id": i, "sigle": sigle, "nom": nom, "cursus": cursus})
        lignes_fil += [{"departement_id": i, "sigle": s, "nom": n} for s, n in filieres]
    op.bulk_insert(departement, lignes_dep)
    op.bulk_insert(filiere, lignes_fil)


def downgrade() -> None:
    with op.batch_alter_table("utilisateur") as t:
        t.drop_constraint("fk_utilisateur_decideur", type_="foreignkey")
        t.drop_constraint("fk_utilisateur_filiere", type_="foreignkey")
        for colonne in (
            "motif_refus",
            "inscription_decidee_le",
            "inscription_decidee_par",
            "niveau",
            "filiere_id",
            "inscription_statut",
        ):
            t.drop_column(colonne)
    op.drop_table("responsable_filiere")
    op.drop_index("ix_filiere_departement_id", "filiere")
    op.drop_table("filiere")
    op.drop_table("departement")
