"""Testy korekty wlasciwosc_kolegiow: obszar kolegium z gotowych ścieżek."""

import sqlite3

from kod.korekty import wlasciwosc_kolegiow as k


def _baza(z_terytem=True):
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, rodzaj TEXT, powiat TEXT,"
        " wojewodztwo TEXT, teryt_siedziby TEXT);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, obszar TEXT,"
        " rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT);"
        "CREATE TABLE sciezki_odwolawcze (instytucja_id INTEGER, organ_id INTEGER,"
        " organ_nazwa TEXT, pewnosc TEXT);"
    )
    baza.execute("INSERT INTO karty VALUES (10, 'Samorządowe kolegia odwoławcze',"
                 " 'Kraków', 'małopolskie', '1261011')")
    teryt = "1206082" if z_terytem else ""
    baza.execute("INSERT INTO karty VALUES (1, 'Urzędy gmin', 'krakowski',"
                 " 'małopolskie', ?)", (teryt,))
    baza.execute("INSERT INTO sciezki_odwolawcze VALUES"
                 " (1, 10, 'Samorządowe Kolegium Odwoławcze w Krakowie', 'z przepisu')")
    baza.commit()
    return baza


def test_zastosuj_odtwarza_obszar_kolegium():
    baza = _baza()
    liczby = k.zastosuj(baza)
    assert liczby["kolegiow"] == 1
    assert liczby["obszarow"] == 1
    wpis = baza.execute(
        "SELECT teryt, rodzaj_obszaru FROM wlasciwosc WHERE instytucja_id = 10").fetchone()
    assert wpis == ("1206", "powiat")


def test_zastosuj_bez_tablicy_sciezek_milknie():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, rodzaj TEXT, powiat TEXT,"
        " wojewodztwo TEXT, teryt_siedziby TEXT);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, obszar TEXT,"
        " rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT);"
    )
    liczby = k.zastosuj(baza)
    assert liczby.get("pominiety") == 1


def test_zastosuj_powtorzony_nic_nie_dokłada():
    baza = _baza()
    k.zastosuj(baza)
    assert k.zastosuj(baza)["obszarow"] == 0
    assert k.sprawdz(baza) == []
