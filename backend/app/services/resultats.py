"""Résultats d'un CC (SPEC F8).

- Note retenue d'un étudiant : la meilleure de ses copies remises (décision du 15/12/2026).
- Les statistiques (moyenne, médiane, position, répartition) portent sur les notes retenues.
- L'étudiant ne voit rien avant la publication des résultats par l'enseignant.
"""

import json
import statistics

from sqlmodel import Session, col, select

from app.models import (
    EC,
    Choix,
    Evaluation,
    EvaluationQuestion,
    Question,
    Reponse,
    Tentative,
    Utilisateur,
)
from app.services import copies, evaluations
from app.services.seances import ErreurSeance

TRANCHES = 10  # histogramme : 10 tranches égales de 0 au total du CC


def meilleures(session: Session, e: Evaluation) -> dict[int, Tentative]:
    """Meilleure copie remise de chaque étudiant (à note égale, la première)."""
    retenues: dict[int, Tentative] = {}
    for t in session.exec(
        select(Tentative)
        .where(Tentative.evaluation_id == e.id, Tentative.statut == "rendue")
        .order_by(col(Tentative.id))
    ):
        actuelle = retenues.get(t.etudiant_id)
        if actuelle is None or (t.note or 0) > (actuelle.note or 0):
            retenues[t.etudiant_id] = t
    return retenues


def _repartition(notes: list[float], maxi: float) -> list[int]:
    effectifs = [0] * TRANCHES
    for n in notes:
        effectifs[min(TRANCHES - 1, int(n / maxi * TRANCHES)) if maxi else 0] += 1
    return effectifs


def statistiques(session: Session, e: Evaluation) -> dict:
    retenues = meilleures(session, e)
    notes = [t.note or 0.0 for t in retenues.values()]
    maxi = copies.total_points(session, e)
    # Réussite par question : points obtenus / points possibles, sur les copies retenues.
    lignes = session.exec(
        select(EvaluationQuestion, Question)
        .join(Question, col(Question.id) == EvaluationQuestion.question_id)
        .where(EvaluationQuestion.evaluation_id == e.id)
        .order_by(col(EvaluationQuestion.ordre))
    ).all()
    reponses = session.exec(
        select(Reponse).where(col(Reponse.tentative_id).in_([t.id for t in retenues.values()]))
    ).all()
    par_question = []
    for eq, q in lignes:
        # tirage au sort : seules les copies où la question figure comptent
        vues = [
            t for t in retenues.values() if any(o["q"] == q.id for o in json.loads(t.ordre_json))
        ]
        obtenus = sum(
            r.points or 0.0
            for r in reponses
            if r.question_id == q.id and r.tentative_id in {t.id for t in vues}
        )
        par_question.append(
            {
                "id": q.id,
                "enonce": q.enonce,
                "type": q.type,
                "chapitre": q.chapitre,
                "max": eq.points,
                "copies": len(vues),
                "reussite": round(obtenus / (eq.points * len(vues)), 3) if vues else None,
            }
        )
    return {
        "effectif": len(notes),
        "total": maxi,
        "moyenne": round(statistics.fmean(notes), 2) if notes else None,
        "mediane": round(statistics.median(notes), 2) if notes else None,
        "meilleure": max(notes) if notes else None,
        "plus_basse": min(notes) if notes else None,
        "repartition": _repartition(notes, maxi),
        "questions": par_question,
    }


def publies(session: Session, etu: Utilisateur) -> list[tuple[Evaluation, EC, Tentative | None]]:
    """CC de la classe de l'étudiant dont les résultats sont publiés, avec sa copie retenue."""
    return [
        (e, ec, meilleures(session, e).get(etu.id))
        for e, ec in evaluations.de_l_etudiant(session, etu)
        if e.publie_resultats
    ]


def detail(session: Session, etu: Utilisateur, evaluation_id: int) -> dict:
    """Résultat d'un CC pour l'étudiant : note retenue, position, corrigé de sa meilleure copie."""
    trouve = next((x for x in publies(session, etu) if x[0].id == evaluation_id), None)
    if trouve is None:
        raise ErreurSeance("resultat_introuvable", "Résultat introuvable ou pas encore publié.")
    e, ec, t = trouve
    stats = statistiques(session, e)
    sortie = {"evaluation": e, "ec": ec, "stats": stats, "copie": t, "questions": []}
    if t is None:
        return sortie  # pas de copie remise : la note n'existe pas, la classe reste visible
    autres = [x.note or 0.0 for x in meilleures(session, e).values()]
    sortie["rang"] = 1 + sum(n > (t.note or 0.0) for n in autres)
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
    for o in ordre:
        q, r = questions[o["q"]], reponses.get(o["q"])
        sortie["questions"].append(
            {
                "id": q.id,
                "type": q.type,
                "enonce": q.enonce,
                "chapitre": q.chapitre,
                "max": points[q.id],
                "points": (r.points or 0.0) if r else 0.0,
                "reponse": json.loads(r.valeur_json) if r else None,
                "choix": [
                    {"id": c, "texte": choix[c].texte, "correct": choix[c].correct} for c in o["c"]
                ],
                "attendus": json.loads(q.attendus_json or "[]"),
                "tolerance": q.tolerance,
            }
        )
    return sortie
