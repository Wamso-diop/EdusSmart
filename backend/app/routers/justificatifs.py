"""Justificatifs d'absence (SPEC F5) : l'étudiant dépose, la scolarité accepte ou refuse."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlmodel import col, select

from app.core.deps import Courant, SessionDep, exige_role
from app.models import EC, Justificatif, Seance, Utilisateur
from app.schemas.auth import ErreurReponse
from app.services import justificatifs as service

router = APIRouter(prefix="/justificatifs", tags=["justificatifs"])

EtudiantSeul = Annotated[Utilisateur, Depends(exige_role("etudiant", "delegue"))]
Scolarite = Annotated[Utilisateur, Depends(exige_role("scolarite", "admin"))]
_ERREURS = {c: {"model": ErreurReponse} for c in (400, 403, 404, 409, 413)}
_CODES = {"fichier_trop_gros": 413, "justificatif_introuvable": 404}


def _http(e: service.ErreurJustificatif) -> HTTPException:
    code = _CODES.get(e.code, 409 if e.code.startswith("conflit") else 400)
    return HTTPException(code, detail={"code": e.code, "message": e.message})


class JustificatifPublic(BaseModel):
    id: int
    seance_id: int
    ec_code: str
    ec_intitule: str
    debut: datetime
    statut: str
    motif: str | None
    commentaire: str | None
    depose_le: datetime
    etudiant: str | None = None  # « Nom Prénom (matricule) », pour la scolarité seulement


class Decision(BaseModel):
    accepte: bool
    commentaire: str | None = Field(None, max_length=300)


def _lister(session, filtre, avec_etudiant: bool) -> list[JustificatifPublic]:
    lignes = session.exec(
        select(Justificatif, Seance, EC, Utilisateur)
        .join(Seance, col(Seance.id) == Justificatif.seance_id)
        .join(EC, col(EC.id) == Seance.ec_id)
        .join(Utilisateur, col(Utilisateur.id) == Justificatif.etudiant_id)
        .where(*filtre)
        .order_by(col(Justificatif.depose_le).desc())
    ).all()
    return [
        JustificatifPublic(
            id=j.id,
            seance_id=s.id,
            ec_code=e.code,
            ec_intitule=e.intitule,
            debut=s.debut_reel or s.debut_prevu,
            statut=j.statut,
            motif=j.motif,
            commentaire=j.commentaire,
            depose_le=j.depose_le,
            etudiant=f"{u.nom} {u.prenom} ({u.matricule})" if avec_etudiant else None,
        )  # fmt: skip
        for j, s, e, u in lignes
    ]


@router.post("", response_model=JustificatifPublic, status_code=201, responses=_ERREURS)
def deposer(
    moi: EtudiantSeul,
    session: SessionDep,
    seance_id: Annotated[int, Form()],
    fichier: UploadFile,
    motif: Annotated[str | None, Form(max_length=300)] = None,
):
    contenu = fichier.file.read(service.TAILLE_MAX + 1)
    try:
        j = service.deposer(session, moi, seance_id, contenu, motif)
    except service.ErreurJustificatif as e:
        raise _http(e) from None
    return _lister(session, [Justificatif.id == j.id], False)[0]


@router.get("/moi", response_model=list[JustificatifPublic])
def les_miens(moi: Courant, session: SessionDep):
    return _lister(session, [Justificatif.etudiant_id == moi.id], False)


@router.get("", response_model=list[JustificatifPublic])
def a_traiter(
    _: Scolarite,
    session: SessionDep,
    statut: Annotated[Literal["en_attente", "accepte", "refuse"] | None, Query()] = None,
):
    return _lister(session, [Justificatif.statut == statut] if statut else [], True)


@router.get("/{j_id}/fichier", responses={200: {"content": {"image/*": {}}}, **_ERREURS})
def fichier(j_id: int, moi: Courant, session: SessionDep):
    j = session.get(Justificatif, j_id)
    if j is None or not (j.etudiant_id == moi.id or {"scolarite", "admin"} & set(moi.codes_roles)):
        # même réponse qu'il existe ou non : on ne révèle pas les justificatifs des autres
        raise HTTPException(404, detail={"code": "justificatif_introuvable",
                                         "message": "Justificatif introuvable."})  # fmt: skip
    return FileResponse(
        service.chemin(j),
        media_type=j.type_mime,
        headers={"Cache-Control": "private, no-store", "Content-Disposition": "inline"},
    )


@router.post("/{j_id}/decider", response_model=JustificatifPublic, responses=_ERREURS)
def decider(j_id: int, corps: Decision, acteur: Scolarite, session: SessionDep):
    try:
        service.decider(session, acteur, j_id, corps.accepte, corps.commentaire)
    except service.ErreurJustificatif as e:
        raise _http(e) from None
    return _lister(session, [Justificatif.id == j_id], True)[0]
