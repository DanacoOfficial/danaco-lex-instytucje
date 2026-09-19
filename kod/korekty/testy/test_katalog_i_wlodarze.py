"""Testy korekty katalog_i_wlodarze: dopasowanie urzędów do gmin i rodzaj z TERYT."""

import json
import sqlite3

from kod.korekty import katalog_i_wlodarze as k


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


SCHEMAT = """
CREATE TABLE katalog (rodzaj TEXT, tree TEXT, liczba INTEGER);
CREATE TABLE karty (
    id INTEGER PRIMARY KEY, nazwa_glowna TEXT, gmina TEXT, powiat TEXT,
    wojewodztwo TEXT, teryt_siedziby TEXT, rodzaj TEXT, tree TEXT
);
CREATE TABLE osoby (
    id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT, funkcja_norm TEXT,
    kieruje INTEGER, tytul TEXT, imie TEXT, nazwisko TEXT, od_kiedy TEXT,
    telefon TEXT, email TEXT, zrodlo_url TEXT
);
"""

GMINY_SYNT = [{
    "gmina": "Zabierzów", "powiat": "krakowski", "wojewodztwo": "małopolskie",
    "teryt": "120608", "typ_gminy": "wiejska",
    "funkcja": "Wójt", "funkcja_norm": "wojt", "imie": "Anna", "nazwisko": "Nowak",
    "od_kiedy": "2024-05-06", "zrodlo_url": "https://wybory.gov.pl/zabierzow",
}]


def _baza_syntetyczna():
    baza = sqlite3.connect(":memory:")
    baza.executescript(SCHEMAT)
    baza.executemany(
        "INSERT INTO katalog(rodzaj, tree, liczba) VALUES (?,?,?)",
        [(k.ETYKIETA_STARA, "wku_1", 1), (k.GALAZ_MARTWA, "wsw_2", 0)],
    )
    baza.execute(
        "INSERT INTO karty(id, nazwa_glowna, gmina, powiat, wojewodztwo,"
        " teryt_siedziby, rodzaj, tree) VALUES (1, 'Urząd Gminy Zabierzów',"
        " 'Zabierzów', 'krakowski', 'małopolskie', '1206082', 'Urzędy gmin', 'ug_1')"
    )
    baza.execute(
        "INSERT INTO karty(id, nazwa_glowna, rodzaj, tree)"
        " VALUES (2, 'WKU Kraków', ?, 'wku_1')", (k.ETYKIETA_STARA,)
    )
    baza.commit()
    return baza


def test_zastosuj_poprawia_katalog_i_wstawia_organ(monkeypatch):
    monkeypatch.setattr(k, "wczytaj_zrodlo", lambda sciezka=None: GMINY_SYNT)
    baza = _baza_syntetyczna()

    liczby = k.zastosuj(baza)
    assert liczby["katalog_etykieta_poprawiona"] == 1
    assert liczby["karty_rodzaj_poprawiony"] == 1
    assert liczby["katalog_galezie_usuniete"] == 1
    assert liczby["osoby_wstawione"] == 1
    # Etykieta rodzaju poprawiona, martwa gałąź zniknęła.
    assert baza.execute(
        "SELECT COUNT(*) FROM katalog WHERE rodzaj IN (?, ?)",
        (k.ETYKIETA_STARA, k.GALAZ_MARTWA)).fetchone()[0] == 0
    # Organ wykonawczy gminy z rejestru PKW dopisany do właściwej karty.
    organ = baza.execute(
        "SELECT funkcja, imie, nazwisko, kieruje FROM osoby WHERE instytucja_id=1"
    ).fetchall()
    assert organ == [("Wójt", "Anna", "Nowak", 1)]

    # Kontrola po korekcie — bez zastrzeżeń.
    assert k.sprawdz(baza) == []


def test_zastosuj_powtorzony_nie_mnozy_organu(monkeypatch):
    monkeypatch.setattr(k, "wczytaj_zrodlo", lambda sciezka=None: GMINY_SYNT)
    baza = _baza_syntetyczna()

    k.zastosuj(baza)
    stan = baza.execute(
        "SELECT funkcja, imie, nazwisko, kieruje FROM osoby WHERE instytucja_id=1"
    ).fetchall()
    # Bieg powtórzony: rejestr zastępuje sam siebie, organ się nie mnoży.
    liczby = k.zastosuj(baza)
    assert liczby["osoby_zastapione"] == 1
    assert baza.execute(
        "SELECT funkcja, imie, nazwisko, kieruje FROM osoby WHERE instytucja_id=1"
    ).fetchall() == stan
    assert k.sprawdz(baza) == []
