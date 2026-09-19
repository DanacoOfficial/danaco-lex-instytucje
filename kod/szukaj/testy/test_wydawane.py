"""Biała lista pól i stopka źródła (pkt 54, 102) oraz publiczne id (pkt 58)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import identyfikatory  # noqa: E402
import wydawane  # noqa: E402

KARTA = {
    "id": 1,
    "nazwa": "Urząd Skarbowy w Bolesławcu",
    "nazwa_norm": "urzad skarbowy w boleslawcu",
    "rodzaj": "Urzędy skarbowe",
    "telefon": "+48 75 649 61 00",
    "nip": "6121004432",
    # Pola pochodzenia i wewnętrzne — nie wolno ich wydać (pkt 54).
    "zrodla": "wykaz instytucji publicznych, pobranie 2026-09-16",
    "zrodlo_polozenia": "PRG — punkty adresowe (GUGiK)",
    "zrodlo_url": "https://www.wi.lex.pl/karta/2804",
    "telefon_zrodlowy": "757 111 111",
    "tekst": "wewnętrzny opis",
    "id_zastany": 2804,
    # Znak wydawcy — zostaje (wymaganie stałe).
    "wydawca": "Danaco LEX",
    "prawa": "© Danaco Holding Group",
    "jednostka_nadrzedna": {"id": 5, "nazwa": "Izba Administracji Skarbowej"},
    "jednostki_podlegle": [{"id": 9, "nazwa": "Oddział"}],
    "sciezka_odwolawcza": [{"wariant": 1, "kroki": [{"organ_id": 5, "tryb": "odwolanie_op"}]}],
}


def test_karta_odcina_pola_pochodzenia_i_wewnetrzne():
    wynik = wydawane.karta(dict(KARTA))
    for zakazane in ("zrodla", "zrodlo_polozenia", "zrodlo_url", "telefon_zrodlowy",
                     "tekst", "id_zastany", "nazwa_norm"):
        assert zakazane not in wynik, "wydano pole pochodzenia/wewnętrzne: %s" % zakazane


def test_karta_zostawia_znak_wydawcy_i_pola_uzytkowe():
    wynik = wydawane.karta(dict(KARTA))
    assert wynik["wydawca"] == "Danaco LEX"
    assert wynik["prawa"] == "© Danaco Holding Group"
    assert wynik["nazwa"] == KARTA["nazwa"]
    assert wynik["nip"] == KARTA["nip"]


def test_stopka_zrodla_nie_bierze_posrednika():
    """`zrodlo_url` to serwis pośredniczący — stopka nie ma prawa go pokazać (pkt 102)."""
    wynik = wydawane.karta(dict(KARTA))
    assert wynik["zrodlo_domena"] == "", "stopka pokazała serwis pośredniczący"
    # Gdy bieg zapisze źródło instytucjonalne, stopka niesie samą domenę.
    z_zrodlem = dict(KARTA, zrodlo_domena="https://www.gov.pl/kas")
    assert wydawane.karta(z_zrodlem)["zrodlo_domena"] == "gov.pl"


def test_identyfikatory_wychodza_publiczne():
    wynik = wydawane.karta(dict(KARTA))
    assert wynik["id"] == identyfikatory.publiczny(1)
    assert wynik["jednostka_nadrzedna"]["id"] == identyfikatory.publiczny(5)
    assert wynik["jednostki_podlegle"][0]["id"] == identyfikatory.publiczny(9)
    assert wynik["sciezka_odwolawcza"][0]["kroki"][0]["organ_id"] == identyfikatory.publiczny(5)


def test_wynik_wyszukiwania_ma_biala_liste_i_publiczne_id():
    wiersz = {"id": 7, "nazwa": "Sąd", "rodzaj": "Sądy rejonowe",
              "miejscowosc": "Wrocław", "tekst": "wewnętrzny", "zrodlo_url": "x"}
    wynik = wydawane.wynik(wiersz)
    assert wynik["id"] == identyfikatory.publiczny(7)
    assert "tekst" not in wynik and "zrodlo_url" not in wynik
