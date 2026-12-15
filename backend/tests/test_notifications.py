"""Notifications calculées : chacun ne voit que ce qui le concerne (sa classe, ses CC, son
périmètre), et une notification disparaît quand la situation est réglée."""

from sqlmodel import Session

from app.core import db
from app.models import Utilisateur
from app.services import seances
from tests.test_deroulement import classe, horloge_a  # noqa: F401  (fixture)
from tests.test_passage import preparer
from tests.test_seances import h, monde, planifier  # noqa: F401  (fixture)


def ids(client, qui):
    r = client.get("/notifications", headers=qui)
    assert r.status_code == 200, r.text
    return {n["id"] for n in r.json()}


def test_notifications(client, classe, monde, connecter, monkeypatch):  # noqa: F811
    ens, ens2 = connecter("ENS1"), connecter("ENS2")
    e = classe["etus"]
    h_etu, h_rt = connecter(e["assidu"].matricule), connecter(e["rt"].matricule)
    gl3 = client.get(f"/ecs/{monde['ec']}/classes", headers=ens).json()[0]["id"]
    cc, _ = preparer(client, monde, ens, [gl3])  # 20/01, 8 h, 45 min
    s = planifier(monde, debut=h(21, 8), fin=h(21, 10))
    with Session(db.engine) as ses:
        seances.annuler(ses, ses.get(Utilisateur, monde["chef"].id), s.id, "Grève des transports")

    horloge_a(monkeypatch, h(20, 8, 10))
    vus = ids(client, h_etu)
    assert f"cc-{cc['id']}-ouvert" in vus
    assert f"seance-{s.id}-annulee" in vus
    assert ids(client, h_rt) == set()  # autre classe : rien
    assert ids(client, ens2) == set()

    t = client.post(f"/evaluations/{cc['id']}/tentatives", headers=h_etu).json()["tentative_id"]
    assert client.post(f"/tentatives/{t}/rendre", headers=h_etu).status_code == 200
    assert f"cc-{cc['id']}-ouvert" not in ids(client, h_etu)

    horloge_a(monkeypatch, h(20, 10))
    assert f"cc-{cc['id']}-a-publier" in ids(client, ens)
    assert client.post(f"/evaluations/{cc['id']}/publier-resultats", headers=ens).status_code == 200
    assert f"cc-{cc['id']}-a-publier" not in ids(client, ens)
    etu = client.get("/notifications", headers=h_etu).json()
    resultat = next(n for n in etu if n["id"] == f"cc-{cc['id']}-resultat")
    assert resultat["lien"] == f"/resultats/{cc['id']}"


def test_notifications_exige_connexion(client):
    assert client.get("/notifications").status_code == 401
