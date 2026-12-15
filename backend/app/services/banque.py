"""Banque de questions d'un EC (SPEC F7). Décision du 15/12 : l'enseignant qui a au moins une
séance (non annulée) dans l'EC gère ses questions et ses CC."""

import json
from dataclasses import dataclass, field

from sqlmodel import Session, col, select

from app.models import EC, Choix, EvaluationQuestion, Question, Seance, Utilisateur
from app.services.correction import TYPES, nombre
from app.services.seances import ErreurSeance


@dataclass
class Donnees:
    type: str
    enonce: str
    bareme: float = 1.0
    chapitre: str | None = None
    difficulte: int = 2
    tolerance: float | None = None
    negatifs: bool = False
    choix: list[tuple[str, bool]] = field(default_factory=list)
    attendus: list[str] = field(default_factory=list)


def enseigne(session: Session, moi: Utilisateur, ec_id: int) -> EC:
    """L'EC, si l'utilisateur y a une séance ; sinon 404 (on ne révèle pas les autres EC)."""
    ec = session.get(EC, ec_id)
    seance = session.exec(
        select(Seance.id).where(
            Seance.ec_id == ec_id, Seance.enseignant_id == moi.id, Seance.statut != "annulee"
        )
    ).first()
    if ec is None or seance is None:
        raise ErreurSeance("ec_introuvable", "EC introuvable dans vos enseignements.")
    return ec


def _verifier(d: Donnees) -> None:
    if d.type not in TYPES:
        raise ErreurSeance("question_invalide", "Type de question inconnu.")
    if not d.enonce.strip():
        raise ErreurSeance("question_invalide", "Écrivez l'énoncé.")
    justes = sum(c for _, c in d.choix)
    if any(not t.strip() for t, _ in d.choix):
        raise ErreurSeance("question_invalide", "Une proposition est vide.")
    if d.type in ("qcm_unique", "qcm_multiple") and len(d.choix) < 2:
        raise ErreurSeance("question_invalide", "Proposez au moins deux réponses.")
    if d.type == "vrai_faux" and len(d.choix) != 2:
        raise ErreurSeance("question_invalide", "Un vrai/faux a exactement deux propositions.")
    if d.type in ("qcm_unique", "vrai_faux") and justes != 1:
        raise ErreurSeance("question_invalide", "Cochez une seule bonne réponse.")
    if d.type == "qcm_multiple" and justes < 1:
        raise ErreurSeance("question_invalide", "Cochez au moins une bonne réponse.")
    attendus = [a for a in d.attendus if a.strip()]
    if d.type in ("courte_texte", "courte_nombre") and not attendus:
        raise ErreurSeance("question_invalide", "Indiquez au moins une réponse attendue.")
    if d.type == "courte_nombre" and any(nombre(a) is None for a in attendus):
        raise ErreurSeance("question_invalide", "Les réponses attendues doivent être des nombres.")


def creer(session: Session, moi: Utilisateur, ec_id: int, d: Donnees) -> Question:
    enseigne(session, moi, ec_id)
    _verifier(d)
    avec_choix = d.type in ("qcm_unique", "qcm_multiple", "vrai_faux")
    courte = d.type in ("courte_texte", "courte_nombre")
    q = Question(
        ec_id=ec_id,
        chapitre=(d.chapitre or "").strip() or None,
        difficulte=d.difficulte,
        type=d.type,
        enonce=d.enonce.strip(),
        bareme=d.bareme,
        tolerance=d.tolerance if d.type == "courte_nombre" else None,
        negatifs=d.negatifs and d.type == "qcm_multiple",
        attendus_json=json.dumps([a.strip() for a in d.attendus if a.strip()]) if courte else None,
        auteur_id=moi.id,
    )
    session.add(q)
    session.flush()
    for texte, correct in d.choix if avec_choix else []:
        session.add(Choix(question_id=q.id, texte=texte.strip(), correct=correct))
    session.commit()
    session.refresh(q)
    return q


def lister(session: Session, moi: Utilisateur, ec_id: int) -> list[tuple[Question, list[Choix]]]:
    enseigne(session, moi, ec_id)
    questions = session.exec(
        select(Question).where(Question.ec_id == ec_id).order_by(col(Question.id).desc())
    ).all()
    choix = session.exec(
        select(Choix)
        .where(col(Choix.question_id).in_([q.id for q in questions]))
        .order_by(col(Choix.id))
    ).all()
    return [(q, [c for c in choix if c.question_id == q.id]) for q in questions]


def supprimer(session: Session, moi: Utilisateur, question_id: int) -> None:
    q = session.get(Question, question_id)
    if q is None:
        raise ErreurSeance("question_introuvable", "Question introuvable.")
    enseigne(session, moi, q.ec_id)
    if session.exec(
        select(EvaluationQuestion).where(EvaluationQuestion.question_id == question_id)
    ).first():
        raise ErreurSeance("conflit_question_utilisee", "Cette question sert déjà dans un CC.")
    for c in session.exec(select(Choix).where(Choix.question_id == question_id)).all():
        session.delete(c)
    session.delete(q)
    session.commit()
