import {
  CaretLeft,
  CaretRight,
  ChatCircleText,
 
} from "@phosphor-icons/react";
import { resultat as r } from "../../data";
import { Cachet, Coquille } from "./Coquille";

const fr = (n: number) => n.toLocaleString("fr-FR");
const maTranche = Math.min(9, Math.floor(r.note / 2));
const maxEffectif = Math.max(...r.repartition);

export default function Resultat() {
  return (
    <Coquille actif="Résultats">
      <div className="dcr">
        <div className="dcr-tete">
          <a className="dcr-retour" href="#">
            <CaretLeft weight="bold" aria-hidden="true" />
            Tous les résultats
          </a>
          <h1 className="dc-titre">{r.evaluation}</h1>
          <p className="dc-chapeau">
            {r.code}, publié le {r.publieLe}.
          </p>
        </div>

        <div className="dcr-principal">
          <section className="dc-aplat dcr-note" aria-labelledby="dcr-note">
            <h2 id="dcr-note" className="sr-only">
              Votre note
            </h2>
            <div className="dcr-note__haut">
              <div>
                <p className="dcr-chiffre">
                  {fr(r.note)}
                  <small>/20</small>
                </p>
                <p className="dcr-valide">
                  Note validée par {r.validePar}
                </p>
              </div>
              <Cachet />
            </div>
            <dl className="dcr-reperes">
              <div>
                <dt>Position</dt>
                <dd>
                  {r.rang}
                  <sup>e</sup> sur {r.effectif}
                </dd>
              </div>
              <div>
                <dt>Moyenne</dt>
                <dd>{fr(r.moyenne)}</dd>
              </div>
              <div>
                <dt>Meilleure</dt>
                <dd>{fr(r.meilleure)}</dd>
              </div>
            </dl>
          </section>

          <section className="dc-rubrique" aria-labelledby="dcr-classe">
            <div className="dc-rubrique__tete">
              <h2 id="dcr-classe">Notes de la classe</h2>
            </div>
            <p className="dc-sec dca-note-bas">
              Nombre d'étudiants par tranche de 2 points, sur {r.effectif}{" "}
              copies.
            </p>
            <div className="dcr-histo" aria-hidden="true">
              {r.repartition.map((n, i) => (
                <div
                  key={i}
                  className={`dcr-barre${i === maTranche ? " dcr-barre--moi" : ""}`}
                  title={`${i * 2} à ${i * 2 + 2} : ${n} étudiant${n > 1 ? "s" : ""}`}
                >
                  <i style={{ blockSize: `${(n / maxEffectif) * 100}%` }} />
                  {i === maTranche && (
                    <b
                      style={{
                        insetBlockEnd: `calc(${(n / maxEffectif) * 100}% + 4px)`,
                      }}
                    >
                      Vous
                    </b>
                  )}
                </div>
              ))}
              <span
                className="dcr-moyenne"
                style={{ insetInlineStart: `${(r.moyenne / 20) * 100}%` }}
              >
                <span>Moyenne {fr(r.moyenne)}</span>
              </span>
            </div>
            <div className="dcr-axe" aria-hidden="true">
              {[0, 4, 8, 12, 16, 20].map((x) => (
                <span key={x}>{x}</span>
              ))}
            </div>
            <table className="sr-only">
              <caption>Répartition des notes de la classe</caption>
              <thead>
                <tr>
                  <th>Tranche</th>
                  <th>Étudiants</th>
                </tr>
              </thead>
              <tbody>
                {r.repartition.map((n, i) => (
                  <tr key={i}>
                    <td>
                      {i * 2} à {i * 2 + 2}
                      {i === maTranche ? ", votre tranche" : ""}
                    </td>
                    <td>{n}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="dc-rubrique" aria-labelledby="dcr-chap">
            <div className="dc-rubrique__tete">
              <h2 id="dcr-chap">Points par chapitre</h2>
            </div>
            <ul className="dcr-chapitres">
              {r.chapitres.map((c) => (
                <li key={c.nom}>
                  <span>{c.nom}</span>
                  <span className="dcr-pts">
                    {fr(c.obtenu)} sur {c.max}
                  </span>
                  <div className="dc-jauge" aria-hidden="true">
                    <i style={{ transform: `scaleX(${c.obtenu / c.max})` }} />
                  </div>
                </li>
              ))}
            </ul>
          </section>
        </div>

        <div className="dcr-cote">
          <section className="dc-rubrique" aria-labelledby="dcr-revoir">
            <div className="dc-rubrique__tete">
              <h2 id="dcr-revoir">Questions à revoir</h2>
              <a className="dc-lien" href="#">
                Ma copie
                <CaretRight weight="bold" aria-hidden="true" />
              </a>
            </div>
            <ul className="dcr-revoir">
              {r.aRevoir.map((q) => (
                <li key={q.numero}>
                  <a
                    href="#"
                    aria-label={`Question ${q.numero}, ${q.sujet}, ${fr(q.obtenu)} sur ${fr(q.max)}`}
                  >
                    <span className="dcr-num">Q{q.numero}</span>
                    <span>{q.sujet}</span>
                    <span className="dcr-pts">
                      {fr(q.obtenu)}/{fr(q.max)}
                    </span>
                  </a>
                </li>
              ))}
            </ul>
          </section>

          <section className="dcr-conseil" aria-labelledby="dcr-conseil">
            <h2 id="dcr-conseil">
              <ChatCircleText weight="fill" aria-hidden="true" />
              Conseil de l'assistant
            </h2>
            <p>{r.conseil}</p>
            <p>
              Rédigé sans votre nom ni votre matricule. Ce conseil ne change pas
              la note.
            </p>
          </section>
        </div>
      </div>
    </Coquille>
  );
}
