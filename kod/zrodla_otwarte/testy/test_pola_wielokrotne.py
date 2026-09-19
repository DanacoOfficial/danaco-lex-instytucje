"""Reguła pól wielokrotnych (pkt 87) — sprawdzana wprost tablicą rozstrzygającą."""

import pytest
from pola_wielokrotne import scal, scal_ciagi


def wartosci(nowe):
    return [w for w, _ in nowe]


# mamy (niepotwierdzone), strona → wynik — tablica z pkt 87.
@pytest.mark.parametrize("mamy, strona, wynik", [
    (["a@x", "b@x"], ["a@x"], ["a@x", "b@x"]),
    (["a@x", "b@x"], ["c@x"], ["c@x", "b@x"]),
    (["a@x", "b@x"], ["a@x", "c@x"], ["a@x", "c@x"]),
    (["a@x", "b@x"], ["c@x", "d@x"], ["c@x", "d@x"]),
    (["a@x"], ["a@x", "c@x"], ["a@x", "c@x"]),
    (["a@x", "b@x"], [], ["a@x", "b@x"]),
])
def test_tablica_rozstrzygajaca(mamy, strona, wynik):
    obecne = [(w, False) for w in mamy]
    nowe, _ = scal(obecne, strona, rodzaj="email")
    assert wartosci(nowe) == wynik


def test_liczba_wartosci_nigdy_nie_maleje():
    obecne = [("a@x", False), ("b@x", False)]
    nowe, _ = scal(obecne, ["c@x"], rodzaj="email")
    assert len(nowe) >= len(obecne)


def test_wartosc_potwierdzona_nie_jest_zastepowana():
    """Wartość potwierdzona innym źródłem zostaje; strona dopisuje nową obok."""
    obecne = [("a@x", True), ("b@x", False)]
    nowe, zmiany = scal(obecne, ["c@x"], rodzaj="email")
    assert "a@x" in wartosci(nowe)
    assert "c@x" in wartosci(nowe)
    assert ("b@x", "c@x") in zmiany


def test_podobienstwo_domeny_wybiera_wartosc_do_zastapienia():
    """Nowy adres w tej samej domenie zastępuje starą wartość z tej domeny."""
    obecne = [("stary@sad.gov.pl", False), ("kontakt@inna.pl", False)]
    nowe, _ = scal(obecne, ["nowy@sad.gov.pl"], rodzaj="email")
    assert "nowy@sad.gov.pl" in wartosci(nowe)
    assert "kontakt@inna.pl" in wartosci(nowe)
    assert "stary@sad.gov.pl" not in wartosci(nowe)


def test_zastapiona_wartosc_trafia_do_zmian_jako_przed():
    obecne = [("a@x", False), ("b@x", False)]
    _, zmiany = scal(obecne, ["c@x"], rodzaj="email")
    assert zmiany == [("a@x", "c@x")]


def test_dopisanie_ma_pusty_przed():
    obecne = [("a@x", True)]
    _, zmiany = scal(obecne, ["c@x"], rodzaj="email")
    assert zmiany == [("", "c@x")]


def test_scal_ciagi_dziala_na_komorkach_tekstowych():
    nowy, zmiany = scal_ciagi("a@x; b@x", ["c@x"], rodzaj="email")
    assert nowy == "c@x; b@x"
    assert zmiany == [("a@x", "c@x")]


def test_scal_ciagi_potwierdzone_nie_gina():
    nowy, _ = scal_ciagi("a@x; b@x", ["c@x"], rodzaj="email",
                         potwierdzone={"a@x"})
    assert "a@x" in nowy and "c@x" in nowy


def test_pusta_strona_nie_zmienia_niczego():
    nowy, zmiany = scal_ciagi("a@x; b@x", [], rodzaj="email")
    assert nowy == "a@x; b@x"
    assert zmiany == []
