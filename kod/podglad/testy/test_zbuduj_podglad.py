"""Budowa podglądu: escaping, dane kart, ścieżka odwoławcza i znak wydawcy.

Podgląd jest jedyną warstwą, którą człowiek ogląda bez pośrednika, i jedyną,
w której dane wchodzą do HTML-a. Te próby pilnują trzech rzeczy: że treść karty
nie ucieka do znaczników, że plik danych niesie to, co karta ma pokazać, i że
znak wydawcy idzie z każdym plikiem.
"""

import json
import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "podglad"))
sys.path.insert(0, str(KORZEN / "kod" / "szukaj"))

import zbuduj_podglad as zp  # noqa: E402


def _baza(sciezka):
    b = sqlite3.connect(sciezka)
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, tree TEXT, nazwa TEXT,"
        " nazwa_norm TEXT, rodzaj TEXT, grupa TEXT, podgrupa TEXT, ulica TEXT,"
        " kod_pocztowy TEXT, miejscowosc TEXT, wojewodztwo TEXT, powiat TEXT,"
        " gmina TEXT, telefon TEXT, faks TEXT, email TEXT, www TEXT, epuap TEXT,"
        " edoreczenia TEXT, nip TEXT, regon TEXT, teryt_siedziby TEXT,"
        " jednostka_nadrzedna_id INTEGER, szerokosc REAL, dlugosc REAL, uwagi TEXT);"
        "CREATE TABLE karty_katalog (karta_id INTEGER, tree TEXT, glowna INTEGER);"
        "CREATE TABLE katalog (tree TEXT, grupa TEXT, podgrupa TEXT, rodzaj TEXT,"
        " kolejnosc INTEGER, liczba INTEGER, zrodlo TEXT);"
        "CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
        " numer TEXT, nazwa TEXT, rodzaj_spraw TEXT, rodzaj_spraw_nazwa TEXT,"
        " ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT, telefon TEXT, faks TEXT,"
        " email TEXT, www TEXT, przewodniczacy TEXT, uwagi TEXT,"
        " jednostka_odwolawcza_id INTEGER, komorka_odwolawcza_id INTEGER);"
        "CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
        " funkcja TEXT, kieruje INTEGER, tytul TEXT, imie TEXT, nazwisko TEXT,"
        " od_kiedy TEXT, telefon TEXT, email TEXT);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, obszar TEXT,"
        " rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT);"
        "CREATE TABLE rachunki (instytucja_id INTEGER, rodzaj_rachunku TEXT,"
        " numer TEXT, opis TEXT);"
        "CREATE TABLE powiazania (instytucja_id INTEGER, cel_id INTEGER, rola TEXT,"
        " cel_nazwa TEXT);"
        "CREATE TABLE metryka (klucz TEXT PRIMARY KEY, wartosc TEXT);"
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
        " wariant INTEGER, krok INTEGER, warunek TEXT, tryb TEXT, organ_id INTEGER,"
        " organ_nazwa TEXT, podstawa_prawna TEXT, pewnosc TEXT, uwaga TEXT);"
        "CREATE TABLE podstawy_prawne (instytucja_id INTEGER, eli TEXT,"
        " jednostka_redakcyjna TEXT, tytul TEXT, adres_publikacyjny TEXT,"
        " data_ogloszenia TEXT, data_wejscia_w_zycie TEXT, zakres TEXT,"
        " nazwa_w_akcie TEXT, rocznik INTEGER, pozycja INTEGER, w_mocy INTEGER);")
    # Nazwa ze znacznikiem: gdyby escaping nie działał, wejdzie do HTML-a.
    b.execute("INSERT INTO karty (id, tree, nazwa, nazwa_norm, rodzaj, grupa, podgrupa,"
              " ulica, kod_pocztowy, miejscowosc, powiat, telefon, email, www)"
              " VALUES (1,'g','Sąd <script>alert(1)</script> Rejonowy',"
              "'sad rejonowy','Sądy rejonowe','Sądy i komornicy','',"
              "'Sądowa 1','59-700','Bolesławiec','bolesławiecki','+48 75 000 00 00',"
              "'sad@example.gov.pl','https://example.gov.pl')")
    b.execute("INSERT INTO karty_katalog VALUES (1,'g',1)")
    b.execute("INSERT INTO katalog VALUES ('g','Sądy i komornicy','','Sądy rejonowe',1,1,'próba')")
    b.execute("INSERT INTO sciezki_odwolawcze VALUES (1,1,1,1,NULL,'odwolanie_kpa',"
              "NULL,'Wojewoda Dolnośląski','art. 127 § 2 k.p.a.','z przepisu',NULL)")
    b.executemany("INSERT INTO metryka VALUES (?,?)",
                  [("wydawca", "Danaco LEX"), ("prawa", "© Danaco Holding Group"),
                   ("witryna", "danaco-lex.pl"), ("stan_na", "2026-09-17")])
    b.commit()
    b.close()


def _zbuduj(tmp_path):
    baza = tmp_path / "p.db"
    _baza(baza)
    wyjscie = tmp_path / "podglad"
    metryka = zp.zbuduj(str(baza), str(wyjscie), "")
    return wyjscie, metryka


def test_powstaja_wszystkie_pliki_podgladu(tmp_path):
    wyjscie, metryka = _zbuduj(tmp_path)
    for plik in ("index.html", "podglad.js", "styl.css"):
        assert (wyjscie / plik).exists(), plik
    assert (wyjscie / "dane" / "katalog.json").exists()
    assert metryka["instytucje"] == 1


def test_znak_wydawcy_w_kazdym_pliku_danych(tmp_path):
    """Kto pobierze plik danych, pobierze znak — tak samo jak z kartą."""
    wyjscie, _ = _zbuduj(tmp_path)
    for plik in (wyjscie / "dane" / "karty").glob("*.json"):
        dane = json.loads(plik.read_text(encoding="utf-8"))
        assert dane["wydawca"] == "Danaco LEX"
        assert dane["prawa"].startswith("©")


def test_tresc_karty_nie_ucieka_do_znacznikow(tmp_path):
    """Nazwa ze znacznikiem ma zostać treścią, nie kodem strony."""
    wyjscie, _ = _zbuduj(tmp_path)
    for plik in (wyjscie / "dane" / "karty").glob("*.json"):
        surowe = plik.read_text(encoding="utf-8")
        assert "<script>" in surowe  # w danych zostaje, jak w źródle
    strona = (wyjscie / "index.html").read_text(encoding="utf-8")
    assert "alert(1)" not in strona
    skrypt = (wyjscie / "podglad.js").read_text(encoding="utf-8")
    assert "function bezpieczny" in skrypt


def test_sciezka_odwolawcza_w_danych_karty(tmp_path):
    wyjscie, _ = _zbuduj(tmp_path)
    karty = []
    for plik in (wyjscie / "dane" / "karty").glob("*.json"):
        karty += json.loads(plik.read_text(encoding="utf-8"))["karty"]
    warianty = karty[0]["sciezka_odwolawcza"]
    assert warianty[0]["kroki"][0]["organ_nazwa"] == "Wojewoda Dolnośląski"
    assert warianty[0]["kroki"][0]["podstawa_prawna"] == "art. 127 § 2 k.p.a."


def test_stale_normalizacji_ida_z_pythona(tmp_path):
    """Jedno źródło reguły: skrypt podglądu nie ma własnej kopii stałych."""
    kod = zp.stale_normalizacji()
    assert "DLUGOSC_KLUCZA" in kod
    assert "KONCOWKI" in kod
