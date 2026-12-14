import { useId, useRef, useState, type KeyboardEvent } from "react";
import {
  Eye,
  EyeSlash,
  IdentificationCard,
  LockKey,
  WarningCircle,
  type Icon,
} from "@phosphor-icons/react";
import { LogoEduSmart } from "@/components/LogoEduSmart";
import "./base.css";
import "./maquette.css";
import "./connexion.css";

type Vue = "connexion" | "activation";

// Maquette : ?vue=activation&etape=1|2|3 ouvre l'activation ; ?etat=erreur montre l'échec de connexion.
export default function Connexion() {
  const q = new URLSearchParams(location.search);
  const [vue, setVue] = useState<Vue>(
    q.get("vue") === "activation" ? "activation" : "connexion",
  );
  const [etape, setEtape] = useState(
    Math.min(3, Math.max(1, Number(q.get("etape")) || 1)),
  );
  const erreur = q.get("etat") === "erreur";
  const onglets = useRef<(HTMLButtonElement | null)[]>([]);

  const choisir = (v: Vue) => {
    setVue(v);
    setEtape(1);
  };
  // Onglets ARIA : les flèches passent d'un onglet à l'autre.
  const clavier = (e: KeyboardEvent) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    const v: Vue = vue === "connexion" ? "activation" : "connexion";
    choisir(v);
    onglets.current[v === "connexion" ? 0 : 1]?.focus();
  };

  return (
    <div className="proto c-page" data-maquette>
      <header className="c-bandeau">
        <LogoEduSmart />
        <p className="c-ecole">
          <span>École Nationale Supérieure</span>{" "}
          <span>Polytechnique de Douala</span>
        </p>
      </header>

      <main className="c-centre">
        <h1 className="sr-only">Connexion à EduSmart</h1>
        <div className="c-carte">
          <div
            className="c-onglets"
            role="tablist"
            aria-label="Accès à la plateforme"
            onKeyDown={clavier}
          >
            {(["connexion", "activation"] as const).map((v, i) => (
              <button
                key={v}
                ref={(el) => {
                  onglets.current[i] = el;
                }}
                role="tab"
                id={`onglet-${v}`}
                aria-selected={vue === v}
                aria-controls={`panneau-${v}`}
                tabIndex={vue === v ? 0 : -1}
                onClick={() => choisir(v)}
              >
                {v === "connexion" ? "Se connecter" : "Activer mon compte"}
              </button>
            ))}
          </div>

          <div
            className="c-panneau"
            role="tabpanel"
            id={`panneau-${vue}`}
            aria-labelledby={`onglet-${vue}`}
          >
            {vue === "connexion" ? (
              <form
                className="c-champs"
                onSubmit={(e) => e.preventDefault()}
                noValidate
              >
                <p className="c-intro">
                  Avec votre matricule ou votre e-mail et votre mot de passe.
                </p>
                {erreur && (
                  <Alerte id="c-erreur">
                    Identifiant ou mot de passe incorrect. Vérifiez la saisie
                    puis réessayez.
                  </Alerte>
                )}
                <Champ
                  label="Matricule ou e-mail"
                  icone={IdentificationCard}
                  autoComplete="username"
                  defaultValue={erreur ? "aicha.ndjock" : undefined}
                  erreur={erreur ? "c-erreur" : undefined}
                />
                <ChampMotDePasse
                  label="Mot de passe"
                  autoComplete="current-password"
                  defaultValue={erreur ? "motdepasse" : undefined}
                  erreur={erreur ? "c-erreur" : undefined}
                  lien={
                    // shortcut: destination à décider (scolarité ou code par e-mail), question posée à Boris.
                    <a className="c-lien" href="#">
                      Mot de passe oublié ?
                    </a>
                  }
                />
                <button className="m-btn m-btn--encre" type="submit">
                  Se connecter
                </button>
              </form>
            ) : (
              <Activation etape={etape} setEtape={setEtape} />
            )}
          </div>
        </div>
        <p className="c-aide">
          {vue === "connexion"
            ? "Première visite ? Activez votre compte avec votre matricule."
            : "Votre compte est créé par la scolarité. Vous n'avez qu'à l'activer."}
        </p>
      </main>

      <footer className="c-pied">
        EduSmart, plateforme de cours en ligne de l'ENSPD
      </footer>
    </div>
  );
}

function Activation({
  etape,
  setEtape,
}: {
  etape: number;
  setEtape: (n: number) => void;
}) {
  const suite = (e: React.FormEvent) => {
    e.preventDefault();
    if (etape < 3) setEtape(etape + 1);
  };
  return (
    <form className="c-champs" onSubmit={suite} noValidate>
      <div className="c-etapes">
        <p>Étape {etape} sur 3</p>
        <div className="c-etapes__barre" aria-hidden="true">
          {[1, 2, 3].map((n) => (
            <span key={n} data-fait={n <= etape || undefined} />
          ))}
        </div>
      </div>

      {etape === 1 && (
        <>
          <p className="c-intro">
            Saisissez le matricule inscrit sur votre carte d'étudiant.
          </p>
          <Champ
            label="Matricule"
            icone={IdentificationCard}
            autoComplete="username"
          />
          <button className="m-btn m-btn--encre" type="submit">
            Recevoir un code
          </button>
        </>
      )}
      {etape === 2 && (
        <>
          <p className="c-intro">
            Un code vient d'être envoyé à l'adresse e-mail enregistrée par la
            scolarité.
          </p>
          <Champ
            label="Code reçu par e-mail"
            icone={LockKey}
            autoComplete="one-time-code"
            inputMode="numeric"
          />
          <button className="m-btn m-btn--encre" type="submit">
            Vérifier le code
          </button>
          <div className="c-actions-sec">
            <button
              type="button"
              className="c-lien"
              onClick={() => setEtape(1)}
            >
              Changer de matricule
            </button>
            <button type="button" className="c-lien">
              Renvoyer le code
            </button>
          </div>
        </>
      )}
      {etape === 3 && (
        <>
          <p className="c-intro">
            Choisissez le mot de passe que vous utiliserez pour vous connecter.
          </p>
          <ChampMotDePasse
            label="Nouveau mot de passe"
            autoComplete="new-password"
          />
          <ChampMotDePasse
            label="Confirmez le mot de passe"
            autoComplete="new-password"
          />
          <button className="m-btn m-btn--encre" type="submit">
            Activer mon compte
          </button>
        </>
      )}
    </form>
  );
}

type ChampProps = {
  label: string;
  icone: Icon;
  autoComplete: string;
  defaultValue?: string;
  erreur?: string;
  inputMode?: "numeric";
};

function Champ({
  label,
  icone: Icone,
  autoComplete,
  defaultValue,
  erreur,
  inputMode,
}: ChampProps) {
  const id = useId();
  return (
    <div className="c-champ">
      <label htmlFor={id}>{label}</label>
      <div className="c-saisie">
        <Icone className="c-saisie__ico" aria-hidden="true" />
        <input
          id={id}
          autoComplete={autoComplete}
          autoCapitalize="none"
          spellCheck={false}
          inputMode={inputMode}
          defaultValue={defaultValue}
          aria-invalid={erreur ? true : undefined}
          aria-describedby={erreur}
        />
      </div>
    </div>
  );
}

function ChampMotDePasse({
  label,
  autoComplete,
  defaultValue,
  erreur,
  lien,
}: Omit<ChampProps, "icone" | "inputMode"> & { lien?: React.ReactNode }) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  return (
    <div className="c-champ">
      <div className="c-champ__tete">
        <label htmlFor={id}>{label}</label>
        {lien}
      </div>
      <div className="c-saisie">
        <LockKey className="c-saisie__ico" aria-hidden="true" />
        <input
          id={id}
          type={visible ? "text" : "password"}
          autoComplete={autoComplete}
          defaultValue={defaultValue}
          aria-invalid={erreur ? true : undefined}
          aria-describedby={erreur}
        />
        <button
          type="button"
          className="c-oeil"
          aria-label="Afficher le mot de passe"
          aria-pressed={visible}
          onClick={() => setVisible((v) => !v)}
        >
          {visible ? (
            <EyeSlash aria-hidden="true" />
          ) : (
            <Eye aria-hidden="true" />
          )}
        </button>
      </div>
    </div>
  );
}

function Alerte({ id, children }: { id: string; children: React.ReactNode }) {
  return (
    <p className="c-alerte" role="alert" id={id}>
      <WarningCircle weight="fill" aria-hidden="true" />
      {children}
    </p>
  );
}
