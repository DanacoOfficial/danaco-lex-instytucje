"""Czytnik wydziałów sądów (pkt 93, 94; zarzuty Z10, Z12) — na zapisanej stronie.

Sprawdzamy wyłuskanie pól wydziału z zapisanej strony i dopasowanie do bazy po
numerze w obrębie sądu: rekord z jednoznacznym `id` komórki, a wydział spoza bazy
do wykazu (bieg nie dodaje).
"""

import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "pobieranie"))

import pobierz_prezesow as pp  # noqa: E402

STRONA = (Path(__file__).parent / "strony" / "sad-wydzialy.html").read_text(encoding="utf-8")


def test_czyta_pola_wydzialow():
    wydzialy = pp.czytaj_wydzialy(pp.na_tekst(STRONA))
    po_numerze = {w["numer"]: w for w in wydzialy}
    assert set(po_numerze) == {"I", "II", "V"}
    jeden = po_numerze["I"]
    assert jeden["telefon"].replace(" ", "") == "221112233"
    assert jeden["faks"].replace(" ", "") == "221112234"
    assert jeden["email"] == "cywilny@przykladowo.sr.gov.pl"
    assert "Sądowa 1" in jeden["adres"]
    assert jeden["pokoj"] == "12"
    assert jeden["przewodniczacy"] == "Jan Kowalski"
    assert jeden["kierownik_sekretariatu"] == "Anna Nowak"


def test_wiele_numerow_telefonu_nie_gubi_drugiego():
    wydzialy = {w["numer"]: w for w in pp.czytaj_wydzialy(pp.na_tekst(STRONA))}
    assert "22 111 22 41" in wydzialy["II"]["telefon"].replace("  ", " ")


def _baza(tmp_path):
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER, numer TEXT)")
    baza.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT)")
    baza.execute("INSERT INTO komorki VALUES (100, 5, 'I')")
    baza.execute("INSERT INTO komorki VALUES (101, 5, 'II')")
    baza.execute("INSERT INTO osoby VALUES (200, 5, 'Przewodniczący I Wydziału')")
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
    assert any(w["typ"] == "komorka" and w["numer"] == "V" for w in wykaz)
    # Przewodniczący I Wydziału jest w bazie → rekord osoby z id; pozostali → wykaz.
    assert any(r["id"] == 200 for r in ro)
    assert any(w["typ"] == "osoba" for w in wykaz)


def test_zbadaj_wydzialy_na_zapisanej_stronie(tmp_path, monkeypatch):
    baza = _baza(tmp_path)
    monkeypatch.setattr(pp, "pobierz", lambda adres, **k: STRONA if adres.endswith("/wydzialy") else "")
    rk, ro, wykaz, powod = pp.zbadaj_wydzialy(
        5, "https://przykladowo.sr.gov.pl", baza, 0.0)
    assert powod == ""
    assert {r["id"] for r in rk} == {100, 101}
