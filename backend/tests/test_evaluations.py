"""Création et publication d'un CC (SPEC F7) : l'enseignant de l'EC, pour les classes de ses
séances ; l'étudiant voit les CC publiés de sa classe."""

from datetime import datetime, timedelta

from sqlmodel import Session, select

from app.core import db
from app.models import AuditLog
from tests.test_banque import QCM
from tests.test_deroulement import classe  # noqa: F401  (fixture)
from tests.test_seances import h, monde  # noqa: F401  (fixture)


def test_creer_et_publier(client, classe, monde, connecter):  # noqa: F811
    ec = monde["ec"]
    ens, autre = connecter("ENS1"), connecter("ENS2")
    etu, rt = (connecter(classe["etus"][n].matricule) for n in ("assidu", "rt"))
    q1 = client.post(f"/ecs/{ec}/questions", headers=ens, json=QCM).json()["id"]
    q2 = client.post(
        f"/ecs/{ec}/questions", headers=ens, json={"type": "redigee", "enonce": "Expliquez."}
    ).json()["id"]

    assert [e["id"] for e in client.get("/ecs/miens", headers=ens).json()] == [ec]
    assert client.get("/ecs/miens", headers=autre).json() == []
    assert client.get("/ecs/miens", headers=etu).status_code == 403

    classes = client.get(f"/ecs/{ec}/classes", headers=ens).json()
    assert [c["libelle"] for c in classes] == ["GL 3"]  # RT 3 n'a pas de séance avec ENS1
    assert client.get(f"/ecs/{ec}/classes", headers=autre).status_code == 404

    cc = {
        "titre": "CC1 Analyse",
        "ouverture": h(20, 8).isoformat(),
        "duree_min": 45,
        "classes": [classes[0]["id"]],
        "questions": [{"question_id": q1}, {"question_id": q2, "points": 7}],
    }
    url = f"/ecs/{ec}/evaluations"
    r = client.post(url, headers=ens, json=cc)
    assert r.status_code == 201, r.text
    e = r.json()
    assert (e["statut"], e["nb_questions"], e["total"], e["classes"]) == (
        "brouillon", 2, 10.0, ["GL 3"]
    )  # fmt: skip
    assert datetime.fromisoformat(e["fermeture"]) == h(20, 8) + timedelta(minutes=45)

    invalides = [
        {**cc, "titre": "  "},
        {**cc, "ouverture": h(1, 8).replace(year=2020).isoformat()},
        {**cc, "classes": []},
        {**cc, "classes": [999]},
        {**cc, "questions": []},
        {**cc, "questions": [{"question_id": q1}, {"question_id": q1}]},
        {**cc, "questions": [{"question_id": 999}]},
        {**cc, "tirage_n": 3},
    ]
    for corps in invalides:
        r = client.post(url, headers=ens, json=corps)
        assert r.status_code == 400 and r.json()["detail"]["code"] == "evaluation_invalide", corps
    assert (
        client.post(url, headers=ens, json={**cc, "ouverture": "2027-01-20T08:00"}).status_code
        == 422
    )
    assert client.post(url, headers=autre, json=cc).status_code == 404
    assert client.post(url, headers=etu, json=cc).status_code == 403

    assert client.get("/evaluations/moi", headers=etu).json() == []  # brouillon : invisible
    pub = f"/evaluations/{e['id']}/publier"
    assert client.post(pub, headers=autre).status_code == 404
    assert client.post(pub, headers=ens).json()["statut"] == "publiee"
    assert client.post(pub, headers=ens).status_code == 409
    with Session(db.engine) as s:
        assert s.exec(select(AuditLog).where(AuditLog.objet_type == "evaluation")).one()

    mes = client.get("/evaluations/moi", headers=etu).json()
    assert [(m["titre"], m["duree_min"]) for m in mes] == [("CC1 Analyse", 45)]
    assert client.get("/evaluations/moi", headers=rt).json() == []  # autre classe
    assert [x["id"] for x in client.get(url, headers=ens).json()] == [e["id"]]
    assert client.get(url, headers=autre).status_code == 404

    # une question utilisée dans un CC ne peut plus être supprimée
    r = client.delete(f"/questions/{q1}", headers=ens)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "conflit_question_utilisee"
