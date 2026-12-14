import pytest
from sqlmodel import Session, select

from app.core import db
from app.models import AuditLog, Filiere


def tronc_commun() -> int:
    with Session(db.engine) as s:
        return s.exec(select(Filiere.id).where(Filiere.nom == "Tronc commun")).one()


@pytest.fixture
def admin(compte, connecter):
    compte(["admin"], matricule="ADM")
    return connecter("ADM")


def test_rattacher_puis_detacher_avec_audit(client, compte, admin):
    resp = compte(["resp_filiere"], matricule="RESP-TC")
    tc = tronc_commun()
    url = f"/responsables/{resp.id}/filieres/{tc}"
    assert client.put(url, headers=admin).status_code == 204
    assert client.put(url, headers=admin).status_code == 204  # idempotent
    (vu,) = client.get("/responsables", headers=admin).json()
    assert vu["perimetre"] == [tc]
    assert client.delete(url, headers=admin).status_code == 204
    assert client.delete(url, headers=admin).status_code == 404
    assert client.get("/responsables", headers=admin).json()[0]["perimetre"] == []
    with Session(db.engine) as s:
        actions = s.exec(
            select(AuditLog.action).where(AuditLog.objet_type == "responsable_filiere")
        ).all()
    assert actions == ["rattacher", "detacher"]


def test_le_responsable_rattache_au_tronc_commun_traite_ses_inscriptions(
    client, compte, admin, connecter
):
    resp = compte(["resp_filiere"], matricule="RESP-TC")
    tc = tronc_commun()
    client.put(f"/responsables/{resp.id}/filieres/{tc}", headers=admin)
    etu = compte(["etudiant"], inscription_statut="en_attente", filiere_id=tc, niveau=1)
    assert [d["id"] for d in client.get("/inscriptions", headers=connecter("RESP-TC")).json()] == [
        etu.id
    ]


def test_rattacher_un_compte_qui_n_est_pas_responsable(client, compte, admin):
    ens = compte(["enseignant"])
    r = client.put(f"/responsables/{ens.id}/filieres/{tronc_commun()}", headers=admin)
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "responsable_introuvable"


def test_rattacher_a_une_filiere_inconnue(client, compte, admin):
    resp = compte(["resp_filiere"])
    assert client.put(f"/responsables/{resp.id}/filieres/9999", headers=admin).status_code == 404


@pytest.mark.parametrize(
    "role", ["resp_filiere", "chef_departement", "scolarite", "enseignant", "etudiant"]
)
def test_reserve_a_l_administrateur(client, compte, connecter, role):
    u = compte([role], matricule="X1")
    entetes = connecter("X1")
    assert client.get("/responsables", headers=entetes).status_code == 403
    assert (
        client.put(f"/responsables/{u.id}/filieres/{tronc_commun()}", headers=entetes).status_code
        == 403
    )


def test_sans_connexion(client, base):
    assert client.get("/responsables").status_code == 401


def test_rattacher_un_chef_a_son_departement(client, compte, admin):
    from app.models import Departement

    with Session(db.engine) as s:
        git = s.exec(select(Departement.id).where(Departement.sigle == "GIT")).one()
    chef = compte(["chef_departement"], matricule="CHEF-GIT")
    url = f"/chefs/{chef.id}/departements/{git}"
    assert client.put(url, headers=admin).status_code == 204
    (vu,) = client.get("/chefs", headers=admin).json()
    assert vu["perimetre"] == [git]
    r = client.put(f"/chefs/{chef.id}/departements/9999", headers=admin)
    assert r.json()["detail"]["message"] == "Département introuvable."
    assert client.delete(url, headers=admin).status_code == 204
    r = client.delete(url, headers=admin)
    assert r.json()["detail"]["message"] == "Ce compte n'est pas rattaché à ce département."


def test_rattacher_chef_reserve_a_l_admin(client, compte, connecter):
    chef = compte(["chef_departement"], matricule="CHEF-X")
    assert (
        client.put(f"/chefs/{chef.id}/departements/1", headers=connecter("CHEF-X")).status_code
        == 403
    )
    assert client.get("/chefs").status_code == 401
