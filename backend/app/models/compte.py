from datetime import datetime

from sqlmodel import Field, Relationship, SQLModel

from app.core import horloge

# Rôles de la SPEC (table « Rôles »), insérés par la migration 0002.
ROLES = (
    "etudiant",
    "delegue",
    "enseignant",
    "resp_filiere",
    "chef_departement",
    "scolarite",
    "admin",
)


def _maintenant() -> datetime:
    return horloge.maintenant()


class Role(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(max_length=32, unique=True)


class UtilisateurRole(SQLModel, table=True):
    __tablename__ = "utilisateur_role"

    utilisateur_id: int = Field(foreign_key="utilisateur.id", primary_key=True, ondelete="CASCADE")
    role_id: int = Field(foreign_key="role.id", primary_key=True, ondelete="CASCADE")


class Utilisateur(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    # Au moins l'un des deux (vérifié à la création) ; le personnel n'a pas toujours de matricule.
    matricule: str | None = Field(default=None, max_length=32, unique=True)
    email: str | None = Field(default=None, max_length=254, unique=True)  # toujours en minuscules
    nom: str = Field(max_length=100)
    prenom: str = Field(default="", max_length=100)
    mot_de_passe_hash: str = Field(max_length=255)
    doit_changer_mdp: bool = True
    actif: bool = True
    echecs_connexion: int = 0
    verrouille_jusqua: datetime | None = None
    # Les jetons d'accès émis avant cette date sont refusés (changement ou réinitialisation du mot
    # de passe) : sans cela, un jeton volé resterait valable jusqu'à 15 min.
    jetons_valides_apres: datetime | None = None
    cree_le: datetime = Field(default_factory=_maintenant)
    # Inscription libre (SPEC F1) : None pour les comptes créés par l'administration.
    inscription_statut: str | None = Field(default=None, max_length=16)  # en_attente|valide|refuse
    filiere_id: int | None = Field(default=None, foreign_key="filiere.id", ondelete="SET NULL")
    niveau: int | None = Field(default=None, ge=1, le=5)
    inscription_decidee_par: int | None = Field(
        default=None, foreign_key="utilisateur.id", ondelete="SET NULL"
    )
    inscription_decidee_le: datetime | None = None
    motif_refus: str | None = Field(default=None, max_length=500)

    roles: list[Role] = Relationship(link_model=UtilisateurRole)

    @property
    def codes_roles(self) -> list[str]:
        return sorted(r.code for r in self.roles)


class JetonRafraichissement(SQLModel, table=True):
    __tablename__ = "jeton_rafraichissement"

    id: int | None = Field(default=None, primary_key=True)
    utilisateur_id: int = Field(foreign_key="utilisateur.id", index=True, ondelete="CASCADE")
    empreinte: str = Field(
        max_length=64, unique=True
    )  # SHA-256 : le jeton clair n'est jamais stocké
    famille: str = Field(max_length=64, index=True)  # une famille = une session (un appareil)
    cree_le: datetime = Field(default_factory=_maintenant)
    expire_le: datetime
    revoque_le: datetime | None = None
    # rotation | deconnexion | mot_de_passe | reutilisation : seule une rotation qui revient
    # (hors délai de grâce) signale un vol.
    motif: str | None = Field(default=None, max_length=16)


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_log"

    id: int | None = Field(default=None, primary_key=True)
    acteur_id: int | None = Field(default=None, foreign_key="utilisateur.id", ondelete="SET NULL")
    action: str = Field(max_length=64, index=True)
    objet_type: str = Field(max_length=32)
    objet_id: str | None = Field(default=None, max_length=64)
    avant_json: str | None = None
    apres_json: str | None = None
    horodatage: datetime = Field(default_factory=_maintenant, index=True)
