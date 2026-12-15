"""Séances (SPEC F3) : planification par le chef de département, emploi du temps de chacun.

Lecture selon le périmètre : l'étudiant voit sa classe, l'enseignant ses séances, le responsable
ses filières, le chef son département, la scolarité et l'administrateur toute l'école.
"""

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import AwareDatetime, BaseModel, Field
from sqlmodel import Session, col, or_, select

from app.core.config import get_settings
from app.core.deps import Courant, SessionDep, exige_role
from app.models import (
    EC,
    ChefDepartement,
    Classe,
    Filiere,
    ResponsableFiliere,
    Role,
    Seance,
    SeanceClasse,
    Utilisateur,
    UtilisateurRole,
)
from app.schemas.auth import ErreurReponse
from app.schemas.seances import (
    Annulation,
    ClasseSeance,
    CodeQR,
    EnseignantChoix,
    HeuresEC,
    Report,
    Salle,
    Scan,
    ScanEnregistre,
    SeanceCreation,
    SeancePublique,
)
from app.services import deroulement, discussion, seances, supports, transcription
from app.services.seances import ErreurSeance

router = APIRouter(prefix="/seances", tags=["seances"])
Planificateur = Annotated[Utilisateur, Depends(exige_role("chef_departement", "admin"))]
_ERREURS = {c: {"model": ErreurReponse} for c in (400, 401, 403, 404, 409, 413)}
PERIODE_MAX = timedelta(days=42)


def _http(e: ErreurSeance) -> HTTPException:
    code = (
        409 if e.code.startswith("conflit_")
        else 404 if e.code.endswith("_introuvable")
        else 403 if e.code == "hors_perimetre"
        else 413 if e.code == "fichier_trop_gros"
        else 400
    )  # fmt: skip
    return HTTPException(code, detail={"code": e.code, "message": e.message})


def _publiques(session: Session, liste: list[Seance]) -> list[SeancePublique]:
    ids = [s.id for s in liste]
    classes = session.exec(
        select(SeanceClasse.seance_id, Classe, Filiere)
        .join(Classe, col(Classe.id) == SeanceClasse.classe_id)
        .join(Filiere, col(Filiere.id) == Classe.filiere_id)
        .where(col(SeanceClasse.seance_id).in_(ids))
    ).all()
    ecs = {
        ec.id: ec for ec in session.exec(select(EC).where(col(EC.id).in_([s.ec_id for s in liste])))
    }
    profs = {
        u.id: u
        for u in session.exec(
            select(Utilisateur).where(col(Utilisateur.id).in_([s.enseignant_id for s in liste]))
        )
    }
    return [
        SeancePublique(
            id=s.id,
            ec_id=s.ec_id,
            ec_code=ecs[s.ec_id].code,
            ec_intitule=ecs[s.ec_id].intitule,
            type=s.type,
            enseignant=f"{profs[s.enseignant_id].prenom} {profs[s.enseignant_id].nom}",
            debut=s.debut_prevu,
            fin=s.fin_prevue,
            mode=s.mode,
            salle=s.salle,
            statut=s.statut,
            motif=s.motif,
            jitsi_room=s.jitsi_room,
            classes=[
                ClasseSeance(id=c.id, filiere=f.sigle or f.nom, niveau=c.niveau)
                for sid, c, f in classes
                if sid == s.id
            ],
        )
        for s in liste
    ]


def _une(session: Session, seance: Seance) -> SeancePublique:
    return _publiques(session, [seance])[0]


@router.post("", status_code=201, response_model=SeancePublique, responses=_ERREURS)
def creer(corps: SeanceCreation, acteur: Planificateur, session: SessionDep) -> SeancePublique:
    try:
        s = seances.planifier(
            session,
            acteur,
            **corps.model_dump(exclude={"classes"}),
            classes=[(c.filiere_id, c.niveau) for c in corps.classes],
        )
    except ErreurSeance as e:
        raise _http(e) from None
    return _une(session, s)


@router.post("/{seance_id}/reporter", response_model=SeancePublique, responses=_ERREURS)
def reporter(seance_id: int, corps: Report, acteur: Planificateur, session: SessionDep):
    try:
        s = seances.reporter(session, acteur, seance_id, corps.debut, corps.fin, corps.motif)
    except ErreurSeance as e:
        raise _http(e) from None
    return _une(session, s)


@router.post("/{seance_id}/annuler", response_model=SeancePublique, responses=_ERREURS)
def annuler(seance_id: int, corps: Annulation, acteur: Planificateur, session: SessionDep):
    try:
        s = seances.annuler(session, acteur, seance_id, corps.motif)
    except ErreurSeance as e:
        raise _http(e) from None
    return _une(session, s)


@router.get("/enseignants", response_model=list[EnseignantChoix], responses=_ERREURS)
def enseignants(acteur: Planificateur, session: SessionDep) -> list[EnseignantChoix]:
    """Comptes enseignants actifs, que le planificateur peut affecter à une séance."""
    comptes = session.exec(
        select(Utilisateur)
        .join(UtilisateurRole, col(UtilisateurRole.utilisateur_id) == Utilisateur.id)
        .join(Role, col(Role.id) == UtilisateurRole.role_id)
        .where(Role.code == "enseignant", col(Utilisateur.actif).is_(True))
        .order_by(col(Utilisateur.nom), col(Utilisateur.prenom))
    ).all()
    return [EnseignantChoix(id=u.id, nom=u.nom, prenom=u.prenom) for u in comptes]


Enseignant = Annotated[Utilisateur, Depends(exige_role("enseignant"))]


@router.post("/{seance_id}/demarrer", response_model=SeancePublique, responses=_ERREURS)
def demarrer(seance_id: int, moi: Enseignant, session: SessionDep) -> SeancePublique:
    """L'enseignant de la séance la démarre, au plus tôt 10 min avant ; heure réelle notée."""
    try:
        return _une(session, deroulement.demarrer(session, moi, seance_id))
    except ErreurSeance as e:
        raise _http(e) from e


@router.post("/{seance_id}/terminer", response_model=SeancePublique, responses=_ERREURS)
def terminer(seance_id: int, moi: Enseignant, session: SessionDep) -> SeancePublique:
    """L'enseignant termine la séance ; la présence de chaque étudiant est calculée."""
    try:
        return _une(session, deroulement.terminer(session, moi, seance_id))
    except ErreurSeance as e:
        raise _http(e) from e


@router.get("/{seance_id}/qr", response_model=CodeQR, responses=_ERREURS)
def code_qr(seance_id: int, moi: Enseignant, session: SessionDep) -> CodeQR:
    """Jeton du QR code tournant (30 s), affiché par l'enseignant pendant une séance en salle."""
    try:
        jeton, reste = deroulement.code_qr(session, moi, seance_id)
    except ErreurSeance as e:
        raise _http(e) from e
    return CodeQR(jeton=jeton, expire_dans=reste)


class Comprehension(BaseModel):
    clair: int
    moitie: int
    perdu: int


@router.get("/{seance_id}/comprehension", response_model=Comprehension, responses=_ERREURS)
def comprehension(seance_id: int, moi: Enseignant, session: SessionDep) -> Comprehension:
    """Thermomètre de sa séance : nombre d'avis récents (10 min) par niveau, sans les noms."""
    try:
        return Comprehension(**deroulement.comprehension(session, moi, seance_id))
    except ErreurSeance as e:
        raise _http(e) from e


class NouveauMessage(BaseModel):
    texte: str = Field(min_length=1, max_length=500)


class Message(BaseModel):
    id: int
    auteur: str
    enseignant: bool
    moi: bool
    texte: str
    cree_le: datetime


@router.get("/{seance_id}/messages", response_model=list[Message], responses=_ERREURS)
def messages(
    seance_id: int,
    moi: Courant,
    session: SessionDep,
    apres: Annotated[int, Query(ge=0)] = 0,
) -> list[Message]:
    """Discussion de la séance, à partir du message qui suit « apres » (relevé régulier)."""
    try:
        enseignant_id, lignes = discussion.lire(session, moi, seance_id, apres)
    except ErreurSeance as e:
        raise _http(e) from e
    return [
        Message(
            id=m.id,
            auteur=f"{u.prenom} {u.nom}",
            enseignant=u.id == enseignant_id,
            moi=u.id == moi.id,
            texte=m.texte,
            cree_le=m.cree_le,
        )  # fmt: skip
        for m, u in lignes
    ]


@router.post("/{seance_id}/messages", response_model=Message, status_code=201, responses=_ERREURS)
def ecrire(seance_id: int, corps: NouveauMessage, moi: Courant, session: SessionDep) -> Message:
    try:
        m = discussion.ecrire(session, moi, seance_id, corps.texte)
    except ErreurSeance as e:
        raise _http(e) from e
    return messages(seance_id, moi, session, m.id - 1)[0]


class NouvelleQuestion(BaseModel):
    texte: str = Field(min_length=1, max_length=300)


class Question(BaseModel):
    id: int
    texte: str
    auteur: str
    moi: bool
    votes: int
    mon_vote: bool
    repondue: bool
    cree_le: datetime


@router.get("/{seance_id}/questions", response_model=list[Question], responses=_ERREURS)
def questions(seance_id: int, moi: Courant, session: SessionDep) -> list[Question]:
    """Questions votées : sans réponse d'abord, les plus soutenues en tête."""
    try:
        return [Question(**q) for q in discussion.questions(session, moi, seance_id)]
    except ErreurSeance as e:
        raise _http(e) from e


@router.post("/{seance_id}/questions", status_code=201, responses=_ERREURS)
def poser(seance_id: int, corps: NouvelleQuestion, moi: Courant, session: SessionDep) -> None:
    try:
        discussion.poser(session, moi, seance_id, corps.texte)
    except ErreurSeance as e:
        raise _http(e) from e


@router.put("/{seance_id}/questions/{question_id}/vote", status_code=204, responses=_ERREURS)
def voter(seance_id: int, question_id: int, moi: Courant, session: SessionDep) -> None:
    try:
        discussion.voter(session, moi, seance_id, question_id, True)
    except ErreurSeance as e:
        raise _http(e) from e


@router.delete("/{seance_id}/questions/{question_id}/vote", status_code=204, responses=_ERREURS)
def retirer_vote(seance_id: int, question_id: int, moi: Courant, session: SessionDep) -> None:
    try:
        discussion.voter(session, moi, seance_id, question_id, False)
    except ErreurSeance as e:
        raise _http(e) from e


@router.post("/{seance_id}/questions/{question_id}/repondue", status_code=204, responses=_ERREURS)
def repondue(seance_id: int, question_id: int, moi: Courant, session: SessionDep) -> None:
    try:
        discussion.repondre(session, moi, seance_id, question_id)
    except ErreurSeance as e:
        raise _http(e) from e


class Participant(BaseModel):
    nom: str
    en_ligne: bool
    moi: bool


class Participants(BaseModel):
    inscrits: int
    participants: list[Participant]


@router.get("/{seance_id}/participants", response_model=Participants, responses=_ERREURS)
def participants(seance_id: int, moi: Courant, session: SessionDep) -> Participants:
    """Étudiants dont la page du cours est ouverte (toute la classe pour l'enseignant)."""
    try:
        inscrits, liste = deroulement.participants(session, moi, seance_id)
    except ErreurSeance as e:
        raise _http(e) from e
    return Participants(inscrits=inscrits, participants=[Participant(**p) for p in liste])


EtudiantSeul = Annotated[Utilisateur, Depends(exige_role("etudiant", "delegue"))]


@router.post("/{seance_id}/scan", response_model=ScanEnregistre, responses=_ERREURS)
def scan(seance_id: int, corps: Scan, moi: EtudiantSeul, session: SessionDep) -> ScanEnregistre:
    """L'étudiant a scanné le QR code de la salle : son arrivée est enregistrée."""
    try:
        return ScanEnregistre(arrive_a=deroulement.scanner(session, moi, seance_id, corps.jeton))
    except ErreurSeance as e:
        raise _http(e) from e


@router.get("/{seance_id}/salle", response_model=Salle, responses=_ERREURS)
def salle(seance_id: int, moi: Courant, session: SessionDep) -> Salle:
    """Classe virtuelle : réservée à l'enseignant de la séance et aux étudiants de ses classes."""
    try:
        seance, role, nom_salle = deroulement.salle(session, moi, seance_id)
    except ErreurSeance as e:
        raise _http(e) from e
    return Salle(
        seance=_une(session, seance),
        role=role,
        domaine=get_settings().jitsi_domain,
        salle=nom_salle,
        nom_affiche=f"{moi.prenom} {moi.nom}".strip(),
    )


Suivi = Annotated[
    Utilisateur, Depends(exige_role("chef_departement", "resp_filiere", "scolarite", "admin"))
]


@router.get("/heures", response_model=list[HeuresEC], responses=_ERREURS)
def heures(
    acteur: Suivi,
    session: SessionDep,
    filiere_id: Annotated[int, Query()],
    niveau: Annotated[int, Query(ge=1, le=5)],
) -> list[HeuresEC]:
    """Heures réalisées et planifiées par EC et par type, comparées à la grille."""
    try:
        return [HeuresEC(**x) for x in seances.bilan_heures(session, acteur, filiere_id, niveau)]
    except ErreurSeance as e:
        raise _http(e) from e


@router.get("", response_model=list[SeancePublique], responses=_ERREURS)
def lister(
    moi: Courant,
    session: SessionDep,
    du: Annotated[AwareDatetime, Query()],
    au: Annotated[AwareDatetime, Query()],
) -> list[SeancePublique]:
    """Séances qui commencent dans [du, au[, au plus 6 semaines, dans le périmètre de chacun."""
    if not timedelta(0) < au - du <= PERIODE_MAX:
        raise HTTPException(
            400, detail={"code": "periode_invalide", "message": "Période de 6 semaines au plus."}
        )
    requete = (
        select(Seance)
        .where(Seance.debut_prevu >= du, Seance.debut_prevu < au)
        .order_by(col(Seance.debut_prevu))
    )
    roles = set(moi.codes_roles)
    if not roles & {"admin", "scolarite"}:
        classes = select(SeanceClasse.seance_id).join(
            Classe, col(Classe.id) == SeanceClasse.classe_id
        )
        conditions = []
        if roles & {"etudiant", "delegue"} and moi.filiere_id and moi.niveau:
            conditions.append(
                col(Seance.id).in_(
                    classes.where(
                        Classe.filiere_id == moi.filiere_id,
                        Classe.niveau == moi.niveau,
                        Classe.annee_academique == get_settings().annee_academique,
                    )
                )
            )
        if "enseignant" in roles:
            conditions.append(Seance.enseignant_id == moi.id)
        if "resp_filiere" in roles:
            filieres = select(ResponsableFiliere.filiere_id).where(
                ResponsableFiliere.utilisateur_id == moi.id
            )
            conditions.append(
                col(Seance.id).in_(classes.where(col(Classe.filiere_id).in_(filieres)))
            )
        if "chef_departement" in roles:
            deps = select(ChefDepartement.departement_id).where(
                ChefDepartement.utilisateur_id == moi.id
            )
            filieres = select(Filiere.id).where(col(Filiere.departement_id).in_(deps))
            conditions.append(
                col(Seance.id).in_(classes.where(col(Classe.filiere_id).in_(filieres)))
            )
        if not conditions:
            return []
        requete = requete.where(or_(*conditions))
    return _publiques(session, list(session.exec(requete).all()))


class SupportPublic(BaseModel):
    id: int
    titre: str
    taille: int
    version: int
    depose_le: datetime


@router.get("/{seance_id}/supports", response_model=list[SupportPublic], responses=_ERREURS)
def les_supports(seance_id: int, moi: Courant, session: SessionDep):
    try:
        return supports.lister(session, moi, seance_id)
    except ErreurSeance as e:
        raise _http(e) from None


@router.post(
    "/{seance_id}/supports", response_model=SupportPublic, status_code=201, responses=_ERREURS
)
def deposer_support(
    seance_id: int,
    moi: Courant,
    session: SessionDep,
    titre: Annotated[str, Form(max_length=120)],
    fichier: UploadFile,
):
    contenu = fichier.file.read(supports.TAILLE_MAX + 1)
    try:
        return supports.deposer(session, moi, seance_id, titre, contenu)
    except ErreurSeance as e:
        raise _http(e) from None


@router.get(
    "/{seance_id}/supports/{support_id}/fichier",
    responses={200: {"content": {"application/pdf": {}}}, **_ERREURS},
)
def fichier_support(seance_id: int, support_id: int, moi: Courant, session: SessionDep):
    try:
        s = supports.un(session, moi, seance_id, support_id)
    except ErreurSeance as e:
        raise _http(e) from None
    return FileResponse(
        supports.chemin(s),
        media_type="application/pdf",
        filename=f"support-{s.id}-v{s.version}.pdf",
        headers={"Cache-Control": "private, no-store"},
    )


class NouveauSegment(BaseModel):
    texte: str = Field(max_length=2000)
    duree_s: float = Field(ge=0, le=300)  # durée de la phrase dictée, mesurée par le navigateur


class Segment(BaseModel):
    id: int
    debut_s: float
    fin_s: float
    texte: str


@router.post(
    "/{seance_id}/transcription", response_model=Segment, status_code=201, responses=_ERREURS
)
def transcrire(seance_id: int, corps: NouveauSegment, moi: Courant, session: SessionDep):
    try:
        return transcription.ajouter(session, moi, seance_id, corps.texte, corps.duree_s)
    except ErreurSeance as e:
        raise _http(e) from None


@router.get("/{seance_id}/transcription", response_model=list[Segment], responses=_ERREURS)
def la_transcription(seance_id: int, moi: Courant, session: SessionDep):
    try:
        return transcription.lire(session, moi, seance_id)
    except ErreurSeance as e:
        raise _http(e) from None
