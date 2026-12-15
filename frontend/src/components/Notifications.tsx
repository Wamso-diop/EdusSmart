import { useState } from "react";
import { useNavigate } from "react-router";
import { Popover } from "radix-ui";
import { Bell } from "@phosphor-icons/react";
import type { useNotifications } from "@/lib/notifications";
import { heure, jourCourt, jourDe } from "@/features/seances/semaine";

function date(iso: string) {
  const jour = jourDe(new Date(iso));
  return jour === jourDe(new Date()) ? `Aujourd'hui à ${heure(iso)}` : `${jourCourt(jour)} à ${heure(iso)}`;
}

/** Cloche et panneau des notifications (calculées par le serveur selon le rôle). */
export function Notifications({ liste, vues, marquer, charger }: ReturnType<typeof useNotifications>) {
  const aller = useNavigate();
  const [ouvert, setOuvert] = useState(false);

  const nonLues = (liste ?? []).filter((n) => !vues.includes(n.id));
  return (
    <Popover.Root
      open={ouvert}
      onOpenChange={(o) => {
        setOuvert(o);
        if (o) charger();
      }}
    >
      <Popover.Trigger asChild>
        <button
          className={nonLues.length ? "m-icone-btn m-cloche" : "m-icone-btn"}
          aria-label={nonLues.length ? `Notifications, ${nonLues.length} non lues` : "Notifications"}
        >
          <Bell weight={ouvert ? "fill" : "regular"} aria-hidden="true" />
        </button>
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content className="ntf" align="end" sideOffset={6} collisionPadding={8}>
          <div className="ntf-tete">
            <h2>Notifications</h2>
            {nonLues.length > 0 && (
              <button className="ntf-tout" onClick={() => marquer(nonLues.map((n) => n.id))}>
                Tout marquer comme lu
              </button>
            )}
          </div>
          {liste === null ? (
            <p className="ntf-vide">Chargement…</p>
          ) : liste.length === 0 ? (
            <p className="ntf-vide">Rien de nouveau. Les cours qui commencent, les CC ouverts et les résultats publiés s'afficheront ici.</p>
          ) : (
            <ul className="ntf-liste">
              {liste.map((n) => (
                <li key={n.id}>
                  <button
                    className="ntf-ligne"
                    data-lue={vues.includes(n.id) || undefined}
                    onClick={() => {
                      marquer([n.id]);
                      setOuvert(false);
                      aller(n.lien);
                    }}
                  >
                    <span className="ntf-titre">
                      {!vues.includes(n.id) && <span className="sr-only">Non lue : </span>}
                      {n.titre}
                    </span>
                    <span className="ntf-texte">{n.texte}</span>
                    <time className="ntf-quand" dateTime={n.quand}>
                      {date(n.quand)}
                    </time>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
