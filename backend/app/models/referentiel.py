"""Référentiel minimal : départements et filières (tableau 1 de la grille de l'ENSPD).

UE et EC viennent de l'import de la grille (SPEC F2). Un EC partagé par plusieurs filières
(même code) n'existe qu'une fois : la table ue_ec le relie à chaque UE.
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
    # Niveaux ouverts : 1 et 2 pour le tronc commun, 3 à 5 pour une filière de spécialité.
    niveau_min: int = Field(default=3, ge=1, le=5)
    niveau_max: int = Field(default=5, ge=1, le=5)


class ResponsableFiliere(SQLModel, table=True):
    """Périmètre du rôle resp_filiere : les filières dont il valide les inscriptions."""

    __tablename__ = "responsable_filiere"

    utilisateur_id: int = Field(foreign_key="utilisateur.id", primary_key=True, ondelete="CASCADE")
    filiere_id: int = Field(foreign_key="filiere.id", primary_key=True, ondelete="CASCADE")


class UE(SQLModel, table=True):
    __tablename__ = "ue"
    # Un code d'UE peut revenir dans une autre filière : unique par filière seulement.
    __table_args__ = (UniqueConstraint("filiere_id", "code"),)

    id: int | None = Field(default=None, primary_key=True)
    filiere_id: int = Field(foreign_key="filiere.id", index=True, ondelete="CASCADE")
    semestre: int = Field(ge=1, le=10)  # niveau = (semestre + 1) // 2
    code: str = Field(max_length=32)
    intitule: str = Field(max_length=200)
    credits: float = Field(ge=0)  # décimaux dans les Sciences de l'ingénieur (2,5)
    centre_interet: str | None = Field(default=None, max_length=200)


class EC(SQLModel, table=True):
    __tablename__ = "ec"

    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(max_length=32, unique=True)
    intitule: str = Field(max_length=200)
    cm: float = Field(default=0, ge=0)
    td: float = Field(default=0, ge=0)
    tp: float = Field(default=0, ge=0)
    tpe: float = Field(default=0, ge=0)
    th: float = Field(default=0, ge=0)
    credits: float = Field(default=0, ge=0)


class UEEC(SQLModel, table=True):
    """Mutualisation : un EC rattaché à plusieurs UE (de filières différentes)."""

    __tablename__ = "ue_ec"

    ue_id: int = Field(foreign_key="ue.id", primary_key=True, ondelete="CASCADE")
    ec_id: int = Field(foreign_key="ec.id", primary_key=True, index=True, ondelete="CASCADE")
