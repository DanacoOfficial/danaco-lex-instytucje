"""Odporność silnika na zapytania złośliwe, puste i niedorzeczne.

Wyszukiwarka stoi w sieci i przyjmuje dowolny tekst od dowolnego klienta.
Zapytanie ma prawo nie znaleźć niczego; nie ma prawa wywrócić usługi, zawiesić
jej ani oddać liczby trafień bez trafień. Te próby są tanie i biegną przy
każdej zmianie doboru — dotąd sprawdzało się je ręcznie albo wcale.
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pytest  # noqa: E402

import silnik  # noqa: E402

ZAPYTANIA_TRUDNE = [
    "", " ", ".", "-", "''", '"', '""', '"niedomknięty',
    "a" * 500,
    "sąd OR prokuratura", "sąd AND NOT urząd", "sąd*", "*", "%", "_", "\\",
    "sąd; DROP TABLE karty;--", "' OR '1'='1", "NULL", "0", "-1",
    "ąęśćż", "🙂", "\x00wrocław", "sad\nrejonowy", "\tsąd\t",
    'nazwa:"sad okregowy"', "nazwa:", ":", 'nazwa:"',
    "a b c d e f g h i j k l m n o p",
    "sąd " * 60,
]


@pytest.mark.parametrize("zapytanie", ZAPYTANIA_TRUDNE)
def test_zapytanie_trudne_nie_wywraca_silnika(baza, zapytanie):
    polaczenie = silnik.polacz(str(baza))
    start = time.time()
    ile, wiersze, fasety = silnik.szukaj(polaczenie, zapytanie, limit=5)
    assert (time.time() - start) < 2.0, "zapytanie liczyło się dłużej niż dwie sekundy"
    assert isinstance(ile, int) and ile >= 0
    assert isinstance(wiersze, list)
    assert set(fasety) == {"grupy", "rodzaje", "miejscowosci"}
    # Liczba trafień bez trafień to dla klienta gorsza odpowiedź niż zero:
    # stronicowanie obiecuje wyniki, których nie ma.
    if ile:
        assert wiersze, "podano liczbę trafień, a nie oddano żadnego wiersza"


@pytest.mark.parametrize("granica", [-1, 0, 10 ** 9])
def test_granice_stronicowania(baza, granica):
    """Ujemne i niedorzeczne stronicowanie ma być sprowadzone do sensownego."""
    polaczenie = silnik.polacz(str(baza))
    ile, wiersze, _ = silnik.szukaj(polaczenie, "sad", limit=granica, offset=granica)
    assert isinstance(ile, int)
    assert len(wiersze) <= silnik.MAKS_LIMIT


def test_zapytanie_nie_zmienia_bazy(baza):
    """Wyszukiwanie jest odczytem — żadne zapytanie nie ma prawa niczego zapisać."""
    polaczenie = silnik.polacz(str(baza))
    przed = polaczenie.execute("SELECT COUNT(*) FROM karty").fetchone()[0]
    for zapytanie in ("sąd; DROP TABLE karty;--", "' OR '1'='1", "sad"):
        silnik.szukaj(polaczenie, zapytanie, limit=5)
    assert polaczenie.execute("SELECT COUNT(*) FROM karty").fetchone()[0] == przed
