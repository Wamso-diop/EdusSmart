import {
  CaretLeft,
  CaretRight,
  ChatCircleText,
  SealCheck,
} from "@phosphor-icons/react";
import { Coquille } from "./Coquille";
import "./resultat.css";
import { resultat as r } from "./data";

const fr = (n: number) => n.toLocaleString("fr-FR");
const tranche = (i: number) => `${i * 2} à ${i * 2 + 2}`;
const maTranche = Math.min(9, Math.floor(r.note / 2));
const maxEffectif = Math.max(...r.repartition);

export default function Resultat() {
  return (
    <Coquille actif="Résultats">
      <a className="r-retour" href="#">
        <CaretLeft weight="bold" aria-hidden="true" />
        Tous les résultats
      </a>
      <div className="m-salut">
        <h1>{r.evaluation}</h1>
        <p>
          {r.code}, publié {r.publieLe}.
        </p>
      </div>

      <div className="r-grille">
        <div className="m-col">
          <section className="r-note" aria-labelledby="note-titre">
            <h2 id="note-titre" className="sr-only">
              Votre note
            </h2>
            <p className="r-note__chiffre">
              {fr(r.note)}
              <small>/20</small>
            </p>
            <p className="r-note__valide">
              <SealCheck weight="fill" aria-hidden="true" />
              Note validée par {r.validePar}
            </p>
            <dl className="r-stats">
              <div>
                <dt>Position</dt>
                <dd>
                  {r.rang}
                  <sup>e</sup> sur {r.effectif}
                </dd>
              </div>
              <div>
                <dt>Moyenne de la classe</dt>
                <dd>{fr(r.moyenne)}</dd>
              </div>
              <div>
                <dt>Meilleure note</dt>
                <dd>{fr(r.meilleure)}</dd>
              </div>
            </dl>
          </section>

          <section
            className="m-carte r-repartition"
            aria-labelledby="rep-titre"
          >
            <div className="m-carte__tete">
              <h2 id="rep-titre">Notes de la classe</h2>
            </div>
            <p className="m-sec">
              Nombre d'étudiants par tranche de 2 points. Votre tranche est en
              couleur.
            </p>
            <div className="r-histo" aria-hidden="true">
              <span
                className="r-histo__moyenne"
                style={{ insetInlineStart: `${(r.moyenne / 20) * 100}%` }}
              >
                <span>Moyenne {fr(r.moyenne)}</span>
              </span>
              {r.repartition.map((n, i) => (
                <div
                  key={i}
                  className="r-histo__col"
                  data-moi={i === maTranche || undefined}
                >
                  <span className="r-histo__bulle">
                    {n} étudiant{n > 1 ? "s" : ""}, de {tranche(i)}
                  </span>
                  {i === maTranche && (
                    <span
                      className="r-histo__vous"
                      style={{
                        insetBlockEnd: `calc(${(n / maxEffectif) * 100}% + 6px)`,
                      }}
                    >
                      Vous
                    </span>
                  )}
                  <span
                    className="r-histo__barre"
                    style={{ blockSize: `${(n / maxEffectif) * 100}%` }}
                  />
                </div>
              ))}
            </div>
            <div className="r-axe" aria-hidden="true">
              {[0, 4, 8, 12, 16, 20].map((v) => (
                <span key={v} style={{ insetInlineStart: `${v * 5}%` }}>
                  {v}
                </span>
              ))}
            </div>
            <table className="sr-only">
              <caption>Nombre d'étudiants par tranche de notes</caption>
              <thead>
                <tr>
                  <th scope="col">Tranche</th>
                  <th scope="col">Étudiants</th>
                </tr>
              </thead>
              <tbody>
                {r.repartition.map((n, i) => (
                  <tr key={i}>
                    <th scope="row">
                      De {tranche(i)}
                      {i === maTranche ? " (votre tranche)" : ""}
                    </th>
                    <td>{n}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="m-carte r-chapitres" aria-labelledby="chap-titre">
            <div className="m-carte__tete">
              <h2 id="chap-titre">Par chapitre</h2>
            </div>
            <ul className="r-chap">
              {r.chapitres.map((c) => (
                <li key={c.nom}>
                  <div className="r-chap__ligne">
                    <span>{c.nom}</span>
                    <span className="r-chap__pts">
                      {fr(c.obtenu)} <small>/ {c.max}</small>
                    </span>
                  </div>
                  <span className="m-jauge" aria-hidden="true">
                    <span
                      className="m-jauge__plein"
                      style={{ inlineSize: `${(c.obtenu / c.max) * 100}%` }}
                    />
                  </span>
                </li>
              ))}
            </ul>
          </section>
        </div>
        <div className="m-col">
          <section
            className="m-carte r-conseil"
            aria-labelledby="conseil-titre"
          >
            <div className="r-conseil__tete">
              <span className="m-pastille" aria-hidden="true">
                <ChatCircleText weight="fill" />
              </span>
              <h2 id="conseil-titre">Conseil de l'assistant</h2>
            </div>
            <p>{r.conseil}</p>
            <p className="r-conseil__note">
              Rédigé par l'assistant à partir de vos réponses, sans vos nom ni
              matricule. Il ne change pas votre note.
            </p>
          </section>
          <section className="m-carte r-revoir" aria-labelledby="revoir-titre">
            <div className="m-carte__tete">
              <h2 id="revoir-titre">Questions à revoir</h2>
            </div>
            <ul className="r-liste">
              {r.aRevoir.map((q) => (
                <li key={q.numero}>
                  <a href="#">
                    <span className="r-liste__num">{q.numero}</span>
                    <span className="r-liste__texte">
                      {q.sujet}
                      <span className="m-sec">
                        {fr(q.obtenu)} point{q.obtenu > 1 ? "s" : ""} sur{" "}
                        {fr(q.max)}
                      </span>
                    </span>
                    <CaretRight weight="bold" aria-hidden="true" />
                  </a>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </Coquille>
  );
}
