"""Correction d'un CC par l'enseignant qui l'a créé (SPEC F7, F8).

- Les types fermés sont notés automatiquement à la remise (services/passage) ; l'enseignant
  note les questions rédigées et peut corriger n'importe quelle note (barème de la question).
- Toute note posée ou modifiée par l'enseignant est inscrite au journal d'audit (CLAUDE.md).
- Les résultats ne sont publiés qu'une fois le créneau fermé et toutes les copies notées.
"""

import json

from sqlmodel import Session, col, select

from app.core import horloge
from app.models import (
    Choix,
    Classe,
    Evaluation,
    EvaluationClasse,
    EvaluationQuestion,
    Question,
    Reponse,
    Tentative,
    Utilisateur,
)
from app.services import evaluations, passage
from app.services.audit import journaliser
from app.services.deroulement import etudiants_des_classes
from app.services.seances import ErreurSeance


def _cloturer(session: Session, e: Evaluation) -> list[Tentative]:
    """Les tentatives du CC, après remise d'office de celles dont le créneau est passé."""
    ts = list(
        session.exec(
            select(Tentative).where(Tentative.evaluation_id == e.id).order_by(col(Tentative.id))
        ).all()
    )
    for t in ts:
        passage.cloturer_si_expiree(session, t, e)
    return ts


def _a_corriger(session: Session, tentative_ids: list[int]) -> dict[int, int]:
    """Nombre de réponses sans note (rédigées en attente) par tentative."""
    lignes = session.exec(
        select(Reponse.tentative_id).where(
            col(Reponse.tentative_id).in_(tentative_ids), col(Reponse.points).is_(None)
        )
    ).all()
    compte: dict[int, int] = {}
    for tid in lignes:
        compte[tid] = compte.get(tid, 0) + 1
    return compte


def total_points(session: Session, e: Evaluation) -> float:
    return sum(
        x.points
        for x in session.exec(
            select(EvaluationQuestion).where(EvaluationQuestion.evaluation_id == e.id)
        )
    )


def tableau(session: Session, moi: Utilisateur, evaluation_id: int) -> dict:
    """Le CC, ses copies (étudiant, état, note, réponses à corriger, sorties) et les attendus."""
    e = evaluations.sienne(session, moi, evaluation_id)
    ts = _cloturer(session, e)
    classes = session.exec(
        select(Classe)
        .join(EvaluationClasse, col(EvaluationClasse.classe_id) == Classe.id)
        .where(EvaluationClasse.evaluation_id == e.id)
    ).all()
    inscrits = etudiants_des_classes(session, list(classes))
    noms = {u.id: u for u in inscrits}
    for t in ts:  # un étudiant changé de classe depuis garde sa copie
        if t.etudiant_id not in noms:
            noms[t.etudiant_id] = session.get(Utilisateur, t.etudiant_id)
    a_corriger = _a_corriger(session, [t.id for t in ts if t.id is not None])
    return {
        "evaluation": e,
        "total": total_points(session, e),
        "inscrits": len(inscrits),
        "sans_copie": sorted(
            (u for u in inscrits if all(t.etudiant_id != u.id for t in ts)),
            key=lambda u: (u.nom, u.prenom),
        ),
        "copies": [
            {
                "tentative": t,
                "etudiant": noms[t.etudiant_id],
                "a_corriger": a_corriger.get(t.id, 0),
            }
            for t in sorted(ts, key=lambda t: (noms[t.etudiant_id].nom, t.id))
        ],
    }


def _sa_tentative(session: Session, moi: Utilisateur, tentative_id: int):
    t = session.get(Tentative, tentative_id)
    if t is None:
        raise ErreurSeance("tentative_introuvable", "Copie introuvable.")
    e = evaluations.sienne(session, moi, t.evaluation_id)  # 404 si le CC n'est pas le sien
    passage.cloturer_si_expiree(session, t, e)
    return t, e


def detail(session: Session, moi: Utilisateur, tentative_id: int) -> dict:
    """Une copie : chaque question avec la réponse de l'étudiant, le corrigé et les points."""
    t, e = _sa_tentative(session, moi, tentative_id)
    ordre = json.loads(t.ordre_json)
    ids = [o["q"] for o in ordre]
    questions = {q.id: q for q in session.exec(select(Question).where(col(Question.id).in_(ids)))}
    choix = {c.id: c for c in session.exec(select(Choix).where(col(Choix.question_id).in_(ids)))}
    points = {
        x.question_id: x.points
        for x in session.exec(
            select(EvaluationQuestion).where(EvaluationQuestion.evaluation_id == e.id)
        )
    }
    reponses = {
        r.question_id: r for r in session.exec(select(Reponse).where(Reponse.tentative_id == t.id))
    }
    sortie = []
    for o in ordre:
        q, r = questions[o["q"]], reponses.get(o["q"])
        sortie.append(
            {
                "id": q.id,
                "type": q.type,
                "enonce": q.enonce,
                "max": points[q.id],
                "choix": [
                    {"id": c, "texte": choix[c].texte, "correct": choix[c].correct} for c in o["c"]
                ],
                "attendus": json.loads(q.attendus_json or "[]"),
                "tolerance": q.tolerance,
                "reponse": json.loads(r.valeur_json) if r else None,
                # sans réponse : 0 d'office, rien à corriger
                "points": (r.points if r else 0.0),
                "valide_par_enseignant": bool(r and r.valide_par),
            }
        )
    return {"tentative": t, "evaluation": e, "questions": sortie, "etudiant": t.etudiant_id}


def noter(
    session: Session, moi: Utilisateur, tentative_id: int, question_id: int, points: float
) -> Tentative:
    """Pose ou corrige la note d'une réponse ; la note de la copie est recalculée."""
    t, e = _sa_tentative(session, moi, tentative_id)
    if t.statut != "rendue":
        raise ErreurSeance("conflit_copie_en_cours", "L'étudiant compose encore.")
    if e.publie_resultats:
        raise ErreurSeance("conflit_resultats_publies", "Les résultats sont publiés.")
    if all(o["q"] != question_id for o in json.loads(t.ordre_json)):
        raise ErreurSeance("question_introuvable", "Cette question n'est pas dans la copie.")
    maxi = session.exec(
        select(EvaluationQuestion.points).where(
            EvaluationQuestion.evaluation_id == e.id,
            EvaluationQuestion.question_id == question_id,
        )
    ).one()
    if not 0 <= points <= maxi:
        raise ErreurSeance("note_invalide", f"La note doit être entre 0 et {maxi:g}.")
    r = session.exec(
        select(Reponse).where(Reponse.tentative_id == t.id, Reponse.question_id == question_id)
    ).first()
    if r is None:  # pas de réponse : l'enseignant peut quand même accorder des points
        r = Reponse(tentative_id=t.id, question_id=question_id, valeur_json="null")
    avant = r.points
    r.points = round(points, 2)
    r.valide_par = moi.id
    session.add(r)
    session.flush()
    t.note = round(
        sum(
            x.points or 0.0
            for x in session.exec(select(Reponse).where(Reponse.tentative_id == t.id))
        ),
        2,
    )
    session.add(t)
    journaliser(
        session,
        moi.id,
        "noter",
        "reponse",
        r.id,
        avant={"points": avant},
        apres={"points": r.points, "tentative": t.id, "question": question_id},
    )
    session.commit()
    session.refresh(t)
    return t


def publier_resultats(session: Session, moi: Utilisateur, evaluation_id: int) -> Evaluation:
    e = evaluations.sienne(session, moi, evaluation_id)
    if e.publie_resultats:
        raise ErreurSeance("conflit_resultats_publies", "Les résultats sont déjà publiés.")
    if horloge.maintenant() < evaluations.fermeture(e) + passage.GRACE:
        raise ErreurSeance("conflit_cc_en_cours", "Attendez la fermeture du CC.")
    ts = _cloturer(session, e)
    if sum(_a_corriger(session, [t.id for t in ts if t.id is not None]).values()):
        raise ErreurSeance("conflit_copies_a_corriger", "Des réponses rédigées restent à noter.")
    e.publie_resultats = True
    session.add(e)
    journaliser(session, moi.id, "publier_resultats", "evaluation", e.id, apres={"copies": len(ts)})
    session.commit()
    session.refresh(e)
    return e


def notes_publiees(session: Session, etu: Utilisateur, e: Evaluation) -> list[float]:
    """Notes des copies remises de l'étudiant, une fois les résultats publiés."""
    if not e.publie_resultats:
        return []
    return [
        t.note or 0.0
        for t in session.exec(
            select(Tentative)
            .where(
                Tentative.evaluation_id == e.id,
                Tentative.etudiant_id == etu.id,
                Tentative.statut == "rendue",
            )
            .order_by(col(Tentative.id))
        )
    ]
