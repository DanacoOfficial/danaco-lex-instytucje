"""Testy korekty pola_tekstowe: telefony, adresy zanieczyszczone, sufiks nazwy."""

import sqlite3

from kod.korekty import pola_tekstowe as k


def test_kanoniczny_telefon_stacjonarny_i_komorkowy():
    assert k.kanoniczny_telefon("(22) 270 70 69") == "+48 22 270 70 69"
    assert k.kanoniczny_telefon("660 558 097") == "+48 660 558 097"
    # Zero sprzed kierunkowego (zapis sprzed 2005) nie psuje rozbioru.
    assert k.kanoniczny_telefon("022 542 12 50") == "+48 22 542 12 50"


def test_kanoniczny_telefon_lista_dziedziczy_kierunkowy():
    # Drugi numer bez kierunkowego dziedziczy go po pierwszym.
    assert k.kanoniczny_telefon("22 270 70 69, 270 70 70") == (
        "+48 22 270 70 69; +48 22 270 70 70")


def test_kanoniczny_telefon_wewnetrzny_i_niepoznany():
    assert k.kanoniczny_telefon("22 270 70 69 wew. 31") == "+48 22 270 70 69 wew. 31"
    assert k.kanoniczny_telefon("123") == ""
    assert k.kanoniczny_telefon("") == ""


def test_pole_wyglada_na_telefon_i_ulica_bez_tresci():
    assert k._pole_wyglada_na_telefon("56 61-17-793") is True
    assert k._pole_wyglada_na_telefon("Rynek 1") is False
    assert k._ulica_bez_tresci("- ") is True
    assert k._ulica_bez_tresci("Domaniów 56") is False


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, nazwa_glowna TEXT,"
        " nazwa_norm TEXT, ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT,"
        " miejscowosc_norm TEXT, uwagi TEXT, telefon TEXT, faks TEXT);"
        "CREATE TABLE rachunki (rodzaj_rachunku TEXT, opis TEXT);"
    )
    baza.commit()
    return baza


def test_zastosuj_czysci_telefon_z_adresu_i_ujednolica_numer():
    baza = _baza()
    baza.execute(
        "INSERT INTO karty(id, nazwa, nazwa_glowna, nazwa_norm, ulica, kod_pocztowy,"
        " miejscowosc, miejscowosc_norm, uwagi, telefon, faks)"
        " VALUES (1, 'Urząd', 'Urząd', 'urzad', '56 61-17-793', '87-100', 'Toruń',"
        " 'torun', '', '56 622 10 00', '')")
    liczby = k.zastosuj(baza)
    assert liczby["telefon_w_adresie"] >= 1
    assert liczby["telefon_ujednolicony"] == 1
    ulica, telefon = baza.execute(
        "SELECT ulica, telefon FROM karty WHERE id = 1").fetchone()
    assert ulica == ""
    assert telefon == "+48 56 622 10 00"


def test_zastosuj_odcina_sufiks_terytorialny():
    baza = _baza()
    baza.execute(
        "INSERT INTO karty(id, nazwa, nazwa_glowna, nazwa_norm, ulica, kod_pocztowy,"
        " miejscowosc, miejscowosc_norm, uwagi, telefon, faks)"
        " VALUES (1, 'Urząd Gminy Liw (mazowieckie, węgrowski)', 'Urząd Gminy Liw',"
        " '', '', '', '', '', '', '', '')")
    k.zastosuj(baza)
    assert baza.execute("SELECT nazwa FROM karty WHERE id = 1").fetchone()[0] == (
        "Urząd Gminy Liw")


def test_zastosuj_powtorzony_nic_nie_zmienia_i_sprawdz_czyste():
    baza = _baza()
    baza.execute(
        "INSERT INTO karty(id, nazwa, nazwa_glowna, nazwa_norm, ulica, kod_pocztowy,"
        " miejscowosc, miejscowosc_norm, uwagi, telefon, faks)"
        " VALUES (1, 'Urząd', 'Urząd', 'urzad', 'Rynek 1', '00-001', 'Warszawa',"
        " 'warszawa', '', '22 270 70 69', '')")
    k.zastosuj(baza)
    drugi = k.zastosuj(baza)
    assert drugi["telefon_w_adresie"] == 0
    assert k.sprawdz(baza) == []
