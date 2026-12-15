"""Contrôle continu (SPEC F7) : banque de questions de l'EC, création et publication des CC."""

import json
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, Field, StrictInt, StrictStr
from sqlmodel import select

from app.core import horloge
from app.core.deps import Courant, SessionDep, exige_role
from app.models import EvaluationQuestion, Filiere, Utilisateur
from app.routers.seances import _ERREURS, _http
from app.services import banque, copies, evaluations, passage, resultats
from app.services.seances import ErreurSeance

router = APIRouter(tags=["controle continu"])
Enseignant = Annotated[Utilisateur, Depends(exige_role("enseignant"))]
TypeQuestion = Literal[
    "qcm_unique", "vrai_faux", "qcm_multiple", "courte_texte", "courte_nombre", "redigee"
]


class ChoixSaisi(BaseModel):
    texte: str = Field(max_length=1000)
    correct: bool = False


class QuestionCreation(BaseModel):
    type: TypeQuestion
    enonce: str = Field(max_length=4000)
    bareme: float = Field(1.0, gt=0, le=100)
    chapitre: str | None = Field(None, max_length=120)
    difficulte: int = Field(2, ge=1, le=3)
    tolerance: float | None = Field(None, ge=0)
    negatifs: bool = False
    choix: list[ChoixSaisi] = Field(default_factory=list, max_length=10)
    attendus: list[str] = Field(default_factory=list, max_length=10)


class ChoixPublic(BaseModel):
    id: int
    texte: str
    correct: bool


class QuestionPublique(BaseModel):
    id: int
    type: TypeQuestion
    enonce: str
    bareme: float
    chapitre: str | None
    difficulte: int
    tolerance: float | None
    negatifs: bool
    genere_par_ia: bool
    choix: list[ChoixPublic]
    attendus: list[str]


def _publique(q, choix) -> QuestionPublique:
    return QuestionPublique(
        **q.model_dump(exclude={"attendus_json"}),
        choix=[ChoixPublic(**c.model_dump()) for c in choix],
        attendus=json.loads(q.attendus_json or "[]"),
    )


@router.get("/ecs/{ec_id}/questions", response_model=list[QuestionPublique], responses=_ERREURS)
def questions(ec_id: int, moi: Enseignant, session: SessionDep):
    try:
        return [_publique(q, c) for q, c in banque.lister(session, moi, ec_id)]
    except ErreurSeance as e:
        raise _http(e) from None


@router.post(
    "/ecs/{ec_id}/questions", response_model=QuestionPublique, status_code=201, responses=_ERREURS
)
def creer_question(ec_id: int, corps: QuestionCreation, moi: Enseignant, session: SessionDep):
    d = banque.Donnees(
        **corps.model_dump(exclude={"choix"}), choix=[(c.texte, c.correct) for c in corps.choix]
    )
    try:
        q = banque.creer(session, moi, ec_id, d)
    except ErreurSeance as e:
        raise _http(e) from None
    return next(_publique(x, c) for x, c in banque.lister(session, moi, ec_id) if x.id == q.id)


@router.delete("/questions/{question_id}", status_code=204, responses=_ERREURS)
def supprimer_question(question_id: int, moi: Enseignant, session: SessionDep) -> None:
    try:
        banque.supprimer(session, moi, question_id)
    except ErreurSeance as e:
        raise _http(e) from None


class MonEC(BaseModel):
    id: int
    code: str
    intitule: str


@router.get("/ecs/miens", response_model=list[MonEC])
def mes_ecs(moi: Enseignant, session: SessionDep):
    return [
        MonEC(id=e.id, code=e.code, intitule=e.intitule) for e in evaluations.mes_ecs(session, moi)
    ]


class ClasseEnseignee(BaseModel):
    id: int
    libelle: str


@router.get("/ecs/{ec_id}/classes", response_model=list[ClasseEnseignee], responses=_ERREURS)
def classes(ec_id: int, moi: Enseignant, session: SessionDep):
    """Classes de mes séances dans l'EC : celles pour lesquelles je peux créer un CC."""
    try:
        liste = evaluations.classes_enseignees(session, moi, ec_id)
    except ErreurSeance as e:
        raise _http(e) from None
    filieres = {f.id: f for f in session.exec(select(Filiere)).all()}
    return [
        ClasseEnseignee(id=c.id, libelle=evaluations.libelle(filieres[c.filiere_id], c))
        for c in liste
    ]


class QuestionChoisie(BaseModel):
    question_id: int
    points: float | None = Field(None, gt=0, le=100)  # par défaut, le barème de la question


class EvaluationCreation(BaseModel):
    titre: str = Field(max_length=120)
    ouverture: AwareDatetime
    duree_min: int = Field(ge=1, le=600)
    classes: list[int] = Field(max_length=10)
    questions: list[QuestionChoisie] = Field(max_length=100)
    tentatives: int = Field(1, ge=1, le=5)
    melange: bool = True
    tirage_n: int | None = Field(None, ge=1)


class EvaluationPublique(BaseModel):
    id: int
    ec_id: int
    titre: str
    ouverture: datetime
    fermeture: datetime
    duree_min: int
    tentatives: int
    melange: bool
    tirage_n: int | None
    statut: str
    nb_questions: int
    total: float
    classes: list[str]


def _evaluation(session, e) -> EvaluationPublique:
    lignes = session.exec(
        select(EvaluationQuestion).where(EvaluationQuestion.evaluation_id == e.id)
    ).all()
    return EvaluationPublique(
        **e.model_dump(),
        fermeture=evaluations.fermeture(e),
        nb_questions=len(lignes),
        total=sum(q.points for q in lignes),
        classes=evaluations.libelles_classes(session, e.id),
    )


@router.get("/ecs/{ec_id}/evaluations", response_model=list[EvaluationPublique], responses=_ERREURS)
def les_evaluations(ec_id: int, moi: Enseignant, session: SessionDep):
    try:
        return [_evaluation(session, e) for e in evaluations.de_l_enseignant(session, moi, ec_id)]
    except ErreurSeance as e:
        raise _http(e) from None


@router.post(
    "/ecs/{ec_id}/evaluations",
    response_model=EvaluationPublique,
    status_code=201,
    responses=_ERREURS,
)
def creer_evaluation(ec_id: int, corps: EvaluationCreation, moi: Enseignant, session: SessionDep):
    try:
        e = evaluations.creer(
            session,
            moi,
            ec_id,
            **corps.model_dump(exclude={"questions"}),
            questions=[(q.question_id, q.points) for q in corps.questions],
        )
    except ErreurSeance as err:
        raise _http(err) from None
    return _evaluation(session, e)


@router.post(
    "/evaluations/{evaluation_id}/publier", response_model=EvaluationPublique, responses=_ERREURS
)
def publier(evaluation_id: int, moi: Enseignant, session: SessionDep):
    try:
        return _evaluation(session, evaluations.publier(session, moi, evaluation_id))
    except ErreurSeance as e:
        raise _http(e) from None


class MonCC(BaseModel):
    id: int
    titre: str
    ec_intitule: str
    ouverture: datetime
    fermeture: datetime
    duree_min: int
    nb_questions: int
    tentatives: int
    remises: int
    tentative_en_cours: int | None
    total: float
    note: float | None  # note retenue (meilleure copie), seulement une fois les résultats publiés


@router.get("/evaluations/moi", response_model=list[MonCC])
def mes_cc(moi: Courant, session: SessionDep):
    sortie = []
    for e, ec in evaluations.de_l_etudiant(session, moi):
        nb = len(
            session.exec(
                select(EvaluationQuestion.question_id).where(
                    EvaluationQuestion.evaluation_id == e.id
                )
            ).all()
        )
        sortie.append(
            MonCC(
                id=e.id,
                titre=e.titre,
                ec_intitule=ec.intitule,
                ouverture=e.ouverture,
                fermeture=evaluations.fermeture(e),
                duree_min=e.duree_min,
                nb_questions=min(nb, e.tirage_n or nb),
                **passage.etat(session, moi, e),
                total=copies.total_points(session, e),
                note=_retenue(session, moi, e),
            )
        )
    return sortie


def _retenue(session, moi: Utilisateur, e) -> float | None:
    t = resultats.meilleures(session, e).get(moi.id) if e.publie_resultats else None
    return t.note if t else None


# --- Passage du CC par l'étudiant ---
Etudiant = Annotated[Utilisateur, Depends(exige_role("etudiant", "delegue"))]
Valeur = StrictInt | list[StrictInt] | StrictStr | None  # strict : true ne devient pas 1


class ChoixCopie(BaseModel):
    id: int
    texte: str


class QuestionCopie(BaseModel):
    id: int
    type: TypeQuestion
    enonce: str
    points: float
    choix: list[ChoixCopie]
    reponse: Valeur


class Copie(BaseModel):
    tentative_id: int
    titre: str
    duree_min: int
    statut: Literal["en_cours", "rendue"]
    fermeture: datetime
    maintenant: datetime  # heure du serveur : le minuteur de l'interface se cale dessus
    questions: list[QuestionCopie]


def _copie(session, moi, tentative_id: int) -> Copie:
    c = passage.copie(session, moi, tentative_id)
    t, e = c["tentative"], c["evaluation"]
    return Copie(
        tentative_id=t.id,
        titre=e.titre,
        duree_min=e.duree_min,
        statut=t.statut,
        fermeture=c["fermeture"],
        maintenant=horloge.maintenant(),
        questions=c["questions"],
    )


@router.post("/evaluations/{evaluation_id}/tentatives", response_model=Copie, responses=_ERREURS)
def commencer(evaluation_id: int, moi: Etudiant, session: SessionDep):
    """Ouvre la copie, ou reprend celle en cours (après une coupure, par exemple)."""
    try:
        return _copie(session, moi, passage.commencer(session, moi, evaluation_id).id)
    except ErreurSeance as e:
        raise _http(e) from None


@router.get("/tentatives/{tentative_id}", response_model=Copie, responses=_ERREURS)
def lire_copie(tentative_id: int, moi: Etudiant, session: SessionDep):
    try:
        return _copie(session, moi, tentative_id)
    except ErreurSeance as e:
        raise _http(e) from None


class ReponseSaisie(BaseModel):
    valeur: Valeur


class ReponseEnregistree(BaseModel):
    enregistree_le: datetime | None


@router.put(
    "/tentatives/{tentative_id}/reponses/{question_id}",
    response_model=ReponseEnregistree,
    responses=_ERREURS,
)
def repondre(
    tentative_id: int, question_id: int, corps: ReponseSaisie, moi: Etudiant, session: SessionDep
):
    try:
        r = passage.repondre(session, moi, tentative_id, question_id, corps.valeur)
    except ErreurSeance as e:
        raise _http(e) from None
    return ReponseEnregistree(enregistree_le=r.enregistree_le if r else None)


class Remise(BaseModel):
    statut: str
    fin: datetime | None


@router.post("/tentatives/{tentative_id}/rendre", response_model=Remise, responses=_ERREURS)
def rendre(tentative_id: int, moi: Etudiant, session: SessionDep):
    try:
        t = passage.rendre(session, moi, tentative_id)
    except ErreurSeance as e:
        raise _http(e) from None
    return Remise(statut=t.statut, fin=t.fin)


@router.post("/tentatives/{tentative_id}/sortie", status_code=204, responses=_ERREURS)
def sortie(tentative_id: int, moi: Etudiant, session: SessionDep) -> None:
    """L'étudiant a quitté la page pendant le CC : compté et signalé à l'enseignant."""
    try:
        passage.signaler_sortie(session, moi, tentative_id)
    except ErreurSeance as e:
        raise _http(e) from None


# --- Correction par l'enseignant ---
class CopieResume(BaseModel):
    tentative_id: int
    etudiant: str
    matricule: str | None
    statut: Literal["en_cours", "rendue"]
    debut: datetime
    fin: datetime | None
    note: float | None
    a_corriger: int
    sorties: int


class Tableau(BaseModel):
    evaluation: EvaluationPublique
    publie_resultats: bool
    inscrits: int
    sans_copie: list[str]
    copies: list[CopieResume]


def _nom(u: Utilisateur) -> str:
    return f"{u.nom} {u.prenom}".strip()


@router.get("/evaluations/{evaluation_id}/copies", response_model=Tableau, responses=_ERREURS)
def tableau(evaluation_id: int, moi: Enseignant, session: SessionDep):
    try:
        x = copies.tableau(session, moi, evaluation_id)
    except ErreurSeance as e:
        raise _http(e) from None
    return Tableau(
        evaluation=_evaluation(session, x["evaluation"]),
        publie_resultats=x["evaluation"].publie_resultats,
        inscrits=x["inscrits"],
        sans_copie=[_nom(u) for u in x["sans_copie"]],
        copies=[
            CopieResume(
                tentative_id=c["tentative"].id,
                etudiant=_nom(c["etudiant"]),
                matricule=c["etudiant"].matricule,
                statut=c["tentative"].statut,
                debut=c["tentative"].debut,
                fin=c["tentative"].fin,
                note=c["tentative"].note,
                a_corriger=c["a_corriger"],
                sorties=c["tentative"].nb_sorties_onglet,
            )
            for c in x["copies"]
        ],
    )


class ChoixCorrige(BaseModel):
    id: int
    texte: str
    correct: bool


class QuestionCorrigee(BaseModel):
    id: int
    type: TypeQuestion
    enonce: str
    max: float
    choix: list[ChoixCorrige]
    attendus: list[str]
    tolerance: float | None
    reponse: Valeur
    points: float | None
    valide_par_enseignant: bool


class CopieCorrigee(BaseModel):
    tentative_id: int
    etudiant: str
    statut: Literal["en_cours", "rendue"]
    note: float | None
    total: float
    sorties: int
    questions: list[QuestionCorrigee]


def _corrigee(session, moi, tentative_id: int) -> CopieCorrigee:
    x = copies.detail(session, moi, tentative_id)
    t, e = x["tentative"], x["evaluation"]
    return CopieCorrigee(
        tentative_id=t.id,
        etudiant=_nom(session.get(Utilisateur, t.etudiant_id)),
        statut=t.statut,
        note=t.note,
        total=copies.total_points(session, e),
        sorties=t.nb_sorties_onglet,
        questions=x["questions"],
    )


@router.get(
    "/tentatives/{tentative_id}/correction", response_model=CopieCorrigee, responses=_ERREURS
)
def correction(tentative_id: int, moi: Enseignant, session: SessionDep):
    try:
        return _corrigee(session, moi, tentative_id)
    except ErreurSeance as e:
        raise _http(e) from None


class NoteSaisie(BaseModel):
    points: float = Field(ge=0, le=100)


@router.put(
    "/tentatives/{tentative_id}/reponses/{question_id}/note",
    response_model=CopieCorrigee,
    responses=_ERREURS,
)
def noter(
    tentative_id: int, question_id: int, corps: NoteSaisie, moi: Enseignant, session: SessionDep
):
    try:
        copies.noter(session, moi, tentative_id, question_id, corps.points)
        return _corrigee(session, moi, tentative_id)
    except ErreurSeance as e:
        raise _http(e) from None


@router.post(
    "/evaluations/{evaluation_id}/publier-resultats",
    response_model=EvaluationPublique,
    responses=_ERREURS,
)
def publier_resultats(evaluation_id: int, moi: Enseignant, session: SessionDep):
    try:
        return _evaluation(session, copies.publier_resultats(session, moi, evaluation_id))
    except ErreurSeance as e:
        raise _http(e) from None
