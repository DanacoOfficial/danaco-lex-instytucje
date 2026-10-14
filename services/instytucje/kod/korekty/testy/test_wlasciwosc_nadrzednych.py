"""Testy korekty wlasciwosc_nadrzednych: obszar nadrzędnej z obszarów podległych."""

import sqlite3

from kod.korekty import wlasciwosc_nadrzednych as k


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, rodzaj TEXT,"
        " jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, obszar TEXT,"
        " rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT);"
    )
    # Prokuratura rejonowa (2) podległa okręgowej (1); rejonowa ma obszar,
    # okręgowa nie — po korekcie okręgowa dziedziczy obszar rejonowej.
    baza.execute("INSERT INTO karty VALUES (1, 'Prokuratury okręgowe', NULL)")
    baza.execute("INSERT INTO karty VALUES (2, 'Prokuratury rejonowe', 1)")
    baza.execute("INSERT INTO wlasciwosc VALUES (2, 'Wrocław', 'gmina', '0264011', '')")
    baza.commit()
    return baza


def test_zastosuj_dopelnia_obszar_nadrzednej():
    baza = _baza()
    liczby = k.zastosuj(baza)
    assert liczby["obszarow_dopelnionych"] == 1
    assert liczby["jednostek"] == 1
    wpis = baza.execute(
        "SELECT obszar, teryt, zakres FROM wlasciwosc WHERE instytucja_id = 1").fetchone()
    assert wpis == ("Wrocław", "0264011", "obszar jednostki podległej")


def test_zastosuj_nie_dziedziczy_poza_drabina():
    # Urząd gminy pod starostwem nie jest drabiną instancyjną — brak dziedziczenia.
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, rodzaj TEXT,"
        " jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, obszar TEXT,"
        " rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT);"
    )
    baza.execute("INSERT INTO karty VALUES (1, 'Starostwa powiatowe', NULL)")
    baza.execute("INSERT INTO karty VALUES (2, 'Urzędy gmin', 1)")
    baza.execute("INSERT INTO wlasciwosc VALUES (2, 'Gmina', 'gmina', '1401011', '')")
    baza.commit()
    assert k.zastosuj(baza)["obszarow_dopelnionych"] == 0


def test_zastosuj_powtorzony_nic_nie_dokłada():
    baza = _baza()
    k.zastosuj(baza)
    assert k.zastosuj(baza)["obszarow_dopelnionych"] == 0
    assert isinstance(k.sprawdz(baza), list)
