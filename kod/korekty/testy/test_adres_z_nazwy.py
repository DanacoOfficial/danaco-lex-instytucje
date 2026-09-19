"""Testy korekty adres_z_nazwy: wydzielenie adresu z nazwy i schemat witryny."""

import sqlite3

from kod.korekty import adres_z_nazwy as k


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " ulica TEXT, nazwa_glowna TEXT, www TEXT);"
    )
    return baza


def test_rozdziel_wydziela_ogon_adresowy():
    # Ogon „Wroniniec 59" ma kształt adresu i po odcięciu zostaje nazwa nośna.
    assert k._rozdziel("Dom Pomocy Społecznej Wroniniec 59") == (
        "Dom Pomocy Społecznej", "Wroniniec 59")


def test_rozdziel_nie_rusza_liczby_w_srodku_nazwy():
    # Numer nie stoi na końcu — to nazwa własna, nie adres.
    assert k._rozdziel("Dom Pomocy Społecznej nr 2 w Krakowie") == (
        "Dom Pomocy Społecznej nr 2 w Krakowie", "")


def test_rozdziel_odrzuca_urwany_przyimek():
    # Po odcięciu nazwa kończyłaby się przyimkiem — odcięto za dużo.
    assert k._rozdziel("Ośrodek Pomocy w 12")[1] == ""


def test_zastosuj_wydziela_adres_i_dopisuje_schemat_witryny():
    baza = _baza()
    baza.execute("INSERT INTO karty VALUES (1, 'Dom Pomocy Społecznej Wroniniec 59',"
                 " 'Domy pomocy społecznej', '', '', 'gov.pl/dps')")
    liczby = k.zastosuj(baza)
    assert liczby["adres_wydzielony"] == 1
    assert liczby["witryna_ze_schematem"] == 1
    ulica, nazwa_glowna, www = baza.execute(
        "SELECT ulica, nazwa_glowna, www FROM karty WHERE id = 1").fetchone()
    assert ulica == "Wroniniec 59"
    assert nazwa_glowna == "Dom Pomocy Społecznej Wroniniec 59"
    assert www == "https://gov.pl/dps"


def test_zastosuj_powtorzony_nic_nie_zmienia_i_sprawdz_czyste():
    baza = _baza()
    baza.execute("INSERT INTO karty VALUES (1, 'Środowiskowy Dom Samopomocy Kije 15',"
                 " 'Środowiskowe domy samopomocy', '', '', '')")
    k.zastosuj(baza)
    drugi = k.zastosuj(baza)
    assert drugi["adres_wydzielony"] == 0
    assert k.sprawdz(baza) == []
