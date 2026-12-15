import {
  CaretRight,
  CheckCircle,
  ChatCircleText,
  Clock,
  MapPin,
  QrCode,
  FileText,
  Users,
} from "@phosphor-icons/react";
import { useSession } from "@/features/auth/session";
import { Coquille } from "./Coquille";
import "./enseignant.css";
import {
  ccEnCours,
  copiesAValider as c,
  journeeEnseignant,
  prochaineEnseignant as p,
} from "./data";

const fr = (n: number) => n.toLocaleString("fr-FR");

export default function Enseignant() {
  const nom = useSession((s) => (s.utilisateur ? `${s.utilisateur.prenom} ${s.utilisateur.nom}`.trim() : undefined));
  return (
    <Coquille actif="Accueil" role="enseignant">
      <div className="m-salut">
        <h1>Bonjour, {nom ?? "Dr Ngo Nlend"}</h1>
        <p>
          Lundi 14 décembre. {c.total} copies à valider.
        </p>
      </div>

      <div className="m-grille">
        <div className="m-col">
          <section className="m-seance" aria-labelledby="seance-titre">
            <div className="m-seance__principal">
              <p className="m-seance__etat">
                <Clock weight="bold" aria-hidden="true" />
                Prochaine séance dans {p.dans}
              </p>
              <h2 id="seance-titre">TD de {p.intitule}</h2>
              <p className="m-seance__meta">
                {p.classe}, {p.salle}, de {p.debut} à {p.fin}
              </p>
              <div className="m-seance__actions">
                <button className="m-btn m-btn--cyan">
                  <QrCode weight="bold" aria-hidden="true" />
                  QR de présence
                </button>
                <button className="m-btn m-btn--contour">
                  <FileText aria-hidden="true" />
                  <span className="m-court">Supports</span>
                </button>
              </div>
            </div>
            <ul className="m-fiche" aria-label="Détails de la séance">
              <li>
                <span className="m-fiche__ico" aria-hidden="true">
                  <Users />
                </span>
                <span>
                  <span className="m-fiche__label">Inscrits</span>
                  {p.inscrits} étudiants
                </span>
              </li>
              <li>
                <span className="m-fiche__ico" aria-hidden="true">
                  <MapPin />
                </span>
                <span>
                  <span className="m-fiche__label">Présence</span>
                  QR code en salle
                </span>
              </li>
            </ul>
          </section>


          <section className="m-carte e-copies" aria-labelledby="copies-titre">
            <div className="m-carte__tete">
              <h2 id="copies-titre">Copies à valider</h2>
              <a className="m-lien" href="#">
                Les {c.total} copies
                <CaretRight weight="bold" aria-hidden="true" />
              </a>
            </div>
            <p className="m-sec">
              {c.evaluation}, question {c.question} ({c.sujet}). L'assistant
              propose une note ; rien n'est publié sans votre validation.
            </p>
            <div className="e-copie">
              <p className="e-copie__tete">
                <span>{c.exemple.copie}</span>
                <span className="m-sec">Barème : {c.bareme} points</span>
              </p>
              <pre className="e-copie__reponse">{c.exemple.reponse}</pre>
              <div className="e-proposition">
                <span className="m-pastille" aria-hidden="true">
                  <ChatCircleText weight="fill" />
                </span>
                <div>
                  <p className="e-proposition__note">
                    Proposition de l'assistant :{" "}
                    <strong>{fr(c.exemple.noteIa)}</strong> / {c.bareme}
                  </p>
                  <p className="m-sec">{c.exemple.justification}</p>
                </div>
              </div>
              <div className="e-copie__actions">
                <label className="e-note">
                  <span>Votre note</span>
                  <input
                    inputMode="decimal"
                    defaultValue={fr(c.exemple.noteIa)}
                    aria-describedby="copies-titre"
                  />
                  <span className="m-sec">/ {c.bareme}</span>
                </label>
                <button className="m-btn m-btn--encre">
                  <CheckCircle weight="fill" aria-hidden="true" />
                  Valider et suivante
                </button>
              </div>
            </div>
          </section>
        </div>

        <div className="m-col">
          <section className="m-carte e-cc" aria-labelledby="cc-titre">
            <div className="m-carte__tete">
              <h2 id="cc-titre">{ccEnCours.intitule}</h2>
            </div>
            <p className="m-sec">Ouvert jusqu'à {ccEnCours.fermeture}</p>
            <p className="m-chiffre">
              {ccEnCours.remises}
              <small>/ {ccEnCours.inscrits} copies remises</small>
            </p>
            <div className="m-jauge" aria-hidden="true">
              <span
                className="m-jauge__plein"
                style={{
                  inlineSize: `${(ccEnCours.remises / ccEnCours.inscrits) * 100}%`,
                }}
              />
            </div>
            <p className="m-sec">
              {ccEnCours.enCours} étudiants composent en ce moment.
            </p>
          </section>

          <section className="m-carte ens-jour" aria-labelledby="jour-titre">
            <div className="m-carte__tete">
              <h2 id="jour-titre">Aujourd'hui</h2>
              <a className="m-lien" href="#">
                Toute la semaine
              </a>
            </div>
            <ol className="m-jour">
              {journeeEnseignant.map((s) => (
                <li
                  key={s.debut}
                  className={s.etat === "terminee" ? "m-passe" : ""}
                >
                  <time>
                    {s.debut}
                    <span>{s.fin}</span>
                  </time>
                  <div>
                    <p className="m-ec">
                      {s.type} de {s.intitule}
                    </p>
                    <p className="m-sec">
                      {s.classe}, {s.mode}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </section>
        </div>
      </div>
    </Coquille>
  );
}
