"""Rattachement des responsables à leur filière (SPEC F1) : l'administrateur seul.

Un responsable peut gérer plusieurs filières ; le tronc commun (niveaux 1 et 2) a le sien.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlmodel import col, select

from app.core.deps import SessionDep, exige_role
from app.models import Filiere, ResponsableFiliere, Role, Utilisateur, UtilisateurRole
from app.schemas.auth import ErreurReponse
from app.services.audit import journaliser

router = APIRouter(prefix="/responsables", tags=["responsables"])
Admin = Annotated[Utilisateur, Depends(exige_role("admin"))]
_ERREURS = {c: {"model": ErreurReponse} for c in (401, 403, 404, 409)}


class Responsable(BaseModel):
    id: int
    nom: str
    prenom: str
    email: str | None
    filieres: list[int]


def _erreur(code: int, cle: str, message: str) -> HTTPException:
    return HTTPException(code, detail={"code": cle, "message": message})


@router.get("", response_model=list[Responsable], responses=_ERREURS)
def lister(acteur: Admin, session: SessionDep) -> list[Responsable]:
    """Comptes ayant le rôle resp_filiere, avec les filières qui leur sont rattachées."""
    comptes = session.exec(
        select(Utilisateur)
        .join(UtilisateurRole, col(UtilisateurRole.utilisateur_id) == Utilisateur.id)
        .join(Role, col(Role.id) == UtilisateurRole.role_id)
        .where(Role.code == "resp_filiere")
        .order_by(col(Utilisateur.nom), col(Utilisateur.prenom))
    ).all()
    liens = session.exec(select(ResponsableFiliere)).all()
    return [
        Responsable(
            id=u.id,
            nom=u.nom,
            prenom=u.prenom,
            email=u.email,
            filieres=sorted(lien.filiere_id for lien in liens if lien.utilisateur_id == u.id),
        )
        for u in comptes
    ]


@router.put("/{utilisateur_id}/filieres/{filiere_id}", status_code=204, responses=_ERREURS)
def rattacher(utilisateur_id: int, filiere_id: int, acteur: Admin, session: SessionDep) -> Response:
    u = session.get(Utilisateur, utilisateur_id)
    if u is None or "resp_filiere" not in u.codes_roles:
        raise _erreur(404, "responsable_introuvable", "Ce compte n'est pas responsable de filière.")
    if session.get(Filiere, filiere_id) is None:
        raise _erreur(404, "filiere_introuvable", "Filière introuvable.")
    if session.get(ResponsableFiliere, (utilisateur_id, filiere_id)) is None:
        session.add(ResponsableFiliere(utilisateur_id=utilisateur_id, filiere_id=filiere_id))
        journaliser(
            session,
            acteur.id,
            "rattacher",
            "responsable_filiere",
            utilisateur_id,
            apres={"filiere_id": filiere_id},
        )
        session.commit()
    return Response(status_code=204)


@router.delete("/{utilisateur_id}/filieres/{filiere_id}", status_code=204, responses=_ERREURS)
def detacher(utilisateur_id: int, filiere_id: int, acteur: Admin, session: SessionDep) -> Response:
    lien = session.get(ResponsableFiliere, (utilisateur_id, filiere_id))
    if lien is None:
        raise _erreur(
            404, "rattachement_introuvable", "Ce responsable n'est pas rattaché à cette filière."
        )
    session.delete(lien)
    journaliser(
        session,
        acteur.id,
        "detacher",
        "responsable_filiere",
        utilisateur_id,
        avant={"filiere_id": filiere_id},
    )
    session.commit()
    return Response(status_code=204)
