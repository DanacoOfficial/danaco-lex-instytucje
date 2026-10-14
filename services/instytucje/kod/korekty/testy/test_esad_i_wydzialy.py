"""Testy korekty esad_i_wydzialy: powielony e-Sąd i sklejone adresy zamiejscowe."""

import sqlite3

from kod.korekty import esad_i_wydzialy as k


def test_rozdziel_na_poziomie_pomija_przecinek_w_nawiasie():
    tekst = "Rynek 1 (VI Wydział Cywilny, Karny), Boczna 2"
    assert k._rozdziel_na_poziomie(tekst) == [
        "Rynek 1 (VI Wydział Cywilny, Karny)", "Boczna 2"]


def test_poza_nawiasami_i_adres_wielokrotny():
    assert k._poza_nawiasami("Rynek 1 (a, b), Boczna 2") == "Rynek 1 , Boczna 2"
    assert k._adres_wielokrotny("Rynek 1 (Wydział X), Boczna 2", "") is True
    assert k._adres_wielokrotny("Rynek 1", "Toruń") is False


def test_rozdziel_ulice_oddziela_siedzibe_od_zamiejscowych():
    siedziba, zamiejscowe = k._rozdziel_ulice(
        "Rynek 1, Boczna 2 (VIII Wydział Zamiejscowy) 5")
    assert siedziba == "Rynek 1"
    # Numer domu doklejony na koniec za nawiasem zostaje odcięty.
    assert zamiejscowe == ["Boczna 2 (VIII Wydział Zamiejscowy)"]


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " ulica TEXT, miejscowosc TEXT, miejscowosc_norm TEXT, uwagi TEXT);"
        "CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
        " nazwa TEXT, nazwa_norm TEXT, ulica TEXT, miejscowosc TEXT);"
    )
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj) VALUES"
                 " (1, 'Sąd Rejonowy Lublin-Zachód w Lublinie', 'Sądy rejonowe')")
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj) VALUES"
                 " (2, 'Sąd Rejonowy w Toruniu', 'Sądy rejonowe')")
    baza.execute("INSERT INTO komorki(id, instytucja_id, nazwa, nazwa_norm, ulica)"
                 " VALUES (1, 1, 'VI Wydział Cywilny (e-Sąd)', '', 'Boczna Lubomelskiej 13')")
    baza.execute("INSERT INTO komorki(id, instytucja_id, nazwa, nazwa_norm, ulica)"
                 " VALUES (2, 2, 'VI Wydział Cywilny (e-Sąd)', '', 'Boczna Lubomelskiej 13')")
    baza.commit()
    return baza


def test_zastosuj_zostawia_jeden_esad():
    baza = _baza()
    liczby = k.zastosuj(baza)
    assert liczby["esad_usuniete"] == 1
    assert liczby["esad_zostawione"] == 1
    zostaly = baza.execute(
        "SELECT instytucja_id FROM komorki WHERE nazwa = 'VI Wydział Cywilny (e-Sąd)'"
    ).fetchall()
    assert zostaly == [(1,)]
    assert k.sprawdz(baza) == []


def test_zastosuj_powtorzony_nic_nie_zmienia():
    baza = _baza()
    k.zastosuj(baza)
    assert k.zastosuj(baza)["esad_usuniete"] == 0
