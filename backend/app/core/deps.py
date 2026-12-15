"""Contrôle d'accès commun à toutes les routes : authentification, rôle, périmètre.

Le périmètre par département, filière ou EC arrive à l'étape 3 avec ces objets ; à l'étape 2 les
seules ressources sont les comptes (voir routers/comptes.py).
"""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlmodel import Session

from app.core import db, security
from app.models import Utilisateur

SessionDep = Annotated[Session, Depends(db.get_session)]


def _refus(code_http: int, code: str, message: str) -> HTTPException:
    entetes = {"WWW-Authenticate": "Bearer"} if code_http == 401 else None
    return HTTPException(code_http, detail={"code": code, "message": message}, headers=entetes)


def utilisateur_du_jeton(session: Session, jeton: str) -> Utilisateur | None:
    """Compte actif d'un jeton d'accès valable et non révoqué ; None sinon (WebSocket compris)."""
    try:
        charge = security.lire_jeton_acces(jeton)
        u = session.get(Utilisateur, int(charge["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        return None
    if u is None or not u.actif:
        return None
    emis = datetime.fromtimestamp(charge["iat"], UTC)
    if u.jetons_valides_apres is not None and emis < u.jetons_valides_apres:
        return None
    return u


def utilisateur_authentifie(request: Request, session: SessionDep) -> Utilisateur:
    """Jeton d'accès valable, compte actif. N'exige pas que le mot de passe soit définitif."""
    entete = request.headers.get("authorization", "")
    schema, _, jeton = entete.partition(" ")
    if schema.lower() != "bearer" or not jeton:
        raise _refus(401, "non_authentifie", "Connectez-vous pour continuer.")
    u = utilisateur_du_jeton(session, jeton)
    if u is None:
        raise _refus(401, "non_authentifie", "Votre session a expiré. Reconnectez-vous.")
    return u


def utilisateur_courant(
    u: Annotated[Utilisateur, Depends(utilisateur_authentifie)],
) -> Utilisateur:
    """Comme utilisateur_authentifie, et le mot de passe provisoire a été remplacé."""
    if u.doit_changer_mdp:
        raise _refus(
            403,
            "changement_mot_de_passe_requis",
            "Choisissez votre mot de passe avant de continuer.",
        )
    if u.inscription_statut == "en_attente":
        raise _refus(
            403,
            "inscription_en_attente",
            "Votre inscription attend la validation du responsable de votre filière.",
        )
    if u.inscription_statut == "refuse":
        raise _refus(403, "inscription_refusee", "Votre inscription a été refusée.")
    return u


def exige_role(*codes: str) -> Callable[..., Utilisateur]:
    """L'utilisateur doit avoir au moins un des rôles (lus en base, pas dans le jeton)."""

    def verifier(u: Annotated[Utilisateur, Depends(utilisateur_courant)]) -> Utilisateur:
        if not set(codes) & set(u.codes_roles):
            raise _refus(
                status.HTTP_403_FORBIDDEN, "acces_refuse", "Votre rôle ne donne pas accès à ceci."
            )
        return u

    return verifier


Authentifie = Annotated[Utilisateur, Depends(utilisateur_authentifie)]
Courant = Annotated[Utilisateur, Depends(utilisateur_courant)]
