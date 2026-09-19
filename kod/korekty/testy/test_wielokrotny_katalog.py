"""Testy korekty wielokrotny_katalog: jedna karta w wielu gałęziach bez powielania."""

import sqlite3

from kod.korekty import wielokrotny_katalog as k


def test_identyfikator_skraca_regon_lokalny():
    # REGON 14-cyfrowy jednostki lokalnej sprowadza się do 9-cyfrowego macierzystego.
    assert k._identyfikator("123-456-78-90", "12345678512345") == ("1234567890", "123456785")


def test_ta_sama_jednostka_po_identyfikatorach():
    # w: (id, tree, telefon, email, www, tabela_zastana, nip, regon)
    zgodne = [(1, "a", "", "", "", "j", "1234567890", ""),
              (2, "b", "", "", "", "", "1234567890", "")]
    assert k._ta_sama_jednostka(zgodne) is True
    rozne = [(1, "a", "", "", "", "j", "1111111111", ""),
             (2, "b", "", "", "", "", "2222222222", "")]
    assert k._ta_sama_jednostka(rozne) is False


def test_ta_sama_jednostka_bez_identyfikatorow_patrzy_na_kontakt():
    # Bez NIP/REGON: różny telefon → dwie jednostki w jednym budynku.
    dwie = [(1, "a", "111", "", "", "j", "", ""),
            (2, "b", "222", "", "", "", "", "")]
    assert k._ta_sama_jednostka(dwie) is False


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, nazwa_norm TEXT,"
        " miejscowosc_norm TEXT, ulica TEXT, rodzaj TEXT, tree TEXT, telefon TEXT,"
        " email TEXT, www TEXT, tabela_zastana TEXT, nip TEXT, regon TEXT,"
        " teryt_jednostki TEXT, teryt_siedziby TEXT);"
        "CREATE TABLE katalog (tree TEXT, liczba INTEGER);"
        "CREATE TABLE osoby (instytucja_id INTEGER);"
        "CREATE TABLE komorki (instytucja_id INTEGER);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER);"
        "CREATE TABLE rachunki (instytucja_id INTEGER);"
        "CREATE TABLE powiazania (instytucja_id INTEGER, cel_id INTEGER);"
    )
    baza.execute("INSERT INTO katalog VALUES ('sk', 0)")
    baza.execute("INSERT INTO katalog VALUES ('korp', 0)")
    # Ta sama izba komornicza w dwóch gałęziach, ten sam NIP.
    baza.execute("INSERT INTO karty(id, nazwa, nazwa_norm, miejscowosc_norm, ulica, rodzaj,"
                 " tree, tabela_zastana, nip) VALUES (1, 'Izba Komornicza w Krakowie',"
                 " 'izba komornicza w krakowie', 'krakow', 'Rynek 1', 'Izby komornicze',"
                 " 'sk', 'jednostki', '6761234567')")
    baza.execute("INSERT INTO karty(id, nazwa, nazwa_norm, miejscowosc_norm, ulica, rodzaj,"
                 " tree, tabela_zastana, nip) VALUES (2, 'Izba Komornicza w Krakowie',"
                 " 'izba komornicza w krakowie', 'krakow', 'Rynek 1', 'Izby komornicze',"
                 " 'korp', '', '6761234567')")
    baza.commit()
    return baza


def test_zastosuj_zwija_karte_do_wielu_galezi():
    baza = _baza()
    liczby = k.zastosuj(baza)
    assert liczby["karty_zwiniete"] == 1
    assert liczby["przynaleznosci_dodane"] == 1
    assert baza.execute("SELECT COUNT(*) FROM karty").fetchone()[0] == 1
    # Karta zostająca (1) należy do obu gałęzi.
    galezie = {w[0] for w in baza.execute(
        "SELECT tree FROM karty_katalog WHERE karta_id = 1")}
    assert galezie == {"sk", "korp"}


def test_zastosuj_powtorzony_nic_nie_zwija_i_sprawdz_czyste():
    baza = _baza()
    k.zastosuj(baza)
    assert k.zastosuj(baza)["karty_zwiniete"] == 0
    assert k.sprawdz(baza) == []
