"""Thermomètre de compréhension (SPEC F4) : chaque étudiant dit s'il suit ; l'enseignant ne voit
que le total, jamais qui a répondu quoi."""

from datetime import datetime, timedelta

NIVEAUX = ("clair", "moitie", "perdu")
FRAICHEUR = timedelta(minutes=10)  # un avis plus ancien ne dit plus rien du moment présent

# shortcut: avis gardés en mémoire (un seul worker uvicorn), perdus au redémarrage, ce qui est
# sans gravité pour un indicateur instantané. À mettre en base si l'on passe à plusieurs workers.
_AVIS: dict[int, dict[int, tuple[str, datetime]]] = {}


def voter(seance_id: int, etudiant_id: int, niveau: object, instant: datetime) -> bool:
    if niveau not in NIVEAUX:
        return False
    _AVIS.setdefault(seance_id, {})[etudiant_id] = (str(niveau), instant)
    return True


def bilan(seance_id: int, instant: datetime) -> dict[str, int]:
    """Nombre d'avis récents par niveau."""
    totaux = dict.fromkeys(NIVEAUX, 0)
    for niveau, quand in _AVIS.get(seance_id, {}).values():
        if instant - quand <= FRAICHEUR:
            totaux[niveau] += 1
    return totaux


def oublier(seance_id: int) -> None:
    _AVIS.pop(seance_id, None)
