from datetime import UTC, datetime


def maintenant() -> datetime:
    """Heure actuelle en UTC (avec fuseau). SQLModel la stocke en UTC et la relit en UTC ;
    l'affichage en heure de Douala se fait côté interface (CLAUDE.md, règle 9).

    Les tests la remplacent (monkeypatch) pour simuler l'écoulement du temps.
    """
    return datetime.now(UTC)
