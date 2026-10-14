"""Reguła pól wielokrotnych (pkt 87) — sprawdzana wprost tablicą rozstrzygającą."""

import itertools

import pytest
from kod.zrodla_otwarte.pola_wielokrotne import scal, scal_ciagi, tozsamosc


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


@pytest.mark.parametrize("mamy, strona, wynik", [
    (["a@x", "b@x"], ["a@x"], ["a@x", "b@x"]),
    (["a@x", "b@x"], ["c@x"], ["c@x", "b@x"]),
    (["a@x", "b@x"], ["a@x", "c@x"], ["a@x", "c@x"]),
    (["a@x", "b@x"], ["c@x", "d@x"], ["c@x", "d@x"]),
    (["a@x"], ["a@x", "c@x"], ["a@x", "c@x"]),
    (["a@x", "b@x"], [], ["a@x", "b@x"]),
])
def test_tablica_niezalezna_od_kolejnosci_strony(mamy, strona, wynik):
    """Każdy wiersz tablicy w każdej permutacji wartości strony (zarzut Z1).

    Wynik porównujemy jako zbiór wartości: kolejność genuinie nowych wartości
    idzie za kolejnością strony, ale zawartość komórki musi być niezmienna.
    """
    for permutacja in itertools.permutations(strona):
        obecne = [(w, False) for w in mamy]
        nowe, _ = scal(obecne, list(permutacja), rodzaj="email")
        assert sorted(wartosci(nowe)) == sorted(wynik), permutacja


def test_z1_odwrotna_kolejnosc_nie_gubi_wartosci_ze_strony():
    """Dokładny przypadek z zarzutu Z1: strona [c@x, a@x] daje [a@x, c@x]."""
    obecne = [("a@x", False), ("b@x", False)]
    nowe, _ = scal(obecne, ["c@x", "a@x"], rodzaj="email")
    assert wartosci(nowe) == ["a@x", "c@x"]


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


def test_brak_podobienstwa_zastepuje_potwierdzona_najdawniej():
    """Data potwierdzenia w odwrotnej kolejności niż pozycje: pierwsza w komórce

    jest potwierdzona najświeżej, druga najdawniej — zastąpieniu podlega druga
    (najdłużej niepotwierdzona), a nie pierwsza w komórce (zarzut R3).
    """
    # Pozycja 0: „a@x" potwierdzona 2025 (świeżo). Pozycja 1: „b@x" potwierdzona
    # 2019 (najdawniej). Bez podobieństwa do „c@x" ginie „b@x", nie „a@x".
    obecne = [("a@x", False, "2025-01-01"), ("b@x", False, "2019-01-01")]
    nowe, zmiany = scal(obecne, ["c@x"], rodzaj="email")
    assert "a@x" in wartosci(nowe)
    assert "b@x" not in wartosci(nowe)
    assert zmiany == [("b@x", "c@x")]


def test_brak_daty_liczy_sie_jak_najdawniej():
    """Wartość bez daty potwierdzenia jest „nigdy niepotwierdzona" — ginie przed

    wartością z jakąkolwiek datą (zarzut R3).
    """
    obecne = [("a@x", False, "2010-01-01"), ("b@x", False, None)]
    _, zmiany = scal(obecne, ["c@x"], rodzaj="email")
    assert zmiany == [("b@x", "c@x")]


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


# --- Tożsamość wartości: ten sam adres/numer w innym zapisie to nie podmiana (Z5) ---

def test_url_ten_sam_host_bez_podmiany():
    """Adres o tym samym hoście, inna ścieżka/schemat — potwierdza, nie zmienia."""
    obecne = [("https://www.abw.gov.pl/", False)]
    nowe, zmiany = scal(obecne, ["www.abw.gov.pl/pl/"], rodzaj="url")
    assert wartosci(nowe) == ["https://www.abw.gov.pl/"]
    assert zmiany == []


def test_url_inny_host_dopisany():
    obecne = [("https://a.gov.pl", True)]
    nowe, zmiany = scal(obecne, ["https://b.gov.pl"], rodzaj="url")
    assert set(wartosci(nowe)) == {"https://a.gov.pl", "https://b.gov.pl"}
    assert zmiany == [("", "https://b.gov.pl")]


def test_telefon_ten_sam_numer_z_dopiskiem_bez_podmiany():
    """Numer z „wew." albo objaśnieniem — ten sam rdzeń, więc bez zmiany."""
    obecne = [("+48 63 240 11 11 wew. 154", False)]
    nowe, zmiany = scal(obecne, ["+48 63 240 11 11"], rodzaj="telefon")
    assert wartosci(nowe) == ["+48 63 240 11 11 wew. 154"]
    assert zmiany == []


def test_telefon_objasnienie_w_nawiasie_bez_podmiany():
    obecne = [("+48 22 330 03 30 (z komórkowych)", False)]
    nowe, zmiany = scal(obecne, ["+48 22 330 03 30"], rodzaj="telefon")
    assert zmiany == []


def test_tozsamosc_rodzaje():
    assert tozsamosc("url", "https://WWW.Sad.GOV.pl/kontakt") == "sad.gov.pl"
    assert tozsamosc("telefon", "+48 22 1 wew. 5") == "48221"
    assert tozsamosc("email", "Biuro@Sad.PL") == "biuro@sad.pl"


def test_tozsamosc_telefonu_zdejmuje_numer_krajowy():
    """Numer krajowy 48/0048 i wiodące zero nie zmieniają tożsamości (zarzut R1)."""
    assert tozsamosc("telefon", "+48 31 880 32 35") == "318803235"
    assert tozsamosc("telefon", "318803235") == "318803235"
    assert tozsamosc("telefon", "0048 31 880 32 35") == "318803235"
    assert tozsamosc("telefon", "031 880 32 35") == "318803235"


def test_ten_sam_numer_bez_48_nie_jest_podmiana():
    """„318803235" wobec „+48 31 880 32 35" to ten sam numer — brak zmiany (R1)."""
    obecne = [("+48 31 880 32 35", False)]
    nowe, zmiany = scal(obecne, ["318803235"], rodzaj="telefon")
    assert wartosci(nowe) == ["+48 31 880 32 35"]
    assert zmiany == []
