"""Notifications : calculées à la demande à partir de l'état de l'école, dans le périmètre de
chacun (aucune table : rien à purger, jamais de notification périmée). L'identifiant est stable,
ce qui permet à l'interface de retenir ce qui a déjà été lu."""

from datetime import UTC, datetime, timedelta

from sqlmodel import Session, col, func, select

from app.core import horloge
from app.models import EC, Evaluation, Justificatif, Tentative, Utilisateur
from app.services import evaluations, inscriptions, seances
from app.services.evaluations import fermeture
from app.services.seances import DOUALA


def _utc(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=UTC)


def _heure(d: datetime) -> str:
    return _utc(d).astimezone(DOUALA).strftime("%H h %M")


def _jour(d: datetime) -> str:
    jours = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    local = _utc(d).astimezone(DOUALA)
    return f"{jours[local.weekday()]} {local.day}"


def _n(nombre: int, mot: str) -> str:
    return f"{nombre} {mot}{'s' if nombre > 1 else ''}"


def pour(session: Session, moi: Utilisateur) -> list[dict]:
    maintenant = horloge.maintenant()
    roles = set(moi.codes_roles)
    etudiant = bool(roles & {"etudiant", "delegue"})
    liste: list[dict] = []

    def ajouter(cle: str, titre: str, texte: str, lien: str, quand: datetime) -> None:
        liste.append(
            {"id": cle, "titre": titre, "texte": texte, "lien": lien, "quand": _utc(quand)}
        )

    # Séances : cours commencé (étudiant), cours imminent (enseignant), annulations et reports.
    for s in seances.visibles(
        session, moi, maintenant - timedelta(hours=12), maintenant + timedelta(days=7)
    ):
        ec = session.get(EC, s.ec_id)
        nom = ec.intitule if ec else "Séance"
        debut = _utc(s.debut_prevu)
        if s.statut == "en_cours" and etudiant:
            lieu = f"En salle {s.salle}." if s.mode == "salle" else "Rejoignez le cours en ligne."
            ajouter(
                f"seance-{s.id}-ouverte",
                f"{nom} a commencé",
                lieu,
                f"/cours/{s.id}",
                s.debut_reel or debut,
            )
        elif s.statut in ("annulee", "reportee") and debut >= maintenant:
            quoi = "annulé" if s.statut == "annulee" else "reporté"
            texte = (
                f"Cours du {_jour(debut)} à {_heure(debut)}{f' : {s.motif}' if s.motif else ''}."
            )
            ajouter(f"seance-{s.id}-{s.statut}", f"{nom} {quoi}", texte, "/emploi-du-temps", debut)
        elif (
            s.statut == "planifiee"
            and s.enseignant_id == moi.id
            and maintenant - timedelta(minutes=30) <= debut <= maintenant + timedelta(hours=1)
        ):
            ajouter(
                f"seance-{s.id}-bientot",
                f"Votre cours {nom} commence à {_heure(debut)}",
                "Ouvrez la salle depuis l'accueil.",
                "/",
                debut,
            )

    if etudiant:
        rendues = set(
            session.exec(
                select(Tentative.evaluation_id).where(
                    Tentative.etudiant_id == moi.id, Tentative.statut == "rendue"
                )
            ).all()
        )
        for e, ec in evaluations.de_l_etudiant(session, moi):
            fin = _utc(fermeture(e))
            if _utc(e.ouverture) <= maintenant < fin and e.id not in rendues:
                ajouter(
                    f"cc-{e.id}-ouvert",
                    f"CC ouvert : {e.titre}",
                    f"{ec.intitule}, à rendre avant {_heure(fin)}.",
                    "/cc",
                    e.ouverture,
                )
            elif e.publie_resultats and fin >= maintenant - timedelta(days=30):
                ajouter(
                    f"cc-{e.id}-resultat",
                    f"Résultat publié : {e.titre}",
                    ec.intitule,
                    f"/resultats/{e.id}",
                    fin,
                )
        traites = session.exec(
            select(Justificatif).where(
                Justificatif.etudiant_id == moi.id,
                col(Justificatif.traite_le) >= maintenant - timedelta(days=14),
            )
        ).all()
        for j in traites:
            accepte = j.statut == "accepte"
            ajouter(
                f"justificatif-{j.id}-{j.statut}",
                "Justificatif accepté" if accepte else "Justificatif refusé",
                "L'absence est justifiée." if accepte else (j.commentaire or "Voir le détail."),
                "/presences",
                j.traite_le or j.depose_le,
            )

    if "enseignant" in roles:
        a_publier = session.exec(
            select(Evaluation).where(
                Evaluation.cree_par == moi.id,
                Evaluation.statut == "publiee",
                Evaluation.publie_resultats == False,  # noqa: E712
            )
        ).all()
        for e in a_publier:
            fin = _utc(fermeture(e))
            if fin <= maintenant:
                ajouter(
                    f"cc-{e.id}-a-publier",
                    f"Résultats à publier : {e.titre}",
                    "Corrigez les copies rédigées puis publiez les résultats.",
                    f"/evaluations/{e.id}",
                    fin,
                )

    if roles & {"resp_filiere", "admin"}:
        attente = inscriptions.demandes(session, moi)
        if attente:
            ajouter(
                f"inscriptions-{len(attente)}-{attente[-1][0].id}",
                f"{_n(len(attente), 'inscription')} à valider",
                "Étudiants en attente de validation.",
                "/",
                attente[-1][0].cree_le,
            )

    if roles & {"scolarite", "admin"}:
        nombre, dernier = session.exec(
            select(func.count(), func.max(Justificatif.depose_le)).where(
                Justificatif.statut == "en_attente"
            )
        ).one()
        if nombre:
            ajouter(
                f"justificatifs-{nombre}-{dernier}",
                f"{_n(nombre, 'justificatif')} à examiner",
                "Justificatifs d'absence déposés par les étudiants.",
                "/justificatifs",
                dernier,
            )

    return sorted(liste, key=lambda n: n["quand"], reverse=True)[:30]
