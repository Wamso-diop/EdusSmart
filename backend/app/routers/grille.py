"""Import de la grille des enseignements (SPEC F2) : scolarité et administrateur.

Lire le fichier, corriger les anomalies à l'écran (revérifier), puis publier tout ou rien.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core.deps import SessionDep, exige_role
from app.models import Utilisateur
from app.schemas.auth import ErreurReponse
from app.schemas.grille import BilanGrille, Grille, RapportGrille
from app.services import import_grille
from app.services.classeur import TAILLE_MAX, FichierInvalide

router = APIRouter(prefix="/grille", tags=["grille"])
Gestionnaire = Annotated[Utilisateur, Depends(exige_role("scolarite", "admin"))]
_ERREURS = {c: {"model": ErreurReponse} for c in (400, 401, 403, 409, 413)}


def _rapport(lignes: list[import_grille.LigneGrille]) -> RapportGrille:
    return RapportGrille(valide=not any(x.erreurs for x in lignes), lignes=lignes)


def _saisie(grille: Grille) -> list[import_grille.LigneGrille]:
    """Les lignes renvoyées par l'écran : anomalies et filière recalculées par le serveur."""
    for x in grille.lignes:
        x.erreurs, x.filiere_id = [], None
    return grille.lignes


@router.post("/lire", response_model=RapportGrille, responses=_ERREURS)
def lire(fichier: UploadFile, acteur: Gestionnaire, session: SessionDep) -> RapportGrille:
    """Le classeur est lu en mémoire et jamais stocké ; rien n'est créé."""
    contenu = fichier.file.read(TAILLE_MAX + 1)
    try:
        lignes = import_grille.lire(contenu)
    except FichierInvalide as e:
        code = 413 if len(contenu) > TAILLE_MAX else 400
        raise HTTPException(
            code, detail={"code": "fichier_invalide", "message": e.message}
        ) from None
    return _rapport(import_grille.analyser(session, lignes))


@router.post("/verifier", response_model=RapportGrille, responses=_ERREURS)
def verifier(grille: Grille, acteur: Gestionnaire, session: SessionDep) -> RapportGrille:
    return _rapport(import_grille.analyser(session, _saisie(grille)))


@router.post(
    "/publier",
    response_model=BilanGrille,
    responses={**_ERREURS, 422: {"model": RapportGrille}},
)
def publier(grille: Grille, acteur: Gestionnaire, session: SessionDep):
    lignes = _saisie(grille)
    try:
        bilan = import_grille.publier(session, acteur, lignes)
    except FichierInvalide:
        return JSONResponse(_rapport(lignes).model_dump(), status_code=422)
    except IntegrityError:  # publication concurrente des mêmes UE ou EC
        session.rollback()
        raise HTTPException(
            409,
            detail={
                "code": "conflit",
                "message": "Une autre publication vient de créer certains de ces éléments. "
                "Vérifiez à nouveau la grille.",
            },
        ) from None
    return BilanGrille(**bilan)
