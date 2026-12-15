"""Contrôle continu (SPEC F7) : banque de questions par EC, évaluations, tentatives, réponses.

Décisions du 15/12/2026 : créneau commun (de l'ouverture à ouverture + durée), CC créé par
l'enseignant d'une séance de l'EC pour les classes de ses séances. Dates en UTC.
"""

from datetime import datetime

from sqlalchemy import Index, UniqueConstraint, text
from sqlmodel import Field, SQLModel

from app.models.compte import _maintenant


class Question(SQLModel, table=True):
    """Question de la banque d'un EC. Types : voir services/correction.TYPES."""

    id: int | None = Field(default=None, primary_key=True)
    ec_id: int = Field(foreign_key="ec.id", index=True, ondelete="CASCADE")
    chapitre: str | None = Field(default=None, max_length=120)
    difficulte: int = Field(default=2, ge=1, le=3)  # 1 facile, 2 moyenne, 3 difficile
    type: str = Field(max_length=14)
    enonce: str = Field(max_length=4000)
    bareme: float = 1.0
    tolerance: float | None = None  # réponse numérique
    negatifs: bool = False  # QCM multiple : une mauvaise case retire des points
    attendus_json: str | None = None  # réponses courtes acceptées (liste JSON)
    genere_par_ia: bool = False
    auteur_id: int = Field(foreign_key="utilisateur.id")
    cree_le: datetime = Field(default_factory=_maintenant)


class Choix(SQLModel, table=True):
    """Proposition d'un QCM ou d'un vrai/faux."""

    id: int | None = Field(default=None, primary_key=True)
    question_id: int = Field(foreign_key="question.id", index=True, ondelete="CASCADE")
    texte: str = Field(max_length=1000)
    correct: bool = False


class Evaluation(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    ec_id: int = Field(foreign_key="ec.id", index=True)
    titre: str = Field(max_length=120)
    ouverture: datetime = Field(index=True)
    duree_min: int = Field(ge=1, le=600)
    tentatives: int = Field(default=1, ge=1, le=5)
    melange: bool = True
    tirage_n: int | None = None  # nombre de questions tirées au hasard par étudiant
    statut: str = Field(default="brouillon", max_length=10)  # brouillon | publiee
    publie_resultats: bool = False
    cree_par: int = Field(foreign_key="utilisateur.id")
    cree_le: datetime = Field(default_factory=_maintenant)


class EvaluationClasse(SQLModel, table=True):
    """Classes qui composent (un EC mutualisé peut être évalué pour une seule classe)."""

    __tablename__ = "evaluation_classe"

    evaluation_id: int = Field(foreign_key="evaluation.id", primary_key=True, ondelete="CASCADE")
    classe_id: int = Field(foreign_key="classe.id", primary_key=True, ondelete="CASCADE")


class EvaluationQuestion(SQLModel, table=True):
    __tablename__ = "evaluation_question"

    evaluation_id: int = Field(foreign_key="evaluation.id", primary_key=True, ondelete="CASCADE")
    question_id: int = Field(foreign_key="question.id", primary_key=True)
    ordre: int
    points: float


class Tentative(SQLModel, table=True):
    # Deux ouvertures simultanées (double clic, deux onglets) ne créent qu'une copie en cours.
    __table_args__ = (
        Index(
            "ux_tentative_en_cours",
            "evaluation_id",
            "etudiant_id",
            unique=True,
            sqlite_where=text("statut = 'en_cours'"),
            postgresql_where=text("statut = 'en_cours'"),
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    evaluation_id: int = Field(foreign_key="evaluation.id", index=True, ondelete="CASCADE")
    etudiant_id: int = Field(foreign_key="utilisateur.id", index=True)
    debut: datetime = Field(default_factory=_maintenant)
    fin: datetime | None = None  # remise (ou clôture automatique à la fin du créneau)
    ordre_json: str  # questions (et choix) dans l'ordre vu par l'étudiant
    note: float | None = None
    statut: str = Field(default="en_cours", max_length=10)  # en_cours | rendue
    nb_sorties_onglet: int = 0


class Reponse(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("tentative_id", "question_id"),)

    id: int | None = Field(default=None, primary_key=True)
    tentative_id: int = Field(foreign_key="tentative.id", index=True, ondelete="CASCADE")
    question_id: int = Field(foreign_key="question.id")
    valeur_json: str
    enregistree_le: datetime = Field(default_factory=_maintenant)
    points: float | None = None
    note_ia: float | None = None
    justification_ia: str | None = Field(default=None, max_length=2000)
    valide_par: int | None = Field(default=None, foreign_key="utilisateur.id")
