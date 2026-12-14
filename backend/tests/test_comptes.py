import base64
import io
import zipfile

import pytest
from openpyxl import Workbook, load_workbook
from sqlmodel import Session, select

from app.core import db
from app.models import AuditLog, Utilisateur
from tests.conftest import MDP

ENTETE = ["Matricule", "Nom", "Prénom", "E-mail", "Rôles"]
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def classeur(lignes, entete=ENTETE) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(entete)
    for li in lignes:
        ws.append(li)
    sortie = io.BytesIO()
    wb.save(sortie)
    return sortie.getvalue()


def importer(client, entetes, contenu, apercu=False):
    return client.post(
        "/comptes/import",
        params={"apercu": str(apercu).lower()},
        files={"fichier": ("comptes.xlsx", contenu, XLSX)},
        headers=entetes,
    )


def nb_comptes():
    with Session(db.engine) as s:
        return len(s.exec(select(Utilisateur)).all())


@pytest.fixture
def scolarite(compte, connecter):
    compte(["scolarite"], matricule="SCO1")
    return connecter("SCO1")


@pytest.fixture
def admin(compte, connecter):
    compte(["admin"], matricule="ADM1")
    return connecter("ADM1")


VALIDE = [
    ["19g00123", "Ndjock", "Aïcha", "aicha@enspd.cm", "etudiant"],  # mis en majuscules
    [19200124, "Mbarga", "Brice", None, "étudiant, délégué"],  # matricule saisi comme nombre
    ["19G00125", "Etoa", "Linda", None, "etudiant"],
]
PERSONNEL = [[None, "Ngo Nlend", "Clarisse", "ngo.nlend@enspd.cm", "enseignant"]]


# --- Règles d'accès -----------------------------------------------------------------


def test_import_sans_connexion_refuse(client, base):
    assert importer(client, {}, classeur(VALIDE)).status_code == 401


@pytest.mark.parametrize(
    "role", ["etudiant", "delegue", "enseignant", "resp_filiere", "chef_departement"]
)
def test_import_refuse_aux_autres_roles(client, compte, connecter, role):
    compte([role], matricule="X1")
    r = importer(client, connecter("X1"), classeur(VALIDE))
    assert r.status_code == 403 and r.json()["detail"]["code"] == "acces_refuse"
    assert nb_comptes() == 1


# --- Import -------------------------------------------------------------------------


def test_apercu_ne_cree_rien(client, scolarite):
    r = importer(client, scolarite, classeur(VALIDE), apercu=True)
    assert r.status_code == 200
    corps = r.json()
    assert corps["valide"] is True and corps["total"] == 3
    assert corps["lignes"][1]["matricule"] == "19200124"
    assert corps["lignes"][1]["roles"] == ["etudiant", "delegue"]
    assert nb_comptes() == 1


def test_import_cree_les_comptes_et_la_fiche(client, scolarite):
    r = importer(client, scolarite, classeur(VALIDE))
    assert r.status_code == 200, r.text
    assert r.json()["crees"] == 3
    fiche = load_workbook(io.BytesIO(base64.b64decode(r.json()["fiche_xlsx_base64"])))
    lignes = list(fiche.active.iter_rows(values_only=True))
    assert lignes[0][-1] == "Mot de passe provisoire"
    mdp = {li[0]: li[4] for li in lignes[1:]}

    # Chacun se connecte avec son mot de passe provisoire et doit le changer.
    for ident in ("19G00123", "19200124", "19G00125"):
        c = client.post("/auth/connexion", json={"identifiant": ident, "mot_de_passe": mdp[ident]})
        assert c.status_code == 200
        assert c.json()["utilisateur"]["doit_changer_mdp"] is True

    with Session(db.engine) as s:
        journal = s.exec(select(AuditLog).where(AuditLog.action == "compte.cree")).all()
    assert len(journal) == 3
    assert not any(m in (j.apres_json or "") for j in journal for m in mdp.values())


def test_fichier_avec_anomalies_ne_cree_rien(client, scolarite, compte):
    compte(["etudiant"], matricule="19G00999", email="deja@enspd.cm")
    lignes = [
        ["19G00001", "Ok", "Valide", None, "etudiant"],
        [None, "SansMatricule", "Etu", None, "etudiant"],
        ["19G00002", None, "SansNom", None, "etudiant"],
        ["19G00003", "Email", "Faux", "pas-un-email", "etudiant"],
        ["19G00004", "Role", "Inconnu", None, "etudiant, professeur"],
        ["19G00005", "Sans", "Role", None, None],
        ["19G00001", "Double", "Fichier", None, "etudiant"],
        ["19G00999", "Deja", "Base", None, "etudiant"],
        ["19G00006", "Mail", "Deja", "DEJA@enspd.cm", "etudiant"],
        ["19G00007", "+cmd|'/C calc'!A0", "Formule", None, "etudiant"],  # injection de formule
        ["19G00008", "Pirate", "Admin", None, "admin"],
        [None, "Personnel", "SansRien", None, "enseignant"],
        ["19G00009", "Mail", "Formule", "-1@x.com", "etudiant"],
    ]
    r = importer(client, scolarite, classeur(lignes))
    assert r.status_code == 422
    erreurs = {li["numero"]: " ".join(li["erreurs"]) for li in r.json()["lignes"]}
    attendu = {
        2: "",
        3: "Matricule manquant",
        4: "Nom manquant",
        5: "e-mail invalide",
        6: "Rôle inconnu : professeur",
        7: "Rôle manquant",
        8: "Matricule en double (déjà ligne 2)",
        9: "déjà un compte",
        10: "e-mail a déjà un compte",
        11: "formule Excel",
        12: "Seul un administrateur peut créer un compte du personnel",
        13: "Matricule ou e-mail requis",
        14: "formule Excel",
    }
    for numero, texte in attendu.items():
        assert texte in erreurs[numero], (numero, erreurs[numero])
    assert erreurs[2] == ""
    assert nb_comptes() == 2  # la scolarité et le compte déjà présent : rien de créé


@pytest.mark.parametrize(
    "role", ["enseignant", "resp_filiere", "chef_departement", "scolarite", "admin"]
)
def test_comptes_du_personnel_reserves_a_l_admin(client, scolarite, admin, role):
    ligne = [[None, "Nouveau", "Personnel", f"{role}@enspd.cm", role]]
    refus = importer(client, scolarite, classeur(ligne))
    assert refus.status_code == 422
    assert "Seul un administrateur" in refus.json()["lignes"][0]["erreurs"][0]
    assert importer(client, admin, classeur(ligne)).json()["crees"] == 1


def test_fiche_jamais_de_formule():
    from app.services.import_comptes import Creation, Ligne, fiche

    li = Ligne(numero=2, matricule="X", nom="=1+1", prenom="P", email=None, roles=["etudiant"])
    cellule = load_workbook(io.BytesIO(fiche([Creation(li, "Kx7mPq2wRt")]))).active["B2"]
    assert cellule.value == "=1+1" and cellule.data_type == "s"


def test_import_concurrent_renvoie_409(client, scolarite, compte, monkeypatch):
    from app.services import import_comptes

    compte(["etudiant"], matricule="19G00123")
    monkeypatch.setattr(import_comptes, "analyser", lambda *a: True)  # l'autre import a gagné
    r = importer(client, scolarite, classeur(VALIDE[:1]))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "conflit"


def test_entetes_variantes_et_lignes_vides(client, scolarite):
    entete = ["MATRICULE", "nom", "prenom", "mail", "role"]
    r = importer(
        client,
        scolarite,
        classeur([["19G1", "A", "B", None, "etudiant"], [None] * 5], entete),
        apercu=True,
    )
    assert r.json()["total"] == 1


@pytest.mark.parametrize(
    "contenu, code, message",
    [
        (b"%PDF-1.7 pas un classeur", 400, ".xlsx"),
        (b"PK\x03\x04 zip abime", 400, "illisible"),
        (classeur([], ["Nom", "Prénom"]), 400, "Colonnes manquantes : matricule"),
        (classeur([]), 400, "Aucun compte"),
        (b"PK\x03\x04" + b"0" * (2 * 1024 * 1024), 413, "2 Mo"),
    ],
)
def test_fichiers_refuses(client, scolarite, contenu, code, message):
    r = importer(client, scolarite, contenu)
    assert r.status_code == code
    assert message in r.json()["detail"]["message"]


# --- Réinitialisation (mot de passe oublié) -----------------------------------------


def test_reinitialisation_par_la_scolarite(client, scolarite, compte, monkeypatch):
    compte(["etudiant"], matricule="19G00123")
    for _ in range(5):  # compte verrouillé
        client.post("/auth/connexion", json={"identifiant": "19G00123", "mot_de_passe": "x" * 10})
    r = client.post("/comptes/reinitialiser", json={"identifiant": "19G00123"}, headers=scolarite)
    assert r.status_code == 200
    provisoire = r.json()["mot_de_passe_provisoire"]
    ancien = client.post("/auth/connexion", json={"identifiant": "19G00123", "mot_de_passe": MDP})
    assert ancien.status_code == 401  # ancien mot de passe refusé, compte déverrouillé
    nouveau = client.post(
        "/auth/connexion", json={"identifiant": "19G00123", "mot_de_passe": provisoire}
    )
    assert nouveau.status_code == 200 and nouveau.json()["utilisateur"]["doit_changer_mdp"]
    with Session(db.engine) as s:
        assert s.exec(
            select(AuditLog).where(AuditLog.action == "compte.mot_de_passe_reinitialise")
        ).one()


def test_reinitialisation_ferme_les_sessions(client, scolarite, compte, connecter):
    compte(["etudiant"], matricule="19G00123")
    entetes = connecter("19G00123")
    client.post("/comptes/reinitialiser", json={"identifiant": "19G00123"}, headers=scolarite)
    assert client.get("/auth/moi", headers=entetes).status_code == 401


@pytest.mark.parametrize(
    "role", ["enseignant", "resp_filiere", "chef_departement", "scolarite", "admin"]
)
def test_scolarite_ne_reinitialise_pas_le_personnel(client, scolarite, compte, role):
    compte([role], matricule="PERS9")
    r = client.post("/comptes/reinitialiser", json={"identifiant": "PERS9"}, headers=scolarite)
    assert r.status_code == 403


def test_admin_peut_reinitialiser_un_admin(client, admin, compte):
    compte(["admin"], matricule="ADM9")
    r = client.post("/comptes/reinitialiser", json={"identifiant": "ADM9"}, headers=admin)
    assert r.status_code == 200


def test_reinitialisation_compte_inconnu_ou_role_insuffisant(client, scolarite, compte, connecter):
    r = client.post(
        "/comptes/reinitialiser", json={"identifiant": "nulle@part.cm"}, headers=scolarite
    )
    assert r.status_code == 404
    compte(["enseignant"], matricule="ENS1")
    r = client.post(
        "/comptes/reinitialiser", json={"identifiant": "SCO1"}, headers=connecter("ENS1")
    )
    assert r.status_code == 403


def test_bombe_zip_refusee(client, scolarite):
    """Petit fichier compressé, énorme une fois décompressé : refusé avant toute lecture."""
    sortie = io.BytesIO()
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/sharedStrings.xml", "A" * (41 * 1024 * 1024))
    contenu = sortie.getvalue()
    assert len(contenu) < 2 * 1024 * 1024
    r = importer(client, scolarite, contenu)
    assert r.status_code == 400
    assert "trop volumineux" in r.json()["detail"]["message"]


def test_trop_de_lignes_parcourues(client, scolarite, monkeypatch):
    from app.services import classeur as module_classeur

    monkeypatch.setattr(module_classeur, "LIGNES_PARCOURUES_MAX", 5)
    lignes = [[f"19G{i}", "N", "P", None, "etudiant"] for i in range(10)]
    r = importer(client, scolarite, classeur(lignes))
    assert r.status_code == 400 and "Au plus 5 lignes" in r.json()["detail"]["message"]
