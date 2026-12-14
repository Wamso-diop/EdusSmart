import { useId, useState, type InputHTMLAttributes, type ReactNode } from "react";
import { Eye, EyeSlash, IdentificationCard, LockKey, WarningCircle, type Icon } from "@phosphor-icons/react";

type Props = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  erreur?: string; // message affiché sous le champ
  indice?: string;
  lien?: ReactNode;
  ref?: React.Ref<HTMLInputElement>;
};

function Cadre({ id, label, lien, erreur, indice, children }: Omit<Props, "id"> & { id: string; children: ReactNode }) {
  return (
    <div className="c-champ">
      <div className="c-champ__tete">
        <label htmlFor={id}>{label}</label>
        {lien}
      </div>
      {children}
      {indice && (
        <p className="c-indice" id={`${id}-indice`}>
          {indice}
        </p>
      )}
      {erreur && (
        <p className="c-erreur-champ" id={`${id}-erreur`}>
          {erreur}
        </p>
      )}
    </div>
  );
}

function decrit(id: string, erreur?: string, indice?: string, externe?: string) {
  return [indice && `${id}-indice`, erreur && `${id}-erreur`, externe].filter(Boolean).join(" ") || undefined;
}

export function Champ({ label, erreur, indice, lien, icone: Icone = IdentificationCard, ...input }: Props & { icone?: Icon }) {
  const id = useId();
  return (
    <Cadre id={id} label={label} erreur={erreur} indice={indice} lien={lien}>
      <div className="c-saisie">
        <Icone className="c-saisie__ico" aria-hidden="true" />
        <input
          id={id}
          autoCapitalize="none"
          spellCheck={false}
          {...input}
          aria-invalid={erreur || input["aria-invalid"] ? true : undefined}
          aria-describedby={decrit(id, erreur, indice, input["aria-describedby"])}
        />
      </div>
    </Cadre>
  );
}

export function ChampMotDePasse({ label, erreur, indice, lien, ...input }: Props) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  return (
    <Cadre id={id} label={label} erreur={erreur} indice={indice} lien={lien}>
      <div className="c-saisie">
        <LockKey className="c-saisie__ico" aria-hidden="true" />
        <input
          id={id}
          {...input}
          type={visible ? "text" : "password"}
          aria-invalid={erreur || input["aria-invalid"] ? true : undefined}
          aria-describedby={decrit(id, erreur, indice, input["aria-describedby"])}
        />
        <button
          type="button"
          className="c-oeil"
          aria-label={visible ? "Masquer le mot de passe" : "Afficher le mot de passe"}
          onClick={() => setVisible((v) => !v)}
        >
          {visible ? <EyeSlash aria-hidden="true" /> : <Eye aria-hidden="true" />}
        </button>
      </div>
    </Cadre>
  );
}

export function Alerte({ id, children }: { id: string; children: ReactNode }) {
  return (
    <p className="c-alerte" role="alert" id={id}>
      <WarningCircle weight="fill" aria-hidden="true" />
      {children}
    </p>
  );
}
