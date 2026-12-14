import { useEffect, useId, useState } from "react";
import { CheckCircle, WarningCircle, X } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import "@/features/comptes/comptes.css";
import "./responsables.css";

type Responsable = components["schemas"]["Responsable"];
type Option = { id: number; nom: string };

/** Les deux rattachements gérés par l'administrateur : responsable → filière, chef → département. */
const GENRES = {
  filieres: {
    liste: "/responsables",
    titre: "Responsables de filière",
    texte: "Chaque responsable valide les inscriptions des filières qui lui sont rattachées.",
    vide: "Aucun compte n'a le rôle de responsable de filière. Créez-le d'abord par l'import des comptes.",
    sans: "Aucune filière : ses demandes ne sont traitées par personne.",
    un: "filière",
    ajouter: "Ajouter une filière…",
  },
  departements: {
    liste: "/chefs",
    titre: "Chefs de département",
    texte: "Chaque chef planifie les séances des filières de son département.",
    vide: "Aucun compte n'a le rôle de chef de département. Créez-le d'abord par l'import des comptes.",
    sans: "Aucun département : il ne peut rien planifier.",
    un: "département",
    ajouter: "Ajouter un département…",
  },
} as const;
type Genre = keyof typeof GENRES;

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";

const libelle = (o: { nom: string; sigle: string | null }) => (o.sigle ? `${o.nom} (${o.sigle})` : o.nom);

/** Administrateur : rattacher chaque responsable à ses filières, ou chaque chef à son département. */
export function Responsables({ genre = "filieres" }: { genre?: Genre }) {
  const g = GENRES[genre];
  const [responsables, setResponsables] = useState<Responsable[] | null>(null);
  const [options, setOptions] = useState<Option[]>([]);
  const [annonce, setAnnonce] = useState<{ ok: boolean; texte: string } | null>(null);

  useEffect(() => {
    Promise.all([api.GET(g.liste), api.GET("/referentiel/filieres")])
      .then(([r, f]) => {
        if (!r.data) return setAnnonce({ ok: false, texte: messageErreur(r.error) });
        setResponsables(r.data);
        const deps = f.data ?? [];
        const brut = genre === "filieres" ? deps.flatMap((d) => d.filieres) : deps;
        setOptions(brut.map((o) => ({ id: o.id, nom: libelle(o) })));
      })
      .catch(() => setAnnonce({ ok: false, texte: HORS_LIGNE }));
  }, [g.liste, genre]);

  const nom = (id: number) => options.find((x) => x.id === id)?.nom ?? `${g.un} ${id}`;

  const changer = async (r: Responsable, cible: number, ajout: boolean) => {
    const chemin = { params: { path: { utilisateur_id: r.id, cible_id: cible } } };
    try {
      const { error, response } =
        genre === "filieres"
          ? ajout
            ? await api.PUT("/responsables/{utilisateur_id}/filieres/{cible_id}", chemin)
            : await api.DELETE("/responsables/{utilisateur_id}/filieres/{cible_id}", chemin)
          : ajout
            ? await api.PUT("/chefs/{utilisateur_id}/departements/{cible_id}", chemin)
            : await api.DELETE("/chefs/{utilisateur_id}/departements/{cible_id}", chemin);
      if (!response.ok) return setAnnonce({ ok: false, texte: messageErreur(error) });
      const suite = ajout ? [...r.perimetre, cible].sort((a, b) => a - b) : r.perimetre.filter((x) => x !== cible);
      setResponsables((l) => l?.map((x) => (x.id === r.id ? { ...x, perimetre: suite } : x)) ?? null);
      const qui = `${r.prenom} ${r.nom}`;
      setAnnonce({ ok: true, texte: ajout ? `${qui} gère maintenant : ${nom(cible)}.` : `${qui} ne gère plus : ${nom(cible)}.` });
    } catch {
      setAnnonce({ ok: false, texte: HORS_LIGNE });
    }
  };

  return (
    <section className="m-carte r-resp" aria-labelledby={`resp-${genre}`}>
      <h2 id={`resp-${genre}`}>{g.titre}</h2>
      <p className="m-sec">{g.texte}</p>
      <div aria-live="polite">
        {annonce && (
          <p className={annonce.ok ? "k-message" : "k-message k-message--erreur"} role={annonce.ok ? undefined : "alert"}>
            {annonce.ok ? <CheckCircle weight="fill" aria-hidden="true" /> : <WarningCircle weight="fill" aria-hidden="true" />}
            {annonce.texte}
          </p>
        )}
      </div>
      {responsables?.length === 0 && (
        <p className="m-sec">{g.vide}</p>
      )}
      <ul className="r-liste">
        {responsables?.map((r) => (
          <LigneResponsable key={r.id} r={r} options={options} genre={genre} nom={nom} onChanger={changer} />
        ))}
      </ul>
    </section>
  );
}

function LigneResponsable({ r, options, genre, nom, onChanger }: {
  r: Responsable;
  options: Option[];
  genre: Genre;
  nom: (id: number) => string;
  onChanger: (r: Responsable, cible: number, ajout: boolean) => Promise<void>;
}) {
  const g = GENRES[genre];
  const id = useId();
  const [choix, setChoix] = useState("");
  const [occupe, setOccupe] = useState(false);
  const libres = options.filter((o) => !r.perimetre.includes(o.id));
  const agir = async (cible: number, ajout: boolean) => {
    setOccupe(true);
    await onChanger(r, cible, ajout);
    setOccupe(false);
    if (ajout) setChoix("");
  };
  return (
    <li>
      <p className="r-qui">{r.prenom} {r.nom}{r.email && <span className="m-sec"> {r.email}</span>}</p>
      {r.perimetre.length === 0 ? (
        <p className="m-sec">{g.sans}</p>
      ) : (
        <ul className="r-filieres" aria-label={`Rattachements de ${r.prenom} ${r.nom}`}>
          {r.perimetre.map((f) => (
            <li key={f}>
              {nom(f)}
              <button type="button" className="r-retirer" disabled={occupe} onClick={() => agir(f, false)}
                aria-label={`Retirer ${nom(f)} à ${r.prenom} ${r.nom}`}>
                <X weight="bold" aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
      )}
      <form className="r-ajout" onSubmit={(e) => { e.preventDefault(); if (choix) void agir(Number(choix), true); }}>
        <label htmlFor={id} className="sr-only">{g.ajouter.replace("…", "")} à {r.prenom} {r.nom}</label>
        <select id={id} className="c-liste" value={choix} onChange={(e) => setChoix(e.target.value)}>
          <option value="">{g.ajouter}</option>
          {libres.map((o) => <option key={o.id} value={o.id}>{o.nom}</option>)}
        </select>
        <button className="m-btn m-btn--trait" type="submit" disabled={!choix || occupe}>Rattacher</button>
      </form>
    </li>
  );
}
