"""Czytnik wydziałów sądów (pkt 93, 94; zarzuty Z10, Z12, R4) — na zapisanych stronach.

Sprawdzamy wyłuskanie pól wydziału i dopasowanie do bazy po numerze (a przy pustym
numerze — po nazwie): rekord z jednoznacznym `id` komórki, telefon i adres w formacie
bazy, blok wydziału ograniczony do jego sekcji (bez stopki i biura obsługi interesantów),
a komórki spoza strony i spoza bazy — do wykazu.

Dowód R4 stoi na **zapisanych prawdziwych stronach** dwóch sądów: Sądu Okręgowego
w Katowicach i Sądu Rejonowego dla m.st. Warszawy. Ich BIP trzyma spis wydziałów pod
adresem z przecinkami, a dane kontaktowe na podstronie każdego wydziału — czytnik musi
sięgnąć po spis z odnośnika strony i dobrać dane z podstron.
"""

import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "pobieranie"))

import pobierz_prezesow as pp  # noqa: E402

STRONY = Path(__file__).parent / "strony"
STRONA = (STRONY / "sad-wydzialy.html").read_text(encoding="utf-8")

KAT = STRONY / "so-katowice"
WAR = STRONY / "sr-warszawa"
KAT_SPIS = (KAT / "wydzialy.html").read_text(encoding="utf-8")
KAT_VI = (KAT / "vi.html").read_text(encoding="utf-8")
KAT_VIII = (KAT / "viii.html").read_text(encoding="utf-8")
WAR_SPIS = (WAR / "wydzialy.html").read_text(encoding="utf-8")
WAR_V = (WAR / "v.html").read_text(encoding="utf-8")


# --- Wyłuskanie pól z bloku wydziału (mechanika czytnika) ---

def test_czyta_pola_wydzialow():
    wydzialy = pp.czytaj_wydzialy(pp.na_tekst(STRONA))
    po_numerze = {w["numer"]: w for w in wydzialy}
    assert set(po_numerze) == {"I", "II", "V"}
    jeden = po_numerze["I"]
    assert jeden["telefon"].replace(" ", "") == "221112233"
    assert jeden["faks"].replace(" ", "") == "221112234"
    assert jeden["email"] == "cywilny@przykladowo.sr.gov.pl"
    assert jeden["adres"] == "Sądowa 1"
    assert jeden["pokoj"] == "12"
    assert jeden["przewodniczacy"] == "Jan Kowalski"
    assert jeden["kierownik_sekretariatu"] == "Anna Nowak"


def test_wiele_numerow_telefonu_nie_gubi_drugiego():
    wydzialy = {w["numer"]: w for w in pp.czytaj_wydzialy(pp.na_tekst(STRONA))}
    assert "22 111 22 41" in wydzialy["II"]["telefon"].replace("  ", " ")


# --- Sąd Okręgowy w Katowicach: spis + podstrony wydziałów (zapisana prawdziwa strona) ---

def _serw_katowice(adres, **_):
    """Prawdziwe zapisane strony SO Katowice, dobierane po adresie."""
    if adres.rstrip("/").endswith("katowice.so.gov.pl"):
        # Strona główna niesie odnośnik do spisu wydziałów (adres z przecinkami).
        return '<a href="/wydzialy,m,m1,395,240">Wydziały</a>'
    if "wydzialy,m,m1,395,240" in adres:
        return KAT_SPIS
    if "vi-wydzial-karny-odwolawczy" in adres:
        return KAT_VI
    if "viii-wydzial-penitencjarny" in adres:
        return KAT_VIII
    return ""


def _baza_katowice(tmp_path):
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
                 " numer TEXT, nazwa TEXT)")
    baza.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT)")
    for kid, numer, nazwa in [
        (430, "VI", "VI Wydział Karny Odwoławczy"),
        (431, "VII", "VII Wydział Karny Odwoławczy"),
        (432, "VIII", "VIII Wydział Penitencjarny i Nadzoru nad Wykonywaniem Orzeczeń Karnych"),
        (433, "", "X Wydział Pracy i Ubezpieczeń Społecznych"),   # duplikat z pustym numerem
        (444, "X", "X Wydział Ubezpieczeń Społecznych"),
        (446, "XXI", "XXI Wydział Karny"),   # sąd tego wydziału już nie wymienia
    ]:
        baza.execute("INSERT INTO komorki VALUES (?,8795,?,?)", (kid, numer, nazwa))
    baza.commit()
    return baza


def test_katowice_wydzialy_maja_dane_i_zero_skazen_ze_stopki(tmp_path, monkeypatch):
    """Prawdziwa strona SO Katowice: wydziały dostają własne dane kontaktowe, a żaden
    nie bierze adresu ani e-maila biura obsługi interesantów (zarzut R4)."""
    baza = _baza_katowice(tmp_path)
    monkeypatch.setattr(pp, "pobierz", _serw_katowice)
    rk, ro, wykaz, powod = pp.zbadaj_wydzialy(8795, "https://katowice.so.gov.pl", baza, 0.0)
    assert powod == ""
    po_id = {r["id"]: r for r in rk}
    # VI Wydział (Andrzeja 16/18) z własnym e-mailem, nie z BOI.
    assert po_id[430]["email"] == "w6ko@katowice.so.gov.pl"
    assert po_id[430]["ulica"] == "Andrzeja 16/18"
    assert po_id[430]["telefon"].startswith("+48 32")
    assert po_id[430]["przewodniczacy"] == "Jan Kurpas"
    # VIII Wydział — dobrany z własnej podstrony (dowód, że jest odczytany).
    assert po_id[432]["email"] == "w8p@katowice.so.gov.pl"
    # Żaden wydział nie skażony stopką (BOI, e-mail ogólny sądu, redaktor BIP).
    for r in rk:
        assert "informacja@katowice.so.gov.pl" not in r["email"]
        assert "Biuro" not in r["ulica"] and "interesant" not in r["ulica"].lower()


def test_katowice_wykaz_nie_zglasza_obecnego_wydzialu(tmp_path, monkeypatch):
    """VIII Wydział jest na stronie — nie może być w wykazie jako „nieobecna na stronie".
    XXI Wydział, którego strona już nie wymienia, w wykazie być powinien (zarzut R4)."""
    baza = _baza_katowice(tmp_path)
    monkeypatch.setattr(pp, "pobierz", _serw_katowice)
    _, _, wykaz, _ = pp.zbadaj_wydzialy(8795, "https://katowice.so.gov.pl", baza, 0.0)
    nieobecne = {w["id"] for w in wykaz if w.get("stan") == "w bazie, nieobecna na stronie"}
    assert 432 not in nieobecne  # VIII jest na stronie
    assert 433 not in nieobecne  # duplikat „X" z pustym numerem — sąd go wymienia po nazwie
    assert 446 in nieobecne      # XXI — strona go nie wymienia


# --- Sąd Rejonowy dla m.st. Warszawy: duplikaty z pustym numerem (zapisana prawdziwa strona) ---

def _serw_warszawa(adres, **_):
    if adres.rstrip("/").endswith("warszawa.sr.gov.pl"):
        return '<a href="/wydzialy,m,m1,273,277">Wydziały</a>'
    if "wydzialy,m,m1,273,277" in adres and "277," not in adres:
        return WAR_SPIS
    if "v-wydzial-karny" in adres:
        return WAR_V
    return ""


def test_warszawa_pusty_numer_dopasowany_po_nazwie_nie_do_wykazu(tmp_path, monkeypatch):
    """Komórka z pustym numerem („II Wydział Cywilny") jest na stronie po nazwie —
    nie trafia do wykazu jako nieobecna, choć dopasowanie po numerze przypadło jej
    numerowanemu odpowiednikowi (zarzut R4)."""
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
                 " numer TEXT, nazwa TEXT)")
    baza.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT)")
    for kid, numer, nazwa in [
        (762, "", "II Wydział Cywilny"),   # duplikat z pustym numerem
        (2856, "II", "II Wydział Cywilny"),
        (2857, "V", "V Wydział Karny"),
    ]:
        baza.execute("INSERT INTO komorki VALUES (?,9807,?,?)", (kid, numer, nazwa))
    baza.commit()
    monkeypatch.setattr(pp, "pobierz", _serw_warszawa)
    rk, _, wykaz, powod = pp.zbadaj_wydzialy(9807, "https://warszawa.sr.gov.pl", baza, 0.0)
    assert powod == ""
    po_id = {r["id"]: r for r in rk}
    # V Wydział dobrany z własnej podstrony.
    assert po_id[2857]["przewodniczacy"] == "Edyta Syczewska-Kuźniak"
    assert po_id[2857]["ulica"] == "Marszałkowska 82"
    nieobecne = {w["id"] for w in wykaz if w.get("stan") == "w bazie, nieobecna na stronie"}
    assert 762 not in nieobecne  # „II Wydział Cywilny" (pusty numer) jest na stronie po nazwie


def test_katowice_wydzial_dwa_razy_bez_dubla_id(tmp_path):
    """Spis SO Katowice wymienia I Wydział dwa razy — komórka z bazy o numerze „I"
    daje **jeden** rekord, nie dwa o tym samym `id` (dublet id_zmiany, zarzut R4)."""
    from collections import Counter
    wydzialy = pp.czytaj_wydzialy(pp.na_tekst(KAT_SPIS))
    assert Counter(w["numer"] for w in wydzialy)["I"] == 2  # dowód: spis ma „I" dwa razy
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
                 " numer TEXT, nazwa TEXT)")
    baza.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT)")
    baza.execute("INSERT INTO komorki VALUES (425, 8795, 'I', 'I Wydział Cywilny')")
    baza.commit()
    rk, _, _ = pp.rekordy_wydzialow(
        8795, wydzialy, pp._komorki_sadu(baza, 8795), pp._osoby_sadu(baza, 8795),
        "katowice.so.gov.pl", "https://katowice.so.gov.pl/wydzialy")
    ids = [r["id"] for r in rk]
    assert [k for k, c in Counter(ids).items() if c > 1] == []  # bez dubli id
    assert ids.count(425) == 1


def test_warszawa_pusty_numer_z_rzymskim_w_nazwie_nie_do_wykazu(tmp_path):
    """Komórki z pustym numerem, ale numerem rzymskim w nazwie (XI–XIV Wydział SR
    dla m.st. Warszawy) są na stronie po numerze — nie trafiają do wykazu jako
    „w bazie, nieobecna na stronie"; wydział spoza spisu (XXI) trafia (zarzut R4)."""
    wydzialy = pp.czytaj_wydzialy(pp.na_tekst(WAR_SPIS))
    numery_strony = {w["numer"] for w in wydzialy}
    assert {"XI", "XII", "XIII", "XIV"} <= numery_strony  # dowód: spis niesie te numery
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
                 " numer TEXT, nazwa TEXT)")
    baza.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT)")
    for kid, numer, nazwa in [
        (768, "", "XI Wydział Cywilny"),
        (769, "", "XII Wydział Cywilny"),
        (770, "", "XIII Wydział Cywilny"),
        (771, "", "XIV Wydział Cywilny"),
        (446, "XXI", "XXI Wydział Cywilny"),   # strona go nie wymienia
        (447, "XXII", "XXII Wydział Cywilny"),  # strona go nie wymienia
    ]:
        baza.execute("INSERT INTO komorki VALUES (?,9807,?,?)", (kid, numer, nazwa))
    baza.commit()
    _, _, wykaz = pp.rekordy_wydzialow(
        9807, wydzialy, pp._komorki_sadu(baza, 9807), pp._osoby_sadu(baza, 9807),
        "warszawa.sr.gov.pl", "https://warszawa.sr.gov.pl/wydzialy")
    nieobecne = {w["id"] for w in wykaz if w.get("stan") == "w bazie, nieobecna na stronie"}
    assert nieobecne == {446, 447}  # tylko te dwa, nie 768–771


# --- Dopasowanie do bazy po numerze/nazwie i wykaz (mechanika, strona kontrolna) ---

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
    assert {r["id"] for r in rk} == {100, 101}
    assert all("id" in r for r in rk)
    assert any(w["typ"] == "komorka" and w["numer"] == "V"
               and w["stan"] == "na stronie, nieobecna w bazie" for w in wykaz)
    assert all(r["przewodniczacy"] for r in rk if r["numer"] == "I")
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
