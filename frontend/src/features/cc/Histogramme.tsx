import "@/prototypes/resultat.css";

const fr = (n: number) => n.toLocaleString("fr-FR", { maximumFractionDigits: 2 });

/** Notes de la classe en 10 tranches égales de 0 au total (maquette « Résultat » validée) ;
 *  la tranche de l'étudiant, si on la donne, est en couleur et étiquetée « Vous ». */
export function Histogramme({ repartition, total, moyenne, note }: { repartition: number[]; total: number; moyenne: number | null; note?: number | null }) {
  const pas = total / repartition.length;
  const tranche = (i: number) => `${fr(i * pas)} à ${fr((i + 1) * pas)}`;
  const maTranche = note === null || note === undefined ? -1 : Math.min(repartition.length - 1, Math.floor((note / total) * repartition.length));
  const max = Math.max(1, ...repartition);
  return (
    <>
      <div className="r-histo" aria-hidden="true">
        {moyenne !== null && (
          <span className="r-histo__moyenne" style={{ insetInlineStart: `${(moyenne / total) * 100}%` }}>
            <span>Moyenne {fr(moyenne)}</span>
          </span>
        )}
        {repartition.map((n, i) => (
          <div key={i} className="r-histo__col" data-moi={i === maTranche || undefined}>
            <span className="r-histo__bulle">
              {n} étudiant{n > 1 ? "s" : ""}, de {tranche(i)}
            </span>
            {i === maTranche && (
              <span className="r-histo__vous" style={{ insetBlockEnd: `calc(${(n / max) * 100}% + 6px)` }}>
                Vous
              </span>
            )}
            <span className="r-histo__barre" style={{ blockSize: `${(n / max) * 100}%` }} />
          </div>
        ))}
      </div>
      <div className="r-axe" aria-hidden="true">
        {[0, 0.2, 0.4, 0.6, 0.8, 1].map((f) => (
          <span key={f} style={{ insetInlineStart: `${f * 100}%` }}>{fr(f * total)}</span>
        ))}
      </div>
      <table className="sr-only">
        <caption>Nombre d'étudiants par tranche de notes, sur {fr(total)}</caption>
        <thead>
          <tr>
            <th scope="col">Tranche</th>
            <th scope="col">Étudiants</th>
          </tr>
        </thead>
        <tbody>
          {repartition.map((n, i) => (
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
    </>
  );
}
