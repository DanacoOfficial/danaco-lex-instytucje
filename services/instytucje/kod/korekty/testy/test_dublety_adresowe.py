"""Testy korekty dublety_adresowe: scalenie kart tej samej jednostki po adresie."""

import sqlite3

from kod.korekty import dublety_adresowe as k


def test_numer_i_ulica_uproszczona():
    assert k._numer("Al. Piłsudskiego 52/54") == "52/54"
    assert k._ulica_uproszczona("Al. Piłsudskiego 52/54") == "aleja pilsudskiego 52 54"


def test_ten_sam_adres_mimo_roznego_zapisu():
    assert k._ten_sam_adres("Al. Piłsudskiego 52/54",
                            "Aleja Józefa Piłsudskiego 52/54") is True
    # Inny numer domu → inny adres.
    assert k._ten_sam_adres("Rynek 1", "Rynek 2") is False


def test_ta_sama_jednostka_odroznia_sasiadow_pod_adresem():
    assert k._ta_sama_jednostka("Powiatowe Centrum Pomocy Rodzinie w Toruniu",
                                "Powiatowe Centrum Pomocy Rodzinie") is True
    # Dwie różne instytucje pod jednym adresem.
    assert k._ta_sama_jednostka("Powiatowe Centrum Pomocy Rodzinie",
                                "Zespół do spraw Orzekania o Niepełnosprawności") is False


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, nazwa_norm TEXT,"
        " nazwa_glowna TEXT, rodzaj TEXT, tree TEXT, zrodla TEXT, zrodlo_id INTEGER,"
        " id_zastany TEXT, ulica TEXT, kod_pocztowy TEXT, miejscowosc_norm TEXT,"
        " jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE komorki (instytucja_id INTEGER, jednostka_odwolawcza_id INTEGER);"
        "CREATE TABLE osoby (instytucja_id INTEGER);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER);"
        "CREATE TABLE rachunki (instytucja_id INTEGER);"
        "CREATE TABLE powiazania (instytucja_id INTEGER, cel_id INTEGER);"
    )
    return baza


def _wstaw(baza, ident, nazwa, ulica, zrodlo_id, id_zastany, zrodla=""):
    baza.execute(
        "INSERT INTO karty(id, nazwa, nazwa_norm, nazwa_glowna, rodzaj, tree, zrodla,"
        " zrodlo_id, id_zastany, ulica, kod_pocztowy, miejscowosc_norm)"
        " VALUES (?,?,?,?,'Centra pomocy rodzinie','cpr',?,?,?,?,'87-100','torun')",
        (ident, nazwa, "", nazwa, zrodla, zrodlo_id, id_zastany, ulica))


def test_zastosuj_scala_pare_z_dwoch_zrodel():
    baza = _baza()
    # Karta z katalogu (zrodlo_id) i karta zastana (id_zastany) — ten sam adres i jednostka.
    _wstaw(baza, 1, "Powiatowe Centrum Pomocy Rodzinie w Toruniu",
           "Al. Piłsudskiego 52/54", 100, "", zrodla="katalog")
    _wstaw(baza, 2, "Powiatowe Centrum Pomocy Rodzinie",
           "Aleja Józefa Piłsudskiego 52/54", None, "z-9", zrodla="zastana")
    baza.execute("INSERT INTO osoby VALUES (1)")
    baza.commit()
    liczby = k.zastosuj(baza)
    assert liczby["scalone karty"] == 1
    assert baza.execute("SELECT COUNT(*) FROM karty").fetchone()[0] == 1
    # Osoba karty scalonej została przepięta, nie zgubiona.
    assert baza.execute("SELECT COUNT(*) FROM osoby").fetchone()[0] == 1
    assert k.sprawdz(baza) == []


def test_zastosuj_bez_pary_nic_nie_scala():
    baza = _baza()
    _wstaw(baza, 1, "Urząd A", "Rynek 1", 100, "")
    _wstaw(baza, 2, "Zupełnie Inny Urząd", "Rynek 500", None, "z-1")
    baza.commit()
    assert k.zastosuj(baza)["scalone karty"] == 0
    assert k.zastosuj(baza)["scalone karty"] == 0
