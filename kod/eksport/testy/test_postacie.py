"""Postacie wyjściowe muszą znieść to, co naprawdę siedzi w danych."""

import csv
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from postacie import ZNAK, blok_adresowy, wizytowka, wykaz_csv  # noqa: E402

KARTA_TRUDNA = {
    "id": 1,
    "nazwa": 'Urząd "Pod Lipą", Oddział w Łodzi',
    "rodzaj": "Urzędy gmin",
    "ulica": "Piotrkowska 1",
    "kod_pocztowy": "90-001",
    "miejscowosc": "Łódź",
    "telefon": "+48 42 111 11 11",
    "email": "a@b.pl; c@d.pl",
    "www": "https://example.invalid",
    "rachunki": "11 2222 3333\nkolejny rachunek",
    "uwagi": "wiersz\ndrugi",
}


def test_csv_znosi_przecinek_cudzyslow_i_koniec_wiersza():
    """Wcześniej 10 tysięcy wartości ze znakiem końca wiersza rozsypywało eksport."""
    tekst = wykaz_csv([KARTA_TRUDNA], stan_na="2026-09-17")
    assert tekst.startswith("﻿"), "brak znacznika BOM — arkusz zepsuje polskie znaki"
    wiersze = list(csv.reader(io.StringIO(tekst.lstrip("﻿"))))
    assert len(wiersze) == 3, "wiersz znaku wydawcy, nagłówek kolumn i rekord"
    # Znak wydawcy w pierwszym wierszu (nagłówek), nie na końcu (pkt 50).
    assert ZNAK in wiersze[0][0]
    assert wiersze[0][0].startswith("# ")
    assert wiersze[1][0] == "id", "drugi wiersz to nazwy kolumn"
    assert wiersze[2][1] == KARTA_TRUDNA["nazwa"], "nazwa z przecinkiem i cudzysłowem ocalała"


def test_csv_zabezpiecza_przed_formula_arkusza():
    """Komórka zaczynająca się od =,+,-,@ nie może wykonać się w arkuszu (pkt 50)."""
    zlosliwa = {"id": 1, "nazwa": "=1+2", "telefon": "+48 42 111 11 11",
                "email": "@SUM(A1:A9)"}
    wiersze = list(csv.reader(io.StringIO(wykaz_csv([zlosliwa]).lstrip("﻿"))))
    rekord = dict(zip(wiersze[1], wiersze[2], strict=True))
    assert rekord["nazwa"].startswith("'="), "formuła w nazwie nie została zneutralizowana"
    assert rekord["telefon"].startswith("'+"), "numer z + nie został zneutralizowany"
    assert rekord["email"].startswith("'@"), "formuła w e-mailu nie została zneutralizowana"


def test_csv_ma_kolumne_zrodla():
    """Wykaz niesie kolumnę „źródło" z tą samą ochroną co stopka karty (pkt 50, 102)."""
    wiersze = list(csv.reader(io.StringIO(
        wykaz_csv([{"id": 1, "nazwa": "Urząd", "zrodlo": "dane.gov.pl"}]).lstrip("﻿"))))
    assert "zrodlo" in wiersze[1]
    rekord = dict(zip(wiersze[1], wiersze[2], strict=True))
    assert rekord["zrodlo"] == "dane.gov.pl"


def test_vcard_ucieka_znaki_skladni():
    karta = dict(KARTA_TRUDNA)
    wynik = wizytowka(karta, "2026-09-17")
    assert wynik.startswith("BEGIN:VCARD\r\n")
    assert wynik.rstrip().endswith("END:VCARD")
    # Przecinek i średnik w nazwie muszą być poprzedzone odwrotnym ukośnikiem,
    # bo w vCard rozdzielają wartości.
    assert "\\," in wynik
    assert "KIND:org" in wynik, "instytucja jest organizacją, nie osobą"


def test_blok_adresowy_bez_pustych_wierszy():
    wynik = blok_adresowy(KARTA_TRUDNA)
    assert "" not in wynik.split("\n"), "pusty wiersz w adresacie pisma"
    assert wynik.split("\n")[0] == KARTA_TRUDNA["nazwa"]
    assert "90-001 Łódź" in wynik


def test_blok_znosi_karte_prawie_pusta():
    assert blok_adresowy({"nazwa": "Urząd"}) == "Urząd"
    assert wykaz_csv([]).count("\r\n") == 2
