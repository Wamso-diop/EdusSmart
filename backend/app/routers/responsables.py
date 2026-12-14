"""Périmètres des responsables, rattachés par l'administrateur seul :

- responsable de filière → ses filières (SPEC F1 ; le tronc commun a le sien) ;
- chef de département → son département (SPEC F3 ; il y planifie les séances).

Les deux routers sont faits par la même fabrique : mêmes règles, même journal d'audit.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlmodel import SQLModel, col, select

from app.core.deps import SessionDep, exige_role
from app.models import (
    ChefDepartement,
    Departement,
    Filiere,
    ResponsableFiliere,
    Role,
    Utilisateur,
    UtilisateurRole,
)
from app.schemas.auth import ErreurReponse
from app.services.audit import journaliser

Admin = Annotated[Utilisateur, Depends(exige_role("admin"))]
_ERREURS = {c: {"model": ErreurReponse} for c in (401, 403, 404, 409)}


class Responsable(BaseModel):
    id: int
    nom: str
    prenom: str
    email: str | None
    perimetre: list[int]  # filières ou départements rattachés


def _erreur(code: int, cle: str, message: str) -> HTTPException:
    return HTTPException(code, detail={"code": cle, "message": message})


def _routeur(
    prefixe: str,
    role: str,
    lien: type[SQLModel],
    champ: str,
    cible: type[SQLModel],
    segment: str,
    qui: str,
    ce_quoi: str,
    introuvable: str,
) -> APIRouter:
    router = APIRouter(prefix=prefixe, tags=["responsables"])
    nom_operation = prefixe.strip("/")

    @router.get(
        "",
        response_model=list[Responsable],
        responses=_ERREURS,
        operation_id=f"lister_{nom_operation}",
    )
    def lister(acteur: Admin, session: SessionDep) -> list[Responsable]:
        comptes = session.exec(
            select(Utilisateur)
            .join(UtilisateurRole, col(UtilisateurRole.utilisateur_id) == Utilisateur.id)
            .join(Role, col(Role.id) == UtilisateurRole.role_id)
            .where(Role.code == role)
            .order_by(col(Utilisateur.nom), col(Utilisateur.prenom))
        ).all()
        liens = session.exec(select(lien)).all()
        return [
            Responsable(
                id=u.id,
                nom=u.nom,
                prenom=u.prenom,
                email=u.email,
                perimetre=sorted(getattr(x, champ) for x in liens if x.utilisateur_id == u.id),
            )
            for u in comptes
        ]

    chemin = f"/{{utilisateur_id}}/{segment}/{{cible_id}}"

    @router.put(
        chemin, status_code=204, responses=_ERREURS, operation_id=f"rattacher_{nom_operation}"
    )
    def rattacher(utilisateur_id: int, cible_id: int, acteur: Admin, session: SessionDep):
        u = session.get(Utilisateur, utilisateur_id)
        if u is None or role not in u.codes_roles:
            raise _erreur(404, "responsable_introuvable", f"Ce compte n'est pas {qui}.")
        if session.get(cible, cible_id) is None:
            raise _erreur(404, f"{segment[:-1]}_introuvable", introuvable)
        if session.get(lien, (utilisateur_id, cible_id)) is None:
            session.add(lien(utilisateur_id=utilisateur_id, **{champ: cible_id}))
            journaliser(
                session, acteur.id, "rattacher", lien.__tablename__, utilisateur_id,
                apres={champ: cible_id},
            )  # fmt: skip
            session.commit()
        return Response(status_code=204)

    @router.delete(
        chemin, status_code=204, responses=_ERREURS, operation_id=f"detacher_{nom_operation}"
    )
    def detacher(utilisateur_id: int, cible_id: int, acteur: Admin, session: SessionDep):
        x = session.get(lien, (utilisateur_id, cible_id))
        if x is None:
            raise _erreur(
                404, "rattachement_introuvable", f"Ce compte n'est pas rattaché à {ce_quoi}."
            )
        session.delete(x)
        journaliser(
            session, acteur.id, "detacher", lien.__tablename__, utilisateur_id,
            avant={champ: cible_id},
        )  # fmt: skip
        session.commit()
        return Response(status_code=204)

    return router


router = _routeur(
    "/responsables", "resp_filiere", ResponsableFiliere, "filiere_id", Filiere, "filieres",
    "responsable de filière", "cette filière", "Filière introuvable.",
)  # fmt: skip
router_chefs = _routeur(
    "/chefs", "chef_departement", ChefDepartement, "departement_id", Departement, "departements",
    "chef de département", "ce département", "Département introuvable.",
)  # fmt: skip
