# Importer ici chaque module de modèles : Alembic lit SQLModel.metadata.
from app.models.compte import (  # noqa: F401
    ROLES,
    AuditLog,
    JetonRafraichissement,
    Role,
    Utilisateur,
    UtilisateurRole,
)
