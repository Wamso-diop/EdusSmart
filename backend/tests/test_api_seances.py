import pytest
from sqlmodel import Session, select

from app.core import db
from app.models import Filiere, ResponsableFiliere, Utilisateur
from tests.test_seances import h, monde  # noqa: F401  (fixture)

PERIODE = {"du": h(10, 0).isoformat(), "au": h(17, 0).isoformat()}


def corps(m, **champs):
    gl, niveau = m["gl"]
    return {
        "ec_id": m["ec"], "type": "CM", "enseignant_id": m["ens"].id,
        "classes": [{"filiere_id": gl, "niveau": niveau}],
        "debut": h(11, 8).isoformat(), "fin": h(11, 10).isoformat(), "mode": "en_ligne",
    } | champs  # fmt: skip


@pytest.fixture
def chef(connecter, monde):  # noqa: F811
    return connecter("CHEF")


def test_creer_puis_conflit_409(client, monde, chef):  # noqa: F811
    r = client.post("/seances", headers=chef, json=corps(monde))
    assert r.status_code == 201
    s = r.json()
    assert (s["ec_code"], s["enseignant"]) == ("EPD-GIT-3011", "Jean Mbarga")
    assert [(c["filiere"], c["niveau"]) for c in s["classes"]] == [("GL", 3)]
    r = client.post("/seances", headers=chef, json=corps(monde, debut=h(11, 9).isoformat()))
    assert r.status_code == 409
    assert r.json()["detail"]["message"].startswith("Jean Mbarga a déjà une séance du 11/01")


def test_heure_sans_fuseau_refusee(client, monde, chef):  # noqa: F811
    r = client.post("/seances", headers=chef, json=corps(monde, debut="2027-01-11T08:00:00"))
    assert r.status_code == 422


def test_ec_inconnu_404_et_regle_metier_400(client, monde, chef):  # noqa: F811
    assert client.post("/seances", headers=chef, json=corps(monde, ec_id=9999)).status_code == 404
    r = client.post("/seances", headers=chef, json=corps(monde, mode="salle"))
    assert r.status_code == 400 and r.json()["detail"]["code"] == "salle_manquante"


def test_hors_perimetre_403(client, monde, compte, connecter):  # noqa: F811
    compte(["chef_departement"], matricule="CHEF2")  # sans département
    r = client.post("/seances", headers=connecter("CHEF2"), json=corps(monde))
    assert r.status_code == 403 and r.json()["detail"]["code"] == "hors_perimetre"


@pytest.mark.parametrize("role", ["etudiant", "enseignant", "resp_filiere", "scolarite"])
def test_planification_refusee_aux_autres_roles(client, monde, compte, connecter, role):  # noqa: F811
    compte([role], matricule="X1")
    assert client.post("/seances", headers=connecter("X1"), json=corps(monde)).status_code == 403


def test_reporter_et_annuler(client, monde, chef):  # noqa: F811
    sid = client.post("/seances", headers=chef, json=corps(monde)).json()["id"]
    report = {"debut": h(12, 8).isoformat(), "fin": h(12, 10).isoformat(), "motif": "Jour férié"}
    r = client.post(f"/seances/{sid}/reporter", headers=chef, json=report)
    assert r.status_code == 200 and r.json()["motif"] == "Jour férié"
    assert client.post("/seances/9999/reporter", headers=chef, json=report).status_code == 404
    r = client.post(f"/seances/{sid}/annuler", headers=chef, json={"motif": "Grève"})
    assert r.json()["statut"] == "annulee"
    assert (
        client.post(f"/seances/{sid}/annuler", headers=chef, json={"motif": "Bis"}).status_code
        == 400
    )
    assert (
        client.post("/seances/9999/annuler", headers=chef, json={"motif": "Bis"}).status_code == 404
    )
    assert (
        client.post(f"/seances/{sid}/annuler", headers=chef, json={"motif": ""}).status_code == 422
    )


def test_chacun_voit_son_emploi_du_temps(client, monde, chef, compte, connecter):  # noqa: F811
    client.post("/seances", headers=chef, json=corps(monde))
    gl, _ = monde["gl"]
    rt, _ = monde["rt"]
    compte(["etudiant"], matricule="ETU-GL", filiere_id=gl, niveau=3)
    compte(["etudiant"], matricule="ETU-RT", filiere_id=rt, niveau=3)
    compte(["etudiant"], matricule="ETU-GL4", filiere_id=gl, niveau=4)
    compte(["etudiant"], matricule="ETU-SANS")
    compte(["scolarite"], matricule="SCOL")
    resp = compte(["resp_filiere"], matricule="RESP-RT")
    with Session(db.engine) as s:
        s.add(ResponsableFiliere(utilisateur_id=resp.id, filiere_id=rt))
        s.commit()

    def vues(qui):
        r = client.get("/seances", headers=connecter(qui), params=PERIODE)
        assert r.status_code == 200
        return len(r.json())

    attendu = {
        "ETU-GL": 1, "ETU-RT": 0, "ETU-GL4": 0, "ETU-SANS": 0, "ENS1": 1, "ENS2": 0,
        "CHEF": 1, "SCOL": 1, "ADM": 1, "RESP-RT": 0,
    }  # fmt: skip
    assert {qui: vues(qui) for qui in attendu} == attendu


def test_periode_bornee(client, monde, chef):  # noqa: F811
    trop = {"du": h(1, 0).isoformat(), "au": h(1, 0).replace(month=3).isoformat()}
    assert client.get("/seances", headers=chef, params=trop).status_code == 400
    inverse = {"du": PERIODE["au"], "au": PERIODE["du"]}
    assert client.get("/seances", headers=chef, params=inverse).status_code == 400


def test_liste_sans_connexion(client, base):
    assert client.get("/seances", params=PERIODE).status_code == 401


def test_chef_ne_voit_pas_un_autre_departement(client, monde, chef, compte, connecter):  # noqa: F811
    client.post("/seances", headers=chef, json=corps(monde))
    compte(["chef_departement"], matricule="CHEF2")
    assert client.get("/seances", headers=connecter("CHEF2"), params=PERIODE).json() == []
    with Session(db.engine) as s:
        assert s.exec(select(Filiere)).first()


def test_liste_des_enseignants_pour_le_planificateur(client, monde, chef, compte, connecter):  # noqa: F811
    r = client.get("/seances/enseignants", headers=chef)
    assert r.status_code == 200
    liste = r.json()
    assert {"id": monde["ens"].id, "nom": "Mbarga", "prenom": "Jean"} in liste
    assert len(liste) == 2 and all(
        set(e) == {"id", "nom", "prenom"} for e in liste
    )  # ni e-mail ni matricule
    compte(["enseignant"], matricule="ETU9")
    assert client.get("/seances/enseignants", headers=connecter("ETU9")).status_code == 403


def test_heures_comparees_a_la_grille(client, monde, chef, monkeypatch):  # noqa: F811
    from app.core import horloge

    gl, niveau = monde["gl"]
    client.post("/seances", headers=chef, json=corps(monde))  # CM 11/01 8 h-10 h
    client.post("/seances", headers=chef, json=corps(
        monde, debut=h(12, 8).isoformat(), fin=h(12, 11).isoformat()))  # fmt: skip
    td = corps(monde, type="TD", debut=h(13, 8).isoformat(), fin=h(13, 10).isoformat())
    td = client.post("/seances", headers=chef, json=td).json()
    client.post(f"/seances/{td['id']}/annuler", headers=chef, json={"motif": "Grève"})
    monkeypatch.setattr(horloge, "maintenant", lambda: h(11, 12))

    r = client.get("/seances/heures", headers=chef, params={"filiere_id": gl, "niveau": niveau})
    assert r.status_code == 200
    algo = {x["type"]: x for x in r.json() if x["code"] == "EPD-GIT-3011"}
    assert (algo["CM"]["prevu"], algo["CM"]["realise"], algo["CM"]["planifie"]) == (20, 2, 3)
    assert (algo["TD"]["realise"], algo["TD"]["planifie"]) == (0, 0)  # séance annulée
    assert algo["TP"]["prevu"] == 10

    q = {"filiere_id": gl, "niveau": 9}
    assert client.get("/seances/heures", headers=chef, params=q).status_code == 422
    q = {"filiere_id": gl, "niveau": 1}
    assert client.get("/seances/heures", headers=chef, params=q).json()["detail"]["code"] == (
        "niveau_invalide"
    )
    assert (
        client.get(
            "/seances/heures", headers=chef, params={"filiere_id": 9999, "niveau": 3}
        ).status_code
        == 404
    )


def test_heures_selon_le_perimetre(client, monde, compte, connecter):  # noqa: F811
    gl, niveau = monde["gl"]
    q = {"filiere_id": gl, "niveau": niveau}
    compte(["chef_departement"], matricule="CHEF2")  # sans département
    compte(["resp_filiere"], matricule="RESP")
    compte(["enseignant"], matricule="ENS9")
    compte(["scolarite"], matricule="SCO")
    assert client.get("/seances/heures", headers=connecter("CHEF2"), params=q).status_code == 403
    assert client.get("/seances/heures", headers=connecter("RESP"), params=q).status_code == 403
    assert client.get("/seances/heures", headers=connecter("ENS9"), params=q).status_code == 403
    assert client.get("/seances/heures", headers=connecter("SCO"), params=q).status_code == 200
    with Session(db.engine) as s:
        resp = s.exec(select(Utilisateur).where(Utilisateur.matricule == "RESP")).one()
        s.add(ResponsableFiliere(utilisateur_id=resp.id, filiere_id=gl))
        s.commit()
    assert client.get("/seances/heures", headers=connecter("RESP"), params=q).status_code == 200
