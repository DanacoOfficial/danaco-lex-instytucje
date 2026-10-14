"""Testy korekty teryt_i_dublety: tożsamość terytorialna i brak wykazu TERYT."""

import sqlite3

import pytest

from kod.korekty import teryt_i_dublety as k


def test_bez_ogonkow_i_zgodne_pole():
    assert k._bez_ogonkow("Zabłocie Świętej") == "zablocie swietej"
    assert k._zgodne_pole("a", "") is True
    assert k._zgodne_pole("a", "a") is True
    assert k._zgodne_pole("a", "b") is False


def test_ta_sama_nazwa_dopuszcza_miejscownik():
    assert k._ta_sama_nazwa("zabierzow", "zabierzowie") is True
    assert k._ta_sama_nazwa("krakow", "wroclaw") is False


def test_rozbior_nazwy_wydziela_trzon_i_teryt():
    trzon, rodzaje, woj, powiat = k._rozbior_nazwy(
        "Urząd Gminy Zabierzów (małopolskie, krakowski)")
    assert trzon == "zabierzow"
    assert "2" in rodzaje  # gmina wiejska dopuszczalna
    assert woj == "malopolskie"
    assert powiat == "krakowski"


def test_najnowszy_zwraca_none_dla_pustego_katalogu(tmp_path):
    assert k._najnowszy(str(tmp_path), k.WZORZEC_TERC) is None


def test_wykaz_brak_gdy_nie_ma_plikow(tmp_path):
    with pytest.raises(k.Wykaz.Brak):
        k.Wykaz(katalog=str(tmp_path))


def test_zastosuj_bez_wykazu_pomija(tmp_path, monkeypatch):
    # Pusty katalog wykazu (przez podmianę domyślnego argumentu Wykaz) — Brak.
    monkeypatch.setattr(k.Wykaz.__init__, "__defaults__", (str(tmp_path),))
    baza = sqlite3.connect(":memory:")
    baza.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, rodzaj TEXT,"
                 " teryt_siedziby TEXT, miejscowosc TEXT)")
    baza.commit()
    liczby = k.zastosuj(baza)
    assert liczby.get("pominiety") == 1
    assert "brak wykazu TERYT" in liczby["powod"]


TERC_XML = """<catalog>
  <row><WOJ>12</WOJ><POW></POW><GMI></GMI><RODZ></RODZ><NAZWA>MAŁOPOLSKIE</NAZWA></row>
  <row><WOJ>12</WOJ><POW>06</POW><GMI></GMI><RODZ></RODZ><NAZWA>krakowski</NAZWA></row>
  <row><WOJ>12</WOJ><POW>06</POW><GMI>08</GMI><RODZ>2</RODZ><NAZWA>Zabierzów</NAZWA></row>
</catalog>"""

SIMC_XML = """<catalog>
  <row><WOJ>12</WOJ><POW>06</POW><GMI>08</GMI><NAZWA>Zabierzów</NAZWA><SYM>0293120</SYM></row>
</catalog>"""

SCHEMAT = """
CREATE TABLE karty (
    id INTEGER PRIMARY KEY, tree TEXT, nazwa TEXT, nazwa_glowna TEXT, nazwa_norm TEXT,
    rodzaj TEXT, ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT, miejscowosc_norm TEXT,
    wojewodztwo TEXT, powiat TEXT, gmina TEXT, teryt_siedziby TEXT, regon TEXT,
    zrodla TEXT, jednostka_nadrzedna_id INTEGER
);
CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,
    jednostka_odwolawcza_id INTEGER);
CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT);
CREATE TABLE wlasciwosc (instytucja_id INTEGER, teryt TEXT);
CREATE TABLE rachunki (instytucja_id INTEGER, numer TEXT);
CREATE TABLE powiazania (instytucja_id INTEGER, cel_id INTEGER, rola TEXT);
"""


def _wykaz_na_dysku(tmp_path, monkeypatch):
    (tmp_path / "TERC_2026.xml").write_text(TERC_XML, encoding="utf-8")
    (tmp_path / "SIMC_2026.xml").write_text(SIMC_XML, encoding="utf-8")
    # `Wykaz()` bierze katalog z domyślnego argumentu związanego w chwili definicji,
    # więc kieruje się go na wykaz syntetyczny przez podmianę tego domyślnego.
    monkeypatch.setattr(k.Wykaz.__init__, "__defaults__", (str(tmp_path),))


def _baza_dwie_karty_gminy():
    baza = sqlite3.connect(":memory:")
    baza.executescript(SCHEMAT)
    # Dwie karty tego samego urzędu gminy z dwóch źródeł — po ustaleniu TERYT
    # jednostki muszą się scalić w jedną (gmina ma z mocy ustawy jeden urząd).
    wspolne = ("Zabierzów", "zabierzow", "małopolskie", "krakowski", "Zabierzów",
               "1206082")
    baza.execute(
        "INSERT INTO karty(id, tree, nazwa, nazwa_glowna, rodzaj, ulica, kod_pocztowy,"
        " miejscowosc, miejscowosc_norm, wojewodztwo, powiat, gmina, teryt_siedziby,"
        " regon, zrodla) VALUES (1, 'gmina', 'Urząd Gminy Zabierzów (małopolskie,"
        " krakowski)', ?, 'Urzędy gmin', 'Kolejowa 11', '32-080', ?, ?, ?, ?, ?,"
        " ?, '351555930', 'wi.lex.pl')",
        ("Urząd Gminy Zabierzów", wspolne[1], wspolne[0], wspolne[2], wspolne[3],
         wspolne[0], wspolne[5]),
    )
    baza.execute(
        "INSERT INTO karty(id, tree, nazwa, rodzaj, kod_pocztowy, miejscowosc,"
        " miejscowosc_norm, wojewodztwo, powiat, gmina, teryt_siedziby, zrodla)"
        " VALUES (2, 'gmina', 'Urząd Gminy Zabierzów (małopolskie, krakowski)',"
        " 'Urzędy gmin', '32-080', ?, ?, ?, ?, ?, ?, 'dane.gov.pl')",
        (wspolne[0], wspolne[1], wspolne[2], wspolne[3], wspolne[0], wspolne[5]),
    )
    # Wiersz podrzędny karty, która ma zniknąć — musi przenieść się na kartę zostającą.
    baza.execute("INSERT INTO osoby(instytucja_id, funkcja) VALUES (2, 'Sekretarz')")
    baza.commit()
    return baza


def test_zastosuj_z_wykazem_ustala_teryt_i_scala(tmp_path, monkeypatch):
    _wykaz_na_dysku(tmp_path, monkeypatch)

    baza = _baza_dwie_karty_gminy()

    liczby = k.zastosuj(baza)
    assert "pominiety" not in liczby
    assert liczby["teryt jednostki — urzędy gmin"] >= 1
    assert liczby["teryt miejscowości"] >= 1
    assert liczby["scalone karty"] == 1
    # Po scaleniu jedna karta gminy z ustalonym TERYT jednostki i miejscowości.
    wiersze = [tuple(w) for w in baza.execute(
        "SELECT id, teryt_jednostki, teryt_miejscowosci FROM karty WHERE rodzaj='Urzędy gmin'"
    ).fetchall()]
    assert wiersze == [(1, "1206082", "0293120")]
    # Wiersz podrzędny znikającej karty przeszedł na kartę zostającą.
    assert baza.execute(
        "SELECT COUNT(*) FROM osoby WHERE instytucja_id=1").fetchone()[0] == 1
    assert baza.execute(
        "SELECT COUNT(*) FROM osoby WHERE instytucja_id=2").fetchone()[0] == 0

    # Kontrola po korekcie — bez zastrzeżeń.
    assert k.sprawdz(baza) == []


def test_zastosuj_powtorzony_nic_nie_zmienia(tmp_path, monkeypatch):
    _wykaz_na_dysku(tmp_path, monkeypatch)

    baza = _baza_dwie_karty_gminy()

    k.zastosuj(baza)
    stan = [tuple(w) for w in baza.execute(
        "SELECT id, teryt_jednostki, teryt_miejscowosci FROM karty ORDER BY id").fetchall()]
    # Bieg powtórzony na już poprawionej bazie: nic więcej do scalenia.
    liczby = k.zastosuj(baza)
    assert liczby["scalone karty"] == 0
    assert [tuple(w) for w in baza.execute(
        "SELECT id, teryt_jednostki, teryt_miejscowosci FROM karty ORDER BY id").fetchall()] == stan
    assert k.sprawdz(baza) == []
