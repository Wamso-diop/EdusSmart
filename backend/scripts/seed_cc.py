# ruff: noqa: E501  (table de données : une question par ligne, plus lisible)
"""CC de démonstration pour l'enseignante de démo (développement uniquement).

Usage : uv run python scripts/seed_cc.py
Prérequis : scripts/seed.py lancé, et au moins une séance de l'enseignante de démo dans un EC
(de préférence ANALYSE NUMERIQUE). Crée une banque de questions et quatre CC publiés pour les
classes de ses séances : un ouvert maintenant, un d'entraînement ouvert (3 tentatives), un à
venir, un terminé. Sans effet sur un CC qui existe déjà (même titre dans l'EC). Refusé en production.
"""

import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlmodel import Session, select  # noqa: E402

from app.core import horloge  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.db import engine  # noqa: E402
from app.models import (  # noqa: E402
    Evaluation,
    EvaluationClasse,
    EvaluationQuestion,
    Question,
    Utilisateur,
)
from app.services import banque, evaluations  # noqa: E402

# (type, énoncé, barème, chapitre, choix [(texte, juste)], attendus, tolérance, négatifs)
QUESTIONS = [
    ("qcm_unique", "Quel est l'ordre de convergence de la méthode de Newton vers une racine simple ?",
     2, "Équations non linéaires", [("1 (linéaire)", False), ("2 (quadratique)", True), ("3 (cubique)", False)], [], None, False),
    ("qcm_multiple", "Parmi ces méthodes, lesquelles servent à trouver une racine de f(x) = 0 ?",
     3, "Équations non linéaires", [("Newton", True), ("Dichotomie", True), ("Simpson", False), ("Point fixe", True)], [], None, True),
    ("vrai_faux", "La méthode de dichotomie converge toujours si f est continue et change de signe sur [a, b].",
     1, "Équations non linéaires", [("Vrai", True), ("Faux", False)], [], None, False),
    ("courte_nombre", "Combien d'itérations de dichotomie faut-il au minimum pour atteindre une précision de 10⁻³ sur [0, 1] ?",
     2, "Équations non linéaires", [], ["10"], 0, False),
    ("courte_texte", "Quel nom donne-t-on à la méthode qui remplace la courbe par sa tangente ?",
     1, "Équations non linéaires", [], ["Newton", "Newton-Raphson", "méthode de Newton"], None, False),
    ("qcm_unique", "Le polynôme d'interpolation de Lagrange passant par n + 1 points distincts est de degré :",
     2, "Interpolation", [("au plus n", True), ("exactement n + 1", False), ("au plus 2n", False)], [], None, False),
    ("vrai_faux", "Augmenter le nombre de points équidistants améliore toujours l'interpolation polynomiale.",
     1, "Interpolation", [("Vrai", False), ("Faux", True)], [], None, False),
    ("courte_nombre", "Valeur approchée de ∫₀¹ x² dx par la méthode des trapèzes avec un seul intervalle ?",
     2, "Intégration numérique", [], ["0.5"], 0.001, False),
    ("redigee", "Expliquez pourquoi la méthode de Newton peut diverger, et proposez un moyen de l'éviter.",
     4, "Équations non linéaires", [], [], None, False),
]  # fmt: skip


def main() -> None:
    if get_settings().env == "prod":
        sys.exit("Refusé : pas de données de démonstration en production.")
    with Session(engine) as s:
        prof = s.exec(
            select(Utilisateur).where(Utilisateur.email == "enseignant@demo.edusmart")
        ).first()
        if prof is None:
            sys.exit("Lancez d'abord scripts/seed.py (enseignante de démonstration absente).")
        ecs = evaluations.mes_ecs(s, prof)
        ec = next((e for e in ecs if "ANALYSE" in e.intitule.upper()), ecs[0] if ecs else None)
        if ec is None:
            sys.exit("L'enseignante de démo n'a aucune séance : planifiez-en une, puis relancez.")
        classes = [c.id for c in evaluations.classes_enseignees(s, prof, ec.id)]
        if not classes:
            sys.exit(f"Aucune classe de l'année en cours dans les séances de {ec.intitule}.")

        existantes = {q.enonce: q for q in s.exec(select(Question).where(Question.ec_id == ec.id))}
        ids = []
        for type_, enonce, bareme, chapitre, choix, attendus, tol, neg in QUESTIONS:
            q = existantes.get(enonce) or banque.creer(
                s,
                prof,
                ec.id,
                banque.Donnees(
                    type=type_, enonce=enonce, bareme=bareme, chapitre=chapitre, choix=choix,
                    attendus=attendus, tolerance=tol, negatifs=neg,
                ),
            )  # fmt: skip
            ids.append(q.id)

        t0 = horloge.maintenant().replace(second=0, microsecond=0)
        demain_10h = (t0 + timedelta(days=1)).replace(hour=9, minute=0)  # 10 h à Douala (UTC+1)
        cc = [
            # (titre, ouverture, durée, questions, tentatives, tirage)
            ("CC1 Équations non linéaires", t0 - timedelta(minutes=5), 120, ids[:5] + ids[8:], 1, None),
            ("Entraînement : interpolation et intégration", t0 - timedelta(minutes=5), 240, ids[5:8] + ids[:2], 3, 4),
            ("CC2 Interpolation", demain_10h, 45, ids[5:8], 1, None),
            ("CC0 Rappels", t0 - timedelta(days=2), 30, ids[2:5], 1, None),
        ]  # fmt: skip
        titres = {e.titre for e in s.exec(select(Evaluation).where(Evaluation.ec_id == ec.id))}
        for titre, ouverture, duree, qids, tentatives, tirage in cc:
            if titre in titres:
                print(f"déjà là    {titre}")
                continue
            e = Evaluation(
                ec_id=ec.id, titre=titre, ouverture=ouverture, duree_min=duree,
                tentatives=tentatives, tirage_n=tirage, statut="publiee", cree_par=prof.id,
            )  # fmt: skip
            s.add(e)
            s.flush()
            for c in classes:
                s.add(EvaluationClasse(evaluation_id=e.id, classe_id=c))
            for ordre, qid in enumerate(qids):
                pts = s.get(Question, qid).bareme
                s.add(
                    EvaluationQuestion(evaluation_id=e.id, question_id=qid, ordre=ordre, points=pts)
                )
            s.commit()
            print(f"CC créé    {titre} ({ec.intitule})")


if __name__ == "__main__":
    main()
