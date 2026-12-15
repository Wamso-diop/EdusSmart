"""Supports de cours PDF (SPEC F4) : dépôt par l'enseignant du cours, lecture par la classe."""

from app.services import supports
from tests.test_deroulement import agir, classe  # noqa: F401  (fixture)
from tests.test_seances import h, monde  # noqa: F401  (fixture)
from tests.test_ws_seance import salle  # noqa: F401  (fixture)

PDF = b"%PDF-1.4\n%test\n"


def test_supports(client, salle, monkeypatch):  # noqa: F811
    sid = salle["seance"]
    url = f"/seances/{sid}/supports"
    qui = {n: {"Authorization": f"Bearer {j}"} for n, j in salle["jetons"].items()}

    def deposer(qui_, titre="Chapitre 1", contenu=PDF):
        return client.post(
            url, headers=qui_, data={"titre": titre}, files={"fichier": ("a.pdf", contenu)}
        )

    r = deposer(qui["ens"])
    assert r.status_code == 201 and (r.json()["version"], r.json()["taille"]) == (1, len(PDF))
    assert deposer(qui["ens"], " chapitre 1 ").json()["version"] == 2  # même titre : version 2
    assert deposer(qui["ens"], "Exercices").json()["version"] == 1

    # refus : étudiant, autre classe, faux PDF, titre vide, trop gros
    assert deposer(qui["assidu"]).status_code == 403
    assert deposer(qui["rt"]).status_code == 404
    r = deposer(qui["ens"], contenu=b"<html>")
    assert r.status_code == 400 and r.json()["detail"]["code"] == "fichier_invalide"
    assert deposer(qui["ens"], "  ").json()["detail"]["code"] == "titre_vide"
    monkeypatch.setattr(supports, "TAILLE_MAX", 10)
    assert deposer(qui["ens"]).status_code == 413

    liste = client.get(url, headers=qui["assidu"]).json()
    assert [s["titre"] for s in liste] == ["Exercices", "chapitre 1", "Chapitre 1"]
    sup = liste[-1]["id"]
    r = client.get(f"{url}/{sup}/fichier", headers=qui["delegue"])
    assert r.status_code == 200 and r.content == PDF
    assert r.headers["content-type"] == "application/pdf"
    assert client.get(url, headers=qui["rt"]).status_code == 404
    assert client.get(f"{url}/{sup}/fichier", headers=qui["rt"]).status_code == 404
    assert client.get(f"{url}/999/fichier", headers=qui["assidu"]).status_code == 404
    assert client.get(url).status_code == 401
