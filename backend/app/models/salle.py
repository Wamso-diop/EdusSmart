"""Panneau de la salle de cours (SPEC F4) : discussion. Dates en UTC."""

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
