"""Passage d'un CC par l'étudiant (SPEC F7) : tentative, sauvegarde de chaque réponse, remise.

- Le minuteur est côté serveur : on compose jusqu'à la fermeture du créneau commun
  (ouverture + durée, décision du 15/12) ; au-delà, la tentative est remise d'office.
- Une tentative en cours est reprise telle quelle après une coupure (même ordre, mêmes réponses).
- Tirage et mélange sont faits une fois, au début de la tentative, et gardés dans ordre_json.
- La note calculée à la remise n'est pas montrée à l'étudiant tant que l'enseignant n'a pas
  publié les résultats (SPEC F8) ; les questions rédigées attendent la note de l'enseignant.
"""

import json
import random
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.core import horloge
from app.models import (
    Choix,
    Evaluation,
    EvaluationQuestion,
    Question,
    Reponse,
    Tentative,
    Utilisateur,
)
from app.services import evaluations
from app.services.audit import journaliser
from app.services.correction import noter
from app.services.seances import ErreurSeance

# Réponse partie juste avant la fermeture : le réseau peut la retarder de quelques secondes.
GRACE = timedelta(seconds=30)
MAX_COURTE = 200
MAX_REDIGEE = 10_000


def _cc(session: Session, etu: Utilisateur, evaluation_id: int) -> Evaluation:
    """Le CC s'il est publié pour la classe de l'étudiant ; sinon 404 (on ne révèle rien)."""
    for e, _ in evaluations.de_l_etudiant(session, etu):
        if e.id == evaluation_id:
            return e
    raise ErreurSeance("evaluation_introuvable", "CC introuvable.")


def _tentatives(session: Session, etu: Utilisateur, evaluation_id: int) -> list[Tentative]:
    return list(
        session.exec(
            select(Tentative)
            .where(Tentative.evaluation_id == evaluation_id, Tentative.etudiant_id == etu.id)
            .order_by(col(Tentative.id))
        ).all()
    )


def commencer(session: Session, etu: Utilisateur, evaluation_id: int) -> Tentative:
    """Reprend la tentative en cours, sinon en ouvre une nouvelle si le créneau et le nombre
    de tentatives le permettent."""
    e = _cc(session, etu, evaluation_id)
    for t in _tentatives(session, etu, e.id):
        cloturer_si_expiree(session, t, e)
    deja = _tentatives(session, etu, e.id)
    en_cours = next((t for t in deja if t.statut == "en_cours"), None)
    if en_cours:
        return en_cours
    t0 = horloge.maintenant()
    if t0 < e.ouverture:
        raise ErreurSeance("conflit_cc_pas_ouvert", "Ce CC n'est pas encore ouvert.")
    if t0 >= evaluations.fermeture(e):
        raise ErreurSeance("conflit_cc_ferme", "Ce CC est fermé.")
    if len(deja) >= e.tentatives:
        raise ErreurSeance("conflit_plus_de_tentative", "Vous avez utilisé toutes vos tentatives.")

    lignes = session.exec(
        select(EvaluationQuestion)
        .where(EvaluationQuestion.evaluation_id == e.id)
        .order_by(col(EvaluationQuestion.ordre))
    ).all()
    ids = [x.question_id for x in lignes]
    hasard = random.SystemRandom()
    if e.tirage_n and e.tirage_n < len(ids):
        garde = set(hasard.sample(ids, e.tirage_n))
        ids = [i for i in ids if i in garde]
    if e.melange:
        hasard.shuffle(ids)
    choix = session.exec(
        select(Choix).where(col(Choix.question_id).in_(ids)).order_by(col(Choix.id))
    ).all()
    ordre = []
    for qid in ids:
        c = [x.id for x in choix if x.question_id == qid]
        if e.melange:
            hasard.shuffle(c)
        ordre.append({"q": qid, "c": c})
    t = Tentative(evaluation_id=e.id, etudiant_id=etu.id, ordre_json=json.dumps(ordre))
    session.add(t)
    try:
        session.commit()
    except IntegrityError:  # une autre requête vient d'ouvrir la copie : on reprend la sienne
        session.rollback()
        return next(x for x in _tentatives(session, etu, e.id) if x.statut == "en_cours")
    session.refresh(t)
    return t


def sienne(session: Session, etu: Utilisateur, tentative_id: int) -> tuple[Tentative, Evaluation]:
    t = session.get(Tentative, tentative_id)
    if t is None or t.etudiant_id != etu.id:
        raise ErreurSeance("tentative_introuvable", "Copie introuvable.")
    e = session.get(Evaluation, t.evaluation_id)
    assert e is not None
    cloturer_si_expiree(session, t, e)
    return t, e


def copie(session: Session, etu: Utilisateur, tentative_id: int) -> dict:
    """La copie telle que l'étudiant la voit : questions dans son ordre, sans les bonnes
    réponses, avec ce qu'il a déjà répondu."""
    t, e = sienne(session, etu, tentative_id)
    ordre = json.loads(t.ordre_json)
    ids = [o["q"] for o in ordre]
    questions = {q.id: q for q in session.exec(select(Question).where(col(Question.id).in_(ids)))}
    points = {
        x.question_id: x.points
        for x in session.exec(
            select(EvaluationQuestion).where(EvaluationQuestion.evaluation_id == e.id)
        )
    }
    textes = {
        c.id: c.texte for c in session.exec(select(Choix).where(col(Choix.question_id).in_(ids)))
    }
    reponses = {
        r.question_id: json.loads(r.valeur_json)
        for r in session.exec(select(Reponse).where(Reponse.tentative_id == t.id))
    }
    return {
        "tentative": t,
        "evaluation": e,
        "fermeture": evaluations.fermeture(e),
        "questions": [
            {
                "id": o["q"],
                "type": questions[o["q"]].type,
                "enonce": questions[o["q"]].enonce,
                "points": points[o["q"]],
                "choix": [{"id": c, "texte": textes[c]} for c in o["c"]],
                "reponse": reponses.get(o["q"]),
            }
            for o in ordre
        ],
    }


def _valider(q: Question, choix: list[int], valeur: object) -> None:
    def entier(v: object) -> bool:
        return isinstance(v, int) and not isinstance(v, bool) and v in choix

    if q.type in ("qcm_unique", "vrai_faux"):
        ok = entier(valeur)
    elif q.type == "qcm_multiple":
        ok = (
            isinstance(valeur, list)
            and all(entier(v) for v in valeur)
            and len(set(valeur)) == len(valeur)
        )
    elif q.type == "redigee":
        ok = isinstance(valeur, str) and len(valeur) <= MAX_REDIGEE
    else:
        ok = isinstance(valeur, str) and len(valeur) <= MAX_COURTE
    if not ok:
        raise ErreurSeance("reponse_invalide", "Réponse invalide pour cette question.")


def repondre(
    session: Session, etu: Utilisateur, tentative_id: int, question_id: int, valeur: object
) -> Reponse | None:
    """Enregistre (ou remplace) la réponse ; valeur None l'efface."""
    t, _ = sienne(session, etu, tentative_id)
    if t.statut != "en_cours":
        raise ErreurSeance("conflit_copie_remise", "Votre copie est déjà remise.")
    ligne = next((o for o in json.loads(t.ordre_json) if o["q"] == question_id), None)
    if ligne is None:
        raise ErreurSeance("question_introuvable", "Cette question n'est pas dans votre copie.")
    existante = session.exec(
        select(Reponse).where(Reponse.tentative_id == t.id, Reponse.question_id == question_id)
    ).first()
    if valeur is None:
        if existante:
            session.delete(existante)
            session.commit()
        return None
    q = session.get(Question, question_id)
    assert q is not None
    _valider(q, ligne["c"], valeur)
    r = existante or Reponse(tentative_id=t.id, question_id=question_id, valeur_json="null")
    r.valeur_json = json.dumps(valeur, ensure_ascii=False)
    r.enregistree_le = horloge.maintenant()
    session.add(r)
    session.commit()
    session.refresh(r)
    return r


def _corriger(session: Session, t: Tentative, e: Evaluation) -> float:
    points = {
        x.question_id: x.points
        for x in session.exec(
            select(EvaluationQuestion).where(EvaluationQuestion.evaluation_id == e.id)
        )
    }
    total = 0.0
    for r in session.exec(select(Reponse).where(Reponse.tentative_id == t.id)).all():
        q = session.get(Question, r.question_id)
        assert q is not None
        bonnes = session.exec(
            select(Choix.id).where(Choix.question_id == q.id, col(Choix.correct))
        ).all()
        r.points = noter(
            q.type,
            json.loads(r.valeur_json),
            bareme=points[q.id],
            bonnes=[b for b in bonnes if b is not None],
            attendus=json.loads(q.attendus_json or "[]"),
            tolerance=q.tolerance,
            negatifs=q.negatifs,
        )
        session.add(r)
        total += r.points or 0.0
    return round(total, 2)


def _rendre(session: Session, t: Tentative, e: Evaluation, acteur_id: int | None) -> Tentative:
    t.fin = min(horloge.maintenant(), evaluations.fermeture(e) + GRACE)
    t.statut = "rendue"
    t.note = _corriger(session, t, e)  # partie automatique ; les rédigées viennent ensuite
    session.add(t)
    journaliser(
        session,
        acteur_id,
        "remettre" if acteur_id else "remise_automatique",
        "tentative",
        t.id,
        apres={"note_auto": t.note},
    )
    session.commit()
    session.refresh(t)
    return t


def rendre(session: Session, etu: Utilisateur, tentative_id: int) -> Tentative:
    t, e = sienne(session, etu, tentative_id)
    if t.statut != "en_cours":
        raise ErreurSeance("conflit_copie_remise", "Votre copie est déjà remise.")
    return _rendre(session, t, e, etu.id)


def cloturer_si_expiree(session: Session, t: Tentative, e: Evaluation) -> None:
    # shortcut: clôture paresseuse (à la prochaine lecture) ; un job planifié la fera pour
    # les copies jamais rouvertes quand l'enseignant aura l'écran de correction (étape suivante).
    if t.statut == "en_cours" and horloge.maintenant() >= evaluations.fermeture(e) + GRACE:
        _rendre(session, t, e, None)


def signaler_sortie(session: Session, etu: Utilisateur, tentative_id: int) -> None:
    """L'étudiant a quitté la page ou l'application pendant le CC (anti-triche, SPEC F7)."""
    t, _ = sienne(session, etu, tentative_id)
    if t.statut == "en_cours":
        t.nb_sorties_onglet += 1
        session.add(t)
        session.commit()


def etat(session: Session, etu: Utilisateur, e: Evaluation) -> dict:
    """Pour la liste de l'étudiant : tentative en cours, copies remises."""
    ts = _tentatives(session, etu, e.id)
    for t in ts:
        cloturer_si_expiree(session, t, e)
    return {
        "tentative_en_cours": next((t.id for t in ts if t.statut == "en_cours"), None),
        "remises": sum(t.statut == "rendue" for t in ts),
        "tentatives": e.tentatives,
    }
