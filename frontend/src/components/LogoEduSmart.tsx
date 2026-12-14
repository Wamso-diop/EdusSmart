// Marque EduSmart redessinée d'après Logo.png (rectangle encre, demi-anneau cyan, point encre).
// Couleurs via tokens : --logo-encre, --logo-cyan, --logo-fond (le blanc intérieur suit le fond).
export function LogoEduSmart({ withName = true, className = "" }: { withName?: boolean; className?: string }) {
  return (
    <span className={`logo ${className}`}>
      <svg viewBox="0 0 260 400" aria-hidden="true" className="logo__mark">
        <rect x="27" y="0" width="173" height="400" fill="var(--logo-encre)" />
        <path d="M200 0 A200 200 0 0 0 200 400 Z" fill="var(--logo-cyan)" />
        <path d="M200 100 A100 100 0 0 0 200 300 Z" fill="var(--logo-fond)" />
        <circle cx="201" cy="200" r="58" fill="var(--logo-encre)" />
      </svg>
      {withName ? <span className="logo__nom">EduSmart</span> : <span className="sr-only">EduSmart</span>}
    </span>
  );
}
