"""Wartość filtru spoza słownika daje komunikat z podpowiedzią (pkt 39)."""

import sqlite3

from kod.szukaj import slownik_filtrow


def _baza():
    b = sqlite3.connect(":memory:")
    b.execute("CREATE TABLE karty(rodzaj, grupa, podgrupa, wojewodztwo, powiat)")
    b.executemany("INSERT INTO karty VALUES (?,?,?,?,?)", [
        ("Urzędy skarbowe", "Administracja", "", "dolnośląskie", "bolesławiecki"),
        ("Sądy rejonowe", "Sądy", "", "mazowieckie", "Warszawa")])
    return b


def test_znana_wartosc_bez_zarzutu():
    assert slownik_filtrow.nieznane_wartosci(_baza(), {"rodzaj": "Urzędy skarbowe"}) == []


def test_wielkosc_liter_daje_podpowiedz_poprawnej_nazwy():
    nieznane = slownik_filtrow.nieznane_wartosci(_baza(), {"rodzaj": ["Urzędy Skarbowe"]})
    assert nieznane == [{"pole": "rodzaj", "wartosc": "Urzędy Skarbowe",
                         "podpowiedz": ["Urzędy skarbowe"]}]
    tekst = slownik_filtrow.komunikat(nieznane)
    assert tekst.startswith("Nieznany rodzaj »Urzędy Skarbowe«")
    assert "»Urzędy skarbowe«" in tekst


def test_literowka_i_wartosc_bez_podobnej():
    b = _baza()
    assert slownik_filtrow.nieznane_wartosci(b, {"wojewodztwo": "dolnoslaskie"})[0][
        "podpowiedz"] == ["dolnośląskie"]
    wpis = slownik_filtrow.nieznane_wartosci(b, {"rodzaj": "Zupełnie coś innego"})[0]
    assert wpis["podpowiedz"] == []
    assert "/katalog" in slownik_filtrow.komunikat([wpis])
