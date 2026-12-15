/** Champs des formulaires de gestion (styles pl-* de emploi.css). */
import { useId, type InputHTMLAttributes, type ReactNode } from "react";
import "./emploi.css";

export function Bloc({ titre, children }: { titre: string; children: ReactNode }) {
  return (
    <fieldset className="pl-bloc">
      <legend>{titre}</legend>
      {children}
    </fieldset>
  );
}

export function Liste({ label, value, onChange, children }: { label: string; value: string | number; onChange: (v: string) => void; children: ReactNode }) {
  const id = useId();
  return (
    <div className="pl-champ">
      <label htmlFor={id}>{label}</label>
      <select id={id} className="c-liste" value={value} onChange={(e) => onChange(e.target.value)}>{children}</select>
    </div>
  );
}

export function Saisie({ label, onChange, ...input }: { label: string; onChange: (v: string) => void } & Omit<InputHTMLAttributes<HTMLInputElement>, "onChange">) {
  const id = useId();
  return (
    <div className="pl-champ">
      <label htmlFor={id}>{label}</label>
      <input id={id} className="c-liste" {...input} onChange={(e) => onChange(e.target.value)} />
    </div>
  );
}

export function Segments<T extends string | number>({ label, valeurs, choix, onChoix }: {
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
