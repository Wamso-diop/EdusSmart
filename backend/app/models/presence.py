"""Présence automatique (SPEC F5) : signaux de la page de cours, « Je suis là », résultat calculé
à la clôture. Dates en UTC."""

from datetime import datetime

from sqlmodel import Field, Index, SQLModel, UniqueConstraint

from app.models.compte import _maintenant

STATUTS_PRESENCE = ("present", "en_retard", "absent", "justifie")
SOURCES = ("auto", "qr", "justificatif")


class Heartbeat(SQLModel, table=True):
    """Un signal envoyé toutes les 30 s par la page de cours de l'étudiant."""

    __table_args__ = (Index("ix_heartbeat_seance_etudiant", "seance_id", "etudiant_id"),)

    id: int | None = Field(default=None, primary_key=True)
    seance_id: int = Field(foreign_key="seance.id", ondelete="CASCADE")
    etudiant_id: int = Field(foreign_key="utilisateur.id", ondelete="CASCADE")
    horodatage: datetime = Field(default_factory=_maintenant)
    visible: bool = True


class CheckIn(SQLModel, table=True):
    """Un « Je suis là » : envoyé à l'étudiant, avec l'heure de sa réponse s'il a répondu."""

    __tablename__ = "check_in"
    __table_args__ = (Index("ix_check_in_seance_etudiant", "seance_id", "etudiant_id"),)

    id: int | None = Field(default=None, primary_key=True)
    seance_id: int = Field(foreign_key="seance.id", ondelete="CASCADE")
    etudiant_id: int = Field(foreign_key="utilisateur.id", ondelete="CASCADE")
    envoye_a: datetime
    repondu_a: datetime | None = None


class Presence(SQLModel, table=True):
    """Résultat d'un étudiant pour une séance, calculé à la clôture (sans validation humaine)."""

    __table_args__ = (UniqueConstraint("seance_id", "etudiant_id"),)

    id: int | None = Field(default=None, primary_key=True)
    seance_id: int = Field(foreign_key="seance.id", index=True, ondelete="CASCADE")
    etudiant_id: int = Field(foreign_key="utilisateur.id", index=True, ondelete="CASCADE")
    minutes_actives: float = 0
    taux: float = 0
    statut: str = Field(max_length=10)  # present | en_retard | absent | justifie
    arrive_a: datetime | None = None
    valide_par: int | None = Field(default=None, foreign_key="utilisateur.id")  # justificatif
    source: str = Field(default="auto", max_length=12)  # auto | qr | justificatif
    calcule_le: datetime = Field(default_factory=_maintenant)


class ScanQR(SQLModel, table=True):
    """Premier scan du QR code de la salle par un étudiant : son heure d'arrivée en présentiel."""

    __tablename__ = "scan_qr"
    __table_args__ = (UniqueConstraint("seance_id", "etudiant_id"),)

    id: int | None = Field(default=None, primary_key=True)
    seance_id: int = Field(foreign_key="seance.id", index=True, ondelete="CASCADE")
    etudiant_id: int = Field(foreign_key="utilisateur.id", ondelete="CASCADE")
    horodatage: datetime = Field(default_factory=_maintenant)


class Justificatif(SQLModel, table=True):
    """Photo déposée par l'étudiant pour une absence ou un retard, traitée par la scolarité."""

    id: int | None = Field(default=None, primary_key=True)
    seance_id: int = Field(foreign_key="seance.id", index=True, ondelete="CASCADE")
    etudiant_id: int = Field(foreign_key="utilisateur.id", index=True, ondelete="CASCADE")
    fichier: str = Field(max_length=64)  # nom régénéré, dans fichiers_dir
    type_mime: str = Field(max_length=20)
    motif: str | None = Field(default=None, max_length=300)
    statut: str = Field(default="en_attente", max_length=10, index=True)  # accepte | refuse
    depose_le: datetime = Field(default_factory=_maintenant)
    traite_par: int | None = Field(default=None, foreign_key="utilisateur.id")
    traite_le: datetime | None = None
    commentaire: str | None = Field(default=None, max_length=300)
