import {
  Broadcast,
  CaretRight,
  CheckCircle,
  Clock,
  Exam,
  FileText,
  Hash,
  ListChecks,
  MapPin,
  UserCheck,
  VideoCamera,
} from "@phosphor-icons/react";
import { Coquille } from "./Coquille";
import {
  DUREE_JOURNEE,
  cc,
  derniereNote,
  etudiant,
  journee,
  maintenant,
  minutesAvantCours,
  minutesDepuis7h,
  presenceMois,
} from "./data";

const pct = (h: string) => `${(minutesDepuis7h(h) / DUREE_JOURNEE) * 100}%`;
const heuresFrise = Array.from(
  { length: 11 },
  (_, i) => `${String(i + 8).padStart(2, "0")}:00`,
);
const initiales = (nom: string) =>
  nom
    .replace(/^(Dr|M\.|Mme|Pr)\s+/, "")
    .split(/\s+/)
    .map((m) => m[0])
    .slice(0, 2)
    .join("");

export default function Accueil() {
  const prochaine = journee.find((s) => s.etat === "a-venir")!;
  return (
    <Coquille actif="Accueil">
      <div className="m-salut">
        <h1>Bonjour, {etudiant.prenom}</h1>
        <p>
          Lundi 14 décembre. Trois séances et un contrôle continu aujourd'hui.
        </p>
      </div>

      <div className="m-grille">
        <div className="m-col">
          <section className="m-seance" aria-labelledby="seance-titre">
            <div className="m-seance__principal">
              <p className="m-seance__etat">
                <Broadcast weight="bold" aria-hidden="true" />
                Salle ouverte, début dans {minutesAvantCours} min
              </p>
              <h2 id="seance-titre">{prochaine.intitule}</h2>
              <p className="m-seance__meta">
                Cours magistral avec {prochaine.enseignant}, {prochaine.mode}
              </p>
              <div className="m-seance__actions">
                <button className="m-btn m-btn--cyan">
                  <VideoCamera weight="fill" aria-hidden="true" />
                  Rejoindre le cours
                </button>
                <button className="m-btn m-btn--contour">
                  <FileText aria-hidden="true" />
                  <span className="m-court">Supports</span>
                </button>
              </div>
            </div>
            <ul className="m-fiche" aria-label="Détails de la séance">
              <li>
                <span
                  className="m-fiche__ico m-fiche__ico--avatar"
                  aria-hidden="true"
                >
                  {initiales(prochaine.enseignant)}
                </span>
                <span>
                  <span className="m-fiche__label">Enseignant</span>
                  {prochaine.enseignant}
                </span>
              </li>
              <li>
                <span className="m-fiche__ico" aria-hidden="true">
                  <Hash />
                </span>
                <span>
                  <span className="m-fiche__label">EC</span>
                  {prochaine.code}
                </span>
              </li>
              <li>
                <span className="m-fiche__ico" aria-hidden="true">
                  <Clock />
                </span>
                <span>
                  <span className="m-fiche__label">Horaire</span>
                  {prochaine.debut} – {prochaine.fin}
                </span>
              </li>
              <li>
                <span className="m-fiche__ico" aria-hidden="true">
                  <UserCheck />
                </span>
                <span>
                  <span className="m-fiche__label">Présence validée</span>
                  Dès {presenceMois.seuil}&nbsp;% suivis
                </span>
              </li>
            </ul>
          </section>

          <section
            className="m-carte m-jour-carte"
            aria-labelledby="jour-titre"
          >
            <div className="m-carte__tete">
              <h2 id="jour-titre">Aujourd'hui</h2>
              <a className="m-lien" href="#">
                Toute la semaine
              </a>
            </div>
            <div className="m-frise" aria-hidden="true">
              <div className="m-frise__piste">
                {heuresFrise.map((h) => (
                  <span
                    key={h}
                    className="m-frise__ligne"
                    style={{ insetInlineStart: pct(h) }}
                  />
                ))}
                {journee.map((s) => {
                  const Etat =
                    s.etat === "terminee"
                      ? CheckCircle
                      : s.mode === "en ligne"
                        ? VideoCamera
                        : MapPin;
                  return (
                    <span
                      key={s.debut}
                      className={`m-frise__bloc m-frise__bloc--${s.etat}`}
                      style={{
                        insetInlineStart: pct(s.debut),
                        inlineSize: `calc(${pct(s.fin)} - ${pct(s.debut)})`,
                      }}
                    >
                      <span className="m-frise__titre">{s.intitule}</span>
                      <span className="m-frise__heure">
                        <Etat
                          weight={s.etat === "terminee" ? "fill" : "regular"}
                        />
                        {s.debut} – {s.fin}
                      </span>
                    </span>
                  );
                })}
                <span
                  className="m-frise__maintenant"
                  style={{ insetInlineStart: pct(maintenant) }}
                >
                  <span>{maintenant}</span>
                </span>
              </div>
              <div className="m-frise__heures">
                {heuresFrise
                  .filter((_, i) => i % 2 === 0)
                  .map((h) => (
                    <span key={h} style={{ insetInlineStart: pct(h) }}>
                      {Number(h.slice(0, 2))} h
                    </span>
                  ))}
              </div>
            </div>
            <ol className="m-jour">
              {journee.map((s) => (
                <li
                  key={s.debut}
                  className={s.etat === "terminee" ? "m-passe" : ""}
                >
                  <time>
                    {s.debut}
                    <span>{s.fin}</span>
                  </time>
                  <div>
                    <p className="m-ec">{s.intitule}</p>
                    <p className="m-sec">
                      {s.type}, {s.enseignant}, {s.mode}
                    </p>
                  </div>
                  {s.etat === "terminee" && (
                    <span className="m-jour__etat m-jour__etat--ok">
                      <CheckCircle weight="fill" aria-hidden="true" />
                      Présente
                    </span>
                  )}
                  {s.etat === "a-venir" && (
                    <span className="m-jour__etat">
                      <Clock aria-hidden="true" />
                      Dans {minutesAvantCours} min
                    </span>
                  )}
                </li>
              ))}
            </ol>
          </section>
        </div>

        <div className="m-col">
          <section className="m-carte m-cc" aria-labelledby="cc-titre">
            <div className="m-cc__tete">
              <span className="m-pastille" aria-hidden="true">
                <Exam weight="fill" />
              </span>
              <div>
                <h2 id="cc-titre">{cc.intitule}</h2>
                <p className="m-sec">Ouvert jusqu'à {cc.fermeture}</p>
              </div>
            </div>
            <dl className="m-cc__infos">
              <div>
                <dt>
                  <ListChecks aria-hidden="true" />
                  Questions
                </dt>
                <dd>{cc.questions}</dd>
              </div>
              <div>
                <dt>
                  <Clock aria-hidden="true" />
                  Durée
                </dt>
                <dd>{cc.duree} min</dd>
              </div>
            </dl>
            <button className="m-btn m-btn--encre">Commencer le CC</button>
            <p className="m-note-bas">
              Chaque réponse est enregistrée dès que vous la donnez.
            </p>
          </section>

          <div className="m-duo">
            <section
              className="m-carte m-presence"
              aria-labelledby="presence-titre"
            >
              <div className="m-carte__tete">
                <h2 id="presence-titre">Présence</h2>
                <a
                  className="m-lien"
                  href="#"
                  aria-label="Détail des présences"
                >
                  Détail
                  <CaretRight weight="bold" aria-hidden="true" />
                </a>
              </div>
              <p className="m-chiffre">
                {presenceMois.taux}
                <small>%</small>
              </p>
              <div className="m-jauge" aria-hidden="true">
                <span
                  className="m-jauge__plein"
                  style={{ inlineSize: `${presenceMois.taux}%` }}
                />
                <span
                  className="m-jauge__seuil"
                  style={{ insetInlineStart: `${presenceMois.seuil}%` }}
                />
              </div>
              <p className="m-sec">
                {presenceMois.suivies} séances suivies sur {presenceMois.total}{" "}
                en {presenceMois.mois}, minimum exigé {presenceMois.seuil}
                &nbsp;%.
              </p>
            </section>

            <section className="m-carte m-note" aria-labelledby="note-titre">
              <div className="m-carte__tete">
                <h2 id="note-titre">Dernière note</h2>
                <a className="m-lien" href="#" aria-label="Tous les résultats">
                  Résultats
                  <CaretRight weight="bold" aria-hidden="true" />
                </a>
              </div>
              <p className="m-chiffre">
                {derniereNote.note}
                <small>/20</small>
              </p>
              <p className="m-sec">
                {derniereNote.evaluation}, publiée {derniereNote.publieeLe}.
                Moyenne de la classe : {derniereNote.moyenneClasse}.
              </p>
            </section>
          </div>
        </div>
      </div>
    </Coquille>
  );
}
