"""Alerte au-delà de 3 absences non justifiées par EC (SPEC F5, décision du 15/12/2026)."""

from sqlmodel import Session

from app.core import db
from app.models import Presence
from tests.test_seances import h, monde, planifier  # noqa: F401  (fixture)


def absences(seance_ids, etudiant, statuts):
    with Session(db.engine) as s:
        for sid, statut in zip(seance_ids, statuts, strict=True):
            s.add(Presence(seance_id=sid, etudiant_id=etudiant.id, statut=statut))
        s.commit()


def test_alertes_au_dela_du_seuil(client, monde, compte, connecter):  # noqa: F811
    gl, niveau = monde["gl"]
    rt, _ = monde["rt"]
    ids = [planifier(monde, debut=h(j, 8), fin=h(j, 10)).id for j in range(11, 16)]
    a = compte(["etudiant"], filiere_id=gl, niveau=niveau, nom="Abena")
    b = compte(["etudiant"], filiere_id=gl, niveau=niveau, nom="Bilong")
    c = compte(["etudiant"], filiere_id=rt, niveau=niveau)
    absences(ids, a, ["absent"] * 4 + ["present"])
    absences(ids, b, ["absent"] * 3 + ["justifie", "en_retard"])  # 3 : pas au-delà
    absences(ids, c, ["absent"] * 5)  # autre classe

    q = {"filiere_id": gl, "niveau": niveau}
    r = client.get("/presences/alertes", headers=connecter("CHEF"), params=q)
    assert r.status_code == 200
    assert [(x["nom"], x["ec_code"], x["absences"]) for x in r.json()] == [
        ("Abena", "EPD-GIT-3011", 4)
    ]

    compte(["resp_filiere"], matricule="RESP")  # sans filière
    compte(["enseignant"], matricule="ENS9")
    for qui in ("RESP", "ENS9", a.matricule):
        assert client.get("/presences/alertes", headers=connecter(qui), params=q).status_code == 403
    r = client.get("/presences/alertes", headers=connecter("CHEF"), params=q | {"niveau": 1})
    assert r.json()["detail"]["code"] == "niveau_invalide"


def test_regles_affichees(client, compte, connecter):
    e = compte(["etudiant"])
    r = client.get("/presences/regles", headers=connecter(e.matricule))
    assert r.json() == {"seuil_presence": 85, "seuil_absences": 3}
