"""Trasy usługi: pole mapy na karcie (pkt 110) i rodzaj spoza słownika (pkt 39)."""

from urllib.parse import quote

from kod.szukaj import identyfikatory


def test_karta_ma_pole_mapy_bez_adresow_google(usluga):
    karta = usluga("/instytucja?id=" + identyfikatory.publiczny(2))["tresc"]
    assert karta["mapa"]["zapytanie"] == "Urząd Skarbowy w Bolesławcu, Garncarska 10, Bolesławiec"
    assert "google" not in repr(karta).lower()


def test_szukaj_z_rodzajem_spoza_slownika_daje_komunikat(usluga):
    odp = usluga("/szukaj?rodzaj=" + quote("Urzędy Skarbowe"))
    assert odp["kod"] == 200
    tresc = odp["tresc"]
    assert tresc["liczba"] == 0
    assert "Nieznany rodzaj »Urzędy Skarbowe«" in tresc["komunikat"]
    assert tresc["nieznane_wartosci"][0]["podpowiedz"] == ["Urzędy skarbowe"]


def test_najblizej_z_rodzajem_spoza_slownika_daje_komunikat(usluga):
    tresc = usluga("/najblizej?szer=51.26&dl=15.56&rodzaj=" + quote("Urzędy Skarbowe"))["tresc"]
    assert tresc["liczba"] == 0
    assert "»Urzędy skarbowe«" in tresc["komunikat"]
    znany = usluga("/najblizej?szer=51.26&dl=15.56&rodzaj=" + quote("Urzędy skarbowe"))["tresc"]
    assert "komunikat" not in znany
