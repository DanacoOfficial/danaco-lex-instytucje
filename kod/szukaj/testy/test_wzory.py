"""Wzory pól filtrów zaawansowanych: kształt i cyfra kontrolna (pkt 39)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import wzory  # noqa: E402


def test_nip_poprawny_przechodzi():
    assert wzory.sprawdz("nip", "5213199092") == "5213199092"


def test_nip_zla_cyfra_kontrolna_konczy_sie_komunikatem():
    with pytest.raises(wzory.BladWzoru) as blad:
        wzory.sprawdz("nip", "5213199091")
    assert "cyfra kontrolna" in str(blad.value)


def test_nip_zly_ksztalt_mowi_o_wzorze_nie_o_braku():
    with pytest.raises(wzory.BladWzoru) as blad:
        wzory.sprawdz("nip", "521 319 90 92")
    assert "10 cyfr" in str(blad.value)


def test_regon_9_i_14_cyfr():
    assert wzory.sprawdz("regon", "017315532") == "017315532"
    assert wzory.sprawdz("regon", "01731553000024") == "01731553000024"


def test_regon_zla_cyfra_kontrolna():
    with pytest.raises(wzory.BladWzoru):
        wzory.sprawdz("regon", "017315538")


def test_teryt_siedem_cyfr_z_zerem():
    assert wzory.sprawdz("teryt", "0201011") == "0201011"
    with pytest.raises(wzory.BladWzoru):
        wzory.sprawdz("teryt", "201011")


def test_telefon_stacjonarny_i_komorkowy():
    assert wzory.sprawdz("telefon", "+48 22 270 70 69") == "+48 22 270 70 69"
    assert wzory.sprawdz("telefon", "+48 660 558 097") == "+48 660 558 097"
    with pytest.raises(wzory.BladWzoru):
        wzory.sprawdz("telefon", "222707069")


def test_email_wymaga_malpy_i_domeny():
    # E-mail nie jest przekształcany (pkt 4, WYMAGANIA 5.3): wpis wraca dokładnie
    # taki, jaki podano. Zgodność z bazą liczy silnik bez rozróżniania wielkości
    # liter, więc wielkie litery we wpisie nie muszą być ręcznie zmniejszane.
    assert wzory.sprawdz("email", "Urzad@Example.PL") == "Urzad@Example.PL"
    with pytest.raises(wzory.BladWzoru):
        wzory.sprawdz("email", "urzad_example.pl")


def test_nazwa_i_nazwisko_bez_wzoru_sztywnego():
    assert wzory.sprawdz("nazwa", "  Sąd Rejonowy ") == "Sąd Rejonowy"
    assert wzory.sprawdz("imie_nazwisko", " Kowalski ") == "Kowalski"
