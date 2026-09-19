"""Testy korekty katalog_i_wlodarze: dopasowanie urzędów do gmin i rodzaj z TERYT."""

import json

import katalog_i_wlodarze as k


def test_norm_i_rdzen():
    assert k._norm("Świętej Anny 3") == "swietej anny 3"
    # Rdzeń zdejmuje przedrostek urzędu i wskazanie siedziby.
    assert k._rdzen("Urząd Gminy Liw z siedzibą w Węgrowie") == "liw"


def test_bliskie_odroznia_przypadki_od_roznic():
    assert k._bliskie("liw", "liw") == 2
    assert k._bliskie("zabierzow", "zabierzowie") == 1
    assert k._bliskie("krakow", "wroclaw") == 0


def test_miejska_i_rodzaj_z_terytu():
    assert k._miejska("Urząd Miasta Krakowa") is True
    assert k._miejska("Urząd Gminy Zabierzów") is False
    assert k._rodzaj_z_terytu("1261011") == "miejska"
    assert k._rodzaj_z_terytu("1206082") == "wiejska"
    assert k._rodzaj_z_terytu("12345") is None


def test_wczytaj_zrodlo_znosi_trzy_postacie(tmp_path):
    gminy = [{"gmina": "Liw", "teryt": "1433052"}]
    p1 = tmp_path / "wykaz.json"
    p1.write_text(json.dumps({"gminy": gminy}), encoding="utf-8")
    assert k.wczytaj_zrodlo(str(p1)) == gminy
    p2 = tmp_path / "lista.json"
    p2.write_text(json.dumps(gminy), encoding="utf-8")
    assert k.wczytaj_zrodlo(str(p2)) == gminy
    p3 = tmp_path / "zawiniete.json"
    p3.write_text(json.dumps([{"gminy": gminy}]), encoding="utf-8")
    assert k.wczytaj_zrodlo(str(p3)) == gminy


def test_dopasuj_wiaze_urzad_z_gmina_po_nazwie_i_powiecie():
    # karty: (id, nazwa_glowna, gmina, powiat, wojewodztwo, teryt_siedziby)
    karty = [(1, "Urząd Gminy Zabierzów", "Zabierzów", "krakowski", "małopolskie", "1206082")]
    gminy = [
        {"gmina": "Zabierzów", "powiat": "krakowski", "wojewodztwo": "małopolskie",
         "teryt": "120608", "typ_gminy": "wiejska"},
        {"gmina": "Kraków", "powiat": "Kraków", "wojewodztwo": "małopolskie",
         "teryt": "126101", "typ_gminy": "miejska"},
    ]
    wynik = k.dopasuj(karty, gminy)
    assert wynik[1]["gmina"] == "Zabierzów"


def test_pospolite_wykrywa_etykiete_zamiast_nazwiska():
    # POSPOLITE zawiera etykiety ze stron; zwykłe nazwisko nie jest pospolite.
    assert k._pospolite("Kowalski") is False
