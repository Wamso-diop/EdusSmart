"""Emploi du temps (SPEC F3) : classes, enseignements, séances.

Classe = filière + niveau + année académique, sans groupes de TD/TP en V1 (Boris, 14/12/2026).
L'étudiant appartient à la classe de sa filière et de son niveau pour l'année en cours : pas de
table d'inscription séparée. Heures libres, pas de créneaux fixes. Dates en UTC.
"""

from datetime import datetime

from sqlmodel import Field, SQLModel, UniqueConstraint

from app.models.compte import _maintenant

TYPES = ("CM", "TD", "TP")
MODES = ("en_ligne", "salle", "hybride")
STATUTS = ("planifiee", "en_cours", "terminee", "reportee", "annulee")


class Classe(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("filiere_id", "niveau", "annee_academique"),)

    id: int | None = Field(default=None, primary_key=True)
    filiere_id: int = Field(foreign_key="filiere.id", index=True, ondelete="CASCADE")
    niveau: int = Field(ge=1, le=5)
    annee_academique: str = Field(max_length=9)  # 2026-2027


class ChefDepartement(SQLModel, table=True):
    """Périmètre du rôle chef_departement : le département dont il planifie les séances."""

    __tablename__ = "chef_departement"

    utilisateur_id: int = Field(foreign_key="utilisateur.id", primary_key=True, ondelete="CASCADE")
    departement_id: int = Field(foreign_key="departement.id", primary_key=True, ondelete="CASCADE")


class Enseignement(SQLModel, table=True):
    """Qui enseigne quel EC, de quel type, à quelle classe."""

    __table_args__ = (UniqueConstraint("enseignant_id", "ec_id", "classe_id", "type"),)

    id: int | None = Field(default=None, primary_key=True)
    enseignant_id: int = Field(foreign_key="utilisateur.id", index=True, ondelete="CASCADE")
    ec_id: int = Field(foreign_key="ec.id", index=True, ondelete="CASCADE")
    classe_id: int = Field(foreign_key="classe.id", index=True, ondelete="CASCADE")
    type: str = Field(max_length=2)  # CM | TD | TP


class Seance(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    ec_id: int = Field(foreign_key="ec.id", index=True)
    enseignant_id: int = Field(foreign_key="utilisateur.id", index=True)
    type: str = Field(max_length=2)  # CM | TD | TP
    debut_prevu: datetime = Field(index=True)
    fin_prevue: datetime
    debut_reel: datetime | None = None
    fin_reelle: datetime | None = None
    mode: str = Field(max_length=8)  # en_ligne | salle | hybride
    salle: str | None = Field(default=None, max_length=60)
    statut: str = Field(default="planifiee", max_length=10)
    motif: str | None = Field(default=None, max_length=300)  # report ou annulation
    jitsi_room: str | None = Field(default=None, max_length=80)
    cree_par: int | None = Field(default=None, foreign_key="utilisateur.id")
    cree_le: datetime = Field(default_factory=_maintenant)


class SeanceClasse(SQLModel, table=True):
    """Une séance peut réunir plusieurs classes (EC mutualisé en CM commun)."""

    __tablename__ = "seance_classe"

    seance_id: int = Field(foreign_key="seance.id", primary_key=True, ondelete="CASCADE")
    classe_id: int = Field(
        foreign_key="classe.id", primary_key=True, index=True, ondelete="CASCADE"
    )
