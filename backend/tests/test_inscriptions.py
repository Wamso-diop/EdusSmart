import pytest
from sqlmodel import Session, select

from app.core import db
from app.models import AuditLog, Filiere, ResponsableFiliere

MDP_ETU = "les-manguiers-de-bonaberi"


def filiere(sigle: str) -> int:
    with Session(db.engine) as s:
        return s.exec(select(Filiere.id).where(Filiere.sigle == sigle)).one()


def inscrire(client, **champs):
    donnees = {
        "matricule": "21g00042",
        "nom": "Fotso",
        "prenom": "Mireille",
        "email": "mireille.fotso@enspd.cm",
        "filiere_id": filiere("GL"),
        "niveau": 3,
        "mot_de_passe": MDP_ETU,
    } | champs
    return client.post("/auth/inscription", json=donnees)


def jeton(reponse) -> dict:
    return {"Authorization": f"Bearer {reponse.json()['jeton_acces']}"}


def audit(action):
    with Session(db.engine) as s:
        return s.exec(select(AuditLog).where(AuditLog.action == action)).all()


@pytest.fixture
def resp(compte, connecter):
    """Responsable de filière : resp("GL") renvoie ses en-têtes, avec ce périmètre."""

    def faire(*sigles):
        u = compte(["resp_filiere"], matricule=f"RESP-{'-'.join(sigles) or 'AUCUNE'}")
        with Session(db.engine) as s:
            for sg in sigles:
                s.add(ResponsableFiliere(utilisateur_id=u.id, filiere_id=filiere(sg)))
            s.commit()
        return connecter(u.matricule)

    return faire


# --- Référentiel public --------------------------------------------------------------


def test_liste_des_filieres_publique(client, base):
    r = client.get("/referentiel/filieres")
    assert r.status_code == 200
    deps = r.json()
    filieres = [f for d in deps for f in d["filieres"]]
    # 33 entrées au tableau 1 : « Cycle licence 1 et 2 » réunies en « Tronc commun »,
    # SSI et MSI retirées du GIT (décisions du 14/12/2026).
    assert len(deps) == 12 and len(filieres) == 30
    tc = next(f for f in filieres if f["nom"] == "Tronc commun")
    assert (tc["niveau_min"], tc["niveau_max"]) == (1, 2)
    assert all((f["niveau_min"], f["niveau_max"]) == (3, 5) for f in filieres if f is not tc)
    git = next(d for d in deps if d["sigle"] == "GIT")
    assert [f["sigle"] for f in git["filieres"]] == ["RT", "GL"]


# --- Inscription ---------------------------------------------------------------------


def test_inscription_cree_un_compte_en_attente(client, base):
    r = inscrire(client)
    assert r.status_code == 201
    u = r.json()["utilisateur"]
    assert (u["matricule"], u["roles"], u["inscription_statut"], u["niveau"]) == (
        "21G00042",
        ["etudiant"],
        "en_attente",
        3,
    )
    assert "edusmart_session" in r.headers["set-cookie"]
    entree = audit("compte.inscription")
    assert len(entree) == 1 and MDP_ETU not in (entree[0].apres_json or "")


def test_compte_en_attente_n_ouvre_aucune_route_metier(client, base):
    entetes = jeton(inscrire(client))
    assert client.get("/auth/moi", headers=entetes).status_code == 200
    r = client.get("/inscriptions", headers=entetes)
    assert r.status_code == 403 and r.json()["detail"]["code"] == "inscription_en_attente"


@pytest.mark.parametrize(
    "champs, attendu",
    [
        ({"matricule": "19G00001"}, "matricule a déjà un compte"),
        ({"email": "DEJA@enspd.cm"}, "e-mail a déjà un compte"),
        ({"filiere_id": 9999}, "Choisissez votre filière"),
        ({"mot_de_passe": "court"}, "10 caractères"),
        ({"mot_de_passe": "azertyuiop"}, "trop courant"),
        ({"mot_de_passe": "moi-21g00042-x"}, "matricule"),
        ({"nom": "=1+1"}, "ne peuvent pas commencer"),
        ({"matricule": "a@b"}, "Matricule invalide"),
        ({"niveau": 1}, "Génie logiciel : niveaux 3 à 5"),
    ],
)
def test_inscription_refusee(client, compte, champs, attendu):
    compte(["etudiant"], matricule="19G00001", email="deja@enspd.cm")
    r = inscrire(client, **champs)
    assert r.status_code == 422
    assert attendu in r.json()["detail"]["message"]


@pytest.mark.parametrize("champs", [{"email": "pas-un-email"}, {"niveau": 6}, {"niveau": 0}])
def test_inscription_champs_invalides(client, base, champs):
    assert inscrire(client, **champs).status_code == 422


# --- Traitement par le responsable de filière ------------------------------------------


def test_le_responsable_ne_voit_que_sa_filiere(client, resp):
    inscrire(client)
    inscrire(client, matricule="21G00043", email="b@enspd.cm", filiere_id=filiere("RT"))
    vus = client.get("/inscriptions", headers=resp("GL")).json()
    assert [d["matricule"] for d in vus] == ["21G00042"]
    assert vus[0]["filiere"] == "Génie logiciel"
    assert client.get("/inscriptions", headers=resp()).json() == []  # sans filière : rien


def test_validation_ouvre_l_acces(client, resp):
    etu = inscrire(client)
    ident = etu.json()["utilisateur"]["id"]
    r = client.post(f"/inscriptions/{ident}/valider", headers=resp("GL"))
    assert r.status_code == 200 and r.json()["statut"] == "valide"
    # Plus bloqué par l'inscription : refusé seulement parce que ce n'est pas son rôle.
    r = client.get("/inscriptions", headers=jeton(etu))
    assert r.json()["detail"]["code"] == "acces_refuse"
    assert len(audit("inscription.validee")) == 1


def test_refus_avec_motif_visible_par_l_etudiant(client, resp):
    etu = inscrire(client)
    ident = etu.json()["utilisateur"]["id"]
    entetes = resp("GL")
    assert (
        client.post(
            f"/inscriptions/{ident}/refuser", headers=entetes, json={"motif": "x"}
        ).status_code
        == 422
    )  # motif trop court
    r = client.post(
        f"/inscriptions/{ident}/refuser",
        headers=entetes,
        json={"motif": "Matricule introuvable à la scolarité."},
    )
    assert r.status_code == 200 and r.json()["statut"] == "refuse"
    moi = client.get("/auth/moi", headers=jeton(etu)).json()
    assert moi["motif_refus"] == "Matricule introuvable à la scolarité."
    r = client.get("/inscriptions", headers=jeton(etu))
    assert r.json()["detail"]["code"] == "inscription_refusee"


def test_responsable_d_une_autre_filiere_refuse(client, resp):
    ident = inscrire(client).json()["utilisateur"]["id"]
    r = client.post(f"/inscriptions/{ident}/valider", headers=resp("RT"))
    assert r.status_code == 404  # même réponse qu'une demande inexistante


def test_demande_deja_traitee(client, resp):
    ident = inscrire(client).json()["utilisateur"]["id"]
    entetes = resp("GL")
    client.post(f"/inscriptions/{ident}/valider", headers=entetes)
    assert client.post(f"/inscriptions/{ident}/valider", headers=entetes).status_code == 409


def test_compte_du_personnel_n_est_pas_une_demande(client, resp, compte):
    ens = compte(["enseignant"], matricule="ENS1")
    assert client.post(f"/inscriptions/{ens.id}/valider", headers=resp("GL")).status_code == 404


def test_admin_voit_et_traite_toutes_les_filieres(client, compte, connecter):
    ident = inscrire(client, filiere_id=filiere("RT")).json()["utilisateur"]["id"]
    compte(["admin"], matricule="ADM1")
    admin = connecter("ADM1")
    assert len(client.get("/inscriptions", headers=admin).json()) == 1
    assert client.post(f"/inscriptions/{ident}/valider", headers=admin).status_code == 200


@pytest.mark.parametrize(
    "role", ["etudiant", "delegue", "enseignant", "chef_departement", "scolarite"]
)
def test_traitement_refuse_aux_autres_roles(client, compte, connecter, role):
    ident = inscrire(client).json()["utilisateur"]["id"]
    compte([role], matricule="X1")
    entetes = connecter("X1")
    assert client.get("/inscriptions", headers=entetes).status_code == 403
    assert client.post(f"/inscriptions/{ident}/valider", headers=entetes).status_code == 403


def test_traitement_sans_connexion(client, base):
    assert client.get("/inscriptions").status_code == 401
    assert client.post("/inscriptions/1/valider").status_code == 401


def test_tronc_commun_niveaux_1_et_2_seulement(client, base):
    with Session(db.engine) as s:
        tc = s.exec(select(Filiere.id).where(Filiere.nom == "Tronc commun")).one()
    assert inscrire(client, filiere_id=tc, niveau=1).status_code == 201
    r = inscrire(client, matricule="21G00099", email="z@enspd.cm", filiere_id=tc, niveau=3)
    assert r.status_code == 422 and "Tronc commun : niveaux 1 et 2" in r.json()["detail"]["message"]
