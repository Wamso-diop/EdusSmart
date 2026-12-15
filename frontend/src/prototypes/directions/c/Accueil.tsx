import {
  Broadcast,
  CaretRight,
  CheckCircle,
  Clock,
  MapPin,
  VideoCamera,
} from "@phosphor-icons/react";
import {
  cc,
  derniereNote,
  etudiant,
  journee,
  minutesAvantCours,
  presenceMois,
} from "../../data";
import { Coquille } from "./Coquille";

const TYPES = {
  CM: "Cours magistral",
  TD: "Travaux dirigés",
  TP: "Travaux pratiques",
};
const prochain = journee.find((s) => s.etat === "a-venir")!;

export default function Accueil() {
  return (
    <Coquille actif="Accueil">
      <div className="dca">
        <div className="dca-tete">
          <h1 className="dc-titre">Bonjour, {etudiant.prenom}</h1>
          <p className="dc-chapeau">
            Lundi 14 décembre. Trois séances aujourd'hui et un CC ouvert jusqu'à{" "}
            {cc.fermeture}.
          </p>
        </div>

        <div className="dca-principal">
          <section className="dc-aplat dca-cours" aria-labelledby="dca-cours">
            <p className="dc-statut">
              <Broadcast weight="bold" aria-hidden="true" />
              Salle ouverte, début dans {minutesAvantCours} min
            </p>
            <h2 id="dca-cours">{prochain.intitule}</h2>
            <p>
              {TYPES[prochain.type]} de {prochain.enseignant}, de{" "}
              {prochain.debut} à {prochain.fin}, {prochain.mode}.
            </p>
            <div className="dca-actions">
              <a className="dc-btn" href="#">
                <VideoCamera weight="fill" aria-hidden="true" />
                Rejoindre le cours
              </a>
              <a className="dc-btn dc-btn--contour" href="#">
                Ouvrir le support
              </a>
            </div>
          </section>

          <section className="dc-rubrique" aria-labelledby="dca-journee">
            <div className="dc-rubrique__tete">
              <h2 id="dca-journee">La journée</h2>
              <a className="dc-lien" href="#">
                Emploi du temps
                <CaretRight weight="bold" aria-hidden="true" />
              </a>
            </div>
            <ol className="dca-seances">
              {journee.map((s) => (
                <li
                  key={s.debut}
                  className={`dca-seance${s.etat === "a-venir" ? " dca-seance--maintenant" : ""}`}
                >
                  <p className="dca-heure">
                    {s.debut}
                    <small>{s.fin}</small>
                  </p>
                  <div>
                    <h3>{s.intitule}</h3>
                    <p className="dc-sec">
                      {s.type}, {s.enseignant}, {s.mode}
                    </p>
                    {s.etat === "terminee" && (
                      <p className="dca-etat">
                        <CheckCircle weight="fill" aria-hidden="true" />
                        {s.presence}
                      </p>
                    )}
                    {s.etat === "a-venir" && (
                      <p className="dca-etat dca-etat--maintenant">
                        <Clock weight="bold" aria-hidden="true" />
                        Dans {minutesAvantCours} min
                      </p>
                    )}
                    {s.etat === "plus-tard" && (
                      <p className="dca-etat dc-sec">
                        <MapPin aria-hidden="true" />
                        Salle B12
                      </p>
                    )}
                  </div>
                </li>
              ))}
            </ol>
          </section>
        </div>

        <div className="dca-cote">
          <section className="dc-rubrique dca-cc" aria-labelledby="dca-cc">
            <div className="dc-rubrique__tete">
              <h2 id="dca-cc">CC ouvert</h2>
            </div>
            <h3>{cc.intitule}</h3>
            <p className="dc-sec">
              {cc.questions} questions en {cc.duree} minutes, à rendre avant{" "}
              {cc.fermeture}.
            </p>
            <a className="dc-btn dc-btn--trait" href="#">
              Commencer le CC
            </a>
          </section>

          <section className="dc-rubrique" aria-labelledby="dca-presence">
            <div className="dc-rubrique__tete">
              <h2 id="dca-presence">Présence de {presenceMois.mois}</h2>
              <a className="dc-lien" href="#">
                Détail
                <CaretRight weight="bold" aria-hidden="true" />
              </a>
            </div>
            <p className="dca-chiffre">
              <strong>
                {presenceMois.taux}
                <small>&nbsp;%</small>
              </strong>
              <span className="dc-sec">
                {presenceMois.suivies} séances validées sur {presenceMois.total}
              </span>
            </p>
            <div
              className="dc-jauge"
              role="img"
              aria-label={`${presenceMois.taux} % de présence`}
            >
              <i style={{ transform: `scaleX(${presenceMois.taux / 100})` }} />
            </div>
            <p className="dc-sec dca-note-bas">
              Une séance est validée dès {presenceMois.seuil}&nbsp;% du cours
              suivi.
            </p>
          </section>

          <section className="dc-rubrique dca-note" aria-labelledby="dca-note">
            <div className="dc-rubrique__tete">
              <h2 id="dca-note">Dernière note</h2>
              <a className="dc-lien" href="#">
                Voir le résultat
                <CaretRight weight="bold" aria-hidden="true" />
              </a>
            </div>
            <p className="dca-chiffre">
              <strong>
                {derniereNote.note}
                <small>/20</small>
              </strong>
              <span className="dc-sec">
                Moyenne de la classe : {derniereNote.moyenneClasse}
              </span>
            </p>
            <p className="dc-sec dca-note-bas">
              {derniereNote.evaluation}, publiée {derniereNote.publieeLe}.
            </p>
          </section>
        </div>
      </div>
    </Coquille>
  );
}
