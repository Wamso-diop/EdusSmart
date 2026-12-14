"""Référentiel public (formulaire d'inscription) et traitement des inscriptions (SPEC F1).

Accès : resp_filiere pour les filières de son périmètre (responsable_filiere), admin pour toutes.
"""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import col, select

from app.core.deps import SessionDep, exige_role
from app.models import Departement, Filiere, Utilisateur
from app.schemas.auth import ErreurReponse
from app.schemas.inscriptions import Demande, DepartementPublic, FilierePublique, Refus
from app.services import inscriptions
from app.services.auth import ErreurAuth

router = APIRouter(tags=["inscriptions"])
Decideur = Annotated[Utilisateur, Depends(exige_role("resp_filiere", "admin"))]
_ERREURS = {
    401: {"model": ErreurReponse},
    403: {"model": ErreurReponse},
    404: {"model": ErreurReponse},
    409: {"model": ErreurReponse},
}


@router.get("/referentiel/filieres", response_model=list[DepartementPublic])
def filieres(session: SessionDep) -> list[DepartementPublic]:
    """Public : la liste des départements et filières (aucune donnée personnelle)."""
    deps = session.exec(select(Departement).order_by(col(Departement.id))).all()
    fils = session.exec(select(Filiere).order_by(col(Filiere.id))).all()
    return [
        DepartementPublic(
            id=d.id,
            sigle=d.sigle,
            nom=d.nom,
            filieres=[
                FilierePublique(
                    id=f.id,
                    sigle=f.sigle,
                    nom=f.nom,
                    niveau_min=f.niveau_min,
                    niveau_max=f.niveau_max,
                )
                for f in fils
                if f.departement_id == d.id
            ],
        )
        for d in deps
    ]


def _demande(u: Utilisateur, f: Filiere | None) -> Demande:
    return Demande(
        id=u.id,
        matricule=u.matricule,
        nom=u.nom,
        prenom=u.prenom,
        email=u.email,
        filiere_id=u.filiere_id,
        filiere=f.nom if f else None,
        niveau=u.niveau,
        statut=u.inscription_statut,
        cree_le=u.cree_le,
        motif_refus=u.motif_refus,
    )


@router.get("/inscriptions", response_model=list[Demande], responses=_ERREURS)
def lister(
    acteur: Decideur,
    session: SessionDep,
    statut: Annotated[Literal["en_attente", "valide", "refuse"], Query()] = "en_attente",
) -> list[Demande]:
    return [_demande(u, f) for u, f in inscriptions.demandes(session, acteur, statut)]


def _decider(session, acteur, utilisateur_id: int, valider: bool, motif: str | None) -> Demande:
    try:
        u = inscriptions.decider(session, acteur, utilisateur_id, valider, motif)
    except ErreurAuth as e:
        code = 409 if isinstance(e, inscriptions.DemandeDejaTraitee) else 404
        raise HTTPException(code, detail={"code": e.code, "message": e.message}) from None
    return _demande(u, session.get(Filiere, u.filiere_id) if u.filiere_id else None)


@router.post("/inscriptions/{utilisateur_id}/valider", response_model=Demande, responses=_ERREURS)
def valider(utilisateur_id: int, acteur: Decideur, session: SessionDep) -> Demande:
    return _decider(session, acteur, utilisateur_id, True, None)


@router.post("/inscriptions/{utilisateur_id}/refuser", response_model=Demande, responses=_ERREURS)
def refuser(utilisateur_id: int, refus: Refus, acteur: Decideur, session: SessionDep) -> Demande:
    return _decider(session, acteur, utilisateur_id, False, refus.motif)
