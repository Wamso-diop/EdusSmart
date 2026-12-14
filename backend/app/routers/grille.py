"""Import de la grille des enseignements (SPEC F2) : scolarité et administrateur.

Lire le fichier, corriger les anomalies à l'écran (revérifier), puis publier tout ou rien.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, func, select

from app.core.deps import Courant, SessionDep, exige_role
from app.models import EC, UE, UEEC, Filiere, Utilisateur
from app.schemas.auth import ErreurReponse
from app.schemas.grille import BilanGrille, ECPublic, Grille, RapportGrille, UEPublique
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


@router.get("/filieres/{filiere_id}", response_model=list[UEPublique], responses=_ERREURS)
def programme(filiere_id: int, moi: Courant, session: SessionDep) -> list[UEPublique]:
    """UE et EC publiés d'une filière, par semestre : consultable par tout compte validé."""
    if session.get(Filiere, filiere_id) is None:
        raise HTTPException(
            404, detail={"code": "filiere_introuvable", "message": "Filière introuvable."}
        )
    ues = session.exec(
        select(UE).where(UE.filiere_id == filiere_id).order_by(col(UE.semestre), col(UE.code))
    ).all()
    liens = session.exec(
        select(UEEC.ue_id, EC)
        .join(EC, col(EC.id) == UEEC.ec_id)
        .where(col(UEEC.ue_id).in_([u.id for u in ues]))
        .order_by(col(EC.code))
    ).all()
    partages = dict(
        session.exec(
            select(UEEC.ec_id, func.count(func.distinct(UE.filiere_id)))
            .join(UE, col(UE.id) == UEEC.ue_id)
            .where(col(UEEC.ec_id).in_([ec.id for _, ec in liens]))
            .group_by(col(UEEC.ec_id))
        ).all()
    )
    return [
        UEPublique(
            **u.model_dump(exclude={"filiere_id"}),
            ecs=[
                ECPublic(**ec.model_dump(), filieres=partages.get(ec.id, 1))
                for ue_id, ec in liens
                if ue_id == u.id
            ],
        )
        for u in ues
    ]
