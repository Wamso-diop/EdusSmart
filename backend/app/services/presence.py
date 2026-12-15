"""Calcul de la présence à la clôture d'une séance (SPEC F5). Fonction pure, sans base de données.

Règles (SPEC, décisions de Boris du 14/12/2026) :
- la page du cours envoie un signal toutes les 30 s, avec l'état de visibilité de l'onglet ;
- un onglet caché plus de 2 min : ce passage n'est pas compté (2 min ou moins : compté) ;
- un « Je suis là » sans réponse en 60 s retire le temps depuis la vérification précédente ;
- taux = minutes actives / (fin réelle − début réel) × 100 ;
- présent ≥ seuil (85 % par défaut), en retard si présent mais arrivé plus de 10 min après le
  début, absent sinon. « Justifié » vient d'un justificatif accepté, pas de ce calcul.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

INTERVALLE = timedelta(seconds=30)
# Tolérance réseau : deux signaux espacés d'au plus 35 s couvrent tout l'écart entre eux.
ECART_MAX = timedelta(seconds=35)
CACHE_MAX = timedelta(minutes=2)
REPONSE_MAX = timedelta(seconds=60)
RETARD = timedelta(minutes=10)
SEUIL = 85.0


@dataclass(frozen=True)
class Signal:
    horodatage: datetime
    visible: bool


@dataclass(frozen=True)
class CheckIn:
    envoye_a: datetime
    repondu_a: datetime | None


@dataclass(frozen=True)
class Resultat:
    minutes_actives: float
    taux: float
    statut: str  # present | en_retard | absent
    arrive_a: datetime | None


Plage = tuple[datetime, datetime]


def _union(plages: list[Plage]) -> list[Plage]:
    fusion: list[Plage] = []
    for debut, fin in sorted(p for p in plages if p[1] > p[0]):
        if fusion and debut <= fusion[-1][1]:
            fusion[-1] = (fusion[-1][0], max(fusion[-1][1], fin))
        else:
            fusion.append((debut, fin))
    return fusion


def _retirer(plages: list[Plage], debut: datetime, fin: datetime) -> list[Plage]:
    reste: list[Plage] = []
    for a, b in plages:
        if b <= debut or a >= fin:
            reste.append((a, b))
            continue
        if a < debut:
            reste.append((a, debut))
        if b > fin:
            reste.append((fin, b))
    return reste


def _plages_comptees(signaux: list[Signal]) -> list[Plage]:
    """Chaque signal couvre l'écart jusqu'au suivant (30 s s'il est le dernier ou après une
    coupure). Un passage caché n'est compté que s'il dure 2 min au plus."""
    tries = sorted({(s.horodatage, s.visible) for s in signaux})
    plages = []
    for i, (t, visible) in enumerate(tries):
        suivant = tries[i + 1][0] if i + 1 < len(tries) else None
        couvre = suivant - t if suivant and suivant - t <= ECART_MAX else INTERVALLE
        plages.append((t, t + couvre, visible))

    comptees: list[Plage] = []
    i = 0
    while i < len(plages):
        if plages[i][2]:
            comptees.append(plages[i][:2])
            i += 1
            continue
        j = i  # passage caché : plages[i..j-1]
        while j < len(plages) and not plages[j][2]:
            j += 1
        cache = plages[i:j]
        if cache[-1][1] - cache[0][0] <= CACHE_MAX:
            comptees.extend(p[:2] for p in cache)
        i = j
    return comptees


def calculer(
    debut: datetime,
    fin: datetime,
    signaux: list[Signal],
    checkins: list[CheckIn],
    seuil: float = SEUIL,
    en_salle_depuis: datetime | None = None,
) -> Resultat:
    """`en_salle_depuis` : heure du scan du QR code ; compté présent de là à la fin."""
    if fin <= debut:
        raise ValueError("La fin de la séance doit suivre son début.")
    plages = _plages_comptees(signaux)
    if en_salle_depuis is not None:
        plages.append((en_salle_depuis, fin))
    plages = _union([(max(a, debut), min(b, fin)) for a, b in plages])

    precedente = debut
    for c in sorted(checkins, key=lambda c: c.envoye_a):
        repondu = c.repondu_a is not None and c.repondu_a - c.envoye_a <= REPONSE_MAX
        if not repondu:
            plages = _retirer(plages, precedente, c.envoye_a)
        precedente = c.envoye_a

    secondes = sum((b - a).total_seconds() for a, b in plages)
    taux_exact = secondes / (fin - debut).total_seconds() * 100
    arrive_a = plages[0][0] if plages else None
    if taux_exact < seuil:
        statut = "absent"
    elif arrive_a and arrive_a - debut > RETARD:
        statut = "en_retard"
    else:
        statut = "present"
    return Resultat(round(secondes / 60, 1), round(taux_exact, 1), statut, arrive_a)
