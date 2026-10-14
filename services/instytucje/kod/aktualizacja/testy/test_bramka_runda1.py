"""Warty bramki — poprawki zakresowe, runda 1 (zarzuty R1–R11).

Schematy odwzorowują prawdziwe klucze bazy produkcyjnej (R13): tabele bez `id`
i klucza głównego (komornicy_dodatkowe, rachunki, jednostki_identyfikatory) mają
klucz naturalny albo są keyless. Każdy zarzut ma przypadek zgodny (cisza) i
przypadek naruszenia (zarzut).
"""
import sqlite3
import sys
from pathlib import Path
from kod.aktualizacja import bramka_bazy
import shutil
import json


def _db(sciezka: Path, *polecenia: str) -> Path:
    pol = sqlite3.connect(sciezka)
    for p in polecenia:
        pol.execute(p)
    pol.commit()
    pol.close()
    return sciezka


def _conn(sciezka: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{sciezka}?mode=ro", uri=True)


def _kopiuj_i_zmien(biez: Path, cel: Path, *polecenia: str) -> Path:
    shutil.copy(biez, cel)
    if polecenia:
        _db(cel, *polecenia)
    return cel


# ── R1: klucz każdej tabeli wedle rzeczywistego schematu, także keyless ──────

SCHEMAT_KEYLESS = (
    "CREATE TABLE komornicy_dodatkowe (jednostka_id INTEGER, imie_nazwisko TEXT,"
    " numer_kancelarii TEXT, telefony TEXT, emaile TEXT)",
    "INSERT INTO komornicy_dodatkowe VALUES (10,'Jan Kowalski','K1','+48 33 333 09 91','a@b.pl')",
    "CREATE TABLE rachunki (instytucja_id INTEGER, rodzaj_rachunku TEXT, numer TEXT, opis TEXT)",
    "INSERT INTO rachunki VALUES (5,'grzywny','12 3456','x'),(5,'zaliczki','99 8877','y')",
    "CREATE TABLE jednostki_identyfikatory (jednostka_id INTEGER, teryt_siedziby TEXT, ade TEXT)",
    "INSERT INTO jednostki_identyfikatory VALUES (7,'3201011','AB1')",
)


def test_r1_klucz_naturalny_i_zlozony(tmp_path):
    biez = _db(tmp_path / "biez.db", *SCHEMAT_KEYLESS,
               "CREATE TABLE radcowie_prawni (numer_wpisu TEXT, izba TEXT, nazwisko TEXT)")
    pol = sqlite3.connect(biez)
    assert bramka_bazy.klucz_tabeli(pol, "main", "komornicy_dodatkowe") == ("jednostka_id",)
    assert bramka_bazy.klucz_tabeli(pol, "main", "jednostki_identyfikatory") == ("jednostka_id",)
    assert bramka_bazy.klucz_tabeli(pol, "main", "radcowie_prawni") == ("numer_wpisu", "izba")
    assert bramka_bazy.klucz_tabeli(pol, "main", "rachunki") == ()  # keyless
    pol.close()


def test_r1_oproznienie_komornicy_dodatkowe(tmp_path):
    biez = _db(tmp_path / "biez.db", *SCHEMAT_KEYLESS)
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db", "UPDATE komornicy_dodatkowe SET telefony=''")
    assert any("opróżnił" in z for z in bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))


def test_r1_oproznienie_jednostki_identyfikatory(tmp_path):
    biez = _db(tmp_path / "biez.db", *SCHEMAT_KEYLESS)
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db",
                           "UPDATE jednostki_identyfikatory SET teryt_siedziby=''")
    assert any("opróżnił" in z for z in bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))


def test_r1_oproznienie_rachunki_keyless(tmp_path):
    """R1: rachunki nie mają klucza — ubytek wartości niepustych też jest zarzutem."""
    biez = _db(tmp_path / "biez.db", *SCHEMAT_KEYLESS)
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db",
                           "UPDATE rachunki SET numer='' WHERE rodzaj_rachunku='grzywny'")
    assert any("opróżnił" in z for z in bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))


def test_r1_rachunki_zmiana_wartosci_cisza(tmp_path):
    """R1: podmiana numeru (nie opróżnienie) mieści się w biegu — cisza."""
    biez = _db(tmp_path / "biez.db", *SCHEMAT_KEYLESS)
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db", "UPDATE rachunki SET numer='71 0000'")
    assert bramka_bazy.zarzuty_zakazu_usuwania(kand, biez) == []


# ── R2: klucze bieżącej obecne w kandydacie; brak nowego klucza struktury ────

def test_r2_przenumerowanie_karty_zarzut(tmp_path):
    biez = _db(tmp_path / "biez.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, telefon TEXT)",
               "INSERT INTO karty VALUES (27217,'Sąd A','+48 22 270 70 69')")
    kand = _db(tmp_path / "kand.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, telefon TEXT)",
               "INSERT INTO karty VALUES (29198,'Sąd A nowy','+48 22 270 70 69')")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))
    assert "zgubił klucze" in zarzuty and "dołożył klucze" in zarzuty


def test_r2_zgodny_klucz_cisza(tmp_path):
    biez = _db(tmp_path / "biez.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, telefon TEXT)",
               "INSERT INTO karty VALUES (27217,'Sąd A','+48 22 270 70 69')")
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db",
                           "UPDATE karty SET telefon='+48 22 270 70 70'")
    assert bramka_bazy.zarzuty_zakazu_usuwania(kand, biez) == []


def test_r2_zliczenia_kluczy_zgubione_i_nowe(tmp_path):
    """W1: LEFT JOIN liczy klucze tak samo jak dawne NOT EXISTS.

    Klucz złożony (radcowie_prawni, spoza struktury) — tylko zgubione; klucz
    prosty tabeli struktury (karty) — zgubione i nowe. Sprawdzamy dokładne
    liczby, nie samą obecność komunikatu.
    """
    biez = _db(tmp_path / "biez.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT)",
               "INSERT INTO karty VALUES (1,'A'),(2,'B'),(3,'C')",
               "CREATE TABLE radcowie_prawni (numer_wpisu TEXT, izba TEXT, nazwisko TEXT)",
               "INSERT INTO radcowie_prawni VALUES ('1','WA','X'),('2','WA','Y'),('3','KR','Z')")
    kand = _db(tmp_path / "kand.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT)",
               "INSERT INTO karty VALUES (2,'B'),(3,'C'),(4,'D'),(5,'E')",
               "CREATE TABLE radcowie_prawni (numer_wpisu TEXT, izba TEXT, nazwisko TEXT)",
               "INSERT INTO radcowie_prawni VALUES ('3','KR','Z')")
    pol = bramka_bazy._attach_ro(kand, biez)
    try:
        zarzuty = bramka_bazy._zarzuty_kluczy(pol, ["karty", "radcowie_prawni"])
    finally:
        pol.close()
    scalone = " || ".join(zarzuty)
    assert "zgubił klucze wierszy tabeli karty: 1" in scalone
    assert "dołożył klucze wierszy do tabeli struktury karty: 2" in scalone
    assert "zgubił klucze wierszy tabeli radcowie_prawni: 2" in scalone
    # radcowie_prawni spoza struktury — nowy klucz nie jest raportowany
    assert "dołożył klucze wierszy do tabeli struktury radcowie_prawni" not in scalone


# ── R3: 'aktywna' poza polami dozwolonymi w biegu ───────────────────────────

def test_r3_aktywna_nie_jest_polem_dozwolonym():
    assert "aktywna" not in bramka_bazy._DOZWOLONE_WSPOLNE


def test_r3_wydzialy_aktywna_zarzut(tmp_path):
    biez = _db(tmp_path / "biez.db",
               "CREATE TABLE wydzialy (id INTEGER PRIMARY KEY, jednostka_id INTEGER,"
               " nazwa TEXT, telefon TEXT, aktywna INTEGER)",
               "INSERT INTO wydzialy VALUES (1,1,'I Wydział','+48 94 311 45 11',1)")
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db", "UPDATE wydzialy SET aktywna=0")
    assert any("wydzialy.aktywna" in z for z in bramka_bazy.zarzuty_zakresu_biegu(kand, biez))


def test_r3_wydzialy_telefon_cisza(tmp_path):
    biez = _db(tmp_path / "biez.db",
               "CREATE TABLE wydzialy (id INTEGER PRIMARY KEY, jednostka_id INTEGER,"
               " nazwa TEXT, telefon TEXT, aktywna INTEGER)",
               "INSERT INTO wydzialy VALUES (1,1,'I Wydział','+48 94 311 45 11',1)")
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db",
                           "UPDATE wydzialy SET telefon='+48 94 311 45 12'")
    assert bramka_bazy.zarzuty_zakresu_biegu(kand, biez) == []


# ── R4: zniknięcie kolumny / zmiana schematu w biegu ────────────────────────

def test_r4_drop_kolumny_zarzut(tmp_path):
    biez = _db(tmp_path / "biez.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, edoreczenia TEXT)")
    kand = _db(tmp_path / "kand.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT)")
    zarzuty = " ".join(bramka_bazy.zarzuty_schematu_biegu(kand, biez))
    assert "karty.edoreczenia" in zarzuty


def test_r4_schemat_zgodny_cisza(tmp_path):
    biez = _db(tmp_path / "biez.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, edoreczenia TEXT)")
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db")
    assert bramka_bazy.zarzuty_schematu_biegu(kand, biez) == []


# ── R5: tabele spoza zakresu biegu = odcisk równy bieżącej ───────────────────

def _baza_zamknieta(sciezka: Path) -> Path:
    return _db(
        sciezka,
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, obszar TEXT, teryt TEXT)",
        "INSERT INTO wlasciwosc VALUES (1,'Białogard','3201011')",
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
        " wariant TEXT, krok INTEGER, tryb TEXT, organ_id INTEGER, podstawa_prawna TEXT)",
        "INSERT INTO sciezki_odwolawcze VALUES (1,1,'A',1,'zwykly',2,'art. 26 k.p.k.')",
    )


def test_r5_wlasciwosc_teryt_zarzut(tmp_path):
    biez = _baza_zamknieta(tmp_path / "biez.db")
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db", "UPDATE wlasciwosc SET teryt='9999999'")
    assert any("wlasciwosc" in z for z in
               bramka_bazy.zarzuty_tabel_zamknietych_biegu(kand, biez))


def test_r5_sciezki_organ_zarzut(tmp_path):
    biez = _baza_zamknieta(tmp_path / "biez.db")
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db", "UPDATE sciezki_odwolawcze SET organ_id=999")
    assert any("sciezki_odwolawcze" in z for z in
               bramka_bazy.zarzuty_tabel_zamknietych_biegu(kand, biez))


def test_r5_sciezki_dopisany_wiersz_zarzut(tmp_path):
    biez = _baza_zamknieta(tmp_path / "biez.db")
    kand = _kopiuj_i_zmien(
        biez, tmp_path / "kand.db",
        "INSERT INTO sciezki_odwolawcze VALUES (2,1,'B',1,'zwykly',3,'art. 26 k.p.k.')")
    assert any("liczbę wierszy" in z and "sciezki_odwolawcze" in z for z in
               bramka_bazy.zarzuty_tabel_zamknietych_biegu(kand, biez))


def test_r5_zamkniete_zgodne_cisza(tmp_path):
    biez = _baza_zamknieta(tmp_path / "biez.db")
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db")
    assert bramka_bazy.zarzuty_tabel_zamknietych_biegu(kand, biez) == []


# ── R5: tabele kontaktowe spoza rdzenia — wykaz kolumn dozwolonych ───────────

_SCHEMAT_KOMORNICY = (
    "CREATE TABLE komornicy_dodatkowe (jednostka_id INTEGER, imie_nazwisko TEXT,"
    " numer_kancelarii TEXT, status_kancelarii TEXT, sad_rejonowy_id TEXT,"
    " telefony TEXT, emaile TEXT)",
    "INSERT INTO komornicy_dodatkowe VALUES"
    " (10,'Jan Kowalski','KM 1','czynna','501','+48 33 333 09 91','a@b.pl')",
)


def test_r5_kontakt_zastane_kolumna_chroniona_zarzut(tmp_path):
    biez = _db(tmp_path / "biez.db", *_SCHEMAT_KOMORNICY)
    kand = _kopiuj_i_zmien(
        biez, tmp_path / "kand.db",
        "UPDATE komornicy_dodatkowe SET sad_rejonowy_id='99999',"
        " status_kancelarii='zlikwidowana', numer_kancelarii='KM 0'")
    zarzuty = " ".join(bramka_bazy.zarzuty_nazw_biegu(kand, biez))
    assert "komornicy_dodatkowe.sad_rejonowy_id" in zarzuty
    assert "komornicy_dodatkowe.status_kancelarii" in zarzuty
    assert "komornicy_dodatkowe.numer_kancelarii" in zarzuty


def test_r5_kontakt_zastane_kontakt_dozwolony_cisza(tmp_path):
    biez = _db(tmp_path / "biez.db", *_SCHEMAT_KOMORNICY)
    kand = _kopiuj_i_zmien(
        biez, tmp_path / "kand.db",
        "UPDATE komornicy_dodatkowe SET telefony='+48 22 595 06 11', emaile='c@d.pl'")
    assert bramka_bazy.zarzuty_nazw_biegu(kand, biez) == []


# ── R6: odcisk i zmiany_tabel dla każdej tabeli, w tym adwokaci ─────────────

def test_r6_adwokaci_w_odciskach(tmp_path):
    biez = _db(tmp_path / "biez.db",
               "CREATE TABLE adwokaci (id INTEGER PRIMARY KEY, nazwisko TEXT, email TEXT)",
               "INSERT INTO adwokaci VALUES (1,'Nowak','n@izba.pl')")
    pol = sqlite3.connect(biez)
    assert "adwokaci" in bramka_bazy.tabele_do_odciskow(pol)
    pol.close()


def test_r6_adwokaci_zmiana_w_raporcie(tmp_path):
    biez = _db(tmp_path / "biez.db",
               "CREATE TABLE adwokaci (id INTEGER PRIMARY KEY, nazwisko TEXT, email TEXT)",
               "INSERT INTO adwokaci VALUES (1,'Nowak','n@izba.pl')")
    kand = _kopiuj_i_zmien(biez, tmp_path / "kand.db", "UPDATE adwokaci SET nazwisko='X'")
    raport = bramka_bazy.raport_zmian_tabel(sqlite3.connect(kand), sqlite3.connect(biez))
    assert "adwokaci" in raport and raport["adwokaci"]["tresc_zmieniona"] is True


# ── R7: warta źródła prawdy (91) nie działa w trybie bieg ───────────────────

def _uruchom_main(tmp_path, tryb, monkeypatch, kalendarz):
    """Uruchamia main() z odchudzonymi wartami; zwraca (wynik_json, wywolania_zp)."""
    kand = _db(tmp_path / "kand.db", "CREATE TABLE karty (id INTEGER PRIMARY KEY)")
    biez = _db(tmp_path / "biez.db", "CREATE TABLE karty (id INTEGER PRIMARY KEY)")
    wywolania = []

    def zp(kandydat_p, buduj=None):
        wywolania.append(kandydat_p)
        return ["produkcja różni się od zbudowanej ze źródła prawdy: tabela karty"], None

    for nazwa, wynik in {
        "sprawnosc": [], "wpiecie": [], "zarzuty_trafnosci": [],
        "zarzuty_formatow": [], "zarzuty_kolejnosci_korekt": [],
        "zarzuty_dokumentacji": [], "uwagi_korekt": [],
        "zarzuty_zakresu_biegu": [], "zarzuty_zakazu_usuwania": [],
        "zarzuty_tabel_zamknietych_biegu": [], "zarzuty_nazw_biegu": [],
        "zarzuty_schematu_biegu": [],
    }.items():
        monkeypatch.setattr(bramka_bazy, nazwa, (lambda w: (lambda *a, **k: list(w)))(wynik))
    monkeypatch.setattr(bramka_bazy, "wyswietlanie", lambda *a, **k: ([], {}))
    monkeypatch.setattr(bramka_bazy, "wyszukiwarka", lambda *a, **k: ([], {}))
    monkeypatch.setattr(bramka_bazy, "zarzuty_teryt", lambda *a, **k: ([], None))
    monkeypatch.setattr(bramka_bazy, "zarzuty_jednostek_systemd", lambda *a, **k: ([], None))
    monkeypatch.setattr(bramka_bazy, "zarzuty_pozostalosci_jednostek", lambda *a, **k: ([], []))
    monkeypatch.setattr(bramka_bazy, "zarzuty_sum_i_skrzynek", lambda *a, **k: ([], []))
    monkeypatch.setattr(bramka_bazy, "porownanie", lambda *a, **k: ([], [], {}, False))
    monkeypatch.setattr(bramka_bazy, "zarzuty_zrodla_prawdy", zp)
    wynik_plik = tmp_path / "wynik.json"
    argv = ["bramka_bazy.py", "--kandydat", str(kand), "--biezaca", str(biez),
            "--tryb", tryb, "--bez-testow", "--wynik", str(wynik_plik)]
    monkeypatch.setattr(sys, "argv", argv)
    bramka_bazy.main()
    return json.loads(wynik_plik.read_text(encoding="utf-8")), wywolania


def test_r7_bieg_nie_uruchamia_zrodla_prawdy(tmp_path, monkeypatch):
    wynik, wywolania = _uruchom_main(tmp_path, "bieg", monkeypatch, None)
    assert wywolania == []
    assert not any("źródła prawdy" in z for z in wynik["zarzuty"])
    assert any("pominięta w trybie bieg" in u for u in wynik["uwagi"])


def test_r7_wydanie_uruchamia_zrodla_prawdy(tmp_path, monkeypatch):
    wynik, wywolania = _uruchom_main(tmp_path, "wydanie", monkeypatch, None)
    assert len(wywolania) == 1
    assert any("źródła prawdy" in z for z in wynik["zarzuty"])


# ── R8: odczyt utf-8-sig (BOM) i położenie wedle K4 ─────────────────────────

def _pisz_terc(sciezka: Path, gmina="Białogard", kodowanie="utf-8-sig"):
    sciezka.write_text(
        "WOJ;POW;GMI;RODZ;NAZWA;NAZWA_DOD;STAN_NA\n"
        "32;;;;ZACHODNIOPOMORSKIE;;2026-01-01\n"
        "32;01;;;białogardzki;;2026-01-01\n"
        "32;01;01;1;%s;;2026-01-01\n" % gmina,
        encoding=kodowanie)


def _baza_teryt(sciezka: Path, gmina="Białogard"):
    return _db(
        sciezka,
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, teryt_siedziby TEXT, gmina TEXT,"
        " wojewodztwo TEXT, powiat TEXT, teryt_miejscowosci TEXT)",
        "INSERT INTO karty VALUES (1,'3201011','%s','zachodniopomorskie','białogardzki','')"
        % gmina)


def test_r8_bom_kolumny_rozpoznane(tmp_path):
    """R8: plik z BOM nie daje 'bez rozpoznanych kolumn' — kontrola merytoryczna działa."""
    terc = tmp_path / "TERC.csv"
    _pisz_terc(terc, kodowanie="utf-8-sig")
    baza = _baza_teryt(tmp_path / "b.db", gmina="Kołobrzeg")  # niezgodna gmina
    zarzuty, uwaga = bramka_bazy.zarzuty_teryt(_conn(baza), simc=tmp_path / "brak.csv", terc=terc)
    assert not any("bez rozpoznanych kolumn" in z for z in zarzuty)
    assert any("gminy" in z for z in zarzuty)


def test_r8_bom_zgodny_cisza(tmp_path):
    terc = tmp_path / "TERC.csv"
    _pisz_terc(terc, kodowanie="utf-8-sig")
    baza = _baza_teryt(tmp_path / "b.db")
    zarzuty, _ = bramka_bazy.zarzuty_teryt(_conn(baza), simc=tmp_path / "brak.csv", terc=terc)
    assert zarzuty == []


def test_r8_polozenie_calosc_teryt(tmp_path, monkeypatch):
    """R8: plik znajdowany w <pobrania>/_calosc/teryt/<data>/TERC.csv (K4, pkt 89)."""
    monkeypatch.setattr(bramka_bazy, "KATALOG_POBRAN", tmp_path)
    katalog = tmp_path / "_calosc" / "teryt" / "2026-01-01"
    katalog.mkdir(parents=True)
    (katalog / "TERC.csv").write_text("WOJ;NAZWA\n32;X\n", encoding="utf-8-sig")
    assert bramka_bazy._znajdz_plik_teryt("TERC.csv") == katalog / "TERC.csv"


# ── R9: drop-iny jednostek systemd wchodzą do porównania ────────────────────

def test_r9_dropin_zgodny_cisza(tmp_path):
    plik = tmp_path / "u.service"
    plik.write_text("[Service]\nExecStart=/a\n", encoding="utf-8")
    conf = tmp_path / "pamiec.conf"
    conf.write_text("[Service]\nMemoryMax=1G\n", encoding="utf-8")
    zarzuty, _ = bramka_bazy.zarzuty_jednostek_systemd(
        cat=lambda n: "[Service]\nExecStart=/a\n\n[Service]\nMemoryMax=1G\n",
        pliki=[plik], dropiny=lambda p: [conf])
    assert zarzuty == []


def test_r9_dropin_rozjazd_zarzut(tmp_path):
    plik = tmp_path / "u.service"
    plik.write_text("[Service]\nExecStart=/a\n", encoding="utf-8")
    conf = tmp_path / "pamiec.conf"
    conf.write_text("[Service]\nMemoryMax=1G\n", encoding="utf-8")
    # Działająca jednostka bez wiersza z drop-inu → rozjazd.
    zarzuty, _ = bramka_bazy.zarzuty_jednostek_systemd(
        cat=lambda n: "[Service]\nExecStart=/a\n",
        pliki=[plik], dropiny=lambda p: [conf])
    assert any("rozjechana" in z for z in zarzuty)


def test_r9_dropiny_repo_czyta_service_d(tmp_path):
    plik = tmp_path / "danaco-x.service"
    plik.write_text("[Service]\n", encoding="utf-8")
    katalog = tmp_path / "danaco-x.service.d"
    katalog.mkdir()
    (katalog / "pamiec.conf").write_text("[Service]\nMemoryMax=1G\n", encoding="utf-8")
    (katalog / "notatka.txt").write_text("x", encoding="utf-8")
    assert bramka_bazy._dropiny_repo(plik) == [katalog / "pamiec.conf"]


# ── R10: format pól — poziom TERC powiatów, grupowanie numeru, tabele zastane ─

def test_r10_teryt_jednostki_powiat_4cyfry_ok(tmp_path):
    baza = _db(tmp_path / "b.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, teryt_jednostki TEXT)",
               "INSERT INTO karty VALUES (1,'0201'),(2,'02'),(3,'0201011'),(4,'02; 0201')")
    assert not any("teryt_jednostki" in z for z in bramka_bazy.zarzuty_formatow(_conn(baza)))


def test_r10_telefon_grupowanie_strefowy_zle(tmp_path):
    """R10c: '+48 618 956 980' — strefa 61 wymaga 2-3-2-2, nie 3-3-3."""
    assert bramka_bazy.telefon_ok("+48 618 956 980") is False
    baza = _db(tmp_path / "b.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, telefon TEXT)",
               "INSERT INTO karty VALUES (1,'+48 618 956 980')")
    assert any("telefon" in z for z in bramka_bazy.zarzuty_formatow(_conn(baza)))


def test_r10_telefon_grupowanie_komorkowy_zle(tmp_path):
    """R10c: '+48 53 605 53 11' — numer komórkowy wymaga 3-3-3."""
    assert bramka_bazy.telefon_ok("+48 53 605 53 11") is False
    baza = _db(tmp_path / "b.db",
               "CREATE TABLE karty (id INTEGER PRIMARY KEY, telefon TEXT)",
               "INSERT INTO karty VALUES (1,'+48 53 605 53 11')")
    assert any("telefon" in z for z in bramka_bazy.zarzuty_formatow(_conn(baza)))


def test_r10_telefon_grupowanie_poprawne_cisza():
    assert bramka_bazy.telefon_ok("+48 61 895 69 80") is True   # strefowy 2-3-2-2
    assert bramka_bazy.telefon_ok("+48 536 055 311") is True    # komórkowy 3-3-3


def test_r10_komornicy_dodatkowe_telefony_pole(tmp_path):
    """R10a: komornicy_dodatkowe.telefony objęte formatem."""
    zla = _db(tmp_path / "zla.db",
              "CREATE TABLE komornicy_dodatkowe (jednostka_id INTEGER, telefony TEXT, emaile TEXT)",
              "INSERT INTO komornicy_dodatkowe VALUES (1,'33 333 09 91','a@b.pl')")
    assert any("komornicy_dodatkowe.telefony" in z for z in bramka_bazy.zarzuty_formatow(_conn(zla)))
    dobra = _db(tmp_path / "dobra.db",
                "CREATE TABLE komornicy_dodatkowe (jednostka_id INTEGER, telefony TEXT, emaile TEXT)",
                "INSERT INTO komornicy_dodatkowe VALUES (1,'+48 33 333 09 91','a@b.pl')")
    assert bramka_bazy.zarzuty_formatow(_conn(dobra)) == []


def test_r10_urzedy_jst_pola_objete():
    pary = {(t, k) for t, k, *_ in bramka_bazy.FORMATY_POL}
    assert ("urzedy", "nip_jst") in pary
    assert ("urzedy", "regon_jst") in pary
    assert ("urzedy", "teryt_jst") in pary
    assert ("jednostki_identyfikatory", "teryt_siedziby") in pary


# ── R11: uszkodzone środowisko testowe → uv run --frozen ────────────────────

def test_r11_shebang_uznany_za_uszkodzenie():
    assert bramka_bazy._srodowisko_uszkodzone(None, 0, "", "Exec format error") is True


def test_r11_kod_126_127_uszkodzenie():
    assert bramka_bazy._srodowisko_uszkodzone(127, 0, "", None) is True
    assert bramka_bazy._srodowisko_uszkodzone(126, 0, "", None) is True


def test_r11_zwykla_czerwien_nie_jest_uszkodzeniem():
    assert bramka_bazy._srodowisko_uszkodzone(1, 3, "3 passed, 1 failed", None) is False


def test_r11_przejscie_na_uv_przy_uszkodzeniu(tmp_path, monkeypatch):
    """R11a: zły shebang gotowego środowiska → próba uv, werdykt z uv."""
    monkeypatch.setattr(bramka_bazy, "PYTEST", str(tmp_path / "istnieje"))
    (tmp_path / "istnieje").write_text("", encoding="utf-8")
    monkeypatch.setattr(bramka_bazy, "UV", str(tmp_path / "istnieje"))
    wywolania = []

    def uruchom(polecenie, srodowisko, katalogi):
        wywolania.append(polecenie)
        if len(wywolania) == 1:
            return None, "", "Exec format error"   # gotowe środowisko: zły shebang
        return 0, "3 passed in 0.1s", None          # uv: zielono

    zarzuty, stan = bramka_bazy.wynik_testow(uruchom=uruchom)
    assert zarzuty == []
    assert stan["srodowisko"] == "odtworzone"
    assert len(wywolania) == 2


def test_r11_porazka_instalacji_uv_czerwien(tmp_path, monkeypatch):
    """R11a: czerwień dopiero, gdy zawiedzie sama instalacja uv."""
    monkeypatch.setattr(bramka_bazy, "PYTEST", str(tmp_path / "istnieje"))
    (tmp_path / "istnieje").write_text("", encoding="utf-8")
    monkeypatch.setattr(bramka_bazy, "UV", str(tmp_path / "istnieje"))

    def uruchom(polecenie, srodowisko, katalogi):
        return 2, "error: failed to install", None

    zarzuty, stan = bramka_bazy.wynik_testow(uruchom=uruchom)
    assert any("nie udało się odtworzyć" in z for z in zarzuty)


# ── R15 (K4): KATALOG_KANDYDATA/KATALOG_DANYCH z kod/ustawienia.py, inaczej ze zmiennej ─

def test_r15_polozenie_z_ustawien(monkeypatch):
    class Atrapa:
        KATALOG_KANDYDATA = "/danaco/z-ustawien/kandydat"
    monkeypatch.setattr(bramka_bazy, "_UST", Atrapa)
    assert bramka_bazy._polozenie(
        "KATALOG_KANDYDATA", "DANACO_INSTYTUCJE_KANDYDAT", Path("/domyslne")) \
        == Path("/danaco/z-ustawien/kandydat")


def test_r15_polozenie_ze_zmiennej_srodowiska(monkeypatch):
    monkeypatch.setattr(bramka_bazy, "_UST", None)
    monkeypatch.setenv("DANACO_INSTYTUCJE_KANDYDAT", "/danaco/ze-srodowiska")
    assert bramka_bazy._polozenie(
        "KATALOG_KANDYDATA", "DANACO_INSTYTUCJE_KANDYDAT", Path("/domyslne")) \
        == Path("/danaco/ze-srodowiska")


def test_r15_polozenie_domyslne(monkeypatch):
    monkeypatch.setattr(bramka_bazy, "_UST", None)
    monkeypatch.delenv("DANACO_INSTYTUCJE_KANDYDAT", raising=False)
    assert bramka_bazy._polozenie(
        "KATALOG_KANDYDATA", "DANACO_INSTYTUCJE_KANDYDAT", Path("/domyslne")) == Path("/domyslne")
