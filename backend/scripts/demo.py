# ruff: noqa: E501  (données de démonstration : une entrée par ligne, plus lisible)
"""Données de démonstration complètes, en une commande (développement uniquement).

Usage : uv run python scripts/demo.py
Sur une base neuve (après « alembic upgrade head ») : comptes de démonstration, grilles GIT et
tronc commun publiées, séances de la semaine (dont deux cours en ligne qui commencent dans deux
minutes), CC de l'enseignante de GL 3 et un CC du tronc commun. Tout passe par les vraies routes
de l'API (validations, permissions, journal d'audit). Relançable : ce qui existe déjà est gardé.
Refusé en production.
"""

import logging
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import seed  # noqa: E402
import seed_cc  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.db import engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import EC, Evaluation, Filiere, Seance, Utilisateur  # noqa: E402

# Démo publique : mot de passe hors du dépôt (variable Render). Le défaut ne sert qu'en local et en e2e.
MDP = os.environ.get("DEMO_MOT_DE_PASSE") or "pluie-de-mangues-a-bonamoussadi"
DOUALA = ZoneInfo("Africa/Douala")
REFERENTIEL = Path(__file__).resolve().parents[2] / "docs" / "referentiel"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def appel(reponse, *attendus: int):
    if reponse.status_code not in (attendus or (200, 201)):
        sys.exit(f"{reponse.request.method} {reponse.request.url.path} : {reponse.text}")
    return reponse.json() if reponse.content else None


def main() -> None:
    if get_settings().env == "prod":
        sys.exit("Refusé : pas de données de démonstration en production.")

    print("— Comptes")
    sys.argv = ["seed.py", "--mot-de-passe", MDP]
    seed.main()

    logging.disable(logging.INFO)  # pas le journal de chaque requête dans la console
    api = TestClient(create_app())  # sans « with » : ni planificateur ni tâches de fond

    def jeton(identifiant: str) -> dict:
        corps = {"identifiant": identifiant, "mot_de_passe": MDP}
        return {
            "Authorization": "Bearer "
            + appel(api.post("/auth/connexion", json=corps))["jeton_acces"]
        }

    scolarite, admin = jeton("scolarite@demo.edusmart"), jeton("admin@demo.edusmart")

    print("— Grilles des enseignements")
    for fichier in ("grille-demo-git.xlsx", "grille-demo-tc.xlsx"):
        with open(REFERENTIEL / fichier, "rb") as f:
            rapport = appel(
                api.post("/grille/lire", headers=scolarite, files={"fichier": (fichier, f, XLSX)})
            )
        if rapport["valide"]:
            bilan = appel(
                api.post("/grille/publier", headers=scolarite, json={"lignes": rapport["lignes"]})
            )
            print(f"{fichier} : {bilan['ue']} UE, {bilan['ec']} EC publiés")
        else:
            print(f"{fichier} : déjà publiée")

    with Session(engine) as s:
        ec = {e.code: e.id for e in s.exec(select(EC)).all()}
        prof = {
            u.email: u.id
            for u in s.exec(select(Utilisateur).where(Utilisateur.email.like("enseignant%"))).all()
        }  # type: ignore[attr-defined]
        gl = s.exec(select(Filiere).where(Filiere.sigle == "GL")).one().id
        tc = s.exec(select(Filiere).where(Filiere.nom == "Tronc commun")).one().id
        deja = s.exec(
            select(Seance).where(Seance.debut_prevu >= datetime.now(DOUALA) - timedelta(hours=12))
        ).first()

    print("— Séances")
    if deja:
        print("déjà planifiées")
    else:
        t0 = datetime.now(DOUALA).replace(second=0, microsecond=0) + timedelta(minutes=2)

        def jour(j: int, h: int, m: int = 0) -> datetime:
            return (t0 + timedelta(days=j)).replace(hour=h, minute=m)

        clarisse, herve = prof["enseignant@demo.edusmart"], prof["enseignant2@demo.edusmart"]
        seances = [
            # (code EC, type, enseignant, (filière, niveau), début, fin, mode, salle)
            ("EPD-GIT-3011", "CM", clarisse, (gl, 3), t0, t0 + timedelta(hours=2), "en_ligne", None),
            ("EPD-TCO-3011", "TD", clarisse, (gl, 3), jour(1, 8), jour(1, 10), "salle", "B12"),
            ("EPD-TCO-3113", "CM", clarisse, (gl, 3), jour(2, 10), jour(2, 12), "en_ligne", None),
            ("EPD-TCO-1011", "CM", herve, (tc, 1), t0, t0 + timedelta(hours=2), "en_ligne", None),
            ("EPD-TCO-1012", "TD", herve, (tc, 1), jour(1, 10, 30), jour(1, 12, 30), "salle", "Amphi 500"),
            ("EPD-TCO-2031", "CM", herve, (tc, 2), jour(1, 14), jour(1, 16), "en_ligne", None),
        ]  # fmt: skip
        for code, type_, ens, (filiere, niveau), debut, fin, mode, salle in seances:
            corps = {
                "ec_id": ec[code], "type": type_, "enseignant_id": ens,
                "classes": [{"filiere_id": filiere, "niveau": niveau}],
                "debut": debut.isoformat(), "fin": fin.isoformat(), "mode": mode, "salle": salle,
            }  # fmt: skip
            s_ = appel(api.post("/seances", headers=admin, json=corps))
            print(f"{s_['ec_intitule']}, {debut:%d/%m %H h %M}, {mode}")

    print("— CC de l'enseignante de GL 3")
    seed_cc.main()

    print("— CC du tronc commun")
    herve_h = jeton("enseignant2@demo.edusmart")
    titre = "CC1 Analyse réelle 1"
    with Session(engine) as s:
        existe = s.exec(select(Evaluation).where(Evaluation.titre == titre)).first()
    if existe:
        print("déjà là")
    else:
        ec_ar = ec["EPD-TCO-1011"]
        ids = [
            appel(api.post(f"/ecs/{ec_ar}/questions", headers=herve_h, json=q))["id"]
            for q in QUESTIONS_TC
        ]
        classes = [c["id"] for c in appel(api.get(f"/ecs/{ec_ar}/classes", headers=herve_h))]
        ouverture = datetime.now(DOUALA).replace(second=0, microsecond=0) + timedelta(minutes=2)
        corps = {
            "titre": titre, "ouverture": ouverture.isoformat(), "duree_min": 90, "classes": classes,
            "questions": [{"question_id": i} for i in ids],
        }  # fmt: skip
        cc = appel(api.post(f"/ecs/{ec_ar}/evaluations", headers=herve_h, json=corps))
        appel(api.post(f"/evaluations/{cc['id']}/publier", headers=herve_h))
        print(f"{titre} : ouvert à {ouverture:%H h %M} pour 90 minutes")
    print("Données de démonstration prêtes.")


def _choix(*xs: tuple[str, bool]) -> list[dict]:
    return [{"texte": t, "correct": c} for t, c in xs]


QUESTIONS_TC = [
    {"type": "qcm_unique", "enonce": "Quelle est la limite de la suite uₙ = (2n + 1)/(n + 3) quand n tend vers +∞ ?",
     "bareme": 2, "chapitre": "Suites numériques", "choix": _choix(("0", False), ("1/3", False), ("2", True), ("+∞", False))},
    {"type": "vrai_faux", "enonce": "Toute suite croissante et majorée est convergente.",
     "bareme": 1, "chapitre": "Suites numériques", "choix": _choix(("Vrai", True), ("Faux", False))},
    {"type": "qcm_multiple", "enonce": "Parmi ces suites, lesquelles sont convergentes ?", "bareme": 3,
     "chapitre": "Suites numériques", "negatifs": True,
     "choix": _choix(("uₙ = 1/n", True), ("uₙ = (−1)ⁿ", False), ("uₙ = (1 + 1/n)ⁿ", True), ("uₙ = ln(n)", False))},
    {"type": "courte_nombre", "enonce": "Calculez la limite de sin(x)/x quand x tend vers 0.",
     "bareme": 2, "chapitre": "Limites et continuité", "attendus": ["1"], "tolerance": 0},
    {"type": "vrai_faux", "enonce": "Une fonction continue sur un intervalle fermé borné [a, b] y est bornée et atteint ses bornes.",
     "bareme": 1, "chapitre": "Limites et continuité", "choix": _choix(("Vrai", True), ("Faux", False))},
    {"type": "qcm_unique", "enonce": "Quelle est la dérivée de f(x) = x·eˣ ?", "bareme": 2, "chapitre": "Dérivation",
     "choix": _choix(("eˣ", False), ("x·eˣ", False), ("(x + 1)·eˣ", True), ("(x − 1)·eˣ", False))},
    {"type": "courte_texte", "enonce": "Quel théorème garantit qu'une fonction continue sur [a, b] qui change de signe s'annule au moins une fois ?",
     "bareme": 1, "chapitre": "Limites et continuité",
     "attendus": ["valeurs intermédiaires", "théorème des valeurs intermédiaires", "TVI"]},
    {"type": "redigee", "enonce": "Montrez, à l'aide du théorème des accroissements finis, que pour tout x > 0 : x/(1 + x) < ln(1 + x) < x.",
     "bareme": 4, "chapitre": "Dérivation"},
]  # fmt: skip


if __name__ == "__main__":
    main()
