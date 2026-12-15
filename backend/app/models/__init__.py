# Importer ici chaque module de modèles : Alembic lit SQLModel.metadata.
from app.models.compte import (  # noqa: F401
    ROLES,
    AuditLog,
    JetonRafraichissement,
    Role,
    Utilisateur,
    UtilisateurRole,
)
from app.models.evaluation import (  # noqa: F401
    Choix,
    Evaluation,
    EvaluationClasse,
    EvaluationQuestion,
    Question,
    Reponse,
    Tentative,
)
from app.models.planning import (  # noqa: F401
    ChefDepartement,
    Classe,
    Enseignement,
    Seance,
    SeanceClasse,
)
from app.models.presence import CheckIn, Heartbeat, Justificatif, Presence, ScanQR  # noqa: F401
from app.models.referentiel import (  # noqa: F401
    EC,
    UE,
    UEEC,
    Departement,
    Filiere,
    ResponsableFiliere,
)
from app.models.salle import (  # noqa: F401
    MessageSalle,
    QuestionSalle,
    Support,
    TranscriptSegment,
    VoteQuestion,
)
