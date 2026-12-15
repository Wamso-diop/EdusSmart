"""Création et publication d'un CC (SPEC F7). Décisions du 15/12 : l'enseignant d'une séance
de l'EC crée le CC pour les classes de ses séances ; créneau commun de l'ouverture à
ouverture + durée."""

from datetime import datetime, timedelta

from sqlmodel import Session, col, select

from app.core import horloge
from app.core.config import get_settings
from app.models import (
    EC,
    Classe,
    Evaluation,
    EvaluationClasse,
    EvaluationQuestion,
    Filiere,
    Question,
    Seance,
    SeanceClasse,
    Utilisateur,
)
from app.services.audit import journaliser
from app.services.banque import enseigne
from app.services.seances import ErreurSeance


def fermeture(e: Evaluation) -> datetime:
    return e.ouverture + timedelta(minutes=e.duree_min)


def mes_ecs(session: Session, moi: Utilisateur) -> list[EC]:
    """EC où l'enseignant a au moins une séance non annulée : ceux dont il gère les CC."""
    return list(
        session.exec(
            select(EC)
            .join(Seance, col(Seance.ec_id) == EC.id)
            .where(Seance.enseignant_id == moi.id, Seance.statut != "annulee")
            .distinct()
            .order_by(col(EC.intitule))
        ).all()
    )


def classes_enseignees(session: Session, moi: Utilisateur, ec_id: int) -> list[Classe]:
    """Classes des séances (non annulées) de l'enseignant dans l'EC, année en cours."""
    enseigne(session, moi, ec_id)
    return list(
        session.exec(
            select(Classe)
            .join(SeanceClasse, col(SeanceClasse.classe_id) == Classe.id)
            .join(Seance, col(Seance.id) == SeanceClasse.seance_id)
            .where(
                Seance.ec_id == ec_id,
                Seance.enseignant_id == moi.id,
                Seance.statut != "annulee",
                Classe.annee_academique == get_settings().annee_academique,
            )
            .distinct()
            .order_by(col(Classe.filiere_id), col(Classe.niveau))
        ).all()
    )


def creer(
    session: Session,
    moi: Utilisateur,
    ec_id: int,
    *,
    titre: str,
    ouverture: datetime,
    duree_min: int,
    classes: list[int],
    questions: list[tuple[int, float | None]],
    tentatives: int = 1,
    melange: bool = True,
    tirage_n: int | None = None,
) -> Evaluation:
    permises = {c.id for c in classes_enseignees(session, moi, ec_id)}
    if not titre.strip():
        raise ErreurSeance("evaluation_invalide", "Donnez un titre au CC.")
    if ouverture <= horloge.maintenant():
        raise ErreurSeance("evaluation_invalide", "L'ouverture doit être dans le futur.")
    if not classes or not set(classes) <= permises:
        raise ErreurSeance("evaluation_invalide", "Choisissez des classes de vos séances.")
    ids = [q for q, _ in questions]
    if not ids or len(set(ids)) != len(ids):
        raise ErreurSeance("evaluation_invalide", "Choisissez des questions, chacune une fois.")
    banque = {
        q.id: q
        for q in session.exec(
            select(Question).where(col(Question.id).in_(ids), Question.ec_id == ec_id)
        ).all()
    }
    if len(banque) != len(ids):
        raise ErreurSeance("evaluation_invalide", "Une question n'est pas dans la banque de l'EC.")
    if tirage_n is not None and not 1 <= tirage_n <= len(ids):
        raise ErreurSeance("evaluation_invalide", "Le tirage dépasse le nombre de questions.")
    e = Evaluation(
        ec_id=ec_id,
        titre=titre.strip(),
        ouverture=ouverture,
        duree_min=duree_min,
        tentatives=tentatives,
        melange=melange,
        tirage_n=tirage_n,
        cree_par=moi.id,
    )
    session.add(e)
    session.flush()
    for c in sorted(set(classes)):
        session.add(EvaluationClasse(evaluation_id=e.id, classe_id=c))
    for ordre, (qid, points) in enumerate(questions):
        pts = banque[qid].bareme if points is None else points
        session.add(
            EvaluationQuestion(evaluation_id=e.id, question_id=qid, ordre=ordre, points=pts)
        )
    session.commit()
    session.refresh(e)
    return e


def sienne(session: Session, moi: Utilisateur, evaluation_id: int) -> Evaluation:
    e = session.get(Evaluation, evaluation_id)
    if e is None or e.cree_par != moi.id:
        raise ErreurSeance("evaluation_introuvable", "CC introuvable.")
    return e


def publier(session: Session, moi: Utilisateur, evaluation_id: int) -> Evaluation:
    e = sienne(session, moi, evaluation_id)
    if e.statut != "brouillon":
        raise ErreurSeance("conflit_deja_publie", "Ce CC est déjà publié.")
    if e.ouverture <= horloge.maintenant():
        raise ErreurSeance("evaluation_invalide", "L'ouverture est passée : recréez le CC.")
    e.statut = "publiee"
    session.add(e)
    journaliser(session, moi.id, "publier", "evaluation", e.id, apres={"statut": "publiee"})
    session.commit()
    session.refresh(e)
    return e


def de_l_enseignant(session: Session, moi: Utilisateur, ec_id: int) -> list[Evaluation]:
    enseigne(session, moi, ec_id)
    return list(
        session.exec(
            select(Evaluation)
            .where(Evaluation.ec_id == ec_id, Evaluation.cree_par == moi.id)
            .order_by(col(Evaluation.ouverture).desc())
        ).all()
    )


def de_l_etudiant(session: Session, moi: Utilisateur) -> list[tuple[Evaluation, EC]]:
    """CC publiés pour la classe de l'étudiant (filière + niveau, année en cours)."""
    if moi.filiere_id is None or moi.inscription_statut in ("en_attente", "refuse"):
        return []
    return list(
        session.exec(
            select(Evaluation, EC)
            .join(EC, col(EC.id) == Evaluation.ec_id)
            .join(EvaluationClasse, col(EvaluationClasse.evaluation_id) == Evaluation.id)
            .join(Classe, col(Classe.id) == EvaluationClasse.classe_id)
            .where(
                Evaluation.statut == "publiee",
                Classe.filiere_id == moi.filiere_id,
                Classe.niveau == moi.niveau,
                Classe.annee_academique == get_settings().annee_academique,
            )
            .order_by(col(Evaluation.ouverture))
        ).all()
    )


def libelles_classes(session: Session, evaluation_id: int) -> list[str]:
    lignes = session.exec(
        select(Filiere, Classe)
        .join(Classe, col(Classe.filiere_id) == Filiere.id)
        .join(EvaluationClasse, col(EvaluationClasse.classe_id) == Classe.id)
        .where(EvaluationClasse.evaluation_id == evaluation_id)
    ).all()
    return [libelle(f, c) for f, c in lignes]


def libelle(f: Filiere, c: Classe) -> str:
    return f"{f.sigle or f.nom} {c.niveau}"
