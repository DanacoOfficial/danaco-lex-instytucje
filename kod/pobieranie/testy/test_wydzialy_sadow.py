"""Czytnik wydziałów sądów (pkt 93, 94; zarzuty Z10, Z12, R4) — na zapisanych stronach.

Sprawdzamy wyłuskanie pól wydziału z zapisanej strony i dopasowanie do bazy po
numerze (a przy pustym numerze — po nazwie): rekord z jednoznacznym `id` komórki,
telefon i adres w formacie bazy, blok wydziału ograniczony do jego sekcji (bez
stopki i biura obsługi interesantów), a komórki spoza strony i spoza bazy — do wykazu.
"""

import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "pobieranie"))

import pobierz_prezesow as pp  # noqa: E402

STRONY = Path(__file__).parent / "strony"
STRONA = (STRONY / "sad-wydzialy.html").read_text(encoding="utf-8")
KATOWICE = (STRONY / "sad-so-katowice.html").read_text(encoding="utf-8")
BEZ_NUMERU = (STRONY / "sad-bez-numeru.html").read_text(encoding="utf-8")


def test_czyta_pola_wydzialow():
    wydzialy = pp.czytaj_wydzialy(pp.na_tekst(STRONA))
    po_numerze = {w["numer"]: w for w in wydzialy}
    assert set(po_numerze) == {"I", "II", "V"}
    jeden = po_numerze["I"]
    assert jeden["telefon"].replace(" ", "") == "221112233"
    assert jeden["faks"].replace(" ", "") == "221112234"
    assert jeden["email"] == "cywilny@przykladowo.sr.gov.pl"
    # Adres w zapisie bazy: bez przedrostka i bez doklejonego kodu i miasta.
    assert jeden["adres"] == "Sądowa 1"
    assert jeden["pokoj"] == "12"
    assert jeden["przewodniczacy"] == "Jan Kowalski"
    assert jeden["kierownik_sekretariatu"] == "Anna Nowak"


def test_wiele_numerow_telefonu_nie_gubi_drugiego():
    wydzialy = {w["numer"]: w for w in pp.czytaj_wydzialy(pp.na_tekst(STRONA))}
    assert "22 111 22 41" in wydzialy["II"]["telefon"].replace("  ", " ")


# --- Blok wydziału nie sięga stopki ani biura obsługi interesantów (zarzut R4) ---

def test_ostatni_wydzial_nie_bierze_danych_ze_stopki():
    wydzialy = {w["numer"]: w for w in pp.czytaj_wydzialy(pp.na_tekst(KATOWICE))}
    assert set(wydzialy) == {"VI", "VII"}
    siodmy = wydzialy["VII"]
    # VII Wydział ma własny adres i e-mail — nie adres BOI „Francuska 38".
    assert siodmy["adres"] == "Andrzeja 16/18"
    assert siodmy["email"] == "w7ko@katowice.so.gov.pl"
    assert "Francuska" not in siodmy["adres"]
    assert "informacja@katowice.so.gov.pl" not in siodmy["email"]


def _baza_katowice(tmp_path):
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
                 " numer TEXT, nazwa TEXT)")
    baza.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT)")
    baza.execute("INSERT INTO komorki VALUES (430, 8795, 'VI', 'VI Wydział Karny')")
    baza.execute("INSERT INTO komorki VALUES (431, 8795, 'VII', 'VII Wydział Karny Odwoławczy')")
    baza.commit()
    return baza


def test_zbadaj_wydzialy_zero_bledow_ze_stopka(tmp_path, monkeypatch):
    """Bieg czytnika na stronie ze stopką BOI: żadna podmiana nie bierze adresu

    ani e-maila całego sądu — VII Wydział dostaje wyłącznie własne dane (zarzut R4).
    """
    baza = _baza_katowice(tmp_path)
    monkeypatch.setattr(pp, "pobierz",
                        lambda adres, **k: KATOWICE if adres.endswith("/wydzialy") else "")
    rk, ro, wykaz, powod = pp.zbadaj_wydzialy(
        8795, "https://katowice.so.gov.pl", baza, 0.0)
    assert powod == ""
    po_id = {r["id"]: r for r in rk}
    assert set(po_id) == {430, 431}
    assert po_id[431]["ulica"] == "Andrzeja 16/18"
    assert po_id[431]["email"] == "w7ko@katowice.so.gov.pl"
    assert po_id[431]["telefon"] == "+48 32 607 02 00"  # sprowadzony do K4
    for r in rk:
        assert "Francuska" not in r["ulica"]
        assert "informacja@katowice.so.gov.pl" not in r["email"]


def test_wydzial_bez_numeru_dopasowany_po_nazwie_a_brak_na_stronie_do_wykazu(tmp_path, monkeypatch):
    """Komórka z pustym numerem dopasowana po nazwie (nie „nowa"); komórka z bazy

    nieobecna na stronie trafia do wykazu (zarzuty R4, Z12).
    """
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
                 " numer TEXT, nazwa TEXT)")
    baza.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT)")
    # II Wydział ma w bazie pusty numer — dopasowanie tylko po nazwie.
    baza.execute("INSERT INTO komorki VALUES (762, 9807, '', 'II Wydział Cywilny')")
    baza.execute("INSERT INTO komorki VALUES (763, 9807, 'III', 'III Wydział Karny')")
    baza.execute("INSERT INTO komorki VALUES (764, 9807, 'IV', 'IV Wydział Rodzinny')")
    baza.commit()
    monkeypatch.setattr(pp, "pobierz",
                        lambda adres, **k: BEZ_NUMERU if adres.endswith("/wydzialy") else "")
    rk, ro, wykaz, powod = pp.zbadaj_wydzialy(
        9807, "https://beznumerowo.sr.gov.pl", baza, 0.0)
    assert powod == ""
    # II (pusty numer) dopasowany po nazwie do id 762, III po numerze do 763.
    assert {r["id"] for r in rk} == {762, 763}
    # IV Wydział jest w bazie, nie ma go na stronie → wykaz.
    brakujace = [w for w in wykaz if w.get("id") == 764]
    assert brakujace and brakujace[0]["stan"] == "w bazie, nieobecna na stronie"
    # Żaden wydział ze strony nie trafił do wykazu jako „nowa/nieobecna w bazie".
    assert not any(w["stan"] == "na stronie, nieobecna w bazie" for w in wykaz)


def _baza(tmp_path):
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
                 " numer TEXT, nazwa TEXT)")
    baza.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT)")
    baza.execute("INSERT INTO komorki VALUES (100, 5, 'I', 'I Wydział Cywilny')")
    baza.execute("INSERT INTO komorki VALUES (101, 5, 'II', 'II Wydział Karny')")
    baza.commit()
    return baza


def test_dopasowanie_do_bazy_daje_id_i_wykaz(tmp_path):
    baza = _baza(tmp_path)
    wydzialy = pp.czytaj_wydzialy(pp.na_tekst(STRONA))
    rk, ro, wykaz = pp.rekordy_wydzialow(
        5, wydzialy, pp._komorki_sadu(baza, 5), pp._osoby_sadu(baza, 5),
        "przykladowo.sr.gov.pl", "https://przykladowo.sr.gov.pl/wydzialy")
    # I i II mają id w bazie, V nie — trafia do wykazu.
    assert {r["id"] for r in rk} == {100, 101}
    assert all("id" in r for r in rk)
    assert any(w["typ"] == "komorka" and w["numer"] == "V"
               and w["stan"] == "na stronie, nieobecna w bazie" for w in wykaz)
    # Przewodniczący idzie polem komórki, nie wierszem osoby.
    assert all(r["przewodniczacy"] for r in rk if r["numer"] == "I")
    # Kierownik sekretariatu nie ma funkcji w bazie → wykaz z opisem, nie fałszywy rekord.
    assert ro == []
    assert any(w["typ"] == "osoba" and w["stan"] == "funkcja nieobecna w tabeli osób"
               for w in wykaz)


def test_zbadaj_wydzialy_na_zapisanej_stronie(tmp_path, monkeypatch):
    baza = _baza(tmp_path)
    monkeypatch.setattr(pp, "pobierz", lambda adres, **k: STRONA if adres.endswith("/wydzialy") else "")
    rk, ro, wykaz, powod = pp.zbadaj_wydzialy(
        5, "https://przykladowo.sr.gov.pl", baza, 0.0)
    assert powod == ""
    assert {r["id"] for r in rk} == {100, 101}
