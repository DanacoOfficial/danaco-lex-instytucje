"""Testy pochodzenia: opis źródła bez odnośnika i czyszczenie treści karty."""

import sqlite3

from kod.korekty import pochodzenie as k


def test_opis_zrodla_mapuje_domeny_na_slowny_opis():
    assert k._opis_zrodla("https://dane.gov.pl/zbior") == "zbiór otwarty administracji publicznej"
    assert k._opis_zrodla("http://isap.sejm.gov.pl/x") == "dziennik urzędowy"
    assert k._opis_zrodla("https://stat.gov.pl/teryt") == "wykaz TERYT"
    assert k._opis_zrodla("https://przyklad.gov.pl") == "strona własna jednostki"
    assert k._opis_zrodla("") == ""


def test_oczysc_zdejmuje_note_wydawcy_i_adres_sieciowy():
    tekst = ("Urząd Gminy X\nadres: ul. Rynek 1\n"
             "Zobacz https://wolters.example/karta\n"
             "Copyright © 2026 Wolters Kluwer Polska\n")
    czysty = k._oczysc(tekst)
    assert "Rynek 1" in czysty
    assert "http" not in czysty
    assert "Wolters" not in czysty and "Copyright" not in czysty


def test_zastosuj_zamienia_odnosnik_zrodla_na_opis():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, tekst TEXT, zrodla TEXT,"
        " zrodlo_url TEXT);"
        "CREATE TABLE osoby (id INTEGER PRIMARY KEY, zrodlo_url TEXT);"
    )
    baza.execute("INSERT INTO karty VALUES (1, 'treść', 'drzewo katalogowe',"
                 " 'https://dane.gov.pl/x')")
    liczby = k.zastosuj(baza)
    assert isinstance(liczby, dict)
    url = baza.execute("SELECT zrodlo_url FROM karty WHERE id = 1").fetchone()[0]
    assert url == "zbiór otwarty administracji publicznej"
    # Bieg powtórzony nie zmienia już niczego istotnego i nie wyrzuca wyjątku.
    assert isinstance(k.zastosuj(baza), dict)
    assert isinstance(k.sprawdz(baza), list)
