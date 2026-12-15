import { useEffect, useState } from "react";
import { Link } from "react-router";
import { CalendarBlank, CheckCircle, Clock, PencilSimpleLine, WarningCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import { heure } from "@/features/seances/semaine";
import { HORS_LIGNE, jourBref, quand } from "./commun";
import "./cc.css";

type CC = components["schemas"]["MonCC"];
const fr = (n: number) => n.toLocaleString("fr-FR");

/** Étudiant : les CC publiés pour sa classe, ouverts d'abord, puis à venir, puis passés. */
export default function MesCC() {
  const [ccs, setCcs] = useState<CC[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const [maintenant, setMaintenant] = useState(() => Date.now());

  useEffect(() => {
    const minuterie = setInterval(() => setMaintenant(Date.now()), 30_000);
    api
      .GET("/evaluations/moi")
      .then(({ data, error }) => (data ? setCcs(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
    return () => clearInterval(minuterie);
  }, []);

  const ouverts = ccs?.filter((c) => Date.parse(c.ouverture) <= maintenant && maintenant < Date.parse(c.fermeture)) ?? [];
  const aVenir = ccs?.filter((c) => Date.parse(c.ouverture) > maintenant) ?? [];
  const passes = ccs?.filter((c) => Date.parse(c.fermeture) <= maintenant).reverse() ?? [];
  const prochain = ouverts[0] ?? aVenir[0];

  return (
    <Coquille actif="Contrôles continus">
      <div className="m-salut">
        <h1>Contrôles continus</h1>
        <p>
          {ccs &&
            (ouverts.length
              ? `${ouverts.length === 1 ? "Un CC est ouvert" : `${ouverts.length} CC sont ouverts`} en ce moment.`
              : aVenir.length
                ? `${aVenir.length === 1 ? "Un CC à venir" : `${aVenir.length} CC à venir`}.`
                : "Aucun CC à venir.")}
        </p>
      </div>

      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      {!ccs && !erreur && <p className="m-sec">Chargement de vos CC…</p>}

      {ccs && (
        <div className="m-grille">
          <div className="m-col">
            <section className="m-seance" aria-labelledby="prochain-titre">
              <div className="m-seance__principal">
                {prochain ? (
                  <>
                    <p className="m-seance__etat" aria-live="polite">
                      <Clock weight="bold" aria-hidden="true" />
                      {Date.parse(prochain.ouverture) <= maintenant
                        ? `Ouvert, fermeture à ${heure(prochain.fermeture)}`
                        : `Ouvre ${quand(prochain.ouverture).toLowerCase()}`}
                    </p>
                    <h2 id="prochain-titre">{prochain.titre}</h2>
                    <p className="m-seance__meta">{prochain.ec_intitule}</p>
                    <dl className="cc-reperes">
                      <div>
                        <dt>Questions</dt>
                        <dd>{prochain.nb_questions}</dd>
                      </div>
                      <div>
                        <dt>Durée</dt>
                        <dd>{prochain.duree_min} min</dd>
                      </div>
                      <div>
                        <dt>Tentatives</dt>
                        <dd>{prochain.remises} sur {prochain.tentatives}</dd>
                      </div>
                    </dl>
                    <Action cc={prochain} maintenant={maintenant} />
                  </>
                ) : (
                  <>
                    <p className="m-seance__etat">
                      <CalendarBlank weight="bold" aria-hidden="true" />
                      Rien de prévu
                    </p>
                    <h2 id="prochain-titre">Aucun CC programmé</h2>
                    <p className="m-seance__meta">Un CC apparaît ici dès que votre enseignant le publie.</p>
                  </>
                )}
              </div>
            </section>
            {ouverts.length > 1 && <Groupe maintenant={maintenant} titre="Ouverts maintenant" ccs={ouverts.slice(1)} />}
            {aVenir.length > (ouverts.length ? 0 : 1) && (
              <Groupe maintenant={maintenant} titre="À venir" ccs={ouverts.length ? aVenir : aVenir.slice(1)} />
            )}
          </div>
          <div className="m-col">
            <Groupe maintenant={maintenant} titre="Terminés" ccs={passes} vide="Aucun CC terminé pour l'instant." />
          </div>
        </div>
      )}
    </Coquille>
  );
}

function Groupe({ titre, ccs, vide, maintenant }: { titre: string; ccs: CC[]; vide?: string; maintenant: number }) {
  if (!ccs.length && !vide) return null;
  const id = `g-${titre}`;
  return (
    <section className="m-carte cc-carte" aria-labelledby={id}>
      <div className="m-carte__tete">
        <h2 id={id}>{titre}</h2>
      </div>
      {ccs.length === 0 ? (
        <p className="m-sec">{vide}</p>
      ) : (
        <ul className="cc-liste cc-liste--dates">
          {ccs.map((c) => (
            <li key={c.id} className="cc-ligne">
              <time dateTime={c.ouverture}>
                {jourBref(c.ouverture)}
                <span>{heure(c.ouverture)}</span>
              </time>
              <div>
                <p className="m-ec">{c.titre}</p>
                <p className="m-sec">{c.ec_intitule}, {c.nb_questions} questions en {c.duree_min} min.</p>
              </div>
              <Action cc={c} maintenant={maintenant} />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** Ce que l'étudiant peut faire du CC maintenant : composer, reprendre, ou rien (remise faite). */
function Action({ cc, maintenant }: { cc: CC; maintenant: number }) {
  const ouvert = Date.parse(cc.ouverture) <= maintenant && maintenant < Date.parse(cc.fermeture);
  if (cc.tentative_en_cours && ouvert)
    return (
      <div className="m-seance__actions">
        <Link className="m-btn m-btn--cyan" to={`/cc/${cc.id}`}>
          <PencilSimpleLine weight="bold" aria-hidden="true" /> Reprendre ma copie
        </Link>
      </div>
    );
  if (ouvert && cc.remises < cc.tentatives)
    return (
      <div className="m-seance__actions">
        <Link className="m-btn m-btn--cyan" to={`/cc/${cc.id}`}>
          <PencilSimpleLine weight="bold" aria-hidden="true" />
          {cc.remises ? `Nouvelle tentative (${cc.remises + 1} sur ${cc.tentatives})` : "Composer"}
        </Link>
      </div>
    );
  if (cc.note !== null)
    return (
      <Link className="cc-etat cc-etat--lien" to={`/resultats/${cc.id}`}>
        <CheckCircle weight="fill" aria-hidden="true" />
        Note : {fr(cc.note)} sur {fr(cc.total)}
        {cc.remises > 1 ? " (meilleure tentative)" : ""}
      </Link>
    );
  if (cc.remises)
    return (
      <p className="cc-etat">
        <CheckCircle weight="fill" aria-hidden="true" /> Copie remise, en attente des résultats
      </p>
    );
  return null;
}
