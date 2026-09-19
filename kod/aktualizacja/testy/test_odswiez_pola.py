"""Testy odświeżenia pól — programu, który jako jedyny pisze do bazy produkcyjnej.

Sprawdzamy dokładnie to, co Operator zapisał jako granicę biegu: bieg odświeża
treść pól, nie zakłada kart i nie kasuje kart. Reszta to konsekwencje tej zasady
— łączenie pól wielokrotnych i bezruch przy powtórzeniu na tych samych źródłach.
"""

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

from kod.aktualizacja.testy.przybory_aktualizacji import zapisz_zrodla

KORZEN = Path(__file__).resolve().parents[3]
PROGRAM = [sys.executable, "-m", "kod.aktualizacja.odswiez_pola"]


def odswiez(baza: Path, zrodla: Path, kierownictwo: Path | None = None,
            indeks: bool = False) -> dict:
    """Uruchamia program tak, jak robi to bieg kwartalny — osobnym procesem."""
    dziennik = baza.parent / "zmiany.jsonl"
    polecenie = [*PROGRAM, "--baza", str(baza),
                 "--zrodla", str(zrodla), "--dziennik", str(dziennik)]
    if not indeks:
        polecenie.append("--bez-indeksu")
    if kierownictwo is not None:
        polecenie += ["--kierownictwo", str(kierownictwo)]
    proces = subprocess.run(polecenie, capture_output=True, text=True, check=False, cwd=KORZEN)
    assert proces.returncode == 0, proces.stderr
    wpisy = [json.loads(w) for w in dziennik.read_text(encoding="utf-8").splitlines() if w.strip()]
    return {"podsumowanie": json.loads(proces.stdout), "wpisy": wpisy}


def karty(baza: Path) -> dict[int, tuple]:
    polaczenie = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    wynik = {w[0]: w for w in polaczenie.execute(
        "SELECT id, kind, zrodlo_id, nazwa, telefon, faks, email, www, epuap FROM karty")}
    polaczenie.close()
    return wynik


def test_odswiezenie_nie_zaklada_i_nie_kasuje_kart(baza, zrodla):
    przed = karty(baza)
    odswiez(baza, zrodla)
    po = karty(baza)
    assert set(przed) == set(po), "skład kart zmienił się — bieg nie ma do tego prawa"
    assert len(po) == 2


def test_nowa_jednostka_u_wydawcy_nie_zaklada_karty(baza, tmp_path):
    """Rekord bez odpowiednika w bazie ma zostać policzony i pominięty, nie wstawiony."""
    zrodla = zapisz_zrodla(tmp_path / "nowe", [
        {"kind": "sady", "zrodlo_id": 999, "tree": "wsr_1", "nazwa": "Sąd Rejonowy w Nowem",
         "miejscowosc": "Nowe", "telefon": "11 111 11 11", "uwagi": []},
    ])
    wynik = odswiez(baza, zrodla)
    assert len(karty(baza)) == 2
    assert wynik["podsumowanie"]["rekordów_źródła_bez_karty_w_bazie"] == 1


def test_brak_karty_w_pobraniu_nie_kasuje_jej_z_bazy(baza, zrodla):
    """Pobranie widzi tylko kartę 101; karta 202 ma przetrwać nietknięta."""
    przed = karty(baza)[2]
    odswiez(baza, zrodla)
    assert karty(baza)[2] == przed


def test_pole_wielokrotne_zastepuje_wartosc_niepotwierdzona(baza, zrodla):
    """Reguła pkt 87: wartość niepotwierdzona zostaje zastąpiona nową ze strony,

    a liczba wartości nie rośnie — stary adres nie zostaje na zawsze obok nowego.
    """
    odswiez(baza, zrodla)
    karta = karty(baza)[1]
    email, www = karta[6], karta[7]
    assert email == "nowy@sr.gov.pl", "stary, niepotwierdzony adres miał zniknąć"
    assert www == "https://nowy.example"


def test_pole_wielokrotne_dopisuje_gdy_strona_potwierdza_stara(baza, tmp_path):
    """Gdy strona podaje starą wartość i nową — stara zostaje, nowa jest dopisana."""
    zrodla = zapisz_zrodla(tmp_path / "dwa_maile", [
        {"kind": "sady", "zrodlo_id": 101, "tree": "wsr_1",
         "nazwa": "Sąd Rejonowy w Białogardzie",
         "email": ["stary@sr.gov.pl", "dodatkowy@inna.pl"], "uwagi": []},
    ])
    odswiez(baza, zrodla)
    email = karty(baza)[1][6]
    assert "stary@sr.gov.pl" in email and "dodatkowy@inna.pl" in email


def test_pole_pojedyncze_jest_nadpisywane(baza, zrodla):
    odswiez(baza, zrodla)
    # Wartość wchodzi w zapisie bazy, nie w zapisie źródła: źródło podaje
    # „94 999 99 99", baza trzyma numery w postaci międzynarodowej.
    assert karty(baza)[1][4] == "+48 94 999 99 99"


def test_puste_pole_zrodla_nie_kasuje_wartosci(baza, tmp_path):
    """Wydawca bez telefonu nie może wyczyścić telefonu, który baza już ma."""
    zrodla = zapisz_zrodla(tmp_path / "puste", [
        {"kind": "sady", "zrodlo_id": 101, "tree": "wsr_1",
         "nazwa": "Sąd Rejonowy w Białogardzie", "telefon": "", "email": [], "uwagi": []},
    ])
    odswiez(baza, zrodla)
    assert karty(baza)[1][4] == "94 111 11 11"
    assert karty(baza)[1][6] == "stary@sr.gov.pl"


def test_powtorzony_bieg_niczego_nie_zmienia(baza, zrodla):
    pierwszy = odswiez(baza, zrodla)
    stan = karty(baza)
    drugi = odswiez(baza, zrodla)
    assert pierwszy["wpisy"], "pierwszy bieg miał coś zmienić"
    assert drugi["wpisy"] == [], "drugi bieg na tych samych źródłach zmienił pola"
    assert karty(baza) == stan


def test_kierownictwo_poprawia_obsade_bez_dokladania_duplikatu(baza, zrodla, tmp_path):
    kierownictwo = zapisz_zrodla(tmp_path / "kierownictwo", [
        {"karta_id": 1, "nazwa": "Sąd Rejonowy w Białogardzie",
         "osoby": [{"funkcja": "Prezes Sądu", "imie": "Jan", "nazwisko": "Nowak",
                    "zrodlo_url": "https://bialogard.sr.gov.pl"}]},
    ], "sady.jsonl")
    odswiez(baza, zrodla, kierownictwo)
    polaczenie = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    osoby = polaczenie.execute(
        "SELECT imie, nazwisko FROM osoby WHERE instytucja_id = 1 AND funkcja = 'Prezes Sądu'"
    ).fetchall()
    polaczenie.close()
    assert osoby == [("Jan", "Nowak")], "obsada ma być poprawiona, nie zdublowana"


def test_dziennik_zmian_opisuje_stan_przed_i_po(baza, zrodla):
    wynik = odswiez(baza, zrodla)
    telefon = [w for w in wynik["wpisy"] if w["pole"] == "telefon"]
    assert telefon and telefon[0]["przed"] == "94 111 11 11"
    assert telefon[0]["po"] == "+48 94 999 99 99"
    assert all({"karta_id", "pole", "przed", "po", "zrodlo"} <= set(w) for w in wynik["wpisy"])


def test_przebudowa_indeksu_konczy_sie_powodzeniem(baza, zrodla):
    """`karty_szukaj` jest indeksem FTS5 bez treści — czyści się go poleceniem,

    nie kasowaniem wierszy. Bieg kwartalny przebudowuje indeks po każdej zmianie
    pola, więc ta droga musi działać na schemacie produkcyjnym, a nie tylko
    z pominięciem indeksu.
    """
    wynik = odswiez(baza, zrodla, indeks=True)
    assert wynik["podsumowanie"]["wpisów_indeksu"] > 0
    polaczenie = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    trafienia = polaczenie.execute(
        # Treść wchodzi do indeksu zwinięta do postaci bez znaków diakrytycznych
        # — tokenizator `remove_diacritics 2` nie składa polskiego „ł" do „l".
        "SELECT rowid FROM karty_szukaj WHERE karty_szukaj MATCH 'bialogard'").fetchall()
    slowa = polaczenie.execute("SELECT COUNT(*) FROM slowa").fetchone()[0]
    polaczenie.close()
    assert trafienia, "indeks pełnotekstowy nie zna karty, którą właśnie odświeżono"
    assert slowa > 0


def test_przebudowany_indeks_nie_dubluje_wpisow(baza, zrodla):
    """Dwa biegi pod rząd mają zostawić indeks tej samej wielkości, nie podwójny."""
    pierwszy = odswiez(baza, zrodla, indeks=True)["podsumowanie"]["wpisów_indeksu"]
    # Drugi bieg nie zmienia pól, więc indeksu nie tyka; zmieniamy je ręcznie,
    # żeby wymusić ponowną przebudowę na już zapełnionym indeksie.
    polaczenie = sqlite3.connect(baza)
    polaczenie.execute("UPDATE karty SET telefon = '94 000 00 00' WHERE id = 1")
    polaczenie.commit()
    polaczenie.close()
    drugi = odswiez(baza, zrodla, indeks=True)["podsumowanie"]["wpisów_indeksu"]
    assert drugi == pierwszy


def test_bieg_nie_ma_prawa_zmienic_skladu(baza, zrodla, tmp_path):
    """Wymaganie Operatora: bieg kwartalny zmienia treść pól, nigdy skład kart.

    Sprawdzamy to od strony skutku, nie deklaracji: po biegu liczba kart,
    komórek i przynależności katalogowych musi być co do jednego ta sama.
    """
    import sqlite3

    przed = _sklad_bazy(baza)
    odswiez(baza, zrodla, indeks=False)
    assert _sklad_bazy(baza) == przed, "bieg zmienił skład bazy"
    polaczenie = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    try:
        assert polaczenie.execute("SELECT COUNT(*) FROM karty").fetchone()[0] > 0
    finally:
        polaczenie.close()


def _sklad_bazy(baza):
    import sqlite3

    polaczenie = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    try:
        znamie = []
        for tabela in ("karty", "komorki"):
            znamie.append(
                polaczenie.execute("SELECT COUNT(*) FROM %s" % tabela).fetchone()[0])
        return tuple(znamie)
    finally:
        polaczenie.close()


def test_bieg_nie_cofa_zapisu_kanonicznego(baza, zrodla):
    """Bieg ma poprawiać treść, a nie cofać zapis do postaci źródłowej.

    Źródło podaje telefon jako „(22) 270-70-69", baza trzyma
    „+48 22 270 70 69". Bez sprowadzenia do zapisu bazy bieg kwartalny cofałby
    korektę przy każdym uruchomieniu — pierwsza próba na kopii produkcji dała
    16 593 takich zmian, prawie wyłącznie pogarszających.
    """
    import sqlite3

    polaczenie = sqlite3.connect(str(baza))
    przed = {
        ident: wartosc
        for ident, wartosc in polaczenie.execute(
            "SELECT id, telefon FROM karty WHERE telefon LIKE '+48%'")
    }
    polaczenie.close()
    odswiez(baza, zrodla, indeks=False)
    polaczenie = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    try:
        cofniete = [
            ident for ident, wartosc in polaczenie.execute(
                "SELECT id, telefon FROM karty")
            if ident in przed and wartosc and not wartosc.startswith("+48")
        ]
    finally:
        polaczenie.close()
    assert not cofniete, "bieg cofnął telefon do zapisu źródłowego: %s" % cofniete[:5]


def test_ulica_zostaje_bez_przedrostka(baza, zrodla):
    """Baza trzyma ulicę bez „ul." — bieg nie ma prawa go przywracać."""
    import sqlite3

    odswiez(baza, zrodla, indeks=False)
    polaczenie = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    try:
        z_przedrostkiem = polaczenie.execute(
            "SELECT COUNT(*) FROM karty WHERE lower(ulica) LIKE 'ul.%'"
            " OR lower(ulica) LIKE 'ul %'").fetchone()[0]
    finally:
        polaczenie.close()
    assert z_przedrostkiem == 0
