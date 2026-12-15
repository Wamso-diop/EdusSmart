import { useId, useState, type FormEvent } from "react";
import { PaperPlaneRight, WarningCircle } from "@phosphor-icons/react";

/** Zone d'écriture en bas du panneau. `envoyer` rend un message d'erreur, ou null si c'est parti. */
export function Saisie({ label, placeholder, max, envoyer }: {
  label: string;
  placeholder: string;
  max: number;
  envoyer: (texte: string) => Promise<string | null>;
}) {
  const id = useId();
  const [texte, setTexte] = useState("");
  const [erreur, setErreur] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);
  const soumettre = async (e: FormEvent) => {
    e.preventDefault();
    if (!texte.trim() || envoi) return;
    setEnvoi(true);
    let probleme: string | null;
    try {
      probleme = await envoyer(texte.trim());
    } catch {
      probleme = "Pas de connexion internet : rien n'est parti. Réessayez.";
    }
    setErreur(probleme);
    if (!probleme) setTexte("");
    setEnvoi(false);
  };
  return (
    <>
      {erreur && (
        <p className="k-message k-message--erreur cv-panneau__erreur" role="alert">
          <WarningCircle weight="fill" aria-hidden="true" />
          {erreur}
        </p>
      )}
      <form className="s-saisie" onSubmit={soumettre}>
        <label htmlFor={id} className="sr-only">{label}</label>
        <input id={id} value={texte} maxLength={max} onChange={(e) => setTexte(e.target.value)} placeholder={placeholder} autoComplete="off" />
        <button className="s-envoyer" aria-label={label} disabled={envoi}>
          <PaperPlaneRight weight="fill" aria-hidden="true" />
        </button>
      </form>
    </>
  );
}
