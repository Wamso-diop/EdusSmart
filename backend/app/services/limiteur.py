import time
from collections import defaultdict, deque


class LimiteurIP:
    """Nombre maximal d'échecs par adresse IP sur une fenêtre glissante.

    Seuls les échecs comptent : une salle entière derrière la même adresse (wifi du campus,
    CGNAT des opérateurs) peut se connecter en même temps sans être bloquée.

    shortcut: compteurs en mémoire, valables avec un seul worker uvicorn (choix de déploiement) ;
    à déplacer en base si l'on passe à plusieurs workers.
    """

    def __init__(self, maximum: int, fenetre_s: int = 300):
        self.maximum = maximum
        self.fenetre_s = fenetre_s
        self._echecs: dict[str, deque[float]] = defaultdict(deque)

    def _purger(self, ip: str, t: float) -> deque[float]:
        echecs = self._echecs[ip]
        while echecs and echecs[0] <= t - self.fenetre_s:
            echecs.popleft()
        return echecs

    def bloque(self, ip: str, maintenant: float | None = None) -> bool:
        t = time.monotonic() if maintenant is None else maintenant
        return len(self._purger(ip, t)) >= self.maximum

    def oublier(self, suffixe: str) -> None:
        """Efface les échecs des clés qui finissent par ce suffixe (ex. « |19G00123 »)."""
        for cle in [k for k in self._echecs if k.endswith(suffixe)]:
            del self._echecs[cle]

    def echec(self, ip: str, maintenant: float | None = None) -> None:
        t = time.monotonic() if maintenant is None else maintenant
        self._purger(ip, t).append(t)
        if len(self._echecs) > 10_000:  # borne la mémoire : oublie les IP sans échec récent
            for cle in [k for k, v in self._echecs.items() if not v or v[-1] <= t - self.fenetre_s]:
                del self._echecs[cle]
