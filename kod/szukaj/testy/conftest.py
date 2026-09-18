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


# Karty do prób właściwości miejscowej: dwie gminy jednego powiatu, miasto
# podzielone między dwa sądy rejonowe oraz organy szczebla powiatowego
# i wojewódzkiego. Kody TERYT są prawdziwe co do budowy, nie co do treści.
KARTY_WLASCIWE = (
    # id, nazwa, rodzaj, teryt_jednostki, teryt_siedziby, kod_pocztowy, miejscowosc
    (101, "Urząd Gminy Bolesławiec", "Urzędy gmin", "0201022", "0201022", "59-700", "Bolesławiec"),
    (102, "Sąd Rejonowy w Bolesławcu", "Sądy rejonowe", "", "0201011", "59-700", "Bolesławiec"),
    (103, "Prokuratura Rejonowa w Bolesławcu", "Prokuratury rejonowe", "", "0201011",
     "59-700", "Bolesławiec"),
    (104, "Sąd Okręgowy w Jeleniej Górze", "Sądy okręgowe", "", "0261011", "58-500",
     "Jelenia Góra"),
    (105, "Starostwo Powiatowe w Bolesławcu", "Starostwa powiatowe", "0201", "0201011",
     "59-700", "Bolesławiec"),
    (106, "Wojewódzki Sąd Administracyjny we Wrocławiu", "Sądy Administracyjne", "",
     "0264011", "50-001", "Wrocław"),
    (107, "Powiatowy Inspektorat Nadzoru Budowlanego w Bolesławcu",
     "Powiatowe inspektoraty nadzoru budowlanego", "", "0201011", "59-700", "Bolesławiec"),
    (108, "Powiatowy Urząd Pracy w Bolesławcu", "Powiatowe Urzędy Pracy", "", "0201011",
     "59-700", "Bolesławiec"),
    (109, "Komornik Sądowy przy Sądzie Rejonowym w Bolesławcu", "Komornicy sądowi", "",
     "0201011", "59-700", "Bolesławiec"),
    (110, "Urząd Skarbowy w Bolesławcu", "Urzędy skarbowe", "", "0201011", "59-700",
     "Bolesławiec"),
    (111, "Sąd Rejonowy dla Wrocławia-Fabrycznej", "Sądy rejonowe", "", "0264011",
     "50-046", "Wrocław"),
    (112, "Sąd Rejonowy dla Wrocławia-Krzyków", "Sądy rejonowe", "", "0264011",
     "50-046", "Wrocław"),
    (113, "Urząd Miejski Wrocławia", "Urzędy miast na prawach powiatu", "0264011",
     "0264011", "50-141", "Wrocław"),
    (114, "Samorządowe Kolegium Odwoławcze we Wrocławiu", "Samorządowe kolegia odwoławcze",
     "", "0264011", "50-153", "Wrocław"),
)

WLASCIWOSC_PROBNA = (
    (101, "Bolesławiec", "gmina", "0201022"),
    (102, "Bolesławiec", "gmina", "0201022"),
    # Druga gmina tego samego powiatu: bez niej powiat bolesławiecki wyglądałby
    # jak miasto na prawach powiatu i próba sprowadzania dzielnicy do gminy
    # przechodziłaby na danych, które tego przypadku nie zawierają.
    (102, "Nowogrodziec", "gmina", "0201043"),
    (103, "Bolesławiec", "gmina", "0201022"),
    (104, "Bolesławiec", "gmina", "0201022"),
    (105, "bolesławiecki", "powiat", "0201"),
    (106, "dolnośląskie", "województwo", "02"),
    (110, "Bolesławiec", "gmina", "0201022"),
    (111, "Wrocław", "gmina", "0264011"),
    (112, "Wrocław", "gmina", "0264011"),
    (113, "Wrocław", "gmina", "0264011"),
)

POWIAZANIA_PROBNE = (
    (101, 110, "właściwa dla obszaru", "Urząd Skarbowy w Bolesławcu"),
)


@pytest.fixture
def baza_wlasciwa(tmp_path):
    """Baza do prób `wlasciwosc.wlasciwe` — z obszarami właściwości i powiązaniami.

    Osobna od `baza`, bo tamta opisuje dobór słowny i nie ma ani jednego kodu
    TERYT. Trzymanie obu przypadków w jednej bazie zaciemniałoby, która kolumna
    czemu służy.
    """
    import scal_bazy
    from normalizacja import bez_znakow

    sciezka = tmp_path / "wlasciwa.db"
    polaczenie = sqlite3.connect(sciezka)
    polaczenie.executescript(scal_bazy.SCHEMAT)
    # `teryt_jednostki` dokładają warstwy późniejsze niż schemat scalenia, a na
    # produkcji kolumna jest. Dokładamy ją tu wprost, żeby próba stała na tym
    # samym kształcie tablicy co baza wydawana użytkownikowi.
    if "teryt_jednostki" not in {w[1] for w in polaczenie.execute("PRAGMA table_info(karty)")}:
        # Kolumna stoi dziś w schemacie scalenia; wcześniej dokładały ją
        # warstwy późniejsze, więc oprawa dokładała ją sama.
        if "teryt_jednostki" not in {w[1] for w in polaczenie.execute(
                "PRAGMA table_info(karty)")}:
            polaczenie.execute("ALTER TABLE karty ADD COLUMN teryt_jednostki TEXT")
    for ident, nazwa, rodzaj, teryt_jednostki, teryt_siedziby, kod, miejscowosc in KARTY_WLASCIWE:
        polaczenie.execute(
            "INSERT INTO karty(id, nazwa, nazwa_norm, rodzaj, grupa, podgrupa, miejscowosc,"
            " miejscowosc_norm, kod_pocztowy, teryt_siedziby, teryt_jednostki, tekst)"
            " VALUES (?,?,?,?,'','',?,?,?,?,?,'')",
            (ident, nazwa, bez_znakow(nazwa), rodzaj, miejscowosc, bez_znakow(miejscowosc),
             kod, teryt_siedziby, teryt_jednostki or None),
        )
    polaczenie.execute("UPDATE karty SET jednostka_nadrzedna_id = 102 WHERE id = 109")
    polaczenie.executemany("INSERT INTO wlasciwosc VALUES (?,?,?,?,'')", WLASCIWOSC_PROBNA)
    polaczenie.executemany("INSERT INTO powiazania VALUES (?,?,?,?)", POWIAZANIA_PROBNE)
    polaczenie.commit()
    polaczenie.close()
    return sciezka
