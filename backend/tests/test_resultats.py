"""Résultats (SPEC F8) : meilleure copie retenue, statistiques, position, corrigé de l'étudiant,
rien de visible avant publication, refus hors périmètre."""

from tests.test_deroulement import classe, horloge_a  # noqa: F401  (fixture)
from tests.test_passage import choix, preparer
from tests.test_seances import h, monde  # noqa: F401  (fixture)


def test_resultats(client, classe, monde, connecter, monkeypatch):  # noqa: F811
    ens, autre = connecter("ENS1"), connecter("ENS2")
    e = classe["etus"]
    h_etu, h_etu2 = connecter(e["assidu"].matricule), connecter(e["retard"].matricule)
    h_etu3, h_rt = connecter(e["absent"].matricule), connecter(e["rt"].matricule)
    gl3 = client.get(f"/ecs/{monde['ec']}/classes", headers=ens).json()[0]["id"]
    cc, banque = preparer(client, monde, ens, [gl3], tentatives=2, melange=False)
    base = f"/evaluations/{cc['id']}"
    ordre, simpson = "Ordre de Newton ?", "Simpson intègre."
    redigee = banque["Expliquez la convergence."]["id"]

    def composer(qui, reponses):
        t = client.post(f"{base}/tentatives", headers=qui).json()["tentative_id"]
        for enonce, valeur in reponses:
            url = f"/tentatives/{t}/reponses/{banque[enonce]['id']}"
            assert client.put(url, headers=qui, json={"valeur": valeur}).status_code == 200
        assert client.post(f"/tentatives/{t}/rendre", headers=qui).status_code == 200
        return t

    horloge_a(monkeypatch, h(20, 8, 5))
    composer(h_etu, [(ordre, choix(banque, ordre, "1"))])  # 0
    t_etu = composer(
        h_etu,
        [(ordre, choix(banque, ordre, "2")), ("Itérations ?", "10"),
         ("Expliquez la convergence.", "Quadratique.")],
    )  # fmt: skip  # 3 + rédigée
    t_etu2 = composer(
        h_etu2,
        [(ordre, choix(banque, ordre, "3")), (simpson, choix(banque, simpson, "Vrai")),
         ("Expliquez la convergence.", "Je ne sais pas.")],
    )  # fmt: skip  # 1 + rédigée

    assert client.get("/resultats/moi", headers=h_etu).json() == []
    assert client.get(f"/resultats/{cc['id']}", headers=h_etu).status_code == 404
    stats = client.get(f"{base}/statistiques", headers=ens)  # provisoires pour l'enseignant
    assert stats.status_code == 200 and stats.json()["effectif"] == 2
    assert client.get(f"{base}/statistiques", headers=autre).status_code == 404
    assert client.get(f"{base}/statistiques", headers=h_etu).status_code == 403

    horloge_a(monkeypatch, h(20, 9))
    for t, pts in [(t_etu, 1), (t_etu2, 0)]:
        url = f"/tentatives/{t}/reponses/{redigee}/note"
        assert client.put(url, headers=ens, json={"points": pts}).status_code == 200
    assert client.post(f"{base}/publier-resultats", headers=ens).status_code == 200

    s = client.get(f"{base}/statistiques", headers=ens).json()
    assert (s["effectif"], s["total"], s["moyenne"], s["mediane"], s["meilleure"]) == (
        2, 9, 2.5, 2.5, 4
    )  # fmt: skip
    assert s["repartition"] == [0, 1, 0, 0, 1, 0, 0, 0, 0, 0]  # 1/9 et 4/9 du total
    assert {q["enonce"]: q["reussite"] for q in s["questions"]}[ordre] == 0.5

    mes = client.get("/resultats/moi", headers=h_etu).json()
    assert [(r["note"], r["total"], r["moyenne"]) for r in mes] == [(4.0, 9, 2.5)]  # meilleure
    assert client.get("/evaluations/moi", headers=h_etu).json()[0]["note"] == 4.0
    r = client.get(f"/resultats/{cc['id']}", headers=h_etu).json()
    assert (r["note"], r["rang"], r["statut"], r["valide_par"]) == (4.0, 1, "notee", "Jean Mbarga")
    q = {x["enonce"]: x for x in r["questions"]}
    assert (q[ordre]["points"], q[ordre]["max"]) == (2, 2)
    assert [c["correct"] for c in q[ordre]["choix"] if c["texte"] == "2"] == [True]
    assert q["Expliquez la convergence."]["points"] == 1
    assert client.get(f"/resultats/{cc['id']}", headers=h_etu2).json()["rang"] == 2

    r = client.get(f"/resultats/{cc['id']}", headers=h_etu3).json()  # pas de copie
    assert (r["note"], r["rang"], r["statut"], r["questions"]) == (None, None, "sans_copie", [])
    assert client.get("/resultats/moi", headers=h_etu3).json()[0]["note"] is None
    assert client.get(f"/resultats/{cc['id']}", headers=h_rt).status_code == 404  # autre classe
    assert client.get("/resultats/moi", headers=ens).status_code == 403
