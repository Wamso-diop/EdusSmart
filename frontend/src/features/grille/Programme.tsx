import { useEffect, useId, useState, type ReactNode } from "react";
import { useSearchParams } from "react-router";
import {
  Books,
  ChalkboardTeacher,
  GraduationCap,
  Notebook,
  ShareNetwork,
  WarningCircle,
  type Icon,
} from "@phosphor-icons/react";
import { rolePrincipal, useSession } from "@/features/auth/session";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { AlertesAbsences } from "@/features/presences/AlertesAbsences";
import { Coquille } from "@/prototypes/Coquille";
import "@/features/comptes/comptes.css";
import "./programme.css";

type Departement = components["schemas"]["DepartementPublic"];
type UE = components["schemas"]["UEPublique"];
type EC = components["schemas"]["ECPublic"];
type Heures = components["schemas"]["HeuresEC"];

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const nombre = (n: number) => n.toLocaleString("fr-FR");
const pluriel = (n: number, mot: string, pl = `${mot}s`) => `${nombre(n)} ${n > 1 ? pl : mot}`;

/** Programme publié : Département → Filière → Niveau → Semestre → UE → EC (SPEC F2).
 * L'étudiant voit le sien ; la gestion choisit la filière et le niveau (gardés dans l'URL). */
export default function Programme() {
  const utilisateur = useSession((s) => s.utilisateur)!;
  const etudiant = ["etudiant", "delegue"].includes(rolePrincipal(utilisateur));
  const [params, setParams] = useSearchParams();
  const [departements, setDepartements] = useState<Departement[] | null>(null);
  const [ues, setUes] = useState<UE[] | null>(null);
  const [erreur, setErreur] = useState<string | null>(null);

  const filiereId = (etudiant ? utilisateur.filiere_id : Number(params.get("filiere"))) || null;
  const filiere = departements?.flatMap((d) => d.filieres).find((f) => f.id === filiereId);
  const niveaux = filiere
    ? Array.from({ length: filiere.niveau_max - filiere.niveau_min + 1 }, (_, i) => filiere.niveau_min + i)
    : [];
  const demande = etudiant ? utilisateur.niveau : Number(params.get("niveau"));
  const niveau = demande && niveaux.includes(demande) ? demande : niveaux[0];
  const semestres = niveau ? [2 * niveau - 1, 2 * niveau] : [];
  const semestre = semestres.includes(Number(params.get("semestre"))) ? Number(params.get("semestre")) : semestres[0];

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

  const choisir = (valeurs: Record<string, string | number | null>) =>
    setParams((p) => {
      for (const [cle, v] of Object.entries(valeurs)) {
        if (v === null) p.delete(cle);
        else p.set(cle, String(v));
      }
      return p;
    });

  // Gestion : heures faites et planifiées de la classe, comparées à la grille (hors périmètre : rien).
  const [suivi, setSuivi] = useState<Heures[] | null>(null);
  useEffect(() => {
    if (etudiant || !filiereId || !niveau) return;
    let actuel = true;
    api
      .GET("/seances/heures", { params: { query: { filiere_id: filiereId, niveau } } })
      .then(({ data }) => actuel && setSuivi(data ?? null))
      .catch(() => undefined);
    return () => {
      actuel = false;
      setSuivi(null);
    };
  }, [etudiant, filiereId, niveau]);

  const duNiveau = ues?.filter((u) => semestres.includes(u.semestre)) ?? [];
  const duSemestre = duNiveau.filter((u) => u.semestre === semestre);

  return (
    <Coquille actif={etudiant ? "Mes cours" : "Programme"} role={etudiant ? "etudiant" : "gestion"}>
      <div className="m-salut">
        <h1>{etudiant ? "Mes cours" : "Programme"}</h1>
        <p>
          {etudiant
            ? "Les UE et les EC de votre année, tels que la scolarité les a publiés."
            : "Les UE et les EC publiés, par filière, niveau et semestre."}
        </p>
      </div>

      {!etudiant && (
        <Filtres
          departements={departements}
          filiereId={filiereId}
          niveaux={niveaux}
          niveau={niveau}
          onFiliere={(id) => choisir({ filiere: id, niveau: null, semestre: null })}
          onNiveau={(n) => choisir({ niveau: n, semestre: null })}
        />
      )}

      {erreur && (
        <p className="k-message k-message--erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}

      {etudiant && !filiereId && (
        <p className="m-sec">Votre compte n'est rattaché à aucune filière : adressez-vous à la scolarité.</p>
      )}
      {!etudiant && !filiereId && departements && (
        <p className="m-sec">Choisissez une filière pour voir son programme.</p>
      )}

      {filiere && niveau && ues && (
        <>
          <Bilan
            titre={filiere.sigle ? `${filiere.nom} (${filiere.sigle})` : filiere.nom}
            contexte={`Niveau ${niveau}, semestres ${semestres[0]} et ${semestres[1]}`}
            ues={duNiveau}
          />
          {!etudiant && <AlertesAbsences filiereId={filiere.id} niveau={niveau} />}
          {duNiveau.length > 0 && (
            <div className="p-onglets" role="group" aria-label="Semestre">
              {semestres.map((s) => {
                const credits = duNiveau.filter((u) => u.semestre === s).reduce((t, u) => t + u.credits, 0);
                return (
                  <button
                    key={s}
                    type="button"
                    className="p-onglet"
                    aria-pressed={s === semestre}
                    onClick={() => choisir({ semestre: s })}
                  >
                    Semestre {s}
                    <span>{pluriel(credits, "crédit")}</span>
                  </button>
                );
              })}
            </div>
          )}
          <div className="p-ues">
            {duSemestre.map((u) => (
              <CarteUE key={u.id} ue={u} suivi={suivi} />
            ))}
            {duNiveau.length > 0 && duSemestre.length === 0 && (
              <p className="m-sec">Aucune UE publiée pour le semestre {semestre}.</p>
            )}
          </div>
        </>
      )}
    </Coquille>
  );
}

function Filtres({
  departements,
  filiereId,
  niveaux,
  niveau,
  onFiliere,
  onNiveau,
}: {
  departements: Departement[] | null;
  filiereId: number | null;
  niveaux: number[];
  niveau: number | undefined;
  onFiliere: (id: string) => void;
  onNiveau: (n: number) => void;
}) {
  const id = useId();
  return (
    <div className="p-filtres">
      <div className="p-filtre">
        <label htmlFor={id}>Filière</label>
        <select id={id} className="c-liste" value={filiereId ?? ""} onChange={(e) => onFiliere(e.target.value)}>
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
            <button key={n} type="button" className="p-niveau" aria-pressed={n === niveau} onClick={() => onNiveau(n)}>
              Niveau {n}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

/** Bloc fort : la filière, le niveau et les chiffres de l'année. */
function Bilan({ titre, contexte, ues }: { titre: string; contexte: string; ues: UE[] }) {
  const ecs = [...new Map(ues.flatMap((u) => u.ecs).map((ec) => [ec.id, ec])).values()];
  const somme = (f: (ec: EC) => number) => ecs.reduce((t, ec) => t + f(ec), 0);
  return (
    <section className="p-bloc" aria-labelledby="p-bloc-titre">
      <div className="p-bloc__texte">
        <h2 id="p-bloc-titre">{titre}</h2>
        <p>{ues.length ? contexte : `${contexte} : programme pas encore publié par la scolarité.`}</p>
      </div>
      {ues.length > 0 && (
        <ul className="p-fiche" aria-label="L'année en chiffres">
          <Chiffre icone={GraduationCap} valeur={nombre(ues.reduce((t, u) => t + u.credits, 0))} label="crédits" />
          <Chiffre icone={Books} valeur={nombre(ecs.length)} label="EC" />
          <Chiffre
            icone={ChalkboardTeacher}
            valeur={`${nombre(somme((ec) => ec.cm + ec.td + ec.tp))} h`}
            label="encadrées (CM, TD, TP)"
          />
          <Chiffre icone={Notebook} valeur={`${nombre(somme((ec) => ec.tpe))} h`} label="de travail personnel" />
        </ul>
      )}
    </section>
  );
}

function Chiffre({ icone: Icone, valeur, label }: { icone: Icon; valeur: ReactNode; label: string }) {
  return (
    <li>
      <span className="p-fiche__ico" aria-hidden="true">
        <Icone />
      </span>
      <span>
        <strong>{valeur}</strong> {label}
      </span>
    </li>
  );
}

function CarteUE({ ue, suivi }: { ue: UE; suivi: Heures[] | null }) {
  return (
    <article className="m-carte p-ue" aria-labelledby={`p-ue${ue.id}`}>
      <header className="p-ue__tete">
        <div>
          <h3 id={`p-ue${ue.id}`}>{ue.intitule}</h3>
          <p className="m-sec">
            {ue.code}
            {ue.centre_interet ? `, ${ue.centre_interet.toLowerCase()}` : ""}
          </p>
        </div>
        <p className="p-ue__credits">
          <strong>{nombre(ue.credits)}</strong> {ue.credits > 1 ? "crédits" : "crédit"}
        </p>
      </header>
      <ul className="p-ecs">
        {ue.ecs.map((ec) => (
          <LigneEC key={ec.id} ec={ec} suivi={suivi?.filter((x) => x.ec_id === ec.id)} />
        ))}
      </ul>
    </article>
  );
}

function LigneEC({ ec, suivi }: { ec: EC; suivi?: Heures[] }) {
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
        <p className="p-ec__meta">
          {ec.code}
          {ec.filieres > 1 && (
            <span className="p-partage">
              <ShareNetwork aria-hidden="true" /> commun à {ec.filieres} filières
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
          <dt>Total</dt>
          <dd>{nombre(ec.th)} h</dd>
        </div>
        <div className="p-heures__credits">
          <dt>Crédits</dt>
          <dd>{nombre(ec.credits)}</dd>
        </div>
      </dl>
      {suivi && suivi.length > 0 && <Suivi lignes={suivi} />}
    </li>
  );
}

/** Avancement par type : la barre pleine = heures faites, la barre claire = heures planifiées. */
function Suivi({ lignes }: { lignes: Heures[] }) {
  const part = (h: number, prevu: number) => `${Math.min(prevu ? (h / prevu) * 100 : 0, 100)}%`;
  return (
    <ul className="p-suivi" aria-label="Heures faites et planifiées">
      {lignes.map((x) => (
        <li key={x.type}>
          <span className="p-suivi__type">{x.type}</span>
          <span className="p-suivi__piste" aria-hidden="true">
            <span className="p-suivi__plan" style={{ inlineSize: part(x.realise + x.planifie, x.prevu) }} />
            <span className="p-suivi__fait" style={{ inlineSize: part(x.realise, x.prevu) }} />
          </span>
          <span className="p-suivi__texte">
            <strong>{nombre(x.realise)}</strong> / {nombre(x.prevu)} h faites
            {x.planifie > 0 && <span>, {nombre(x.planifie)} h planifiées</span>}
            {x.realise + x.planifie > x.prevu && <span className="p-suivi__depasse"> (au-delà de la grille)</span>}
          </span>
        </li>
      ))}
    </ul>
  );
}
