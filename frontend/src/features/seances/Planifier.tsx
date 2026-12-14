import { useEffect, useId, useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate } from "react-router";
import { ArrowLeft, WarningCircle } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { Coquille } from "@/prototypes/Coquille";
import "@/features/comptes/comptes.css";
import { ajouter, jourDe } from "./semaine";
import "./emploi.css";

type Departement = components["schemas"]["DepartementPublic"];
type UE = components["schemas"]["UEPublique"];
type Enseignant = components["schemas"]["EnseignantChoix"];
type Type = "CM" | "TD" | "TP";
type Mode = "en_ligne" | "salle" | "hybride";

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";
const MODES: [Mode, string][] = [["en_ligne", "En ligne"], ["salle", "En salle"], ["hybride", "Hybride"]];
const HEURES: Record<Type, "cm" | "td" | "tp"> = { CM: "cm", TD: "td", TP: "tp" };

/** Chef de département : planifier une séance pour une classe (SPEC F3, heures libres). */
export default function Planifier() {
  const naviguer = useNavigate();
  const [departements, setDepartements] = useState<Departement[] | null>(null);
  const [enseignants, setEnseignants] = useState<Enseignant[]>([]);
  const [ues, setUes] = useState<UE[] | null>(null);
  const [filiereId, setFiliereId] = useState<number | null>(null);
  const [niveau, setNiveau] = useState<number | null>(null);
  const [ecId, setEcId] = useState<number | null>(null);
  const [type, setType] = useState<Type | null>(null);
  const [enseignantId, setEnseignantId] = useState("");
  const [date, setDate] = useState(() => ajouter(jourDe(new Date()), 1));
  const [debut, setDebut] = useState("08:00");
  const [fin, setFin] = useState("10:00");
  const [mode, setMode] = useState<Mode>("en_ligne");
  const [salle, setSalle] = useState("");
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);

  useEffect(() => {
    Promise.all([api.GET("/referentiel/filieres"), api.GET("/seances/enseignants")])
      .then(([d, e]) => {
        if (!d.data || !e.data) return setErreur(messageErreur(d.error ?? e.error));
        setDepartements(d.data);
        setEnseignants(e.data);
      })
      .catch(() => setErreur(HORS_LIGNE));
  }, []);

  useEffect(() => {
    if (!filiereId) return;
    let actuel = true;
    api
      .GET("/grille/filieres/{filiere_id}", { params: { path: { filiere_id: filiereId } } })
      .then(({ data, error }) => actuel && (data ? setUes(data) : setErreur(messageErreur(error))))
      .catch(() => actuel && setErreur(HORS_LIGNE));
    return () => {
      actuel = false;
      setUes(null);
    };
  }, [filiereId]);

  const filiere = departements?.flatMap((d) => d.filieres).find((f) => f.id === filiereId);
  const niveaux = filiere ? Array.from({ length: filiere.niveau_max - filiere.niveau_min + 1 }, (_, i) => filiere.niveau_min + i) : [];
  const semestres = niveau ? [2 * niveau - 1, 2 * niveau] : [];
  const duNiveau = ues?.filter((u) => semestres.includes(u.semestre)) ?? [];
  const ec = duNiveau.flatMap((u) => u.ecs).find((e) => e.id === ecId);
  const types = (["CM", "TD", "TP"] as Type[]).filter((t) => ec && ec[HEURES[t]] > 0);
  const avecSalle = mode !== "en_ligne";

  const soumettre = async (e: FormEvent) => {
    e.preventDefault();
    setErreur(null);
    if (!filiereId || !niveau || !ec || !type || !enseignantId) return setErreur("Choisissez la classe, l'EC, le type et l'enseignant.");
    if (fin <= debut) return setErreur("L'heure de fin doit suivre l'heure de début.");
    if (avecSalle && !salle.trim()) return setErreur("Indiquez la salle.");
    setEnvoi(true);
    try {
      const { data, error } = await api.POST("/seances", {
        body: {
          ec_id: ec.id,
          type,
          enseignant_id: Number(enseignantId),
          classes: [{ filiere_id: filiereId, niveau }],
          // Heure de Douala, UTC+1 toute l'année (voir semaine.ts).
          debut: `${date}T${debut}:00+01:00`,
          fin: `${date}T${fin}:00+01:00`,
          mode,
          salle: avecSalle ? salle.trim() : null,
        },
      });
      if (!data) return setErreur(messageErreur(error));
      naviguer(`/emploi-du-temps?semaine=${date}`, { state: { planifiee: `${data.type} ${data.ec_intitule}` } });
    } catch {
      setErreur(HORS_LIGNE);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <Coquille actif="Emploi du temps" role="gestion">
      <div className="m-salut">
        <Link to="/emploi-du-temps" className="pl-retour">
          <ArrowLeft aria-hidden="true" /> Emploi du temps
        </Link>
        <h1>Planifier une séance</h1>
        <p>La séance apparaît aussitôt dans l'emploi du temps de la classe et de l'enseignant.</p>
      </div>

      <form className="m-carte pl-form" onSubmit={soumettre} noValidate>
        <Bloc titre="Classe">
          <Liste label="Filière" value={filiereId ?? ""} onChange={(v) => { setFiliereId(Number(v) || null); setNiveau(null); setEcId(null); setType(null); }}>
            <option value="" disabled>{departements ? "Choisir une filière" : "Chargement…"}</option>
            {departements?.map((d) => (
              <optgroup key={d.id} label={d.nom}>
                {d.filieres.map((f) => <option key={f.id} value={f.id}>{f.sigle ? `${f.nom} (${f.sigle})` : f.nom}</option>)}
              </optgroup>
            ))}
          </Liste>
          {niveaux.length > 0 && (
            <Segments label="Niveau" valeurs={niveaux.map((n) => [n, `Niveau ${n}`])} choix={niveau} onChoix={(n) => { setNiveau(n); setEcId(null); setType(null); }} />
          )}
        </Bloc>

        {niveau && (
          <Bloc titre="Enseignement">
            {ues && duNiveau.length === 0 && <p className="m-sec">Aucun EC publié pour ce niveau : la grille doit d'abord être publiée.</p>}
            {duNiveau.length > 0 && (
              <Liste label="EC" value={ecId ?? ""} onChange={(v) => { setEcId(Number(v) || null); setType(null); }}>
                <option value="" disabled>Choisir un EC</option>
                {semestres.map((s) => (
                  <optgroup key={s} label={`Semestre ${s}`}>
                    {duNiveau.filter((u) => u.semestre === s).flatMap((u) => u.ecs).map((e) => (
                      <option key={e.id} value={e.id}>{e.code} · {e.intitule}</option>
                    ))}
                  </optgroup>
                ))}
              </Liste>
            )}
            {ec && (
              <Segments
                label="Type"
                valeurs={types.map((t) => [t, `${t} · ${ec[HEURES[t]]} h`])}
                choix={type}
                onChoix={setType}
              />
            )}
            <Liste label="Enseignant" value={enseignantId} onChange={setEnseignantId}>
              <option value="" disabled>Choisir un enseignant</option>
              {enseignants.map((x) => <option key={x.id} value={x.id}>{x.nom} {x.prenom}</option>)}
            </Liste>
          </Bloc>
        )}

        {niveau && (
          <Bloc titre="Horaire et lieu">
            <div className="pl-horaire">
              <Saisie label="Date" type="date" value={date} onChange={setDate} />
              <Saisie label="Début" type="time" value={debut} onChange={setDebut} step={300} />
              <Saisie label="Fin" type="time" value={fin} onChange={setFin} step={300} />
            </div>
            <Segments label="Mode" valeurs={MODES} choix={mode} onChoix={setMode} />
            {avecSalle && <Saisie label="Salle" value={salle} onChange={setSalle} maxLength={60} placeholder="Amphi 300, B12…" />}
          </Bloc>
        )}

        <div aria-live="assertive">
          {erreur && (
            <p className="k-message k-message--erreur" role="alert">
              <WarningCircle weight="fill" aria-hidden="true" />
              {erreur}
            </p>
          )}
        </div>
        <button className="m-btn m-btn--encre" type="submit" disabled={envoi || !niveau}>
          {envoi ? "Planification…" : "Planifier la séance"}
        </button>
      </form>
    </Coquille>
  );
}

function Bloc({ titre, children }: { titre: string; children: ReactNode }) {
  return (
    <fieldset className="pl-bloc">
      <legend>{titre}</legend>
      {children}
    </fieldset>
  );
}

function Liste({ label, value, onChange, children }: { label: string; value: string | number; onChange: (v: string) => void; children: ReactNode }) {
  const id = useId();
  return (
    <div className="pl-champ">
      <label htmlFor={id}>{label}</label>
      <select id={id} className="c-liste" value={value} onChange={(e) => onChange(e.target.value)}>{children}</select>
    </div>
  );
}

function Saisie({ label, onChange, ...input }: { label: string; onChange: (v: string) => void } & Omit<React.InputHTMLAttributes<HTMLInputElement>, "onChange">) {
  const id = useId();
  return (
    <div className="pl-champ">
      <label htmlFor={id}>{label}</label>
      <input id={id} className="c-liste" {...input} onChange={(e) => onChange(e.target.value)} />
    </div>
  );
}

function Segments<T extends string | number>({ label, valeurs, choix, onChoix }: {
  label: string;
  valeurs: [T, string][];
  choix: T | null;
  onChoix: (v: T) => void;
}) {
  return (
    <div className="pl-champ">
      <span className="pl-label">{label}</span>
      <div className="pl-segments" role="group" aria-label={label}>
        {valeurs.map(([v, texte]) => (
          <button key={v} type="button" aria-pressed={v === choix} onClick={() => onChoix(v)}>{texte}</button>
        ))}
      </div>
    </div>
  );
}
