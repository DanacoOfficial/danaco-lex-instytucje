"""Pole mapy na karcie i klucz Maps Embed API (pkt 110) — klucz wyłącznie atrapą."""

from kod.szukaj import mapa, wydawane

ATRAPA = "ATRAPA-KLUCZA-123"
REKORD = {"id": 1, "nazwa": "Urząd Skarbowy w Bolesławcu", "ulica": "Garncarska 10",
          "kod_pocztowy": "59-700", "miejscowosc": "Bolesławiec",
          "szerokosc": 51.26, "dlugosc": 15.56}


def test_pole_mapy_z_nazwa_adresem_i_wspolrzednymi():
    pole = mapa.pole_mapy(REKORD)
    assert pole == {"zapytanie": "Urząd Skarbowy w Bolesławcu, Garncarska 10, 59-700 Bolesławiec",
                    "szerokosc": 51.26, "dlugosc": 15.56}
    assert mapa.pole_mapy({"nazwa": "Sąd"}) is None
    assert mapa.pole_mapy({"nazwa": ""}) is None
    bez_polozenia = mapa.pole_mapy(dict(REKORD, szerokosc=None))
    assert bez_polozenia["szerokosc"] is None and bez_polozenia["dlugosc"] is None


def test_karta_niesie_pole_mapy_bez_adresow_google():
    karta = wydawane.karta(REKORD)
    assert karta["mapa"]["zapytanie"].startswith("Urząd Skarbowy")
    assert "google" not in repr(karta).lower()


def test_klucz_ze_zmiennej_albo_z_pliku(tmp_path, monkeypatch):
    monkeypatch.delenv("GOOGLE_MAPS_EMBED_KEY", raising=False)
    monkeypatch.setenv("DANACO_MAPY_GOOGLE_ENV", str(tmp_path / "brak.env"))
    assert mapa.klucz_osadzenia() is None
    plik = tmp_path / "mapy-google.env"
    plik.write_text("# klucz\nexport GOOGLE_MAPS_EMBED_KEY='%s'\n" % ATRAPA, encoding="utf-8")
    assert mapa.klucz_osadzenia(str(plik)) == ATRAPA
    monkeypatch.setenv("DANACO_MAPY_GOOGLE_ENV", str(plik))
    assert mapa.klucz_osadzenia() == ATRAPA
    monkeypatch.setenv("GOOGLE_MAPS_EMBED_KEY", "INNA-ATRAPA")
    assert mapa.klucz_osadzenia() == "INNA-ATRAPA"


def test_adresy_osadzenia_i_trasy():
    pole = mapa.pole_mapy(REKORD)
    assert mapa.adres_osadzenia(pole, None) is None
    osadzenie = mapa.adres_osadzenia(pole, ATRAPA)
    assert osadzenie.startswith("https://www.google.com/maps/embed/v1/place?")
    assert "key=" + ATRAPA in osadzenie and "center=51.260000%2C15.560000" in osadzenie
    trasa = mapa.adres_trasy(pole)
    assert trasa.startswith("https://www.google.com/maps/dir/?api=1&destination=")
    assert "key" not in trasa
    assert mapa.adres_trasy(None) is None
