"""Testy korekty placowki_nierezydujace: placówki akredytowane z siedzibą za granicą."""

import sqlite3

from kod.korekty import placowki_nierezydujace as k


def test_nierezydujaca_rozpoznaje_brak_polskiego_adresu():
    # Brak polskiego kodu i miejscowości, jest adres → placówka poza Polską.
    assert k._nierezydujaca("", "", "Unter den Linden 72, Berlin") is True
    # Polski kod → rezyduje w Polsce.
    assert k._nierezydujaca("00-580", "", "Aleje Ujazdowskie 1") is False
    # Jest miejscowość → rezyduje.
    assert k._nierezydujaca("", "Warszawa", "Ulica 1") is False
    # Bez adresu nie ma na czym oprzeć rozpoznania.
    assert k._nierezydujaca("", "", "") is False


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, rodzaj TEXT, kod_pocztowy TEXT,"
        " miejscowosc TEXT, ulica TEXT, grupa TEXT, podgrupa TEXT, tree TEXT);"
        "CREATE TABLE katalog (tree TEXT, grupa TEXT, podgrupa TEXT, rodzaj TEXT,"
        " liczba INTEGER, zrodlo TEXT);"
        "CREATE TABLE karty_katalog (karta_id INTEGER, tree TEXT);"
    )
    baza.execute("INSERT INTO karty VALUES (1, 'Ambasady państw obcych w Polsce',"
                 " '', '', 'Rådhuspladsen 1, Kopenhaga', 'Dyplomacja', 'Ambasady', 'amb_1')")
    baza.execute("INSERT INTO katalog VALUES ('amb_1', 'Dyplomacja', 'Ambasady',"
                 " 'Ambasady państw obcych w Polsce', 1, 'drzewo')")
    baza.execute("INSERT INTO karty_katalog VALUES (1, 'amb_1')")
    baza.commit()
    return baza


def test_zastosuj_przenosi_do_wlasnej_galezi():
    baza = _baza()
    liczby = k.zastosuj(baza)
    nowy = "Ambasady państw obcych akredytowane dla Polski z siedzibą za granicą"
    assert liczby[nowy] == 1
    rodzaj, tree = baza.execute("SELECT rodzaj, tree FROM karty WHERE id = 1").fetchone()
    assert rodzaj == nowy
    assert tree == "zew_ambasady_akredytowane_z_siedziba_za_granica"
    # Licznik nowej gałęzi zgadza się z zawartością.
    liczba = baza.execute(
        "SELECT liczba FROM katalog WHERE tree = ?", (tree,)).fetchone()[0]
    assert liczba == 1


def test_zastosuj_powtorzony_nic_nie_zmienia_i_sprawdz_czyste():
    baza = _baza()
    k.zastosuj(baza)
    drugi = k.zastosuj(baza)
    assert all(v == 0 for v in drugi.values()) or drugi == {}
    assert k.sprawdz(baza) == []
