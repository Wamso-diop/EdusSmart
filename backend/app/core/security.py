import hashlib
import secrets
import uuid
from datetime import datetime, timedelta
from functools import lru_cache

import jwt
from pwdlib import PasswordHash

from app.core import horloge
from app.core.config import get_settings

ALGO = "HS256"
_hacheur = PasswordHash.recommended()  # argon2id


def hacher(mot_de_passe: str) -> str:
    return _hacheur.hash(mot_de_passe)


def verifier(mot_de_passe: str, haché: str) -> tuple[bool, str | None]:
    """(valide, nouveau haché si les paramètres argon2 ont changé et qu'il faut le remplacer)."""
    return _hacheur.verify_and_update(mot_de_passe, haché)


@lru_cache
def _haché_factice() -> str:
    return hacher(secrets.token_urlsafe(16))


def verifier_a_vide(mot_de_passe: str) -> None:
    """Même coût qu'une vraie vérification : un compte inconnu ne répond pas plus vite."""
    _hacheur.verify(mot_de_passe, _haché_factice())


def creer_jeton_acces(utilisateur_id: int, roles: list[str], provisoire: bool) -> tuple[str, int]:
    """JWT d'accès signé. Retourne (jeton, durée de validité en secondes)."""
    s = get_settings()
    debut = horloge.maintenant()
    duree = timedelta(minutes=s.acces_min)
    charge = {
        "sub": str(utilisateur_id),
        "roles": roles,
        "mdp_provisoire": provisoire,
        "typ": "acces",
        "iat": _epoch(debut),  # fractionnaire : comparé à la microseconde (deps.py)
        "exp": int(_epoch(debut + duree)),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(charge, s.jwt_secret, algorithm=ALGO), int(duree.total_seconds())


def lire_jeton_acces(jeton: str) -> dict:
    """Décode et vérifie un JWT d'accès. Lève jwt.InvalidTokenError s'il n'est pas valable."""
    charge = jwt.decode(
        jeton,
        get_settings().jwt_secret,
        algorithms=[ALGO],  # imposé : « alg: none » et les autres algorithmes sont refusés
        options={"require": ["exp", "iat", "sub", "typ"]},
        leeway=0,
    )
    if charge.get("typ") != "acces":
        raise jwt.InvalidTokenError("type de jeton inattendu")
    return charge


def nouveau_jeton_rafraichissement() -> tuple[str, str]:
    """(jeton clair à remettre au navigateur, empreinte à stocker)."""
    clair = secrets.token_urlsafe(32)
    return clair, empreinte(clair)


def empreinte(jeton: str) -> str:
    return hashlib.sha256(jeton.encode()).hexdigest()


def _epoch(dt: datetime) -> float:
    return dt.timestamp()
