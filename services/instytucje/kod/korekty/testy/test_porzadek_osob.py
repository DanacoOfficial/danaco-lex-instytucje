"""Testy korekty porzadek_osob: odpad parsera, przesunięte imiona, dublety."""

import sqlite3

from kod.korekty import porzadek_osob as k


def test_odpad_rozpoznaje_elementy_strony():
    # Oba człony z wykazu odpadu → cały rekord jest śmieciem.
    assert k._odpad("Archiwum", "Aktualne") is True
    assert k._odpad("Udostępnij", "Stopka") is True
    # Prawdziwa osoba nie jest odpadem.
    assert k._odpad("Jan", "Kowalski") is False


def test_przesuniete_zwraca_dwa_czlony_albo_none():
    assert k._przesuniete("Pokój", "Szarlip Andrzej") == ("Szarlip", "Andrzej")
    # Imię nie jest odpadem — nie przesuwamy.
    assert k._przesuniete("Andrzej", "Szarlip") is None


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
        " imie TEXT, nazwisko TEXT, funkcja TEXT);"
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT);"
    )
    baza.execute("INSERT INTO karty VALUES (1, 'Sąd Rejonowy w Kłodzku')")
    # Prawdziwa osoba (żeby „Andrzej" był znany jako imię).
    baza.execute("INSERT INTO osoby VALUES (1, 1, 'Andrzej', 'Nowak', 'Prezes Sądu')")
    # Odpad w całości.
    baza.execute("INSERT INTO osoby VALUES (2, 1, 'Archiwum', 'Aktualne', 'Starosta')")
    # Przesunięte imię: „Pokój" + „Szarlip Andrzej".
    baza.execute("INSERT INTO osoby VALUES (3, 1, 'Pokój', 'Szarlip Andrzej', 'Kierownik')")
    baza.commit()
    return baza


def test_zastosuj_usuwa_odpad_i_przywraca_imie():
    baza = _baza()
    liczby = k.zastosuj(baza)
    assert liczby["odpad_usuniety"] == 1
    assert liczby["imie_przywrocone"] == 1
    assert baza.execute("SELECT COUNT(*) FROM osoby WHERE id = 2").fetchone()[0] == 0
    imie, nazwisko = baza.execute(
        "SELECT imie, nazwisko FROM osoby WHERE id = 3").fetchone()
    assert (imie, nazwisko) == ("Andrzej", "Szarlip")


def test_zastosuj_scala_dublet_osoby():
    baza = _baza()
    baza.execute("INSERT INTO osoby VALUES (4, 1, 'Jan', 'Kowalski', 'Prezes Sądu Rejonowego')")
    baza.execute("INSERT INTO osoby VALUES (5, 1, 'Jan', 'Kowalski', 'Prezes Sądu')")
    baza.commit()
    liczby = k.zastosuj(baza)
    assert liczby["dublet_osoby_scalony"] == 1
    # Zostaje rekord z pełniejszym opisem funkcji.
    zostal = baza.execute(
        "SELECT funkcja FROM osoby WHERE imie = 'Jan' AND nazwisko = 'Kowalski'").fetchall()
    assert len(zostal) == 1
    assert zostal[0][0] == "Prezes Sądu Rejonowego"


def test_zastosuj_powtorzony_nic_nie_zmienia():
    baza = _baza()
    k.zastosuj(baza)
    drugi = k.zastosuj(baza)
    assert drugi["odpad_usuniety"] == 0
    assert drugi["imie_przywrocone"] == 0
    assert isinstance(k.sprawdz(baza), list)
