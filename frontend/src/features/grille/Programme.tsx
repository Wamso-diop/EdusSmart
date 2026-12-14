import { useEffect, useId, useState } from "react";
import { useSearchParams } from "react-router";
import { ShareNetwork, WarningCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import "@/features/comptes/comptes.css";
import "./programme.css";

type Departement = components["schemas"]["DepartementPublic"];
type UE = components["schemas"]["UEPublique"];
type EC = components["schemas"]["ECPublic"];

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const nombre = (n: number) => n.toLocaleString("fr-FR");

/** Programme publié : Département → Filière → Niveau → UE → EC (SPEC F2). Filtre gardé dans l'URL. */
export default function Programme() {
  const [params, setParams] = useSearchParams();
  const [departements, setDepartements] = useState<Departement[] | null>(null);
  const [ues, setUes] = useState<UE[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);
  const idFiliere = useId();

  const filiereId = Number(params.get("filiere")) || null;
  const filieres = departements?.flatMap((d) => d.filieres) ?? [];
  const filiere = filieres.find((f) => f.id === filiereId);
  const niveaux = filiere
    ? Array.from({ length: filiere.niveau_max - filiere.niveau_min + 1 }, (_, i) => filiere.niveau_min + i)
    : [];
  const niveauDemande = Number(params.get("niveau"));
  const niveau = niveaux.includes(niveauDemande) ? niveauDemande : niveaux[0];

  useEffect(() => {
    api
      .GET("/referentiel/filieres")
      .then(({ data, error }) => (data ? setDepartements(data) : setErreur(messageErreur(error))))
      .catch(() => setErreur(HORS_LIGNE));
  }, []);

  useEffect(() => {
    if (!filiereId) return;
    let actuel = true; // une réponse lente d'une autre filière ne remplace pas la bonne
    api
      .GET("/grille/filieres/{filiere_id}", { params: { path: { filiere_id: filiereId } } })
      .then(({ data, error }) => {
        if (!actuel) return;
        if (data) setUes(data);
        else setErreur(messageErreur(error));
      })
      .catch(() => actuel && setErreur(HORS_LIGNE));
    return () => {
      actuel = false;
      setUes(null);
      setErreur(null);
    };
  }, [filiereId]);

  const choisir = (cle: string, valeur: string | number) =>
    setParams((p) => {
      p.set(cle, String(valeur));
      if (cle === "filiere") p.delete("niveau");
      return p;
    });

  const semestres = niveau ? [2 * niveau - 1, 2 * niveau] : [];

  return (
    <Coquille actif="Programme" role="gestion">
      <div className="m-salut">
        <h1>Programme</h1>
        <p>Les UE et les EC publiés, par filière, niveau et semestre.</p>
      </div>

      <div className="p-filtres">
        <div className="c-champ">
          <label htmlFor={idFiliere}>Filière</label>
          <select id={idFiliere} className="c-liste" value={filiereId ?? ""} onChange={(e) => choisir("filiere", e.target.value)}>
            <option value="" disabled>
              {departements ? "Choisir une filière" : "Chargement…"}
            </option>
            {departements?.map((d) => (
              <optgroup key={d.id} label={d.nom}>
                {d.filieres.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.sigle ? `${f.nom} (${f.sigle})` : f.nom}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </div>
        {niveaux.length > 0 && (
          <div className="p-niveaux" role="group" aria-label="Niveau">
            {niveaux.map((n) => (
              <button key={n} type="button" className="p-niveau" aria-pressed={n === niveau} onClick={() => choisir("niveau", n)}>
                Niveau {n}
              </button>
            ))}
          </div>
        )}
      </div>

      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}

      {filiere && ues && (
        <div className="p-semestres">
          {semestres.map((s) => {
            const liste = ues.filter((u) => u.semestre === s);
            const credits = liste.reduce((t, u) => t + u.credits, 0);
            return (
              <section key={s} className="p-semestre" aria-labelledby={`p-s${s}`}>
                <h2 id={`p-s${s}`}>
                  Semestre {s} <span className="m-sec">{liste.length ? `${nombre(credits)} crédits` : ""}</span>
                </h2>
                {liste.length === 0 ? (
                  <p className="m-sec">Aucune UE publiée pour ce semestre.</p>
                ) : (
                  liste.map((u) => <CarteUE key={u.id} ue={u} />)
                )}
              </section>
            );
          })}
        </div>
      )}
      {!filiereId && departements && <p className="m-sec">Choisissez une filière pour voir son programme.</p>}
    </Coquille>
  );
}

function CarteUE({ ue }: { ue: UE }) {
  return (
    <article className="m-carte p-ue" aria-labelledby={`p-ue${ue.id}`}>
      <header className="p-ue__tete">
        <h3 id={`p-ue${ue.id}`}>{ue.intitule}</h3>
        <p className="m-sec">
          {ue.code}, {nombre(ue.credits)} crédits{ue.centre_interet ? `, ${ue.centre_interet.toLowerCase()}` : ""}
        </p>
      </header>
      <ul className="p-ecs">
        {ue.ecs.map((ec) => (
          <LigneEC key={ec.id} ec={ec} />
        ))}
      </ul>
    </article>
  );
}

function LigneEC({ ec }: { ec: EC }) {
  const heures: [string, number][] = [
    ["CM", ec.cm],
    ["TD", ec.td],
    ["TP", ec.tp],
    ["TPE", ec.tpe],
  ];
  return (
    <li className="p-ec">
      <div className="p-ec__nom">
        <p className="p-ec__intitule">{ec.intitule}</p>
        <p className="m-sec">
          {ec.code}
          {ec.filieres > 1 && (
            <span className="p-partage">
              <ShareNetwork aria-hidden="true" /> partagé par {ec.filieres} filières
            </span>
          )}
        </p>
      </div>
      <dl className="p-heures">
        {heures.map(([nom, h]) => (
          <div key={nom}>
            <dt>{nom}</dt>
            <dd>{nombre(h)}</dd>
          </div>
        ))}
        <div className="p-heures__total">
          <dt>TH</dt>
          <dd>{nombre(ec.th)}</dd>
        </div>
        <div className="p-heures__total">
          <dt>Crédits</dt>
          <dd>{nombre(ec.credits)}</dd>
        </div>
      </dl>
    </li>
  );
}
