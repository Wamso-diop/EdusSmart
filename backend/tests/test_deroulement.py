"""Démarrage et fin de séance par l'enseignant, présence enregistrée à la fin (SPEC F4, F5)."""

import json
from datetime import timedelta

import pytest
from sqlmodel import Session, select

from app.core import db, horloge
from app.models import AuditLog, CheckIn, Heartbeat, Presence, Seance, Utilisateur
from app.services import deroulement
from app.services.seances import ErreurSeance
from tests.test_seances import h, monde, planifier  # noqa: F401  (fixture)


@pytest.fixture
def classe(monde, compte, monkeypatch):  # noqa: F811
    """Séance GL 3 du 11/01 8 h-10 h, trois étudiants de GL 3, un de RT 3, un GL en attente."""
    gl, niveau = monde["gl"]
    rt, _ = monde["rt"]
    seance = planifier(monde)
    etus = {
        nom: compte(["etudiant"], filiere_id=f, niveau=niveau, **extra)
        for nom, f, extra in [
            ("assidu", gl, {}),
            ("retard", gl, {}),
            ("absent", gl, {}),
            ("rt", rt, {}),
            ("attente", gl, {"inscription_statut": "en_attente"}),
        ]
    }
    etus["delegue"] = compte(["delegue"], filiere_id=gl, niveau=niveau)
    return {"seance": seance.id, "etus": etus, "ens": monde["ens"], "autre": monde["ens2"]}


def horloge_a(monkeypatch, t):
    monkeypatch.setattr(horloge, "maintenant", lambda: t)


def agir(fonction, qui, seance_id):
    with Session(db.engine) as s:
        return fonction(s, s.get(Utilisateur, qui.id), seance_id)


def signaux(seance_id, etudiant, de, a):
    with Session(db.engine) as s:
        t = de
        while t < a:
            s.add(Heartbeat(seance_id=seance_id, etudiant_id=etudiant.id, horodatage=t))
            t += timedelta(seconds=30)
        s.commit()


def test_cycle_complet_et_presences(classe, monkeypatch):
    sid, e = classe["seance"], classe["etus"]
    horloge_a(monkeypatch, h(11, 8))
    seance = agir(deroulement.demarrer, classe["ens"], sid)
    assert seance.statut == "en_cours" and seance.debut_reel == h(11, 8)

    signaux(sid, e["assidu"], h(11, 8), h(11, 10))
    signaux(sid, e["retard"], h(11, 8, 15), h(11, 10))
    signaux(sid, e["delegue"], h(11, 8), h(11, 9))
    with Session(db.engine) as s:  # le délégué oublie son « Je suis là »
        s.add(CheckIn(seance_id=sid, etudiant_id=e["delegue"].id, envoye_a=h(11, 8, 30)))
        s.commit()

    horloge_a(monkeypatch, h(11, 10))
    seance = agir(deroulement.terminer, classe["ens"], sid)
    assert seance.statut == "terminee" and seance.fin_reelle == h(11, 10)

    with Session(db.engine) as s:
        res = {p.etudiant_id: p for p in s.exec(select(Presence).where(Presence.seance_id == sid))}
        audit = s.exec(select(AuditLog).where(AuditLog.action == "terminer")).one()
    assert res[e["assidu"].id].statut == "present" and res[e["assidu"].id].taux == 100
    assert res[e["retard"].id].statut == "en_retard" and res[e["retard"].id].taux == 87.5
    assert res[e["absent"].id].statut == "absent" and res[e["absent"].id].minutes_actives == 0
    assert res[e["delegue"].id].statut == "absent"
    assert e["rt"].id not in res and e["attente"].id not in res  # autre classe, compte en attente
    assert len(json.loads(audit.apres_json)["presences"]) == 4


def test_fenetre_de_demarrage(classe, monkeypatch):
    sid = classe["seance"]
    horloge_a(monkeypatch, h(11, 7, 49))
    with pytest.raises(ErreurSeance) as e:
        agir(deroulement.demarrer, classe["ens"], sid)
    assert e.value.code == "trop_tot"
    horloge_a(monkeypatch, h(11, 10))
    with pytest.raises(ErreurSeance) as e:
        agir(deroulement.demarrer, classe["ens"], sid)
    assert e.value.code == "trop_tard"
    horloge_a(monkeypatch, h(11, 7, 50))
    assert agir(deroulement.demarrer, classe["ens"], sid).statut == "en_cours"
    with pytest.raises(ErreurSeance) as e:  # déjà démarrée
        agir(deroulement.demarrer, classe["ens"], sid)
    assert e.value.code == "seance_figee"


def test_seul_l_enseignant_de_la_seance(classe, monkeypatch):
    horloge_a(monkeypatch, h(11, 8))
    for f in (deroulement.demarrer, deroulement.terminer):
        with pytest.raises(ErreurSeance) as e:
            agir(f, classe["autre"], classe["seance"])
        assert e.value.code == "seance_introuvable"
    with pytest.raises(ErreurSeance) as e:
        agir(deroulement.demarrer, classe["ens"], 9999)
    assert e.value.code == "seance_introuvable"


def test_terminer_exige_une_seance_en_cours(classe, monkeypatch):
    horloge_a(monkeypatch, h(11, 8))
    with pytest.raises(ErreurSeance) as e:
        agir(deroulement.terminer, classe["ens"], classe["seance"])
    assert e.value.code == "seance_figee"


def test_fin_immediate_sans_calcul(classe, monkeypatch):
    sid = classe["seance"]
    horloge_a(monkeypatch, h(11, 8))
    agir(deroulement.demarrer, classe["ens"], sid)
    agir(deroulement.terminer, classe["ens"], sid)  # même instant : durée nulle
    with Session(db.engine) as s:
        assert s.exec(select(Presence)).all() == []
        assert s.get(Seance, sid).statut == "terminee"


def test_api_demarrer_terminer(client, classe, connecter, monkeypatch):
    url = f"/seances/{classe['seance']}"
    chef, ens, ens2 = connecter("CHEF"), connecter("ENS1"), connecter("ENS2")  # avant l'horloge
    horloge_a(monkeypatch, h(11, 8))
    assert client.post(f"{url}/demarrer", headers=chef).status_code == 403
    assert client.post(f"{url}/demarrer", headers=ens2).status_code == 404
    r = client.post(f"{url}/demarrer", headers=ens)
    assert r.status_code == 200 and r.json()["statut"] == "en_cours"
    assert client.post(f"{url}/demarrer", headers=ens).status_code == 400
    horloge_a(monkeypatch, h(11, 10))
    r = client.post(f"{url}/terminer", headers=ens)
    assert r.status_code == 200 and r.json()["statut"] == "terminee"


def test_salle_selon_le_role_et_le_moment(client, classe, connecter, monkeypatch):
    url = f"/seances/{classe['seance']}/salle"
    ens, etu, rt = (
        connecter("ENS1"),
        connecter(classe["etus"]["assidu"].matricule),
        connecter(classe["etus"]["rt"].matricule),
    )
    horloge_a(monkeypatch, h(11, 7, 45))
    r = client.get(url, headers=ens).json()
    assert (r["role"], r["salle"], r["domaine"]) == ("enseignant", None, "meet.jit.si")
    horloge_a(monkeypatch, h(11, 7, 50))
    assert client.get(url, headers=ens).json()["salle"].startswith("edusmart-")
    r = client.get(url, headers=etu).json()
    assert (r["role"], r["salle"]) == ("etudiant", None)  # pas encore démarrée
    assert client.get(url, headers=rt).status_code == 404
    client.post(f"/seances/{classe['seance']}/demarrer", headers=ens)
    assert client.get(url, headers=etu).json()["salle"].startswith("edusmart-")
    assert client.get("/seances/9999/salle", headers=etu).status_code == 404


def test_cloture_automatique_des_seances_oubliees(classe, monkeypatch):
    from app.jobs import scheduler

    sid, e = classe["seance"], classe["etus"]
    horloge_a(monkeypatch, h(11, 8))
    agir(deroulement.demarrer, classe["ens"], sid)
    signaux(sid, e["assidu"], h(11, 8), h(11, 10))
    horloge_a(monkeypatch, h(11, 10, 29))
    with Session(db.engine) as s:
        assert deroulement.cloturer_oubliees(s) == 0  # pas encore 30 min après la fin prévue
    horloge_a(monkeypatch, h(11, 10, 30))
    scheduler.cloture_seances()
    with Session(db.engine) as s:
        seance = s.get(Seance, sid)
        assert (seance.statut, seance.fin_reelle) == ("terminee", h(11, 10))
        p = s.exec(select(Presence).where(Presence.etudiant_id == e["assidu"].id)).one()
        assert p.statut == "present" and p.taux == 100
        audit = s.exec(select(AuditLog).where(AuditLog.action == "cloture automatique")).one()
        assert audit.acteur_id is None


def test_cloture_automatique_resiste_aux_erreurs(monkeypatch, caplog):
    from app.jobs import scheduler

    def panne(session):
        raise RuntimeError("base indisponible")

    monkeypatch.setattr(deroulement, "cloturer_oubliees", panne)
    scheduler.cloture_seances()
    assert "clôture des séances en échec" in caplog.text


def test_mes_presences(client, classe, connecter, monkeypatch):
    e = classe["etus"]
    assidu, rt, ens = (connecter(e["assidu"].matricule), connecter(e["rt"].matricule),
                       connecter("ENS1"))  # fmt: skip
    horloge_a(monkeypatch, h(11, 8))
    client.post(f"/seances/{classe['seance']}/demarrer", headers=ens)
    signaux(classe["seance"], e["assidu"], h(11, 8), h(11, 10))
    horloge_a(monkeypatch, h(11, 10))
    client.post(f"/seances/{classe['seance']}/terminer", headers=ens)
    r = client.get("/presences/moi", headers=assidu).json()
    assert [(x["ec_code"], x["statut"], x["taux"]) for x in r] == [("EPD-GIT-3011", "present", 100)]
    assert client.get("/presences/moi", headers=rt).json() == []  # autre classe : rien
    assert client.get("/presences/moi").status_code == 401
