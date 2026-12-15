"""Transcription de la séance (SPEC F6) : l'enseignant seul, pendant le cours, horodatée serveur."""

from datetime import timedelta

from app.core import horloge
from app.services import deroulement
from tests.test_deroulement import agir, classe  # noqa: F401  (fixture)
from tests.test_seances import h, monde  # noqa: F401  (fixture)
from tests.test_ws_seance import salle  # noqa: F401  (fixture)


def test_transcription(client, salle, monkeypatch):  # noqa: F811
    sid = salle["seance"]
    url = f"/seances/{sid}/transcription"
    qui = {n: {"Authorization": f"Bearer {j}"} for n, j in salle["jetons"].items()}

    def dire(qui_, texte="La méthode de Newton", duree_s=4):
        return client.post(url, headers=qui_, json={"texte": texte, "duree_s": duree_s})

    r = dire(qui["ens"])
    assert r.status_code == 400 and r.json()["detail"]["code"] == "transcription_fermee"

    agir(deroulement.demarrer, salle["ens"], sid)
    depart = horloge.maintenant()
    monkeypatch.setattr(horloge, "maintenant", lambda: depart + timedelta(seconds=60))
    r = client.post(
        url, headers=qui["ens"], json={"texte": "  La méthode\n de Newton ", "duree_s": 4}
    )
    assert r.status_code == 201
    seg = r.json()
    assert seg["texte"] == "La méthode de Newton"
    assert 55 <= seg["debut_s"] <= seg["fin_s"] - 4 + 0.01 and seg["fin_s"] <= 61

    assert dire(qui["assidu"]).status_code == 403
    assert dire(qui["rt"]).status_code == 404
    r = dire(qui["ens"], "   ")
    assert r.json()["detail"]["code"] == "segment_vide"
    assert dire(qui["ens"], "x", 301).status_code == 422
    assert dire(qui["ens"], "x" * 2001).status_code == 422

    assert [s["texte"] for s in client.get(url, headers=qui["ens"]).json()] == [
        "La méthode de Newton"
    ]
    assert client.get(url, headers=qui["assidu"]).status_code == 403
    assert client.get(url, headers=qui["rt"]).status_code == 404
