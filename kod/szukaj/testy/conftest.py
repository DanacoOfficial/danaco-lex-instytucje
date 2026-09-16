"""Oprawa testów silnika: mała baza syntetyczna zamiast produkcyjnej.

Testy stały dotąd wyłącznie na bazie produkcyjnej albo nie istniały wcale.
Baza z kilkunastu kart buduje się w ułamku sekundy, więc testy wolno uruchamiać
po każdej zmianie, a przypadki brzegowe da się w niej zapisać wprost — zamiast
zostawiać je w komentarzach, jak dotąd.
"""

import os
import sqlite3
import sys

import pytest

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(KORZEN, "kod", "szukaj"))
sys.path.insert(0, os.path.join(KORZEN, "kod", "scalanie"))

KARTY = (
    # id, tree, nazwa, rodzaj, grupa, miejscowosc, ulica
    (1, "sr_1", "Sąd Rejonowy dla Wrocławia-Krzyków", "Sądy rejonowe",
     "Sądy i komornicy", "Wrocław", "Podwale 30"),
    (2, "sr_1", "Sąd Rejonowy w Białogardzie", "Sądy rejonowe",
     "Sądy i komornicy", "Białogard", "Lipowa 1"),
    (3, "so_2", "Sąd Okręgowy we Wrocławiu", "Sądy okręgowe",
     "Sądy i komornicy", "Wrocław", "Sądowa 1"),
    (4, "ik_8", "Izba Komornicza we Wrocławiu", "Izby komornicze",
     "Sądy i komornicy", "Wrocław", "Powstańców Śląskich 56"),
    (5, "17_53", "Krajowy Rejestr Karny", "Urzędy centralne",
     "Administracja", "Warszawa", "Czerniakowska 100"),
    (6, "us_9", "Urząd Skarbowy Wrocław-Krzyki", "Urzędy skarbowe",
     "Administracja", "Wrocław", "Sztabowa 100"),
    (7, "sn_4", "Sąd Najwyższy", "Sąd Najwyższy",
     "Sądy i komornicy", "Warszawa", "Plac Krasińskich 2/4/6"),
)


@pytest.fixture
def baza(tmp_path):
    import scal_bazy
    from normalizacja import bez_znakow

    sciezka = tmp_path / "proba.db"
    polaczenie = sqlite3.connect(sciezka)
    polaczenie.executescript(scal_bazy.SCHEMAT)
    for wiersz in KARTY:
        polaczenie.execute(
            "INSERT INTO karty(id, tree, nazwa, nazwa_norm, rodzaj, grupa, podgrupa,"
            " miejscowosc, miejscowosc_norm, ulica, tekst)"
            " VALUES (?,?,?,?,?,?,'',?,?,?,'')",
            (wiersz[0], wiersz[1], wiersz[2], bez_znakow(wiersz[2]), wiersz[3],
             wiersz[4], wiersz[5], bez_znakow(wiersz[5]), wiersz[6]),
        )
        polaczenie.execute(
            "INSERT INTO karty_katalog(karta_id, tree, glowna) VALUES (?,?,1)",
            (wiersz[0], wiersz[1]),
        )
    # Izba komornicza stoi także pod korporacjami zawodowymi — przypadek
    # podwójnej przynależności, dla którego powstała tablica `karty_katalog`.
    polaczenie.execute(
        "INSERT INTO karty_katalog(karta_id, tree, glowna) VALUES (4, 'ik_88', 0)")
    for tree, rodzaj in (("sr_1", "Sądy rejonowe"), ("so_2", "Sądy okręgowe"),
                         ("ik_8", "Izby komornicze"), ("ik_88", "Izby komornicze"),
                         ("17_53", "Urzędy centralne"), ("us_9", "Urzędy skarbowe"),
                         ("sn_4", "Sąd Najwyższy")):
        polaczenie.execute(
            "INSERT INTO katalog(tree, grupa, podgrupa, rodzaj, liczba)"
            " VALUES (?,'','',?,0)", (tree, rodzaj))
    scal_bazy.zasil_skroty(polaczenie)
    scal_bazy.zasil_metryke(polaczenie, "2026-09-16")
    scal_bazy.zindeksuj(polaczenie)
    polaczenie.execute(
        "UPDATE katalog SET liczba ="
        " (SELECT COUNT(*) FROM karty_katalog WHERE karty_katalog.tree = katalog.tree)")
    polaczenie.commit()
    polaczenie.close()
    return sciezka
