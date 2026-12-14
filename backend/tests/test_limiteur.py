from app.services.limiteur import LimiteurIP


def test_seuls_les_echecs_comptent_par_ip_sur_fenetre_glissante():
    lim = LimiteurIP(3, fenetre_s=300)
    assert not lim.bloque("1.1.1.1", 0)
    for t in (0, 1, 2):
        lim.echec("1.1.1.1", t)
    assert lim.bloque("1.1.1.1", 3)
    assert not lim.bloque("2.2.2.2", 3)  # une autre IP n'est pas touchée
    assert not lim.bloque("1.1.1.1", 301)  # le premier échec est sorti de la fenêtre


def test_memoire_bornee_les_ip_inactives_sont_oubliees():
    lim = LimiteurIP(3, fenetre_s=300)
    for i in range(10_001):
        lim.echec(f"10.0.{i // 256}.{i % 256}", 0)
    lim.echec("41.202.1.1", 1000)  # bien après la fenêtre : le nettoyage se déclenche
    assert len(lim._echecs) == 1
