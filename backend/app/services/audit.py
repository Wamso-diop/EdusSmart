import json

from sqlmodel import Session

from app.models import AuditLog

# Jamais de secret dans le journal : ces clés sont retirées même si un appelant les passe.
_CLES_INTERDITES = ("mot_de_passe", "mdp", "hash", "jeton", "token", "secret")


def _propre(donnees: dict | None) -> str | None:
    if donnees is None:
        return None
    sures = {k: v for k, v in donnees.items() if not any(x in k.lower() for x in _CLES_INTERDITES)}
    return json.dumps(sures, ensure_ascii=False, sort_keys=True, default=str)


def journaliser(
    session: Session,
    acteur_id: int | None,
    action: str,
    objet_type: str,
    objet_id: str | int | None = None,
    avant: dict | None = None,
    apres: dict | None = None,
) -> None:
    """Ajoute une entrée au journal d'audit dans la transaction en cours (pas de commit ici)."""
    session.add(
        AuditLog(
            acteur_id=acteur_id,
            action=action,
            objet_type=objet_type,
            objet_id=None if objet_id is None else str(objet_id),
            avant_json=_propre(avant),
            apres_json=_propre(apres),
        )
    )
