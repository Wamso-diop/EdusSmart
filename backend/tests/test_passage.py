"""Passage d'un CC par l'étudiant : ouverture, reprise, sauvegarde des réponses, remise,
correction automatique, clôture d'office, refus (rôle, classe, créneau, tentatives)."""

from datetime import timedelta

from sqlmodel import Session, select

from app.core import db
from app.models import AuditLog, Tentative
from tests.test_deroulement import classe, horloge_a  # noqa: F401  (fixture)
from tests.test_seances import h, monde  # noqa: F401  (fixture)

QUESTIONS = [
    {"type": "qcm_unique", "enonce": "Ordre de Newton ?", "bareme": 2,
     "choix": [{"texte": "1"}, {"texte": "2", "correct": True}, {"texte": "3"}]},
    {"type": "qcm_multiple", "enonce": "Méthodes de racine ?", "bareme": 3, "negatifs": True,
     "choix": [{"texte": "Newton", "correct": True}, {"texte": "Dichotomie", "correct": True},
               {"texte": "Simpson"}]},
    {"type": "vrai_faux", "enonce": "Simpson intègre.",
     "choix": [{"texte": "Vrai", "correct": True}, {"texte": "Faux"}]},
    {"type": "courte_nombre", "enonce": "Itérations ?", "attendus": ["10"], "tolerance": 0},
    {"type": "courte_texte", "enonce": "Méthode de la tangente ?", "attendus": ["Newton"]},
    {"type": "redigee", "enonce": "Expliquez la convergence."},
]  # fmt: skip


def preparer(client, m, ens, classes_id, **reglages):
    """Banque de 6 questions, CC du 20/01 8 h (45 min) publié ; renvoie (cc, banque par énoncé)."""
    ec = m["ec"]
    banque = {}
    for q in QUESTIONS:
        r = client.post(f"/ecs/{ec}/questions", headers=ens, json=q)
        assert r.status_code == 201, r.text
        banque[q["enonce"]] = r.json()
    corps = {
        "titre": "CC1",
        "ouverture": h(20, 8).isoformat(),
        "duree_min": 45,
        "classes": classes_id,
        "questions": [{"question_id": q["id"]} for q in banque.values()],
    } | reglages
    cc = client.post(f"/ecs/{ec}/evaluations", headers=ens, json=corps).json()
    assert client.post(f"/evaluations/{cc['id']}/publier", headers=ens).status_code == 200
    return cc, banque


def choix(banque, enonce, *textes):
    ids = [c["id"] for c in banque[enonce]["choix"] if c["texte"] in textes]
    return ids if len(textes) > 1 else ids[0]


def test_passage_complet(client, classe, monde, connecter, monkeypatch):  # noqa: F811
    ens = connecter("ENS1")
    etu, etu2, etu3, rt = (classe["etus"][n] for n in ("assidu", "retard", "absent", "rt"))
    h_etu, h_etu2, h_etu3, h_rt = (connecter(u.matricule) for u in (etu, etu2, etu3, rt))
    gl3 = client.get(f"/ecs/{monde['ec']}/classes", headers=ens).json()[0]["id"]
    cc, banque = preparer(client, monde, ens, [gl3])
    url = f"/evaluations/{cc['id']}/tentatives"

    r = client.post(url, headers=h_etu)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "conflit_cc_pas_ouvert"

    horloge_a(monkeypatch, h(20, 8, 10))
    assert client.post(url, headers=ens).status_code == 403  # rôle
    assert client.post(url, headers=h_rt).status_code == 404  # autre classe
    r = client.post(url, headers=h_etu)
    assert r.status_code == 200, r.text
    copie = r.json()
    tid = copie["tentative_id"]
    assert copie["statut"] == "en_cours" and len(copie["questions"]) == 6
    assert all("correct" not in c for q in copie["questions"] for c in q["choix"])
    assert client.post(url, headers=h_etu).json()["tentative_id"] == tid  # reprise

    def rep(enonce, valeur, qui=h_etu, t=tid):
        return client.put(
            f"/tentatives/{t}/reponses/{banque[enonce]['id']}", headers=qui, json={"valeur": valeur}
        )

    assert rep("Ordre de Newton ?", choix(banque, "Ordre de Newton ?", "2")).status_code == 200
    assert (
        rep(
            "Méthodes de racine ?", choix(banque, "Méthodes de racine ?", "Newton", "Simpson")
        ).status_code
        == 200
    )  # noqa: E501
    assert rep("Simpson intègre.", choix(banque, "Simpson intègre.", "Vrai")).status_code == 200
    assert rep("Itérations ?", "10,0").status_code == 200
    assert rep("Méthode de la tangente ?", " newton ").status_code == 200
    assert (
        rep("Expliquez la convergence.", "Quadratique près d'une racine simple.").status_code == 200
    )  # noqa: E501

    autre_choix = choix(banque, "Simpson intègre.", "Faux")
    for enonce, valeur in [
        ("Ordre de Newton ?", autre_choix),  # choix d'une autre question
        ("Ordre de Newton ?", "2"),
        ("Méthodes de racine ?", [autre_choix]),
        ("Itérations ?", "9" * 201),
        ("Expliquez la convergence.", 3),
    ]:
        r = rep(enonce, valeur)
        assert r.status_code == 400 and r.json()["detail"]["code"] == "reponse_invalide", valeur
    assert rep("Ordre de Newton ?", True).status_code == 422  # pas converti en 1
    assert rep("Ordre de Newton ?", 1, qui=h_etu2).status_code == 404  # copie d'un autre
    r = client.put(f"/tentatives/{tid}/reponses/999999", headers=h_etu, json={"valeur": 1})
    assert r.status_code == 404

    lue = client.get(f"/tentatives/{tid}", headers=h_etu).json()
    assert {q["enonce"]: q["reponse"] for q in lue["questions"]}["Itérations ?"] == "10,0"
    assert client.get(f"/tentatives/{tid}", headers=h_etu2).status_code == 404

    # effacer puis remettre une réponse
    assert rep("Simpson intègre.", None).json() == {"enregistree_le": None}
    assert rep("Simpson intègre.", choix(banque, "Simpson intègre.", "Vrai")).status_code == 200

    assert client.post(f"/tentatives/{tid}/sortie", headers=h_etu).status_code == 204
    mes = client.get("/evaluations/moi", headers=h_etu).json()
    assert (mes[0]["tentative_en_cours"], mes[0]["remises"], mes[0]["nb_questions"]) == (tid, 0, 6)

    r = client.post(f"/tentatives/{tid}/rendre", headers=h_etu)
    assert r.status_code == 200 and r.json()["statut"] == "rendue"
    with Session(db.engine) as s:
        t = s.get(Tentative, tid)
        # 2 (QCM) + 0 (multiple : une bonne, une mauvaise) + 1 + 1 + 1 ; la rédigée attend
        assert (t.note, t.nb_sorties_onglet) == (5.0, 1)
        assert s.exec(select(AuditLog).where(AuditLog.objet_type == "tentative")).one()
    assert rep("Itérations ?", "11").json()["detail"]["code"] == "conflit_copie_remise"
    assert client.post(f"/tentatives/{tid}/rendre", headers=h_etu).status_code == 409
    r = client.post(url, headers=h_etu)
    assert r.json()["detail"]["code"] == "conflit_plus_de_tentative"
    assert client.get("/evaluations/moi", headers=h_etu).json()[0]["remises"] == 1

    # etu2 compose sans remettre : sa copie est remise d'office après la fermeture
    t2 = client.post(url, headers=h_etu2).json()["tentative_id"]
    assert rep("Itérations ?", "10", qui=h_etu2, t=t2).status_code == 200
    horloge_a(monkeypatch, h(20, 8, 45) + timedelta(seconds=10))  # dans la grâce de 30 s
    assert (
        rep(
            "Ordre de Newton ?", choix(banque, "Ordre de Newton ?", "2"), qui=h_etu2, t=t2
        ).status_code
        == 200
    )  # noqa: E501
    horloge_a(monkeypatch, h(20, 9))
    assert client.get(f"/tentatives/{t2}", headers=h_etu2).json()["statut"] == "rendue"
    with Session(db.engine) as s:
        assert s.get(Tentative, t2).note == 3.0

    r = client.post(url, headers=h_etu3)
    assert r.json()["detail"]["code"] == "conflit_cc_ferme"


def test_tirage_et_tentatives(client, classe, monde, connecter, monkeypatch):  # noqa: F811
    ens = connecter("ENS1")
    h_etu = connecter(classe["etus"]["assidu"].matricule)
    gl3 = client.get(f"/ecs/{monde['ec']}/classes", headers=ens).json()[0]["id"]
    cc, _ = preparer(client, monde, ens, [gl3], tirage_n=2, tentatives=2, melange=False)
    horloge_a(monkeypatch, h(20, 8, 5))
    assert client.get("/evaluations/moi", headers=h_etu).json()[0]["nb_questions"] == 2
    url = f"/evaluations/{cc['id']}/tentatives"
    for _ in range(2):
        copie = client.post(url, headers=h_etu).json()
        assert len(copie["questions"]) == 2
        assert (
            client.post(f"/tentatives/{copie['tentative_id']}/rendre", headers=h_etu).status_code
            == 200
        )  # noqa: E501
    assert client.post(url, headers=h_etu).status_code == 409


def test_deux_ouvertures_simultanees(client, classe, monde, connecter, monkeypatch):  # noqa: F811
    """La seconde requête ne voit pas encore la copie de la première : l'index unique l'arrête
    et elle reprend la copie existante (pas de seconde tentative, limite respectée)."""
    from app.services import passage

    ens = connecter("ENS1")
    h_etu = connecter(classe["etus"]["assidu"].matricule)
    gl3 = client.get(f"/ecs/{monde['ec']}/classes", headers=ens).json()[0]["id"]
    cc, _ = preparer(client, monde, ens, [gl3])
    horloge_a(monkeypatch, h(20, 8, 5))
    url = f"/evaluations/{cc['id']}/tentatives"
    premiere = client.post(url, headers=h_etu).json()["tentative_id"]

    vraie, appels = passage._tentatives, []

    def aveugle(*a):  # les 2 lectures de commencer() ne voient pas encore la 1re copie
        appels.append(1)
        return [] if len(appels) <= 2 else vraie(*a)

    monkeypatch.setattr(passage, "_tentatives", aveugle)
    assert client.post(url, headers=h_etu).json()["tentative_id"] == premiere
    assert len(appels) == 3  # 2 lectures aveugles + la reprise après le refus de l'index
    with Session(db.engine) as s:
        assert len(s.exec(select(Tentative)).all()) == 1
