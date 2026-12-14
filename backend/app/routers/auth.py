from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.deps import Authentifie, SessionDep
from app.core.reseau import ip_client
from app.models import Utilisateur
from app.schemas.auth import (
    ChangementMotDePasse,
    Connexion,
    ErreurReponse,
    SessionOuverte,
    UtilisateurPublic,
)
from app.schemas.inscriptions import Inscription
from app.services import auth, inscriptions
from app.services.limiteur import LimiteurIP

router = APIRouter(prefix="/auth", tags=["authentification"])

COOKIE = "edusmart_session"
_limiteur: LimiteurIP | None = None
_ERREURS = {
    401: {"model": ErreurReponse},
    403: {"model": ErreurReponse},
    422: {"model": ErreurReponse},
    429: {"model": ErreurReponse},
}


def limiteur() -> LimiteurIP:
    global _limiteur
    if _limiteur is None:
        _limiteur = LimiteurIP(get_settings().ip_tentatives_max)
    return _limiteur


def _verifier_ip(request: Request) -> str:
    """Refuse si cette adresse a accumulé trop d'échecs ; renvoie l'adresse pour les compter."""
    ip = ip_client(request)
    if limiteur().bloque(ip):
        raise HTTPException(
            429,
            detail={
                "code": "trop_de_tentatives",
                "message": "Trop de tentatives depuis cet appareil. Réessayez dans 5 minutes.",
            },
            headers={"Retry-After": "300"},
        )
    return ip


def _http(e: auth.ErreurAuth) -> HTTPException:
    code = {
        auth.IdentifiantsInvalides: 401,
        auth.SessionInvalide: 401,
        auth.MotDePasseRefuse: 422,
        inscriptions.InscriptionInvalide: 422,
    }.get(type(e), 400)
    return HTTPException(code, detail={"code": e.code, "message": e.message})


def public(u: Utilisateur) -> UtilisateurPublic:
    return UtilisateurPublic(
        id=u.id,
        matricule=u.matricule,
        email=u.email,
        nom=u.nom,
        prenom=u.prenom,
        roles=u.codes_roles,
        doit_changer_mdp=u.doit_changer_mdp,
        inscription_statut=u.inscription_statut,
        motif_refus=u.motif_refus,
        filiere_id=u.filiere_id,
        niveau=u.niveau,
    )


def _repondre(response: Response, s: auth.NouvelleSession) -> SessionOuverte:
    cfg = get_settings()
    response.set_cookie(
        COOKIE,
        s.jeton_rafraichissement,
        max_age=cfg.refresh_jours * 86400,
        path=cfg.refresh_cookie_path,
        httponly=True,
        secure=True,
        samesite="strict",
    )
    response.headers["Cache-Control"] = "no-store"
    return SessionOuverte(
        jeton_acces=s.jeton_acces, expire_dans=s.expire_dans, utilisateur=public(s.utilisateur)
    )


@router.post(
    "/connexion",
    response_model=SessionOuverte,
    responses=_ERREURS,
)
def connexion(
    donnees: Connexion, request: Request, response: Response, session: SessionDep
) -> SessionOuverte:
    ip = _verifier_ip(request)
    try:
        u = auth.authentifier(session, donnees.identifiant, donnees.mot_de_passe, ip)
    except auth.ErreurAuth as e:
        limiteur().echec(ip)  # seuls les échecs comptent (une salle partage souvent une IP)
        raise _http(e) from None
    return _repondre(response, auth.ouvrir_session(session, u))


@router.post("/rafraichir", response_model=SessionOuverte, responses=_ERREURS)
def rafraichir(
    response: Response,
    session: SessionDep,
    edusmart_session: Annotated[str | None, Cookie()] = None,
):
    # Pas de limite par IP : le jeton (256 bits aléatoires) ne se devine pas, et chaque session
    # se rafraîchit régulièrement.
    try:
        return _repondre(response, auth.rafraichir(session, edusmart_session))
    except auth.ErreurAuth as e:
        # Une HTTPException ignorerait les en-têtes de `response` : le cookie mort resterait.
        refus = JSONResponse({"detail": {"code": e.code, "message": e.message}}, status_code=401)
        _effacer_cookie(refus)
        return refus


@router.post("/deconnexion", status_code=204)
def deconnexion(
    response: Response,
    session: SessionDep,
    edusmart_session: Annotated[str | None, Cookie()] = None,
) -> None:
    auth.fermer_session(session, edusmart_session)
    _effacer_cookie(response)


def _effacer_cookie(response: Response) -> None:
    response.delete_cookie(
        COOKIE,
        path=get_settings().refresh_cookie_path,
        httponly=True,
        secure=True,
        samesite="strict",
    )


@router.post("/mot-de-passe", response_model=SessionOuverte, responses=_ERREURS)
def mot_de_passe(
    donnees: ChangementMotDePasse,
    u: Authentifie,
    request: Request,
    response: Response,
    session: SessionDep,
) -> SessionOuverte:
    ip = _verifier_ip(request)
    try:
        s = auth.changer_mot_de_passe(session, u, donnees.actuel, donnees.nouveau)
    except auth.ErreurAuth as e:
        limiteur().echec(ip)
        raise _http(e) from None
    return _repondre(response, s)


@router.get("/moi", response_model=UtilisateurPublic, responses=_ERREURS)
def moi(u: Authentifie) -> UtilisateurPublic:
    return public(u)


@router.post("/inscription", response_model=SessionOuverte, status_code=201, responses=_ERREURS)
def inscription(
    donnees: Inscription, request: Request, response: Response, session: SessionDep
) -> SessionOuverte:
    """Inscription libre d'un étudiant : compte en attente de validation, session ouverte."""
    ip = _verifier_ip(request)
    try:
        u = inscriptions.inscrire(session, **donnees.model_dump())
    except auth.ErreurAuth as e:
        limiteur().echec(ip)  # seuls les échecs comptent : une promotion s'inscrit depuis le wifi
        raise _http(e) from None
    return _repondre(response, auth.ouvrir_session(session, u))
