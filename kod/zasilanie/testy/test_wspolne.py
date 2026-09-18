"""Wspólne przybory zasilania: tożsamość karty, porządkowanie pól, dopisanie.

`dopisz_karte` jest jedynym wejściem do zasobu — każdy moduł zasilania nim
stoi. Trzy rzeczy muszą trzymać: karta nie powstaje drugi raz, powstaje wraz
z przynależnością katalogową i wraz z wpisami indeksu. Karta wpisana do samej
tabeli `karty` dla odbiorcy nie istnieje.
"""

import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "zasilanie"))
sys.path.insert(0, str(KORZEN / "kod" / "scalanie"))
sys.path.insert(0, str(KORZEN / "kod" / "szukaj"))

import wspolne  # noqa: E402
from normalizacja import bez_znakow  # noqa: E402


def _baza(tmp_path):
    import scal_bazy
    b = sqlite3.connect(tmp_path / "z.db")
    b.executescript(scal_bazy.SCHEMAT)
    return b


REKORD = {
    "nazwa": "Urząd Gminy Ruja", "rodzaj": "Urzędy gmin", "grupa": "Administracja",
    "miejscowosc": "Ruja", "ulica": "ul. Ruja 23", "nip": "6911003023",
    "regon": "000544290", "telefon": "76 858 04 11",
}


def test_identyfikator_porownuje_pelny_regon():
    """Porównanie po przedrostku scaliło kiedyś 16 izb w jedną krajową."""
    assert wspolne.identyfikator("", "000544290") != wspolne.identyfikator("", "000544")
    assert wspolne.identyfikator("6911003023", "") == wspolne.identyfikator("6911003023", "")


def test_ulica_traci_przedrostek():
    assert wspolne.ulica_bez_przedrostka("ul. Ruja 23") == "Ruja 23"
    assert wspolne.ulica_bez_przedrostka("aleja Wojska Polskiego 1") \
        == "aleja Wojska Polskiego 1"


def test_dopisanie_zaklada_karte_przynaleznosc_i_galaz(tmp_path):
    b = _baza(tmp_path)
    wspolne.zapewnij_galaz(b, "ug_1", "Administracja", "", "Urzędy gmin")
    numer, nowa = wspolne.dopisz_karte(b, dict(REKORD), "ug_1", bez_znakow)
    assert nowa is True
    assert b.execute("SELECT COUNT(*) FROM karty").fetchone()[0] == 1
    assert b.execute(
        "SELECT COUNT(*) FROM karty_katalog WHERE karta_id = ?", (numer,)
    ).fetchone()[0] == 1
    assert b.execute("SELECT COUNT(*) FROM katalog WHERE tree = 'ug_1'").fetchone()[0] == 1


def test_ta_sama_jednostka_nie_powstaje_drugi_raz(tmp_path):
    b = _baza(tmp_path)
    wspolne.zapewnij_galaz(b, "ug_1", "Administracja", "", "Urzędy gmin")
    pierwszy, nowa = wspolne.dopisz_karte(b, dict(REKORD), "ug_1", bez_znakow)
    drugi, powtorzona = wspolne.dopisz_karte(b, dict(REKORD), "ug_1", bez_znakow)
    assert pierwszy == drugi
    assert nowa is True and powtorzona is False
    assert b.execute("SELECT COUNT(*) FROM karty").fetchone()[0] == 1


def test_druga_galaz_dopisuje_przynaleznosc_a_nie_karte(tmp_path):
    """Izba komornicza stoi i pod komornikami, i pod korporacjami zawodowymi."""
    b = _baza(tmp_path)
    wspolne.zapewnij_galaz(b, "ug_1", "Administracja", "", "Urzędy gmin")
    numer, _ = wspolne.dopisz_karte(b, dict(REKORD), "ug_1", bez_znakow)
    wspolne.zapewnij_galaz(b, "ug_2", "Administracja", "", "Urzędy gmin")
    wspolne.dopisz_karte(b, dict(REKORD), "ug_2", bez_znakow)
    assert b.execute("SELECT COUNT(*) FROM karty").fetchone()[0] == 1
    assert b.execute(
        "SELECT COUNT(*) FROM karty_katalog WHERE karta_id = ?", (numer,)
    ).fetchone()[0] == 2


def test_indeks_powstaje_i_znajduje_karte(tmp_path):
    b = _baza(tmp_path)
    wspolne.zapewnij_galaz(b, "ug_1", "Administracja", "", "Urzędy gmin")
    wspolne.dopisz_karte(b, dict(REKORD), "ug_1", bez_znakow)
    wpisow = wspolne.zaindeksuj(b)
    assert wpisow > 0
    assert b.execute(
        "SELECT COUNT(*) FROM slowa_pelne WHERE slowo = 'ruja'").fetchone()[0] >= 1


def test_liczniki_galezi_licza_przynaleznosci(tmp_path):
    b = _baza(tmp_path)
    wspolne.zapewnij_galaz(b, "ug_1", "Administracja", "", "Urzędy gmin")
    wspolne.dopisz_karte(b, dict(REKORD), "ug_1", bez_znakow)
    wspolne.przelicz_liczniki(b)
    assert b.execute("SELECT liczba FROM katalog WHERE tree = 'ug_1'").fetchone()[0] == 1
