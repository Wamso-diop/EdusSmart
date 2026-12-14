// Dates de l'emploi du temps, toujours en heure de Douala (CLAUDE.md règle 9).
// Douala est à UTC+1 toute l'année (pas d'heure d'été) : un jour « AAAA-MM-JJ » commence à T00:00+01:00.
const FUSEAU = "Africa/Douala";
const DECALAGE = "+01:00";

/** Jour de Douala (AAAA-MM-JJ) d'un instant. */
export const jourDe = (d: Date) => new Intl.DateTimeFormat("en-CA", { timeZone: FUSEAU }).format(d);

/** Ajoute n jours à un jour AAAA-MM-JJ. */
export function ajouter(jour: string, n: number) {
  const [a, m, j] = jour.split("-").map(Number);
  return new Date(Date.UTC(a, m - 1, j + n)).toISOString().slice(0, 10);
}

/** Lundi de la semaine qui contient ce jour. */
export function lundi(jour: string) {
  const [a, m, j] = jour.split("-").map(Number);
  const rang = (new Date(Date.UTC(a, m - 1, j)).getUTCDay() + 6) % 7; // lundi = 0
  return ajouter(jour, -rang);
}

/** Début d'un jour de Douala, au format accepté par l'API (avec fuseau). */
export const debutDu = (jour: string) => `${jour}T00:00:00${DECALAGE}`;

const midi = (jour: string) => new Date(`${jour}T12:00:00${DECALAGE}`);
/** « Lundi 14 décembre » (majuscule de début de titre). */
export function nomDuJour(jour: string) {
  const t = new Intl.DateTimeFormat("fr-FR", { timeZone: FUSEAU, weekday: "long", day: "numeric", month: "long" }).format(midi(jour));
  return t[0].toUpperCase() + t.slice(1);
}
export const jourCourt = (jour: string) =>
  new Intl.DateTimeFormat("fr-FR", { timeZone: FUSEAU, day: "numeric", month: "long" }).format(midi(jour));

/** « 08 h 00 » à Douala. */
export function heure(iso: string) {
  const [h, m] = new Intl.DateTimeFormat("fr-FR", { timeZone: FUSEAU, hour: "2-digit", minute: "2-digit" })
    .format(new Date(iso))
    .split(":");
  return `${h} h ${m}`;
}
