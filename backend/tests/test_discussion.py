"""Discussion de la salle de cours (SPEC F4) : membres de la séance seulement, pendant le cours."""

from app.services import deroulement
from tests.test_deroulement import agir, classe  # noqa: F401  (fixture)
from tests.test_seances import h, monde  # noqa: F401  (fixture)
from tests.test_ws_seance import salle  # noqa: F401  (fixture)


def test_discussion(client, salle):  # noqa: F811
    sid = salle["seance"]
    url = f"/seances/{sid}/messages"
    qui = {n: {"Authorization": f"Bearer {j}"} for n, j in salle["jetons"].items()}
    r = client.post(url, headers=qui["assidu"], json={"texte": "Bonjour"})
    assert r.status_code == 400 and r.json()["detail"]["code"] == "discussion_fermee"

    agir(deroulement.demarrer, salle["ens"], sid)
    r = client.post(url, headers=qui["assidu"], json={"texte": "  Bonjour madame  "})
    assert r.status_code == 201
    premier = r.json()
    assert (premier["texte"], premier["moi"], premier["enseignant"]) == (
        "Bonjour madame",
        True,
        False,
    )
    r = client.post(url, headers=qui["ens"], json={"texte": "Bonjour à tous"})
    assert r.json()["enseignant"] is True and r.json()["auteur"] == "Jean Mbarga"

    lus = client.get(url, headers=qui["retard"]).json()
    assert [(m["texte"], m["moi"]) for m in lus] == [
        ("Bonjour madame", False),
        ("Bonjour à tous", False),
    ]
    suite = client.get(url, headers=qui["retard"], params={"apres": premier["id"]}).json()
    assert [m["texte"] for m in suite] == ["Bonjour à tous"]

    assert client.get(url, headers=qui["rt"]).status_code == 404  # autre classe
    assert client.post(url, headers=qui["rt"], json={"texte": "x"}).status_code == 404
    r = client.post(url, headers=qui["assidu"], json={"texte": "   "})
    assert r.json()["detail"]["code"] == "message_vide"
    assert client.post(url, headers=qui["assidu"], json={"texte": "x" * 501}).status_code == 422
    assert client.get(url, headers=qui["assidu"], params={"apres": -1}).status_code == 422

    agir(deroulement.terminer, salle["ens"], sid)
    assert client.post(url, headers=qui["assidu"], json={"texte": "Merci"}).status_code == 400
    assert len(client.get(url, headers=qui["assidu"]).json()) == 2  # relisible après le cours


def test_questions_votees(client, salle):  # noqa: F811
    sid = salle["seance"]
    url = f"/seances/{sid}/questions"
    qui = {n: {"Authorization": f"Bearer {j}"} for n, j in salle["jetons"].items()}
    assert client.post(url, headers=qui["assidu"], json={"texte": "Q"}).status_code == 400  # fermé
    agir(deroulement.demarrer, salle["ens"], sid)

    for n, texte in (("assidu", "Newton converge-t-il toujours ?"), ("retard", "Et la sécante ?")):
        assert client.post(url, headers=qui[n], json={"texte": texte}).status_code == 201
    q1, q2 = (q["id"] for q in client.get(url, headers=qui["ens"]).json())
    vote = f"{url}/{q2}/vote"
    for n in ("assidu", "delegue", "delegue"):  # répété : une seule voix
        assert client.put(vote, headers=qui[n]).status_code == 204
    lues = client.get(url, headers=qui["assidu"]).json()
    assert [(q["id"], q["votes"], q["mon_vote"], q["moi"]) for q in lues] == [
        (q2, 2, True, False), (q1, 0, False, True)
    ]  # fmt: skip
    assert client.delete(vote, headers=qui["delegue"]).status_code == 204
    assert client.get(url, headers=qui["ens"]).json()[0]["votes"] == 1

    r = client.put(f"{url}/{q1}/vote", headers=qui["assidu"])
    assert r.status_code == 400 and r.json()["detail"]["code"] == "vote_propre_question"
    assert client.put(vote, headers=qui["ens"]).status_code == 403
    assert client.post(url, headers=qui["ens"], json={"texte": "x"}).status_code == 403
    assert client.post(f"{url}/{q1}/repondue", headers=qui["assidu"]).status_code == 403
    assert client.put(f"{url}/999/vote", headers=qui["retard"]).status_code == 404
    assert client.get(url, headers=qui["rt"]).status_code == 404
    assert client.post(url, headers=qui["assidu"], json={"texte": " "}).status_code == 400
    assert client.post(url, headers=qui["assidu"], json={"texte": "x" * 301}).status_code == 422

    for _ in range(2):  # répété : sans effet
        assert client.post(f"{url}/{q2}/repondue", headers=qui["ens"]).status_code == 204
    lues = client.get(url, headers=qui["ens"]).json()
    assert [(q["id"], q["repondue"]) for q in lues] == [(q1, False), (q2, True)]  # répondues après

    agir(deroulement.terminer, salle["ens"], sid)
    assert client.put(f"{url}/{q1}/vote", headers=qui["retard"]).status_code == 400
    assert len(client.get(url, headers=qui["assidu"]).json()) == 2


def test_participants(client, salle):  # noqa: F811
    from datetime import timedelta

    from tests.test_deroulement import signaux

    sid, e = salle["seance"], salle["etus"]
    url = f"/seances/{sid}/participants"
    qui = {n: {"Authorization": f"Bearer {j}"} for n, j in salle["jetons"].items()}
    agir(deroulement.demarrer, salle["ens"], sid)
    signaux(sid, e["assidu"], h(11, 8), h(11, 8, 5))  # dernier signal à 8 h 04 30
    signaux(sid, e["retard"], h(11, 8), h(11, 8, 1))  # parti à 8 h 00 30
    salle["montre"].t = h(11, 8, 5)

    r = client.get(url, headers=qui["ens"]).json()
    assert r["inscrits"] == 4  # assidu, retard, absent, délégué (pas RT ni le compte en attente)
    assert [p["en_ligne"] for p in r["participants"]] == [True, False, False, False]
    assert r["participants"][0]["nom"] == f"{e['assidu'].prenom} {e['assidu'].nom}"

    vu = client.get(url, headers=qui["absent"]).json()["participants"]
    assert [(p["en_ligne"], p["moi"]) for p in vu] == [(True, False)]  # les absents sont cachés
    assert client.get(url, headers=qui["rt"]).status_code == 404

    salle["montre"].t = h(11, 8, 5) + timedelta(seconds=60)  # plus de 75 s sans signal
    assert not any(
        p["en_ligne"] for p in client.get(url, headers=qui["ens"]).json()["participants"]
    )
