"""Warty bramki dodane w części 1 — pozycje 3, 4, 29, 35, 61, 69, 86, 91, 101.

Bazy syntetyczne, żeby warta była sprawdzona co do zachowania, nie co do stanu
produkcji. Każda warta ma tu przypadek zgodny (cisza) i przypadek naruszenia (zarzut).
"""

import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "aktualizacja"))

import bramka_bazy  # noqa: E402


def _polacz(sciezka: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{sciezka}?mode=ro", uri=True)


# ── pkt 35: odcisk schematu z pełnej treści sqlite_master ──────────────────

def test_odcisk_schematu_lapie_zmiane_check(tmp_path):
    """Zmiana warunku CHECK zmienia schemat, choć kolumny zostają te same."""
    a = sqlite3.connect(tmp_path / "a.db")
    a.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nip TEXT CHECK(length(nip)=10))")
    b = sqlite3.connect(tmp_path / "b.db")
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nip TEXT CHECK(length(nip)=9))")
    assert bramka_bazy.odcisk_schematu(a) != bramka_bazy.odcisk_schematu(b)


def test_odcisk_schematu_stabilny(tmp_path):
    a = sqlite3.connect(tmp_path / "a.db")
    a.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT)")
    b = sqlite3.connect(tmp_path / "b.db")
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT)")
    assert bramka_bazy.odcisk_schematu(a) == bramka_bazy.odcisk_schematu(b)


# ── pkt 3: odcisk treści osobno per tabela i zakres biegu ──────────────────

def _baza_biegu(sciezka: Path, nazwa="Sąd Rejonowy", telefon="+48 94 111 11 11",
                sciezka_organ="Sąd Okręgowy", kart=2):
    b = sqlite3.connect(sciezka)
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, telefon TEXT)")
    b.executemany("INSERT INTO karty VALUES (?,?,?)",
                  [(i, f"{nazwa} {i}", telefon) for i in range(1, kart + 1)])
    b.execute("CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY,"
              " instytucja_id INTEGER, organ_nazwa TEXT)")
    b.execute("INSERT INTO sciezki_odwolawcze VALUES (1, 1, ?)", (sciezka_organ,))
    b.commit()
    return b


def test_odciski_tabel_rozdzielaja_zmiane(tmp_path):
    a = _baza_biegu(tmp_path / "a.db")
    b = _baza_biegu(tmp_path / "b.db", telefon="+48 94 999 99 99")
    oa, ob = bramka_bazy.odciski_tabel(a), bramka_bazy.odciski_tabel(b)
    assert oa["karty"] != ob["karty"]
    assert oa["sciezki_odwolawcze"] == ob["sciezki_odwolawcze"]


def test_zakres_biegu_telefon_wolno(tmp_path):
    """Zmiana samego telefonu mieści się w zakresie biegu — brak zarzutu."""
    biez = _baza_biegu(tmp_path / "biez.db")
    kand = _baza_biegu(tmp_path / "kand.db", telefon="+48 94 999 99 99")
    assert bramka_bazy.zarzuty_zakresu_biegu(kand, biez) == []


def test_zakres_biegu_nazwa_zarzut(tmp_path):
    biez = _baza_biegu(tmp_path / "biez.db")
    kand = _baza_biegu(tmp_path / "kand.db", nazwa="Sąd Okręgowy")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakresu_biegu(kand, biez))
    assert "nazwy" in zarzuty


def test_zakres_biegu_struktura_zarzut(tmp_path):
    biez = _baza_biegu(tmp_path / "biez.db", kart=2)
    kand = _baza_biegu(tmp_path / "kand.db", kart=3)
    zarzuty = " ".join(bramka_bazy.zarzuty_zakresu_biegu(kand, biez))
    assert "strukturę" in zarzuty


def test_zakres_biegu_warstwa_prawna_zarzut(tmp_path):
    biez = _baza_biegu(tmp_path / "biez.db")
    kand = _baza_biegu(tmp_path / "kand.db", sciezka_organ="Wojewoda")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakresu_biegu(kand, biez))
    assert "warstwę prawną" in zarzuty


def test_raport_zmian_tabel_wypisuje_liczby(tmp_path):
    biez = _baza_biegu(tmp_path / "biez.db", kart=2)
    kand = _baza_biegu(tmp_path / "kand.db", kart=3, telefon="+48 94 999 99 99")
    raport = bramka_bazy.raport_zmian_tabel(kand, biez)
    assert raport["karty"]["biezaca"] == 2
    assert raport["karty"]["kandydat"] == 3


# ── pkt 86: warta zakazu usuwania ──────────────────────────────────────────

def test_zakaz_usuwania_pole_w_pustke(tmp_path):
    biez, kand = tmp_path / "biez.db", tmp_path / "kand.db"
    _baza_biegu(biez).close()
    k = _baza_biegu(kand)
    k.execute("UPDATE karty SET telefon = '' WHERE id = 1")
    k.commit()
    k.close()
    zarzuty = " ".join(bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))
    assert "opróżnił" in zarzuty


def test_zakaz_usuwania_ubytek_wierszy(tmp_path):
    biez, kand = tmp_path / "biez.db", tmp_path / "kand.db"
    _baza_biegu(biez, kart=3).close()
    _baza_biegu(kand, kart=2).close()
    zarzuty = " ".join(bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))
    assert "usunął wiersze" in zarzuty


def test_zakaz_usuwania_cisza_przy_zgodnej(tmp_path):
    biez, kand = tmp_path / "biez.db", tmp_path / "kand.db"
    _baza_biegu(biez).close()
    _baza_biegu(kand, telefon="+48 94 999 99 99").close()
    assert bramka_bazy.zarzuty_zakazu_usuwania(kand, biez) == []


# ── pkt 91: warta produkcja == zbudowane ze źródła prawdy (atrapa) ──────────

def test_zrodlo_prawdy_zgodne(tmp_path):
    kand = tmp_path / "kand.db"
    _baza_biegu(kand).close()

    def buduj(cel):
        _baza_biegu(Path(cel)).close()
        return Path(cel)

    zarzuty, uwaga = bramka_bazy.zarzuty_zrodla_prawdy(kand, buduj=buduj)
    assert zarzuty == [] and uwaga is None


def test_zrodlo_prawdy_rozjazd(tmp_path):
    kand = tmp_path / "kand.db"
    _baza_biegu(kand).close()

    def buduj(cel):
        _baza_biegu(Path(cel), telefon="+48 94 999 99 99").close()
        return Path(cel)

    zarzuty, _ = bramka_bazy.zarzuty_zrodla_prawdy(kand, buduj=buduj)
    assert any("źródła prawdy" in z for z in zarzuty)


# ── pkt 69: KOLEJNOSC zgodna z plikami w kod/korekty ───────────────────────

def test_kolejnosc_korekt_zgodna_z_repozytorium():
    """Na stanie repozytorium wykaz i pliki muszą się zgadzać."""
    assert bramka_bazy.zarzuty_kolejnosci_korekt() == []


# ── pkt 29: warta TERYT (atrapa rejestru SIMC) ─────────────────────────────

def _baza_teryt(sciezka: Path, kody):
    b = sqlite3.connect(sciezka)
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, teryt_siedziby TEXT)")
    b.executemany("INSERT INTO karty VALUES (?,?)", list(enumerate(kody, 1)))
    b.commit()
    return b


def test_teryt_kod_spoza_rejestru(tmp_path):
    simc = tmp_path / "simc.csv"
    simc.write_text("sym;nazwa\n0198379;Białogard\n", encoding="utf-8")
    baza = _baza_teryt(tmp_path / "b.db", ["0198379", "9999999"])
    zarzuty, uwaga = bramka_bazy.zarzuty_teryt(baza, simc=simc, terc=tmp_path / "brak.csv")
    assert uwaga is None
    assert any("spoza rejestru" in z for z in zarzuty)


def test_teryt_brak_rejestru_to_uwaga(tmp_path):
    baza = _baza_teryt(tmp_path / "b.db", ["0198379"])
    zarzuty, uwaga = bramka_bazy.zarzuty_teryt(
        baza, simc=tmp_path / "brak.csv", terc=tmp_path / "brak.csv")
    assert zarzuty == [] and uwaga and "niewpięty" in uwaga


# ── pkt 61: warta jednostek systemd (atrapa systemctl cat) ─────────────────

def test_systemd_zgodna():
    pliki = list(bramka_bazy.KATALOG_SYSTEMD.glob("*.service")) \
        + list(bramka_bazy.KATALOG_SYSTEMD.glob("*.timer"))
    tresci = {p.name: p.read_text(encoding="utf-8") for p in pliki}
    zarzuty, _ = bramka_bazy.zarzuty_jednostek_systemd(cat=lambda n: tresci.get(n))
    assert zarzuty == []


def test_systemd_rozjazd():
    zarzuty, _ = bramka_bazy.zarzuty_jednostek_systemd(
        cat=lambda n: "[Service]\nExecStart=/co/innego\n")
    assert any("rozjechana" in z for z in zarzuty)


def test_systemd_nieobecna_to_uwaga():
    zarzuty, uwaga = bramka_bazy.zarzuty_jednostek_systemd(cat=lambda n: None)
    assert zarzuty == [] and uwaga and "nieobecne" in uwaga


def test_porownanie_jednostki_pomija_komentarze():
    a = "# /etc/…\n[Service]\nExecStart=/a\n"
    b = "[Service]\n# inny komentarz\nExecStart=/a\n"
    assert bramka_bazy.porownaj_jednostke(a, b)


# ── pkt 101: warta jednego formatu pola ────────────────────────────────────

def _baza_formaty(sciezka, telefony, nipy):
    b = sqlite3.connect(sciezka)
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nip TEXT, regon TEXT,"
              " teryt_siedziby TEXT, telefon TEXT)")
    for i, (tel, nip) in enumerate(zip(telefony, nipy, strict=True), 1):
        b.execute("INSERT INTO karty (id, nip, telefon) VALUES (?,?,?)", (i, nip, tel))
    b.commit()
    return b


def test_formaty_wychwytuja_bledny_telefon_i_nip(tmp_path):
    baza = _baza_formaty(tmp_path / "b.db",
                         ["+48 22 270 70 69", "22 999 99 99"],
                         ["5213199092", "521-319-90-92"])
    zarzuty = " ".join(bramka_bazy.zarzuty_formatow(baza))
    assert "telefon" in zarzuty and "nip" in zarzuty


def test_formaty_telefon_wielokrotny_ok(tmp_path):
    baza = _baza_formaty(tmp_path / "b.db",
                         ["+48 22 270 70 69; +48 660 558 097"], ["5213199092"])
    assert bramka_bazy.zarzuty_formatow(baza) == []


# ── pkt 4: automatyka zależna — decyzja o poleceniu testów ──────────────────

def test_polecenie_testow_obecne():
    polecenie, srodowisko, etykieta = bramka_bazy.polecenie_testow(True)
    assert polecenie == [bramka_bazy.PYTEST] and etykieta == "obecne" and srodowisko == {}


def test_polecenie_testow_odtworzone():
    polecenie, srodowisko, etykieta = bramka_bazy.polecenie_testow(False)
    assert "run" in polecenie and "--frozen" in polecenie and etykieta == "odtworzone"
    assert srodowisko["UV_CACHE_DIR"].startswith("/danaco/programy")
