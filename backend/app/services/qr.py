"""QR code tournant des séances en salle (SPEC F5) : un nouveau jeton toutes les 30 s.

Le jeton est un HMAC du numéro de séance et de la tranche de 30 s : rien à stocker, impossible à
deviner sans le secret du serveur. Le jeton de la tranche précédente reste accepté, pour laisser
le temps au téléphone d'ouvrir le lien.
"""

import hashlib
import hmac
from datetime import datetime

from app.core.config import get_settings

PERIODE = 30  # secondes


def _tranche(instant: datetime) -> int:
    return int(instant.timestamp()) // PERIODE


def _signe(seance_id: int, tranche: int) -> str:
    cle = hashlib.sha256(b"edusmart-qr:" + get_settings().jwt_secret.encode()).digest()
    mac = hmac.new(cle, f"{seance_id}:{tranche}".encode(), hashlib.sha256)
    return mac.hexdigest()[:24]


def jeton(seance_id: int, instant: datetime) -> tuple[str, int]:
    """Jeton en vigueur et secondes avant le suivant."""
    return _signe(seance_id, _tranche(instant)), PERIODE - int(instant.timestamp()) % PERIODE


def valide(seance_id: int, propose: str, instant: datetime) -> bool:
    t = _tranche(instant)
    return any(hmac.compare_digest(propose, _signe(seance_id, x)) for x in (t, t - 1))
