"""Justificatifs d'absence (SPEC F5) : dépôt par l'étudiant, décision par la scolarité."""

import json

import pytest
from sqlmodel import Session, select

from app.core import db
from app.models import AuditLog, Presence
from app.services import deroulement, justificatifs
from tests.test_deroulement import agir, classe, horloge_a, signaux  # noqa: F401  (fixture)
from tests.test_seances import h, monde  # noqa: F401  (fixture)

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@pytest.fixture
def fin(client, classe, compte, connecter, monkeypatch):  # noqa: F811
    """Séance terminée : « assidu » présent, « absent » absent ; jetons pris avant l'horloge."""
    e = classe["etus"]
    compte(["scolarite"], matricule="SCOL")
    jetons = {n: connecter(e[n].matricule) for n in ("assidu", "absent", "retard")}
    jetons |= {"scol": connecter("SCOL"), "ens": connecter(classe["ens"].matricule)}
    sid = classe["seance"]
    horloge_a(monkeypatch, h(11, 8))
    agir(deroulement.demarrer, classe["ens"], sid)
    signaux(sid, e["assidu"], h(11, 8), h(11, 10))
    horloge_a(monkeypatch, h(11, 10))
    agir(deroulement.terminer, classe["ens"], sid)
    return {"sid": sid, "j": jetons, "etus": e}


def deposer(client, f, qui="absent", contenu=PNG, **form):
    return client.post(
        "/justificatifs", headers=f["j"][qui],
        data={"seance_id": f["sid"], **form}, files={"fichier": ("x.png", contenu)},
    )  # fmt: skip


def presence(f, nom):
    with Session(db.engine) as s:
        return s.exec(select(Presence).where(
            Presence.seance_id == f["sid"], Presence.etudiant_id == f["etus"][nom].id
        )).one()  # fmt: skip


def test_type_image_par_signature():
    assert justificatifs.type_image(PNG) == ("image/png", ".png")
    assert justificatifs.type_image(b"\xff\xd8\xff\xe0abc") == ("image/jpeg", ".jpg")
    assert justificatifs.type_image(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == ("image/webp", ".webp")
    assert justificatifs.type_image(b"<svg onload=alert(1)>") is None
    assert justificatifs.type_image(b"%PDF-1.7") is None


def test_depot_puis_fichier_reserve(client, fin, settings):
    r = deposer(client, fin, motif="  Malade  ")
    assert r.status_code == 201, r.text
    j = r.json()
    assert (j["statut"], j["motif"], j["etudiant"]) == ("en_attente", "Malade", None)
    fichiers = list(settings.fichiers_dir.iterdir())
    assert len(fichiers) == 1 and fichiers[0].name != "x.png"  # nom régénéré
    assert [x["id"] for x in client.get("/justificatifs/moi", headers=fin["j"]["absent"]).json()] \
        == [j["id"]]  # fmt: skip

    url = f"/justificatifs/{j['id']}/fichier"
    r = client.get(url, headers=fin["j"]["absent"])
    assert r.status_code == 200 and r.content == PNG
    assert r.headers["content-type"] == "image/png" and "no-store" in r.headers["cache-control"]
    assert client.get(url, headers=fin["j"]["scol"]).status_code == 200
    assert client.get(url, headers=fin["j"]["assidu"]).status_code == 404  # pas le sien
    assert client.get(url, headers=fin["j"]["ens"]).status_code == 404
    assert client.get("/justificatifs/999/fichier", headers=fin["j"]["scol"]).status_code == 404


def test_depots_refuses(client, fin, settings):
    r = deposer(client, fin, contenu=b"<svg/>")
    assert r.status_code == 400 and r.json()["detail"]["code"] == "fichier_invalide"
    r = deposer(client, fin, contenu=PNG + b"\x00" * justificatifs.TAILLE_MAX)
    assert r.status_code == 413
    r = deposer(client, fin, qui="assidu")
    assert r.status_code == 400 and r.json()["detail"]["code"] == "rien_a_justifier"
    assert deposer(client, fin, qui="ens").status_code == 403
    assert deposer(client, fin, motif="x" * 301).status_code == 422
    assert deposer(client, fin).status_code == 201
    r = deposer(client, fin)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "conflit_justificatif"
    assert len(list(settings.fichiers_dir.iterdir())) == 1  # aucun fichier pour les refus


def test_scolarite_accepte(client, fin):
    jid = deposer(client, fin).json()["id"]
    assert client.get("/justificatifs", headers=fin["j"]["absent"]).status_code == 403
    liste = client.get("/justificatifs?statut=en_attente", headers=fin["j"]["scol"]).json()
    assert [x["id"] for x in liste] == [jid]
    assert fin["etus"]["absent"].matricule in liste[0]["etudiant"]
    assert client.get("/justificatifs?statut=accepte", headers=fin["j"]["scol"]).json() == []

    url = f"/justificatifs/{jid}/decider"
    assert client.post(url, headers=fin["j"]["ens"], json={"accepte": True}).status_code == 403
    assert client.post(url, headers=fin["j"]["absent"], json={"accepte": True}).status_code == 403
    r = client.post(url, headers=fin["j"]["scol"], json={"accepte": True, "commentaire": "OK"})
    assert r.status_code == 200 and r.json()["statut"] == "accepte"
    p = presence(fin, "absent")
    assert (p.statut, p.source) == ("justifie", "justificatif") and p.valide_par is not None
    with Session(db.engine) as s:
        audit = s.exec(select(AuditLog).where(AuditLog.objet_type == "justificatif",
                                              AuditLog.action == "decider")).one()  # fmt: skip
    assert json.loads(audit.apres_json)["presence"] == {"avant": "absent", "apres": "justifie"}

    r = client.post(url, headers=fin["j"]["scol"], json={"accepte": False})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "conflit_deja_traite"
    assert deposer(client, fin).status_code == 400  # déjà justifiée : plus rien à justifier
    r = client.post("/justificatifs/999/decider", headers=fin["j"]["scol"], json={"accepte": True})
    assert r.status_code == 404


def test_refus_permet_un_nouveau_depot(client, fin):
    jid = deposer(client, fin).json()["id"]
    r = client.post(f"/justificatifs/{jid}/decider", headers=fin["j"]["scol"],
                    json={"accepte": False, "commentaire": "Illisible"})  # fmt: skip
    assert r.json()["commentaire"] == "Illisible"
    assert presence(fin, "absent").statut == "absent"
    assert deposer(client, fin).status_code == 201


def test_fichier_efface_si_la_base_refuse(fin, settings, monkeypatch):  # noqa: F811
    def panne(*a, **k):
        raise RuntimeError("base indisponible")

    monkeypatch.setattr(justificatifs, "journaliser", panne)
    with Session(db.engine) as s, pytest.raises(RuntimeError):
        moi = fin["etus"]["absent"]
        justificatifs.deposer(s, s.merge(moi), fin["sid"], PNG, None)
    assert not list(settings.fichiers_dir.iterdir())
