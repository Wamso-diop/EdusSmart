"""Correction automatique d'une réponse de CC (SPEC F7). Fonction pure, sans base de données.

Règles (décisions de Boris du 15/12/2026) :
- QCM à une réponse et vrai/faux : tout le barème si le choix est bon, sinon 0 ;
- QCM multiple : barème × bonnes cases cochées / bonnes cases ; si la question a des points
  négatifs, chaque mauvaise case retire autant qu'une bonne en rapporte ; jamais moins de 0 ;
- réponse courte texte : juste si elle égale une réponse attendue, sans tenir compte des
  majuscules, des accents ni des espaces en trop ;
- réponse courte numérique : juste à la tolérance près (virgule ou point décimal) ;
- question rédigée : None, la note vient de l'enseignant (l'IA pourra proposer, étape 6).
"""

import math
import unicodedata
from collections.abc import Sequence

TYPES = ("qcm_unique", "vrai_faux", "qcm_multiple", "courte_texte", "courte_nombre", "redigee")


def _texte(s: str) -> str:
    sans_accents = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode()
    return " ".join(sans_accents.lower().split())


def _nombre(v: object) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        return None
    try:
        x = float(v.strip().replace(",", ".")) if isinstance(v, str) else float(v)
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def noter(
    type_: str,
    valeur: object,
    *,
    bareme: float,
    bonnes: Sequence[int] = (),
    attendus: Sequence[str] = (),
    tolerance: float | None = None,
    negatifs: bool = False,
) -> float | None:
    """Points obtenus (arrondis au centième), ou None si la correction est manuelle."""
    if type_ not in TYPES:
        raise ValueError(f"type de question inconnu : {type_}")
    if type_ == "redigee":
        return None
    if type_ in ("qcm_unique", "vrai_faux"):
        juste = isinstance(valeur, int) and not isinstance(valeur, bool) and valeur in bonnes
        return float(bareme) if juste else 0.0
    if type_ == "qcm_multiple":
        if not isinstance(valeur, list) or not bonnes:
            return 0.0
        cochees = {v for v in valeur if isinstance(v, int) and not isinstance(v, bool)}
        justes = len(cochees & set(bonnes))
        fausses = len(cochees - set(bonnes)) if negatifs else 0
        return round(max(0.0, bareme * (justes - fausses) / len(set(bonnes))), 2)
    if type_ == "courte_texte":
        if not isinstance(valeur, str) or not valeur.strip():
            return 0.0
        return float(bareme) if _texte(valeur) in {_texte(a) for a in attendus} else 0.0
    x = _nombre(valeur)  # courte_nombre
    if x is None:
        return 0.0
    marge = (tolerance or 0.0) + 1e-9  # 3,14 ± 0,01 accepte 3,15 malgré l'arrondi binaire
    cibles = [c for c in (_nombre(a) for a in attendus) if c is not None]
    return float(bareme) if any(abs(x - c) <= marge for c in cibles) else 0.0
