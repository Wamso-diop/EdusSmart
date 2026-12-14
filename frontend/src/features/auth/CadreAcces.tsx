import type { ReactNode } from "react";
import { LogoEduSmart } from "@/components/LogoEduSmart";
import "@/styles/composants.css";
import "./acces.css";

/** Bandeau encre avec le nom de l'école, carte du formulaire, pied. Pas de drapeau (DESIGN.md). */
export function CadreAcces({ children, aide, compact }: { children: ReactNode; aide?: ReactNode; compact?: boolean }) {
  return (
    <div className={compact ? "proto c-page c-page--compact" : "proto c-page"} data-maquette>
      <header className="c-bandeau">
        <LogoEduSmart />
        <p className="c-ecole">
          <span>École Nationale Supérieure</span> <span>Polytechnique de Douala</span>
        </p>
      </header>
      <main className="c-centre">
        <div className="c-carte">
          <div className="c-panneau">{children}</div>
        </div>
        {aide && <p className="c-aide">{aide}</p>}
      </main>
      <footer className="c-pied">EduSmart, plateforme de cours en ligne de l'ENSPD</footer>
    </div>
  );
}
