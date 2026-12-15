"""Panneau de la salle de cours (SPEC F4) : discussion, questions votées, supports,
transcription. Dates en UTC."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.compte import _maintenant


class MessageSalle(SQLModel, table=True):
    """Un message de la discussion d'une séance, lisible par l'enseignant et la classe."""

    __tablename__ = "message_salle"

    id: int | None = Field(default=None, primary_key=True)
    seance_id: int = Field(foreign_key="seance.id", index=True, ondelete="CASCADE")
    auteur_id: int = Field(foreign_key="utilisateur.id", ondelete="CASCADE")
    texte: str = Field(max_length=500)
    cree_le: datetime = Field(default_factory=_maintenant)


class QuestionSalle(SQLModel, table=True):
    """Question d'un étudiant à l'enseignant, votée par la classe."""

    __tablename__ = "question_salle"

    id: int | None = Field(default=None, primary_key=True)
    seance_id: int = Field(foreign_key="seance.id", index=True, ondelete="CASCADE")
    auteur_id: int = Field(foreign_key="utilisateur.id", ondelete="CASCADE")
    texte: str = Field(max_length=300)
    cree_le: datetime = Field(default_factory=_maintenant)
    repondue_le: datetime | None = None


class VoteQuestion(SQLModel, table=True):
    """Un étudiant soutient la question d'un autre (une voix par question)."""

    __tablename__ = "vote_question"

    question_id: int = Field(foreign_key="question_salle.id", primary_key=True, ondelete="CASCADE")
    etudiant_id: int = Field(foreign_key="utilisateur.id", primary_key=True, ondelete="CASCADE")


class Support(SQLModel, table=True):
    """Support de cours (PDF) d'un EC. Un nouveau dépôt du même titre en fait une version."""

    id: int | None = Field(default=None, primary_key=True)
    ec_id: int = Field(foreign_key="ec.id", index=True, ondelete="CASCADE")
    titre: str = Field(max_length=120)
    fichier: str = Field(max_length=64)  # nom régénéré, rangé hors du dossier public
    taille: int
    version: int = 1
    depose_par: int = Field(foreign_key="utilisateur.id")
    depose_le: datetime = Field(default_factory=_maintenant)


class TranscriptSegment(SQLModel, table=True):
    """Morceau de transcription (Web Speech API de l'enseignant). Secondes depuis le début réel."""

    __tablename__ = "transcript_segment"

    id: int | None = Field(default=None, primary_key=True)
    seance_id: int = Field(foreign_key="seance.id", index=True, ondelete="CASCADE")
    debut_s: float
    fin_s: float
    texte: str = Field(max_length=2000)
