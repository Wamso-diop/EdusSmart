import { useEffect, useId, useState } from "react";
import { CheckCircle, WarningCircle, X } from "@phosphor-icons/react";
import { api, messageErreur } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import "@/features/comptes/comptes.css";
import "./responsables.css";

type Responsable = components["schemas"]["Responsable"];
type Filiere = components["schemas"]["FilierePublique"];

const HORS_LIGNE = "Pas de connexion internet. Réessayez quand le réseau revient.";

/** Administrateur : rattacher chaque responsable aux filières dont il valide les inscriptions. */
export function Responsables() {
  const [responsables, setResponsables] = useState<Responsable[] | null>(null);
  const [filieres, setFilieres] = useState<Filiere[]>([]);
  const [annonce, setAnnonce] = useState<{ ok: boolean; texte: string } | null>(null);

  useEffect(() => {
    Promise.all([api.GET("/responsables"), api.GET("/referentiel/filieres")])
      .then(([r, f]) => {
        if (!r.data) return setAnnonce({ ok: false, texte: messageErreur(r.error) });
        setResponsables(r.data);
        setFilieres(f.data?.flatMap((d) => d.filieres) ?? []);
      })
      .catch(() => setAnnonce({ ok: false, texte: HORS_LIGNE }));
  }, []);

  const nom = (id: number) => {
    const f = filieres.find((x) => x.id === id);
    return f ? (f.sigle ? `${f.nom} (${f.sigle})` : f.nom) : `Filière ${id}`;
  };

  const changer = async (r: Responsable, filiere: number, ajout: boolean) => {
    const chemin = { params: { path: { utilisateur_id: r.id, filiere_id: filiere } } };
    try {
      const { error, response } = ajout
        ? await api.PUT("/responsables/{utilisateur_id}/filieres/{filiere_id}", chemin)
        : await api.DELETE("/responsables/{utilisateur_id}/filieres/{filiere_id}", chemin);
      if (!response.ok) return setAnnonce({ ok: false, texte: messageErreur(error) });
      const suite = ajout ? [...r.filieres, filiere].sort((a, b) => a - b) : r.filieres.filter((x) => x !== filiere);
      setResponsables((l) => l?.map((x) => (x.id === r.id ? { ...x, filieres: suite } : x)) ?? null);
      const qui = `${r.prenom} ${r.nom}`;
      setAnnonce({ ok: true, texte: ajout ? `${qui} gère maintenant : ${nom(filiere)}.` : `${qui} ne gère plus : ${nom(filiere)}.` });
    } catch {
      setAnnonce({ ok: false, texte: HORS_LIGNE });
    }
  };

  return (
    <section className="m-carte r-resp" aria-labelledby="resp-titre">
      <h2 id="resp-titre">Responsables de filière</h2>
      <p className="m-sec">Chaque responsable valide les inscriptions des filières qui lui sont rattachées.</p>
      <div aria-live="polite">
        {annonce && (
          <p className={annonce.ok ? "k-message" : "k-message k-message--erreur"} role={annonce.ok ? undefined : "alert"}>
            {annonce.ok ? <CheckCircle weight="fill" aria-hidden="true" /> : <WarningCircle weight="fill" aria-hidden="true" />}
            {annonce.texte}
          </p>
        )}
      </div>
      {responsables?.length === 0 && (
        <p className="m-sec">Aucun compte n'a le rôle de responsable de filière. Créez-le d'abord par l'import des comptes.</p>
      )}
      <ul className="r-liste">
        {responsables?.map((r) => (
          <LigneResponsable key={r.id} r={r} filieres={filieres} nom={nom} onChanger={changer} />
        ))}
      </ul>
    </section>
  );
}

function LigneResponsable({ r, filieres, nom, onChanger }: {
  r: Responsable;
  filieres: Filiere[];
  nom: (id: number) => string;
  onChanger: (r: Responsable, filiere: number, ajout: boolean) => Promise<void>;
}) {
  const id = useId();
  const [choix, setChoix] = useState("");
  const [occupe, setOccupe] = useState(false);
  const libres = filieres.filter((f) => !r.filieres.includes(f.id));
  const agir = async (filiere: number, ajout: boolean) => {
    setOccupe(true);
    await onChanger(r, filiere, ajout);
    setOccupe(false);
    if (ajout) setChoix("");
  };
  return (
    <li>
      <p className="r-qui">{r.prenom} {r.nom}{r.email && <span className="m-sec"> {r.email}</span>}</p>
      {r.filieres.length === 0 ? (
        <p className="m-sec">Aucune filière : ses demandes ne sont traitées par personne.</p>
      ) : (
        <ul className="r-filieres" aria-label={`Filières de ${r.prenom} ${r.nom}`}>
          {r.filieres.map((f) => (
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
        <label htmlFor={id} className="sr-only">Filière à rattacher à {r.prenom} {r.nom}</label>
        <select id={id} className="c-liste" value={choix} onChange={(e) => setChoix(e.target.value)}>
          <option value="">Ajouter une filière…</option>
          {libres.map((f) => <option key={f.id} value={f.id}>{nom(f.id)}</option>)}
        </select>
        <button className="m-btn m-btn--trait" type="submit" disabled={!choix || occupe}>Rattacher</button>
      </form>
    </li>
  );
}
