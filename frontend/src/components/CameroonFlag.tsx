// Drapeau du Cameroun : trois bandes verticales égales (vert, rouge, jaune) et l'étoile
// jaune à cinq branches au centre de la bande rouge. Couleurs officielles via les tokens --flag-*.
const STAR = Array.from({ length: 10 }, (_, i) => {
  const r = i % 2 === 0 ? 1 : 0.382; // rayon intérieur d'une étoile régulière
  const a = ((-90 + i * 36) * Math.PI) / 180;
  return `${(r * Math.cos(a)).toFixed(4)},${(r * Math.sin(a)).toFixed(4)}`;
}).join(" ");

export function CameroonFlag({ className = "" }: { className?: string }) {
  return (
    <div className={`flag ${className}`} role="img" aria-label="Drapeau du Cameroun">
      <span className="flag__band flag__band--vert" />
      <span className="flag__band flag__band--rouge">
        <svg className="flag__star" viewBox="-1 -1.05 2 2" aria-hidden="true">
          <polygon points={STAR} />
        </svg>
      </span>
      <span className="flag__band flag__band--jaune" />
    </div>
  );
}
