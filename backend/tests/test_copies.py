"""Correction d'un CC par l'enseignant : tableau des copies, notation des rédigées,
correction d'une note automatique, audit, publication des résultats, note de l'étudiant."""

from sqlmodel import Session, select

from app.core import db
from app.models import AuditLog
from tests.test_deroulement import classe, horloge_a  # noqa: F401  (fixture)
from tests.test_passage import choix, preparer
from tests.test_seances import h, monde  # noqa: F401  (fixture)


def test_correction_et_publication(client, classe, monde, connecter, monkeypatch):  # noqa: F811
    ens, autre = connecter("ENS1"), connecter("ENS2")
    e = classe["etus"]
    h_etu, h_etu2 = connecter(e["assidu"].matricule), connecter(e["retard"].matricule)
    gl3 = client.get(f"/ecs/{monde['ec']}/classes", headers=ens).json()[0]["id"]
    cc, banque = preparer(client, monde, ens, [gl3])
    base = f"/evaluations/{cc['id']}"

    horloge_a(monkeypatch, h(20, 8, 10))
    t1 = client.post(f"{base}/tentatives", headers=h_etu).json()["tentative_id"]
    t2 = client.post(f"{base}/tentatives", headers=h_etu2).json()["tentative_id"]

    def rep(enonce, valeur, qui=h_etu, t=t1):
        url = f"/tentatives/{t}/reponses/{banque[enonce]['id']}"
        assert client.put(url, headers=qui, json={"valeur": valeur}).status_code == 200

    rep("Ordre de Newton ?", choix(banque, "Ordre de Newton ?", "2"))
    rep("Méthodes de racine ?", choix(banque, "Méthodes de racine ?", "Newton", "Simpson"))
    rep("Simpson intègre.", choix(banque, "Simpson intègre.", "Vrai"))
    rep("Itérations ?", "10")
    rep("Méthode de la tangente ?", "Newton")
    rep("Expliquez la convergence.", "Quadratique.")
    assert client.post(f"/tentatives/{t1}/rendre", headers=h_etu).status_code == 200
    rep("Itérations ?", "10", qui=h_etu2, t=t2)

    tab = client.get(f"{base}/copies", headers=ens)
    assert tab.status_code == 200, tab.text
    tab = tab.json()
    # GL 3 : assidu, retard, absent, délégué (l'inscription en attente ne compte pas)
    assert (tab["inscrits"], len(tab["sans_copie"]), tab["publie_resultats"]) == (4, 2, False)
    par_id = {c["tentative_id"]: c for c in tab["copies"]}
    assert (par_id[t1]["statut"], par_id[t1]["note"], par_id[t1]["a_corriger"]) == (
        "rendue",
        5.0,
        1,
    )
    assert par_id[t2]["statut"] == "en_cours"
    assert client.get(f"{base}/copies", headers=autre).status_code == 404
    assert client.get(f"{base}/copies", headers=h_etu).status_code == 403
    assert client.get(f"/tentatives/{t1}/correction", headers=autre).status_code == 404

    redigee = banque["Expliquez la convergence."]["id"]
    note = f"/tentatives/{t2}/reponses/{redigee}/note"
    r = client.put(note, headers=ens, json={"points": 1})
    assert r.json()["detail"]["code"] == "conflit_copie_en_cours"
    r = client.post(f"{base}/publier-resultats", headers=ens)
    assert r.json()["detail"]["code"] == "conflit_cc_en_cours"

    horloge_a(monkeypatch, h(20, 9))  # créneau fermé : la copie de etu2 est remise d'office
    tab = client.get(f"{base}/copies", headers=ens).json()
    assert {c["tentative_id"]: c["statut"] for c in tab["copies"]}[t2] == "rendue"
    r = client.post(f"{base}/publier-resultats", headers=ens)
    assert r.json()["detail"]["code"] == "conflit_copies_a_corriger"

    copie = client.get(f"/tentatives/{t1}/correction", headers=ens).json()
    q = {x["enonce"]: x for x in copie["questions"]}
    assert len(copie["questions"]) == 6 and copie["total"] == 9
    assert q["Expliquez la convergence."]["points"] is None
    assert q["Expliquez la convergence."]["reponse"] == "Quadratique."
    assert [c["correct"] for c in q["Ordre de Newton ?"]["choix"] if c["texte"] == "2"] == [True]

    note = f"/tentatives/{t1}/reponses/{redigee}/note"
    assert client.put(note, headers=ens, json={"points": 0.5}).json()["note"] == 5.5
    r = client.put(note, headers=ens, json={"points": 2})  # barème : 1 point
    assert r.status_code == 400 and r.json()["detail"]["code"] == "note_invalide"
    assert client.put(note, headers=autre, json={"points": 1}).status_code == 404
    multiple = banque["Méthodes de racine ?"]["id"]
    r = client.put(f"/tentatives/{t1}/reponses/{multiple}/note", headers=ens, json={"points": 1.5})
    assert r.json()["note"] == 7.0  # correction d'une note automatique
    r = client.put(f"/tentatives/{t1}/reponses/999999/note", headers=ens, json={"points": 1})
    assert r.status_code == 404
    with Session(db.engine) as s:
        journal = s.exec(select(AuditLog).where(AuditLog.action == "noter")).all()
        assert len(journal) == 2

    assert client.get("/evaluations/moi", headers=h_etu).json()[0]["notes"] == []
    r = client.post(f"{base}/publier-resultats", headers=ens)
    assert r.status_code == 200, r.text
    assert client.post(f"{base}/publier-resultats", headers=ens).status_code == 409
    r = client.put(note, headers=ens, json={"points": 1})
    assert r.json()["detail"]["code"] == "conflit_resultats_publies"
    mes = client.get("/evaluations/moi", headers=h_etu).json()[0]
    assert (mes["notes"], mes["total"]) == ([7.0], 9)
    assert client.get("/evaluations/moi", headers=h_etu2).json()[0]["notes"] == [1.0]
