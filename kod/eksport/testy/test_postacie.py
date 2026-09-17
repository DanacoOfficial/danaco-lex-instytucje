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
    assert len(wiersze) == 3, "nagłówek, rekord i wiersz oznaczenia"
    assert wiersze[1][1] == KARTA_TRUDNA["nazwa"], "nazwa z przecinkiem i cudzysłowem ocalała"
    assert ZNAK in wiersze[2][0]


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
