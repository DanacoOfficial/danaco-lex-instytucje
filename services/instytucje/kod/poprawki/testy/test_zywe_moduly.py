"""Testy modułów poprawek, które woła bramka wydania.

Zachowane z testów zużytych generatorów części 5 przy ich usunięciu
(21.09.2026): generatory odpadły razem z ręcznymi wykazami wejściowymi,
ale `walidatory` i `kontrola_skrzynki` są nadal wołane przez
`kod/aktualizacja/bramka_bazy.py` i muszą mieć pokrycie.
"""

import sqlite3

from kod.poprawki.kontrola_skrzynki import macierz, niezgodnosci
from kod.poprawki.walidatory import nip_ok, regon_ok


def test_cyfra_kontrolna_nip():
    assert nip_ok("5213199092")
    assert not nip_ok("5213199091")


def test_cyfra_kontrolna_regon():
    assert regon_ok("000539785")
    assert not regon_ok("000539786")


def test_regon_spoza_dlugosci_odrzucony():
    # REGON karty 14334 z kontroli 21.09.2026: siedem cyfr, więc nieprawidłowy
    # przy każdym uzupełnieniu zerami.
    assert not regon_ok("4715713")
    assert not regon_ok("004715713")


def test_macierz_z_nazwy_oddzialu():
    assert macierz("WIORiN w Opolu Oddział w Prudniku") == "WIORiN w Opolu"
    assert macierz("Sąd Rejonowy w Kole") is None


def test_niezgodnosc_skrzynki_oddzialu():
    """Oddział z adresem innym niż inspektorat macierzysty — zgłoszony."""
    polacz = sqlite3.connect(":memory:")
    polacz.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, "
                   "edoreczenia TEXT)")
    polacz.executemany("INSERT INTO karty VALUES (?, ?, ?)", [
        (1, "WIORiN w Opolu", "AE:PL-11111-11111-AAAAA-11"),
        (2, "WIORiN w Opolu Oddział w Prudniku", "AE:PL-22222-22222-BBBBB-22"),
        (3, "WIORiN w Opolu Oddział w Nysie", "AE:PL-11111-11111-AAAAA-11"),
    ])
    polacz.commit()
    wynik = list(niezgodnosci(polacz))
    assert [w[0] for w in wynik] == [2], "zgłoszony ma być tylko oddział o innym adresie"
