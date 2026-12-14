"""Gestion des comptes par la scolarité et l'administrateur (SPEC F1).

Périmètre : la scolarité gère les comptes des étudiants et des délégués de toute l'école ;
l'administrateur gère tous les comptes, dont ceux du personnel (import_comptes.peut_gerer).
"""

import base64
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core import horloge, security
from app.core.deps import SessionDep, exige_role
from app.models import Utilisateur
from app.schemas.auth import ErreurReponse
from app.schemas.comptes import (
    DemandeReinitialisation,
    LigneRapport,
    RapportImport,
    Reinitialisation,
    ResultatImport,
)
from app.services import auth, import_comptes
from app.services.audit import journaliser
from app.services.mots_de_passe import mot_de_passe_provisoire

router = APIRouter(prefix="/comptes", tags=["comptes"])
Gestionnaire = Annotated[Utilisateur, Depends(exige_role("scolarite", "admin"))]
_ERREURS = {
    401: {"model": ErreurReponse},
    403: {"model": ErreurReponse},
    404: {"model": ErreurReponse},
    413: {"model": ErreurReponse},
}


def _rapport(lignes: list[import_comptes.Ligne], valide: bool) -> RapportImport:
    return RapportImport(
        valide=valide,
        total=len(lignes),
        lignes=[LigneRapport(**li.__dict__) for li in lignes],
    )


@router.post(
    "/import",
    response_model=ResultatImport | RapportImport,
    responses={**_ERREURS, 422: {"model": RapportImport}},
)
def importer(
    fichier: UploadFile,
    acteur: Gestionnaire,
    session: SessionDep,
    response: Response,
    apercu: Annotated[bool, Query()] = False,
):
    """Avec apercu=true : rapport ligne par ligne, rien n'est créé. Sinon : tout ou rien.

    Route synchrone : FastAPI l'exécute dans un pool de threads, la lecture Excel et les hachages
    argon2 ne bloquent pas les autres requêtes (audit de sécurité, H2).
    """
    response.headers["Cache-Control"] = "no-store"
    # Lu en mémoire puis oublié ; Starlette garde les envois de plus de 1 Mo dans un fichier
    # temporaire, effacé à la fin de la requête (PrivateTmp dans le service systemd).
    contenu = fichier.file.read(import_comptes.TAILLE_MAX + 1)
    try:
        lignes = import_comptes.lire(contenu)
    except import_comptes.FichierInvalide as e:
        code = 413 if len(contenu) > import_comptes.TAILLE_MAX else 400
        raise HTTPException(
            code, detail={"code": "fichier_invalide", "message": e.message}
        ) from None
    valide = import_comptes.analyser(session, lignes, acteur.codes_roles)
    if apercu:
        return _rapport(lignes, valide)
    if not valide:
        return JSONResponse(_rapport(lignes, valide).model_dump(), status_code=422)
    try:
        creations = import_comptes.creer(session, lignes, acteur.id)
    except IntegrityError:  # un autre import vient de créer le même matricule ou e-mail
        session.rollback()
        raise HTTPException(
            409,
            detail={
                "code": "conflit",
                "message": "Un autre import a créé certains de ces comptes entre-temps. "
                "Vérifiez à nouveau le fichier.",
            },
        ) from None
    return ResultatImport(
        crees=len(creations),
        nom_fichier=f"comptes-{horloge.maintenant():%Y%m%d-%H%M}.xlsx",
        fiche_xlsx_base64=base64.b64encode(import_comptes.fiche(creations)).decode(),
    )


@router.post("/reinitialiser", response_model=Reinitialisation, responses=_ERREURS)
def reinitialiser(
    demande: DemandeReinitialisation, acteur: Gestionnaire, response: Response, session: SessionDep
) -> Reinitialisation:
    """Mot de passe oublié : nouveau mot de passe provisoire, toutes les sessions fermées."""
    response.headers["Cache-Control"] = "no-store"
    cible = auth.trouver(session, demande.identifiant)
    if cible is None:
        raise HTTPException(
            404,
            detail={
                "code": "compte_introuvable",
                "message": "Aucun compte avec ce matricule ou cet e-mail.",
            },
        )
    if not import_comptes.peut_gerer(acteur.codes_roles, cible.codes_roles):
        raise HTTPException(
            403,
            detail={
                "code": "acces_refuse",
                "message": "Seul un administrateur peut réinitialiser le compte "
                "d'un membre du personnel.",
            },
        )
    mdp = mot_de_passe_provisoire()
    cible.mot_de_passe_hash = security.hacher(mdp)
    cible.doit_changer_mdp = True
    cible.echecs_connexion = 0
    cible.verrouille_jusqua = None
    for ident in (cible.matricule, cible.email):  # identité vérifiée par la scolarité
        if ident:
            auth.oublier_echecs(ident)
    auth.invalider_jetons_acces(cible)
    auth.revoquer_tout(session, cible.id)
    journaliser(session, acteur.id, "compte.mot_de_passe_reinitialise", "utilisateur", cible.id)
    session.add(cible)
    session.commit()
    return Reinitialisation(
        matricule=cible.matricule,
        email=cible.email,
        nom=cible.nom,
        prenom=cible.prenom,
        mot_de_passe_provisoire=mdp,
    )
