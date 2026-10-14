"""Testy korekty odwolawczosc: kierunek relacji i szczebel sądu."""

import sqlite3

from kod.korekty import odwolawczosc as k


def test_w_gore_tylko_w_jednej_drabinie():
    szczeble = {1: ("powszechne", 2), 2: ("powszechne", 3), 3: ("administracyjne", 1)}
    assert k._w_gore(szczeble, 1, 2) is True     # okręgowy < apelacyjny
    assert k._w_gore(szczeble, 2, 1) is False    # kierunek odwrotny
    assert k._w_gore(szczeble, 1, 3) is False    # inna drabina
    assert k._w_gore(szczeble, 1, 99) is None    # brak szczebla


def test_czy_odwolawczy_po_nazwie_i_rodzaju():
    assert k._czy_odwolawczy("wydzial odwolawczy", "") is True
    assert k._czy_odwolawczy("wydzial pracy i ubezpieczen spolecznych", "") is True
    assert k._czy_odwolawczy("wydzial cywilny", "cywilny") is False


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE powiazania (instytucja_id INTEGER, cel_id INTEGER, rola TEXT,"
        " cel_nazwa TEXT);"
        "CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
        " jednostka_odwolawcza_id INTEGER, komorka_odwolawcza_id INTEGER,"
        " nazwa_norm TEXT, rodzaj_spraw TEXT);"
    )
    baza.execute("INSERT INTO karty VALUES (1, 'Sąd Okręgowy', 'Sądy okręgowe', NULL)")
    # Apelacyjny z okręgowym jako nadrzędną — zapis odwrotny.
    baza.execute("INSERT INTO karty VALUES (2, 'Sąd Apelacyjny', 'Sądy apelacyjne', 1)")
    baza.commit()
    return baza


def test_zastosuj_zdejmuje_odwrocona_nadrzedna_i_symetrie():
    baza = _baza()
    # Rola odwoławcza w złym kierunku: apelacyjny → okręgowy.
    baza.execute("INSERT INTO powiazania VALUES (2, 1, 'jednostka odwoławcza', 'Sąd Okręgowy')")
    baza.commit()
    liczby = k.zastosuj(baza)
    assert liczby["karty_nadrzedna_zdjeta"] == 1
    assert liczby["powiazania_odwolawcze_usuniete"] == 1
    assert baza.execute(
        "SELECT jednostka_nadrzedna_id FROM karty WHERE id = 2").fetchone()[0] is None
    assert baza.execute("SELECT COUNT(*) FROM powiazania").fetchone()[0] == 0


def test_zastosuj_powtorzony_nic_nie_zmienia_i_sprawdz_czyste():
    baza = _baza()
    baza.execute("UPDATE karty SET jednostka_nadrzedna_id = NULL WHERE id = 2")
    baza.commit()
    k.zastosuj(baza)
    drugi = k.zastosuj(baza)
    assert drugi["karty_nadrzedna_zdjeta"] == 0
    assert k.sprawdz(baza) == []
