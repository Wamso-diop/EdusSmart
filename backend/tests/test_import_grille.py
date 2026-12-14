import io

import pytest
from openpyxl import Workbook
from sqlmodel import Session, func, select

from app.core import db
from app.models import EC, UE, UEEC, AuditLog
from app.services import import_grille
from app.services.classeur import FichierInvalide

ENTETE = [
    "Département", "Filière", "Niveau", "Semestre", "Centre d'intérêt", "Code UE", "Intitulé UE",
    "Crédits UE", "Code EC", "Intitulé EC", "CM", "TD", "TP", "TPE", "TH", "Crédits EC",
]  # fmt: skip


def ligne(filiere="GL", semestre=5, code_ue="EPD-GIT-301", intitule_ue="Programmation",
          credits_ue=6, code_ec="EPD-GIT-3011", intitule_ec="Algorithmique",
          cm=20, td=10, tp=10, tpe=5, th=45, credits_ec=3, departement="GIT"):  # fmt: skip
    niveau = (semestre + 1) // 2 if isinstance(semestre, int) else None
    return [departement, filiere, niveau, semestre, "Informatique", code_ue, intitule_ue,
            credits_ue, code_ec, intitule_ec, cm, td, tp, tpe, th, credits_ec]  # fmt: skip


def classeur(lignes, entete=ENTETE) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(entete)
    for x in lignes:
        ws.append(x)
    sortie = io.BytesIO()
    wb.save(sortie)
    return sortie.getvalue()


def analyse(lignes):
    with Session(db.engine) as s:
        return import_grille.analyser(s, import_grille.lire(classeur(lignes)))


def analyse_fichier(contenu: bytes):
    with Session(db.engine) as s:
        return import_grille.analyser(s, import_grille.lire(contenu))


def erreurs(lignes) -> list[str]:
    return [e for x in analyse(lignes) for e in x.erreurs]


GRILLE_VALIDE = [
    ligne(),
    ligne(code_ec="EPD-GIT-3012", intitule_ec="Structures de données"),
    # Même EC, même intitulé et volumes, dans RT : mutualisation.
    ligne(filiere="RT", code_ue="EPD-GIT-311", intitule_ue="Informatique", credits_ue=3),
]


def test_grille_valide_publiee_avec_mutualisation(base, compte):
    admin = compte(["admin"])
    assert erreurs(GRILLE_VALIDE) == []
    with Session(db.engine) as s:
        bilan = import_grille.publier(s, admin, import_grille.lire(classeur(GRILLE_VALIDE)))
        assert bilan == {"ue": 2, "ec": 2, "liens": 3}
        algo = s.exec(select(EC).where(EC.code == "EPD-GIT-3011")).one()
        assert (
            s.exec(select(func.count()).select_from(UEEC).where(UEEC.ec_id == algo.id)).one() == 2
        )
        assert s.exec(select(func.count()).select_from(EC)).one() == 2  # un seul EC partagé
        assert s.exec(select(AuditLog).where(AuditLog.objet_type == "grille")).one()


@pytest.mark.parametrize(
    ("modif", "attendu"),
    [
        ({"code_ue": "EPD-GIT 309"}, "mal formé"),
        ({"code_ec": "epd-git-3011"}, "mal formé"),
        ({"code_ec": "EPD-QSE--332"}, "mal formé"),
        ({"th": 50}, "TH 50 différent de CM+TD+TP+TPE (45)"),
        ({"th": None}, "TH manquant"),
        ({"credits_ec": None}, "Crédits de l'EC manquants"),
        ({"filiere": "Inconnue"}, "Filière « Inconnue » inconnue"),
        ({"semestre": 2}, "hors des niveaux"),
        ({"semestre": 11}, "Semestre 11 invalide"),
        ({"intitule_ec": "@commande"}, "signe de formule"),
        ({"cm": "vingt"}, "n'est pas un nombre"),
        ({"intitule_ec": ""}, "Intitulé EC manquant"),
        ({"credits_ue": None}, "Crédits de l'UE manquants"),
        ({"code_ue": ""}, "Code UE manquant"),
    ],
)
def test_anomalies_d_une_ligne(base, modif, attendu):
    lignes = [ligne(**modif), ligne(code_ec="EPD-GIT-3012", intitule_ec="Structures")]
    assert any(attendu in e for e in erreurs(lignes)), erreurs(lignes)


def test_credits_d_ue_incoherents(base):
    assert "UE EPD-GIT-301 : 6 crédits, ses EC en totalisent 3." in erreurs([ligne()])


def test_meme_code_pour_deux_ec_differents(base):
    lignes = [ligne(), ligne(code_ue="EPD-GIT-302", intitule_ue="Réseaux", intitule_ec="Autre")]
    assert any("utilisé pour des EC différents" in e for e in erreurs(lignes))


def test_meme_code_pour_deux_ue_differentes(base):
    lignes = [ligne(credits_ue=3), ligne(intitule_ue="Autre UE", code_ec="EPD-GIT-3012")]
    assert any("plusieurs UE dans la même filière" in e for e in erreurs(lignes))


def test_zero_a_la_place_de_o(base):
    lignes = [
        ligne(code_ue="EPD-TCO-401", code_ec="EPD-TCO-4011", credits_ue=3),
        ligne(
            code_ue="EPD-TC0402",
            code_ec="EPD-TC04021",
            intitule_ue="Anglais",
            intitule_ec="Anglais",
            credits_ue=3,
        ),  # fmt: skip
    ]
    assert "Code UE « EPD-TC0402 » : zéro à la place de la lettre O ?" in erreurs(lignes)


def test_grille_demo_git_recopiee_du_pdf(base):
    """Le fichier de démonstration GIT : ses anomalies réelles sont toutes signalées."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from grille_demo_git import ENTETE as ENTETE_DEMO
    from grille_demo_git import lignes as lignes_demo

    analysees = analyse_fichier(classeur(lignes_demo(), entete=ENTETE_DEMO))
    signalees = {(x.code_ec, e) for x in analysees for e in x.erreurs}
    attendues = {
        ("EPD-GIT-3012", "TH manquant."),  # p. 60
        ("EPD-GIT-3021", "Code UE « EPD-GIT 309 » mal formé (espace, minuscule ou tiret en trop)."),
        ("EPD-TC0-4011", "Code UE « EPD-TC0-401 » : zéro à la place de la lettre O ?"),  # p. 62
        ("EPD-GIT-4031", "Crédits de l'EC manquants."),
        ("EPD-GIT-4121", "TH 45 différent de CM+TD+TP+TPE (40)."),
        ("EPD-GIT-4042", "TH 45 différent de CM+TD+TP+TPE (50)."),
        ("EPD-GIT-4122", "Code UE EPD-GIT-412 utilisé pour plusieurs UE dans la même filière."),
        # RT, p. 66 à 70
        ("EPD-GIT-3091", "Code EC EPD-GIT-3091 utilisé pour des EC différents."),  # GL ≠ RT
        ("EPD-TCO-3112", "Code EC EPD-TCO-3112 utilisé pour des EC différents."),
        ("EPD-GIT-5111", "Code EC EPD-GIT-5111 utilisé pour des EC différents."),
        ("EPD-GIT-515", "Code EC EPD-GIT-515 identique à un code d'UE."),
    }
    assert attendues <= signalees, attendues - signalees
    # Mutualisation : un EC identique dans GL et RT n'est pas une anomalie.
    assert not [
        e for x in analysees if x.code_ec in ("EPD-TCO-3011", "EPD-GIT-3011") for e in x.erreurs
    ]


def test_code_ec_identique_a_un_code_d_ue(base):
    lignes = [ligne(code_ue="EPD-GIT-515", code_ec="EPD-GIT-515", semestre=9, filiere="RT")]
    assert any("identique à un code d'UE" in e for e in erreurs(lignes))


def test_credits_decimaux_et_virgule(base):
    lignes = [ligne(credits_ue="2,5", credits_ec="2,5", cm="17,5", td=10, tp=5, tpe=5, th="37,5")]
    (x,) = analyse(lignes)
    assert (x.credits_ec, x.th, x.erreurs) == (2.5, 37.5, [])


def test_publication_refusee_si_anomalie(base, compte):
    admin = compte(["admin"])
    with Session(db.engine) as s:
        with pytest.raises(FichierInvalide):
            import_grille.publier(s, admin, import_grille.lire(classeur([ligne(th=99)])))
        assert s.exec(select(func.count()).select_from(UE)).one() == 0


def test_deuxieme_publication_signalee(base, compte):
    admin = compte(["admin"])
    with Session(db.engine) as s:
        import_grille.publier(s, admin, import_grille.lire(classeur(GRILLE_VALIDE)))
    assert any("déjà publiée" in e for e in erreurs(GRILLE_VALIDE))
    autre = [ligne(code_ue="EPD-GIT-401", semestre=7, intitule_ec="Autre intitulé", credits_ue=3)]
    assert any("existe déjà sous l'intitulé « Algorithmique »" in e for e in erreurs(autre))


def test_colonnes_manquantes(base):
    with pytest.raises(FichierInvalide, match="Colonnes manquantes : th"):
        import_grille.lire(classeur([], entete=[c for c in ENTETE if c != "TH"]))


def test_lignes_vides_ignorees(base):
    assert len(import_grille.lire(classeur([ligne(), [None] * 16, ligne()]))) == 2


def test_niveau_incoherent_avec_le_semestre(base):
    x = ligne(credits_ue=3)
    x[2] = 4  # niveau 4 pour le semestre 5
    assert "Niveau 4 incohérent avec le semestre 5." in erreurs([x])


def test_ec_deux_fois_dans_la_meme_ue(base):
    assert any("présent deux fois dans la même UE" in e for e in erreurs([ligne(), ligne()]))


def test_classeur_vide(base):
    wb = Workbook()
    sortie = io.BytesIO()
    wb.save(sortie)
    with pytest.raises(FichierInvalide, match="vide"):
        import_grille.lire(sortie.getvalue())


# --- API --------------------------------------------------------------------------------


@pytest.fixture
def scolarite(compte, connecter):
    compte(["scolarite"], matricule="SCOL")
    return connecter("SCOL")


def deposer(client, entetes, contenu: bytes):
    types = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return client.post(
        "/grille/lire", headers=entetes, files={"fichier": ("g.xlsx", contenu, types)}
    )


def test_api_lire_corriger_publier(client, scolarite):
    r = deposer(
        client,
        scolarite,
        classeur(
            [
                GRILLE_VALIDE[0],
                ligne(code_ec="EPD-GIT-3012", intitule_ec="Structures de données", th=99),
                GRILLE_VALIDE[2],
            ]
        ),
    )
    assert r.status_code == 200
    rapport = r.json()
    assert rapport["valide"] is False
    assert rapport["lignes"][1]["erreurs"] == ["TH 99 différent de CM+TD+TP+TPE (45)."]

    lignes = rapport["lignes"]
    r = client.post("/grille/publier", headers=scolarite, json={"lignes": lignes})
    assert r.status_code == 422 and r.json()["valide"] is False
    with Session(db.engine) as s:
        assert s.exec(select(func.count()).select_from(UE)).one() == 0

    lignes[1]["th"] = 45  # correction à l'écran
    r = client.post("/grille/verifier", headers=scolarite, json={"lignes": lignes})
    assert r.json()["valide"] is True
    r = client.post("/grille/publier", headers=scolarite, json={"lignes": lignes})
    assert r.status_code == 200 and r.json() == {"ue": 2, "ec": 2, "liens": 3}


def test_api_les_anomalies_envoyees_par_le_client_sont_ignorees(client, scolarite):
    (x,) = deposer(client, scolarite, classeur([ligne(th=99)])).json()["lignes"]
    x["erreurs"], x["filiere_id"] = [], 9999
    r = client.post("/grille/publier", headers=scolarite, json={"lignes": [x]})
    assert r.status_code == 422


def test_api_valeurs_hors_bornes_refusees(client, scolarite):
    (x,) = deposer(client, scolarite, classeur([ligne()])).json()["lignes"]
    for champ, valeur in (("cm", -1), ("intitule_ec", "x" * 201)):
        r = client.post(
            "/grille/verifier", headers=scolarite, json={"lignes": [{**x, champ: valeur}]}
        )
        assert r.status_code == 422
    assert (
        client.post("/grille/verifier", headers=scolarite, json={"lignes": []}).status_code == 422
    )


def test_api_fichier_negatif_ou_texte_trop_long_signale(client, scolarite):
    r = deposer(client, scolarite, classeur([ligne(cm=-5, intitule_ec="x" * 250)]))
    erreurs_ligne = r.json()["lignes"][0]["erreurs"]
    assert "CM : valeur négative." in erreurs_ligne
    assert "Intitulé EC : plus de 200 caractères." in erreurs_ligne


def test_api_fichier_invalide(client, scolarite):
    assert deposer(client, scolarite, b"pas un classeur").status_code == 400
    assert deposer(client, scolarite, b"PK\x03\x04" + b"0" * (2 * 1024 * 1024)).status_code == 413


def test_api_admin_autorise(client, compte, connecter):
    compte(["admin"], matricule="ADM")
    assert deposer(client, connecter("ADM"), classeur([ligne()])).status_code == 200


@pytest.mark.parametrize(
    "role", ["etudiant", "delegue", "enseignant", "resp_filiere", "chef_departement"]
)
def test_api_reservee_a_la_scolarite_et_a_l_admin(client, compte, connecter, role):
    compte([role], matricule="X1")
    entetes = connecter("X1")
    assert deposer(client, entetes, classeur([ligne()])).status_code == 403
    corps = {"lignes": [{"numero": 2}]}
    assert client.post("/grille/verifier", headers=entetes, json=corps).status_code == 403
    assert client.post("/grille/publier", headers=entetes, json=corps).status_code == 403


def test_api_sans_connexion(client, base):
    assert client.post("/grille/verifier", json={"lignes": [{"numero": 2}]}).status_code == 401


def test_api_publication_concurrente(client, scolarite, monkeypatch):
    from sqlalchemy.exc import IntegrityError

    def collision(*_):
        raise IntegrityError("INSERT", {}, Exception("UNIQUE"))

    monkeypatch.setattr(import_grille, "publier", collision)
    (x,) = deposer(client, scolarite, classeur([ligne()])).json()["lignes"]
    r = client.post("/grille/publier", headers=scolarite, json={"lignes": [x]})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "conflit"


def test_semestre_limite_a_30_credits(base):
    # 11 EC de 3 crédits au semestre 5 de GL : 33 crédits.
    lignes = [
        ligne(code_ue=f"EPD-GIT-3{i:02d}", code_ec=f"EPD-GIT-3{i:02d}1", intitule_ec=f"EC {i}",
              credits_ue=3)
        for i in range(11)
    ]  # fmt: skip
    assert "Semestre 5 de GL : 33 crédits, 30 au plus." in erreurs(lignes)
    assert not any("au plus" in e for e in erreurs(lignes[:10]))  # 30 : accepté


def test_api_programme_d_une_filiere(client, compte, connecter, base):
    admin = compte(["admin"])
    with Session(db.engine) as s:
        import_grille.publier(s, admin, import_grille.lire(classeur(GRILLE_VALIDE)))
        gl = s.exec(select(UE.filiere_id).where(UE.code == "EPD-GIT-301")).one()
    compte(["etudiant"], matricule="ETU1")
    (ue,) = client.get(f"/grille/filieres/{gl}", headers=connecter("ETU1")).json()
    assert (ue["code"], ue["semestre"], len(ue["ecs"])) == ("EPD-GIT-301", 5, 2)
    partage = {ec["code"]: ec["filieres"] for ec in ue["ecs"]}
    assert partage == {"EPD-GIT-3011": 2, "EPD-GIT-3012": 1}  # 3011 mutualisé avec RT


def test_api_programme_filiere_inconnue_et_acces(client, compte, connecter, base):
    compte(["etudiant"], matricule="ETU1")
    assert client.get("/grille/filieres/9999", headers=connecter("ETU1")).status_code == 404
    assert client.get("/grille/filieres/1").status_code == 401
    compte(["etudiant"], matricule="ETU2", inscription_statut="en_attente")
    assert client.get("/grille/filieres/1", headers=connecter("ETU2")).status_code == 403


def test_grille_demo_git_conforme_publiable(base, compte):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from grille_demo_git import ENTETE as ENTETE_DEMO
    from grille_demo_git import conforme

    contenu = classeur(conforme(), entete=ENTETE_DEMO)
    assert [(x.code_ec, x.erreurs) for x in analyse_fichier(contenu) if x.erreurs] == []
    with Session(db.engine) as s:
        bilan = import_grille.publier(s, compte(["admin"]), import_grille.lire(contenu))
    # Les EC identiques dans GL et RT n'existent qu'une fois.
    assert bilan["ec"] < bilan["liens"]


def test_grille_deposee_dans_l_import_des_comptes(client, scolarite):
    types = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    r = client.post(
        "/comptes/import?apercu=true",
        headers=scolarite,
        files={"fichier": ("g.xlsx", classeur([ligne()]), types)},
    )
    assert r.status_code == 400 and "onglet « Grille »" in r.json()["detail"]["message"]
