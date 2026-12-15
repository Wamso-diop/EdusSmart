import { useEffect, useState } from "react";
import { WarningCircle } from "@phosphor-icons/react";
import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import "./presences.css";

type Alerte = components["schemas"]["AlerteAbsences"];

/** Suivi d'une classe : étudiants au-delà du seuil d'absences non justifiées dans un EC (SPEC F5).
 * Hors périmètre ou hors connexion, la carte ne s'affiche pas : le reste du programme reste utile. */
export function AlertesAbsences({ filiereId, niveau }: { filiereId: number; niveau: number }) {
  const [alertes, setAlertes] = useState<Alerte[] | null>(null);
  const [seuil, setSeuil] = useState<number | null>(null);
  useEffect(() => {
    let actuel = true;
    Promise.all([
      api.GET("/presences/alertes", { params: { query: { filiere_id: filiereId, niveau } } }),
      api.GET("/presences/regles"),
    ])
      .then(([a, r]) => {
        if (!actuel || !a.data || !r.data) return;
        setAlertes(a.data);
        setSeuil(r.data.seuil_absences);
      })
      .catch(() => undefined);
    return () => {
      actuel = false;
      setAlertes(null);
    };
  }, [filiereId, niveau]);

  if (!alertes || seuil === null) return null;
  return (
    <section className="m-carte pr-alertes" aria-labelledby="pr-alertes">
      <h2 id="pr-alertes">Absences au-delà de {seuil} par EC</h2>
      {alertes.length === 0 ? (
        <p className="m-sec">Aucun étudiant de cette classe n'a dépassé {seuil} absences non justifiées dans un EC.</p>
      ) : (
        <ul>
          {alertes.map((a) => (
            <li key={`${a.etudiant_id}-${a.ec_id}`}>
              <span className="pr-alertes__qui">
                <strong>{a.prenom} {a.nom}</strong>
                {a.matricule && <span className="m-sec">{a.matricule}</span>}
              </span>
              <span className="pr-alertes__ec">
                {a.ec_intitule} <span className="m-sec">{a.ec_code}</span>
              </span>
              <span className="pr-alertes__n">
                <WarningCircle weight="fill" aria-hidden="true" />
                {a.absences} absences
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
