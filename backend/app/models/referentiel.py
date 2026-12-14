"""Référentiel minimal : départements et filières (tableau 1 de la grille de l'ENSPD).

L'étape 3 ajoutera semestres, UE et EC à partir de l'import de la grille.
"""

from sqlmodel import Field, SQLModel, UniqueConstraint


class Departement(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    sigle: str | None = Field(default=None, max_length=16, unique=True)  # absent pour le n° 12
    nom: str = Field(max_length=150)
    cursus: str = Field(max_length=32)  # ingenieur | sciences_ingenieur


class Filiere(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("departement_id", "nom"),)

    id: int | None = Field(default=None, primary_key=True)
    departement_id: int = Field(foreign_key="departement.id", index=True, ondelete="CASCADE")
    sigle: str | None = Field(default=None, max_length=16)  # absent dans la grille pour certaines
    nom: str = Field(max_length=150)


class ResponsableFiliere(SQLModel, table=True):
    """Périmètre du rôle resp_filiere : les filières dont il valide les inscriptions."""

    __tablename__ = "responsable_filiere"

    utilisateur_id: int = Field(foreign_key="utilisateur.id", primary_key=True, ondelete="CASCADE")
    filiere_id: int = Field(foreign_key="filiere.id", primary_key=True, ondelete="CASCADE")
