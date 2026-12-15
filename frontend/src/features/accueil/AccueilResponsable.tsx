import { useEffect, useState } from "react";
import { Link } from "react-router";
import { ArrowClockwise, CheckCircle, Clock, Plus, WarningCircle, XCircle } from "@phosphor-icons/react";
import { Coquille } from "@/prototypes/Coquille";
import { useSession } from "@/features/auth/session";
import { Demandes } from "@/features/inscriptions/Demandes";
import { ajouter, debutDu, etatSeance, heure, jourCourt, jourDe, lundi, nomDuJour } from "@/features/seances/semaine";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import "@/features/comptes/comptes.css";
import "./accueil.css";

type Seance = components["schemas"]["SeancePublique"];

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const classes = (s: Seance) => s.classes.map((c) => `${c.filiere} ${c.niveau}`).join(", ");
const lieu = (s: Seance) => (s.mode === "en_ligne" ? "en ligne" : s.mode === "hybride" ? `hybride, ${s.salle}` : `en salle ${s.salle}`);
const nb = (n: number, mot: string) => `${n} ${n > 1 ? `${mot}s` : mot}`;

/** Responsable de filière et chef de département : la semaine de leur périmètre (l'API /seances
 * ne renvoie que celui-ci), les séances du jour, les changements, et les inscriptions à valider. */
export default function AccueilResponsable() {
  const u = useSession((s) => s.utilisateur);
  const chef = u?.roles.includes("chef_departement");
  const [seances, setSeances] = useState<Seance[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [maintenant, setMaintenant] = useState(() => Date.now());
  const aujourdhui = jourDe(new Date(maintenant));
  const debut = lundi(aujourdhui);

  useEffect(() => {
    const minuterie = setInterval(() => setMaintenant(Date.now()), 30_000);
    return () => clearInterval(minuterie);
  }, []);

  useEffect(() => {
    api
      .GET("/seances", { params: { query: { du: debutDu(debut), au: debutDu(ajouter(debut, 7)) } } })
      .then(({ data, error }) => (data ? setSeances(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
  }, [debut]);

  const tenues = seances?.filter((s) => s.statut !== "annulee") ?? [];
  const duJour = seances?.filter((s) => jourDe(new Date(s.debut)) === aujourdhui) ?? [];
  const annulees = seances?.filter((s) => s.statut === "annulee") ?? [];
  const reportees = tenues.filter((s) => s.motif);
  const heures = tenues.reduce((t, s) => t + (Date.parse(s.fin) - Date.parse(s.debut)) / 3_600_000, 0);
  const nbJour = duJour.filter((s) => s.statut !== "annulee").length;

  return (
    <Coquille actif="Accueil" role="gestion">
      <div className="m-salut">
        <h1>Bonjour, {u?.prenom || u?.nom}</h1>
        <p>
          {nomDuJour(aujourdhui)}.{" "}
          {seances &&
            (nbJour === 0
              ? `Aucune séance aujourd'hui dans votre ${chef ? "département" : "filière"}.`
              : `${nb(nbJour, "séance")} aujourd'hui dans votre ${chef ? "département" : "filière"}.`)}
        </p>
      </div>

      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}

      <div className="m-grille">
        <div className="m-col">
          {seances && (
            <section className="m-seance a-semaine" aria-labelledby="semaine-titre">
              <div className="m-seance__principal">
                <h2 id="semaine-titre" className="num">{nb(tenues.length, "séance")} cette semaine</h2>
                <p className="m-seance__meta">
                  Du {jourCourt(debut)} au {jourCourt(ajouter(debut, 6))} : {heures.toLocaleString("fr-FR", { maximumFractionDigits: 1 })} h de cours,{" "}
                  {annulees.length ? nb(annulees.length, "annulée") : "aucune annulée"},{" "}
                  {reportees.length ? nb(reportees.length, "reportée") : "aucune reportée"}.
                </p>
                <div className="m-seance__actions">
                  {chef ? (
                    <>
                      <Link className="m-btn m-btn--cyan" to="/emploi-du-temps/planifier">
                        <Plus weight="bold" aria-hidden="true" />
                        Planifier une séance
                      </Link>
                      <Link className="m-btn m-btn--contour" to="/emploi-du-temps">Emploi du temps</Link>
                    </>
                  ) : (
                    <>
                      <Link className="m-btn m-btn--cyan" to="/emploi-du-temps">Emploi du temps</Link>
                      <Link className="m-btn m-btn--contour" to="/programme">Programme</Link>
                    </>
                  )}
                </div>
              </div>
            </section>
          )}

          {seances && (
            <section className="m-carte m-jour-carte" aria-labelledby="jour-titre">
              <div className="m-carte__tete">
                <h2 id="jour-titre">Aujourd'hui</h2>
                <Link className="m-lien" to="/emploi-du-temps">Toute la semaine</Link>
              </div>
              {duJour.length === 0 ? (
                <p className="m-sec">Aucune séance planifiée aujourd'hui.</p>
              ) : (
                <ol className="m-jour">
                  {duJour.map((s) => {
                    const annulee = s.statut === "annulee";
                    const finie = Date.parse(s.fin) <= maintenant;
                    return (
                      <li key={s.id} className={finie || annulee ? "m-passe" : ""}>
                        <time dateTime={s.debut}>
                          {heure(s.debut)}
                          <span>{heure(s.fin)}</span>
                        </time>
                        <div>
                          <p className="m-ec">{s.ec_intitule}</p>
                          <p className="m-sec">{s.type}, {classes(s)}, {s.enseignant}, {lieu(s)}</p>
                        </div>
                        <span className={`m-jour__etat${annulee ? " m-jour__etat--annulee" : finie ? " m-jour__etat--ok" : ""}`}>
                          {annulee ? <XCircle weight="fill" aria-hidden="true" /> : finie ? <CheckCircle weight="fill" aria-hidden="true" /> : <Clock aria-hidden="true" />}
                          {annulee ? "Annulée" : etatSeance(s.debut, s.fin, maintenant)}
                        </span>
                      </li>
                    );
                  })}
                </ol>
              )}
            </section>
          )}
        </div>

        <div className="m-col">
          {u?.roles.includes("resp_filiere") && <div className="a-demandes"><Demandes /></div>}
          {seances && (
            <section className="m-carte m-suite" aria-labelledby="changements-titre">
              <div className="m-carte__tete">
                <h2 id="changements-titre">Changements de la semaine</h2>
              </div>
              {annulees.length + reportees.length === 0 ? (
                <p className="m-sec">Aucune séance annulée ni reportée cette semaine.</p>
              ) : (
                <ol className="m-jour">
                  {[...annulees, ...reportees].sort((a, b) => Date.parse(a.debut) - Date.parse(b.debut)).map((s) => (
                    <li key={s.id}>
                      <time dateTime={s.debut}>
                        {heure(s.debut)}
                        <span>{nomDuJour(jourDe(new Date(s.debut))).split(" ")[0]}</span>
                      </time>
                      <div>
                        <p className="m-ec">{s.ec_intitule}</p>
                        <p className="m-sec">{s.type}, {classes(s)}</p>
                        <p className={`m-jour__etat${s.statut === "annulee" ? " m-jour__etat--annulee" : ""}`}>
                          {s.statut === "annulee" ? <XCircle weight="fill" aria-hidden="true" /> : <ArrowClockwise weight="bold" aria-hidden="true" />}
                          {s.statut === "annulee" ? "Annulée" : "Reportée"} : {s.motif}
                        </p>
                      </div>
                    </li>
                  ))}
                </ol>
              )}
            </section>
          )}
        </div>
      </div>
      {!seances && !erreur && <p className="m-sec">Chargement de la semaine…</p>}
    </Coquille>
  );
}
