"""Banque de questions (SPEC F7) : réservée à l'enseignant qui a une séance dans l'EC."""

from tests.test_deroulement import classe  # noqa: F401  (fixture)
from tests.test_seances import monde  # noqa: F401  (fixture)

QCM = {
    "type": "qcm_multiple",
    "enonce": "Quelles méthodes trouvent une racine ?",
    "bareme": 3,
    "chapitre": "Équations non linéaires",
    "negatifs": True,
    "choix": [
        {"texte": "Newton", "correct": True},
        {"texte": "Dichotomie", "correct": True},
        {"texte": "Simpson", "correct": False},
    ],
}


def test_banque(client, classe, monde, connecter):  # noqa: F811
    url = f"/ecs/{monde['ec']}/questions"
    ens, autre = connecter("ENS1"), connecter("ENS2")
    etu = connecter(classe["etus"]["assidu"].matricule)

    r = client.post(url, headers=ens, json=QCM)
    assert r.status_code == 201
    q = r.json()
    assert (q["negatifs"], [c["correct"] for c in q["choix"]]) == (True, [True, True, False])
    racine = {"type": "courte_nombre", "enonce": "Racine de 2 ?", "attendus": ["1,414", " "]}
    r = client.post(url, headers=ens, json={**racine, "tolerance": 0.001})
    assert r.status_code == 201 and r.json()["attendus"] == ["1,414"]
    r = client.post(url, headers=ens, json={"type": "redigee", "enonce": "Expliquez.", "choix": [
        {"texte": "ignoré", "correct": True}], "negatifs": True})  # fmt: skip
    assert (r.json()["choix"], r.json()["negatifs"]) == ([], False)

    invalides = [
        {**QCM, "choix": QCM["choix"][:1]},  # une seule proposition
        {**QCM, "type": "qcm_unique"},  # deux bonnes réponses
        {**QCM, "choix": [{"texte": "a"}, {"texte": "b"}]},  # aucune bonne réponse
        {**QCM, "type": "vrai_faux"},  # trois propositions
        {**QCM, "choix": [{"texte": " ", "correct": True}, {"texte": "b"}]},
        {"type": "courte_texte", "enonce": "x"},
        {"type": "courte_nombre", "enonce": "x", "attendus": ["pi"]},
        {"type": "redigee", "enonce": "   "},
    ]
    for corps in invalides:
        r = client.post(url, headers=ens, json=corps)
        assert r.status_code == 400 and r.json()["detail"]["code"] == "question_invalide", corps
    assert client.post(url, headers=ens, json={**QCM, "type": "dessin"}).status_code == 422
    assert client.post(url, headers=ens, json={**QCM, "bareme": 0}).status_code == 422

    assert len(client.get(url, headers=ens).json()) == 3
    assert client.get(url, headers=autre).status_code == 404  # pas de séance dans cet EC
    assert client.post(url, headers=autre, json=QCM).status_code == 404
    assert client.get(url, headers=etu).status_code == 403
    assert client.get("/ecs/999999/questions", headers=ens).status_code == 404

    assert client.delete(f"/questions/{q['id']}", headers=autre).status_code == 404
    assert client.delete(f"/questions/{q['id']}", headers=ens).status_code == 204
    assert client.delete(f"/questions/{q['id']}", headers=ens).status_code == 404
    assert len(client.get(url, headers=ens).json()) == 2
