"""Bramka bazy kandydującej — sprawność, poprawność wpięcia, wyświetlanie, wyszukiwanie i warty.

Uruchamiana na pliku z przedsionka, zanim ten wejdzie na produkcję. Nie dotyka
bazy bieżącej i niczego nie zapisuje poza własnym wynikiem.

Dwa tryby (`--tryb`):

* **bieg** — kandydat z biegu kwartalnego. Wolno w nim zmienić wyłącznie dane
  kontaktowe, adresowe i identyfikacyjne (także NIP i REGON) instytucji i wydziałów
  oraz osoby funkcyjne. Zmiana nazw, struktury (dołożenie albo ubytek instytucji
  lub wydziału) i warstw prawnych jest zarzutem. Żadna tabela nie traci wiersza,
  żadne pole nie przechodzi z wartości w pustkę.
* **wydanie** — ręczne wydanie korekt. Zmiana składu jest dozwolona; bramka
  wypisuje zmiany tabela po tabeli z liczbą wierszy, a próg spadku ustępuje przy
  jawnej zgodzie `--zmiana-skladu`, do sufitu bezwzględnego.

Werdykt: `zielony` (wolno wydać), `czerwony` (wada — nie wydawać),
`bez zmian` (kandydat nie różni się od bieżącej — nie ma czego wydawać).

    python3 bramka_bazy.py --kandydat produkcja/przedsionek/instytucje.db \
                           --biezaca produkcja/biezaca/instytucje.db --tryb wydanie
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import contextlib
import csv
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]

# Obiekty, o które pyta `api_instytucje.py` i `instytucje_db.py`. Baza bez
# któregokolwiek z nich nie da się podmienić pod działającą usługą.
WYMAGANE = (
    "jednostki", "wydzialy", "osoby_funkcyjne", "wlasciwosc_miejscowa",
    "komornicy_dodatkowe", "izby_komornicze", "zakres_spraw_jednostki",
    "slownik_wlasciwosci_rzeczowej", "biegi_aktualizacji",
    "urzedy", "urzedy_wlasciwosc_miejscowa", "urzedy_rachunki", "szukaj",
    # Warstwa scalona — na niej stoi wyszukiwarka; bez tych tabel baza jest okrojona.
    "katalog", "karty", "karty_katalog", "komorki", "osoby", "wlasciwosc",
    "rachunki", "powiazania", "slowa", "slowa_pelne", "karty_szukaj",
    "skroty", "metryka",
    "v_komornicy", "v_wydzialy_pelne",
)

# Tabele, których sama liczebność rozstrzyga o tym, czy bieg coś zmienił.
# Bez nich wydanie dokładające 111 skrótów albo warstwę prawną czytało się jako
# „bez zmian" i wejście na produkcję odmawiało podmiany — wytwór był poprawny,
# a produkcja zostawała stara.
TABELE_TRESCI = (
    "skroty", "przedrostki_nazw", "sciezki_odwolawcze", "podstawy_prawne",
    "terminy_zaskarzenia", "opisy_rodzajow",
)

# Cztery tabele warstwy prawnej spoza `WYMAGANE`. Dotąd żaden próg spadku ich
# nie obejmował — bieg mógł je opróżnić bez zarzutu (pkt 2). Opisy rodzajów
# odpadają wraz ze słownikiem asystenta (pkt 42), więc nie ma ich tu.
TABELE_WARSTWY_PRAWNEJ = (
    "sciezki_odwolawcze", "przedrostki_nazw", "podstawy_prawne", "terminy_zaskarzenia",
)

# Ubytek liczby rekordów, powyżej którego bieg uznajemy za pogorszenie. Próg niższy
# niż w biegu miesięcznym (0,20): przy 22 tysiącach instytucji dwadzieścia procent
# to ponad cztery tysiące zniknięć bez alarmu.
PROG_SPADKU = 0.02

# Sufit bezwzględny. `--zmiana-skladu` znosi próg 2 %, bo wydanie korekt
# scalających dublety musi zmniejszyć liczby. Poniżej tego progu mówimy o urwanym
# potoku, nie o korekcie, i żadna flaga nie ma prawa tego przepuścić.
PROG_SPADKU_BEZWZGLEDNY = 0.10

# Sufit czasu jednego zapytania wyszukiwarki. Usługa odpowiada klientom na żywo,
# więc kandydat wolniejszy od tego progu jest wadliwy, choćby dane miał dobre.
SUFIT_ZAPYTANIA_S = 1.5

# Podłogi liczności — wartości brane z rzędu wielkości po korektach, obniżone
# o jedną piątą. Podłoga opisuje stan bieżący i jest ostatnią wartą — nie milknie
# nigdy, inaczej kandydat pozbawiony dziewięciu dziesiątych kart przechodzi na
# zielono. Warstwa prawna (pkt 2): dotąd broniona tylko przy porównaniu z bazą
# bieżącą; podłoga trzyma wartę także wtedy, gdy bieżącej nie ma.
PODLOGI = {
    "karty": 19000,
    "slowa": 360000,
    "sciezki_odwolawcze": 60000,
    "przedrostki_nazw": 58000,
    "podstawy_prawne": 950,
    "terminy_zaskarzenia": 10,
}

# Zapytania przepuszczane przez `silnik.szukaj()`. Stary indeks `szukaj` obsługuje
# warstwę zastaną; wyszukiwarka na 8773 czyta warstwę scaloną własnym silnikiem
# i to jego trzeba sprawdzić, bo to on odpowiada klientom.
PROBY_SILNIKA = ("bialogard", "sąd rejonowy wrocław", "prokuratura")

# Progi miernika trafności. Regresja rankingu — zmiana wagi pola, mnożnika, progu
# pospolitości — przechodziła na zielono, bo bramka sprawdzała tylko, czy zapytanie
# coś zwraca. Progi są niższe od wartości zmierzonych o zapas na jedno zapytanie.
PROG_MRR = 0.92
PROG_P5 = 0.94
KONTROLA_TRAFNOSCI = KORZEN / "kod" / "szukaj" / "kontrola_trafnosci.py"
ODNIESIENIE_TRAFNOSCI = KORZEN / "kod" / "szukaj" / "odniesienie-trafnosci.json"
ODSWIEZ_LICZBY = KORZEN / "kod" / "dokumentacja" / "odswiez_liczby.py"


def polacz(sciezka: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{sciezka}?mode=ro", uri=True)


def obiekty(pol: sqlite3.Connection) -> set[str]:
    return {r[0] for r in pol.execute(
        "select name from sqlite_master where type in ('table','view')")}


def licz(pol: sqlite3.Connection, tabela: str) -> int:
    try:
        return int(pol.execute(f'select count(*) from "{tabela}"').fetchone()[0])
    except sqlite3.Error:
        return -1


def kolumny(pol: sqlite3.Connection, tabela: str) -> list[str]:
    try:
        return [w[1] for w in pol.execute(f"PRAGMA table_info({tabela})")]
    except sqlite3.DatabaseError:
        return []


def sprawnosc(pol: sqlite3.Connection) -> list[str]:
    zarzuty = []
    maja = obiekty(pol)
    brak = [o for o in WYMAGANE if o not in maja]
    if brak:
        zarzuty.append(f"brak obiektów wymaganych przez usługę: {', '.join(brak)}")
    try:
        wynik = pol.execute("pragma integrity_check").fetchone()[0]
        if wynik != "ok":
            zarzuty.append(f"integrity_check: {wynik}")
    except sqlite3.Error as blad:
        zarzuty.append(f"integrity_check nie przeszedł: {blad}")
    return zarzuty


def wpiecie(pol: sqlite3.Connection) -> list[str]:
    zarzuty = []
    sieroty = pol.execute("""
        select (select count(*) from wydzialy w
                 where not exists (select 1 from jednostki j where j.id = w.jednostka_id))
             + (select count(*) from osoby_funkcyjne o
                 where coalesce(o.tabela, 'jednostki') = 'jednostki'
                   and not exists (select 1 from jednostki j where j.id = o.jednostka_id))
    """).fetchone()[0]
    if sieroty:
        zarzuty.append(f"wydziały albo osoby bez jednostki: {sieroty}")
    bez_zrodla = pol.execute("""
        select count(*) from jednostki
         where coalesce(zrodlo_url, '') = '' or coalesce(pobrano, '') = ''
    """).fetchone()[0]
    if bez_zrodla:
        zarzuty.append(f"jednostki bez źródła albo daty pobrania: {bez_zrodla}")
    urzedy_bez_zrodla = pol.execute("""
        select count(*) from urzedy
         where coalesce(zrodlo_url, '') = '' or coalesce(pobrano, '') = ''
    """).fetchone()[0]
    if urzedy_bez_zrodla:
        zarzuty.append(f"urzędy bez źródła albo daty pobrania: {urzedy_bez_zrodla}")
    zarzuty += zarzuty_odsylaczy(pol)
    return zarzuty


# Relacja → (tablica, kolumna wskazująca kartę). Każda kolumna, którą warstwa
# scalona wskazuje kartę, musi tu stać: to jedyne miejsce, w którym zerwany
# odsyłacz jest widziany przed wejściem na produkcję.
ODSYLACZE_DO_KART = (
    ("karty_katalog", "karta_id"),
    ("komorki", "instytucja_id"),
    ("osoby", "instytucja_id"),
    ("wlasciwosc", "instytucja_id"),
    ("rachunki", "instytucja_id"),
    ("powiazania", "instytucja_id"),
    ("powiazania", "cel_id"),
    ("sciezki_odwolawcze", "instytucja_id"),
    ("sciezki_odwolawcze", "organ_id"),
    ("podstawy_prawne", "instytucja_id"),
    ("przedrostki_nazw", "instytucja_id"),
    ("karty", "jednostka_nadrzedna_id"),
    ("komorki", "jednostka_odwolawcza_id"),
)


def zarzuty_odsylaczy(pol: sqlite3.Connection) -> list[str]:
    """Wiersze wskazujące kartę, której nie ma — w każdej relacji warstwy.

    Kolumna dopuszczająca NULL-a znaczy „bez wskazania" i nie jest zerwaniem;
    zerwaniem jest wartość wskazująca kartę, która nie istnieje.
    """
    zarzuty = []
    for tablica, kolumna in ODSYLACZE_DO_KART:
        with contextlib.suppress(sqlite3.DatabaseError):
            sieroty = pol.execute(
                "SELECT COUNT(*) FROM %s AS x WHERE x.%s IS NOT NULL"
                "   AND NOT EXISTS (SELECT 1 FROM karty k WHERE k.id = x.%s)"
                % (tablica, kolumna, kolumna)).fetchone()[0]
            if sieroty:
                zarzuty.append(
                    "%s.%s: %d wskazań na nieistniejącą kartę"
                    % (tablica, kolumna, sieroty))
    return zarzuty


def wyswietlanie(pol: sqlite3.Connection) -> tuple[list[str], dict]:
    """Zapytania odpowiadające trasom API. Każde ma wrócić z wynikiem i w czasie."""
    zarzuty, czasy = [], {}
    proby = {
        "szukaj-nazwa": ("select id, nazwa from jednostki where nazwa like '%Białogard%' limit 5", 1),
        "jednostka-karta": ("""select j.id, j.nazwa, count(w.id) from jednostki j
                               left join wydzialy w on w.jednostka_id = j.id
                              where j.rodzaj = 'sad' group by j.id limit 5""", 1),
        "komornicy": ("select jednostka_id, imie_nazwisko from v_komornicy limit 5", 1),
        "wlasciwosc": ("""select jednostka_id, nazwa_obszaru from wlasciwosc_miejscowa
                           where nazwa_norm = 'bialogard' limit 5""", 1),
        "wydzialy": ("select wydzial_id, wydzial from v_wydzialy_pelne limit 5", 1),
        "urzedy-szukaj": ("""select u.id, u.nazwa from urzedy u
                              where u.id in (select id from szukaj
                                              where szukaj match '"skarbowy"*' and tabela = 'urzedy')
                              limit 5""", 1),
        "urzad-karta": ("""select u.id, count(w.urzad_id) from urzedy u
                            left join urzedy_wlasciwosc_miejscowa w on w.urzad_id = u.id
                           where u.rodzaj = 'urzad_skarbowy' group by u.id limit 5""", 1),
        "wlasciwosc-urzedow": ("""select u.id, u.rodzaj from urzedy_wlasciwosc_miejscowa w
                                   join urzedy u on u.id = w.urzad_id
                                  where w.nazwa_norm = 'bialogard' limit 5""", 1),
    }
    for nazwa, (sql, minimum) in proby.items():
        start = time.time()
        try:
            wiersze = pol.execute(sql).fetchall()
        except sqlite3.Error as blad:
            zarzuty.append(f"{nazwa}: zapytanie się nie wykonało ({blad})")
            continue
        czasy[nazwa] = round(time.time() - start, 3)
        if len(wiersze) < minimum:
            zarzuty.append(f"{nazwa}: zero wyników, a oczekiwano co najmniej {minimum}")
        if czasy[nazwa] > SUFIT_ZAPYTANIA_S:
            zarzuty.append(f"{nazwa}: {czasy[nazwa]} s, sufit {SUFIT_ZAPYTANIA_S} s")

    if "szukaj" in obiekty(pol):
        start = time.time()
        try:
            ile = len(pol.execute(
                "select rodzaj from szukaj where szukaj match 'bialogard' limit 5"
            ).fetchall())
            czasy["pelnotekstowe"] = round(time.time() - start, 3)
            if not ile:
                zarzuty.append("indeks pełnotekstowy: zero wyników na „bialogard”")
        except sqlite3.Error as blad:
            zarzuty.append(f"indeks pełnotekstowy nie odpowiada: {blad}")
    return zarzuty, czasy


def wyszukiwarka(kandydat: Path) -> tuple[list[str], dict]:
    """Kontrola przez `silnik.szukaj()` — tą samą drogą, którą idzie usługa 8773."""
    zarzuty, czasy = [], {}
    sys.path.insert(0, str(KORZEN / "kod" / "szukaj"))
    try:
        import silnik
    except ImportError as blad:
        return [f"silnik wyszukiwarki nie daje się wczytać: {blad}"], czasy
    try:
        polaczenie = silnik.polacz(kandydat)
    except sqlite3.Error as blad:
        return [f"silnik nie otworzył kandydata: {blad}"], czasy
    for zapytanie in PROBY_SILNIKA:
        start = time.time()
        try:
            ile, wiersze, _ = silnik.szukaj(polaczenie, zapytanie, limit=5)
        except (sqlite3.Error, KeyError, TypeError, ValueError) as blad:
            zarzuty.append(f"silnik.szukaj('{zapytanie}'): {blad}")
            continue
        czasy[f"silnik:{zapytanie}"] = round(time.time() - start, 3)
        if not ile or not wiersze:
            zarzuty.append(f"silnik.szukaj('{zapytanie}'): zero wyników")
        if czasy[f"silnik:{zapytanie}"] > SUFIT_ZAPYTANIA_S:
            zarzuty.append(
                f"silnik.szukaj('{zapytanie}'): {czasy[f'silnik:{zapytanie}']} s,"
                f" sufit {SUFIT_ZAPYTANIA_S} s")
    try:
        _, wiersze, _ = silnik.szukaj(polaczenie, PROBY_SILNIKA[0], limit=1)
        if wiersze and silnik.karta(polaczenie, wiersze[0]["id"]) is None:
            zarzuty.append("silnik.karta: pierwsze trafienie nie ma karty")
    except (sqlite3.Error, KeyError, TypeError, ValueError) as blad:
        zarzuty.append(f"silnik.karta: {blad}")
    polaczenie.close()
    return zarzuty, czasy


# Odcisk warstwy prawnej. Bramka mierzyła dotąd objętość i strukturę, nigdy
# treść: próba sabotażu podmieniła organ odwoławczy w 11 835 wierszach i wpisała
# zmyśloną podstawę „art. 999 k.p.a.", a werdykt wyszedł zielony.
PODSTAWY_DOPUSZCZALNE = frozenset({
    "—",
    "art. 3 § 2 pkt 1 i art. 13 § 2 p.p.s.a.",
    "art. 173 § 1 p.p.s.a.",
    "art. 11 ust. 2 ustawy — Prawo o aktach stanu cywilnego",
    "art. 12 ust. 2 pkt 1 ustawy o Państwowej Inspekcji Sanitarnej",
    "art. 12 ust. 2 pkt 2 ustawy o Państwowej Inspekcji Sanitarnej",
    "art. 13 § 1 pkt 2 lit. a Ordynacji podatkowej",
    "art. 13 § 1 pkt 2 lit. c Ordynacji podatkowej",
    "art. 13 § 1 pkt 3 Ordynacji podatkowej",
    "art. 24 § 2 k.p.k.",
    "art. 26 k.p.k.",
    "art. 31 pkt 2 ustawy o rynku pracy i służbach zatrudnienia",
    "art. 367 § 2 k.p.c.",
    "art. 398[1] § 1 k.p.c.",
    "art. 519 k.p.k.",
    "art. 654 § 3 k.p.k.",
    "art. 655 § 1 pkt 1 k.p.k.",
    "art. 767 § 1 k.p.c.",
    "art. 83 ust. 2 ustawy o systemie ubezpieczeń społecznych",
    "art. 36 ust. 3 ustawy o ubezpieczeniu społecznym rolników",
    "art. 6a ust. 1 ustawy o rehabilitacji zawodowej i społecznej",
    "art. 6b(3) ust. 1 ustawy o rehabilitacji zawodowej i społecznej",
    "art. 17 § 1 pkt 1 k.p.a. w związku z ustawą o drogach publicznych",
    "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 1 ustawy o Inspekcji Weterynaryjnej",
    "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 2 ustawy o Inspekcji Weterynaryjnej",
    "art. 127 § 2 k.p.a. w związku z art. 11a ust. 1 ustawy o Państwowej Straży Pożarnej",
    "art. 127 § 2 k.p.a. w związku z art. 6 ust. 1 ustawy o Policji",
    "art. 127 § 2 k.p.a. w związku z art. 35 ust. 2 ustawy o lasach",
    "art. 127 § 2 k.p.a. w związku z art. 78 ust. 1 ustawy o ochronie roślin przed agrofagami",
    "art. 99 k.p.w.",
    "art. 14 ust. 6 Prawa wodnego",
    "art. 302 § 3 k.p.k.",
    "art. 306 § 1 k.p.k.",
    "art. 11 ust. 1 ustawy o Agencji Restrukturyzacji i Modernizacji Rolnictwa",
    "art. 7 § 1 i 2 k.k.w.",
    "art. 221 Ordynacji podatkowej",
    "art. 767(4) § 1 k.p.c.",
    "art. 83 § 1 ustawy — Prawo o notariacie",
    "art. 82 ust. 3 Prawa budowlanego",
    "art. 83 ust. 2 Prawa budowlanego",
})
# Podstawy złożone („w zw. z") sprawdzamy po członie wiodącym, bo ich brzmienie
# bywa dopisywane przy kolejnych rodzajach organów.
PRZEDROSTKI_DOPUSZCZALNE = (
    "art. 17 pkt 1 k.p.a.",
    "art. 17 pkt 3 k.p.a.",
    "art. 767 § 1 k.p.c.",
    "art. 83 ust. 2 ustawy o systemie ubezpieczeń społecznych",
    "art. 36 ust. 3 ustawy o ubezpieczeniu społecznym rolników",
    "art. 6a ust. 1 ustawy o rehabilitacji zawodowej i społecznej",
    "art. 6b(3) ust. 1 ustawy o rehabilitacji zawodowej i społecznej",
    "art. 17 § 1 pkt 1 k.p.a. w związku z ustawą o drogach publicznych",
    "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 1 ustawy o Inspekcji Weterynaryjnej",
    "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 2 ustawy o Inspekcji Weterynaryjnej",
    "art. 127 § 2 k.p.a. w związku z art. 11a ust. 1 ustawy o Państwowej Straży Pożarnej",
    "art. 127 § 2 k.p.a. w związku z art. 6 ust. 1 ustawy o Policji",
    "art. 127 § 2 k.p.a. w związku z art. 35 ust. 2 ustawy o lasach",
    "art. 127 § 2 k.p.a. w związku z art. 78 ust. 1 ustawy o ochronie roślin przed agrofagami",
    "art. 99 k.p.w.",
    "art. 14 ust. 6 Prawa wodnego",
    "art. 302 § 3 k.p.k.",
    "art. 306 § 1 k.p.k.",
    "art. 11 ust. 1 ustawy o Agencji Restrukturyzacji i Modernizacji Rolnictwa",
    "art. 7 § 1 i 2 k.k.w.",
    "art. 221 Ordynacji podatkowej",
    "art. 767(4) § 1 k.p.c.",
    "art. 83 § 1 ustawy — Prawo o notariacie",
    "art. 82 ust. 3 Prawa budowlanego",
    "art. 110 ust. 7 ustawy o pomocy społecznej",
    "art. 110 ust. 8a ustawy o pomocy społecznej",
    "art. 112 ust. 5 ustawy o pomocy społecznej",
)


def zarzuty_warstwy_prawnej(polaczenie) -> list[str]:
    """Czy ścieżki odwoławcze i podstawy prawne niosą to, co powinny.

    Brak tabeli `sciezki_odwolawcze` nie jest już cichym „nic do sprawdzenia"
    (pkt 5): baza wydawana bez warstwy odwoławczej to wada, nie stan neutralny.
    """
    zarzuty = []
    try:
        podstawy = [
            w[0] for w in polaczenie.execute(
                "SELECT DISTINCT podstawa_prawna FROM sciezki_odwolawcze")
        ]
    except sqlite3.DatabaseError as blad:
        return ["warstwa odwoławcza nieczytelna (brak tabeli sciezki_odwolawcze?): %s" % blad]

    obce = [
        p for p in podstawy
        if p not in PODSTAWY_DOPUSZCZALNE
        and not any(p.startswith(przedrostek) for przedrostek in PRZEDROSTKI_DOPUSZCZALNE)
    ]
    if obce:
        zarzuty.append(
            "podstawy prawne spoza wykazu dopuszczalnych (%d): %s"
            % (len(obce), "; ".join(sorted(obce)[:3])))

    powtorzone = polaczenie.execute(
        "SELECT COUNT(*) FROM (SELECT 1 FROM sciezki_odwolawcze"
        " GROUP BY instytucja_id, wariant, krok, tryb HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    if powtorzone:
        zarzuty.append("kroki ścieżki odwoławczej powielone: %d" % powtorzone)

    wiszace = polaczenie.execute(
        "SELECT COUNT(*) FROM sciezki_odwolawcze s WHERE NOT EXISTS"
        " (SELECT 1 FROM karty k WHERE k.id = s.instytucja_id)").fetchone()[0]
    if wiszace:
        zarzuty.append("ścieżki wskazujące nieistniejącą kartę: %d" % wiszace)

    with contextlib.suppress(sqlite3.DatabaseError):
        akty = polaczenie.execute(
            "SELECT COUNT(*) FROM podstawy_prawne WHERE eli NOT LIKE 'DU/%'").fetchone()[0]
        if akty:
            zarzuty.append("powiązania z aktem o nieznanym kształcie ELI: %d" % akty)
    return zarzuty


def zarzuty_trafnosci(kandydat: Path) -> list[str]:
    """Miernik trafności jako warta bramki, nie jako narzędzie pomocnicze."""
    if not KONTROLA_TRAFNOSCI.exists():
        return ["brak miernika trafności: %s" % KONTROLA_TRAFNOSCI]
    polecenie = [sys.executable, str(KONTROLA_TRAFNOSCI), "--baza", str(kandydat),
                 "--prog-mrr", str(PROG_MRR), "--prog-p5", str(PROG_P5)]
    if ODNIESIENIE_TRAFNOSCI.exists():
        polecenie += ["--odniesienie", str(ODNIESIENIE_TRAFNOSCI)]
    proces = subprocess.run(polecenie, capture_output=True, text=True, check=False)
    if proces.returncode == 0:
        return []
    ogon = (proces.stdout + proces.stderr).strip().splitlines()
    return ["miernik trafności poniżej progu (MRR %.0f %%, P@5 %.0f %%): %s"
            % (PROG_MRR * 100, PROG_P5 * 100, " | ".join(ogon[-3:]) or "brak wyjaśnienia")]


# Automatyka zależna testów (pkt 4). Gotowy interpreter środowiska narzędziowego
# stoi tu; przy jego braku bramka odtwarza środowisko z wersji zamrożonej w
# `uv.lock` przez `uv run --frozen`. Werdykt czerwony wolno podnieść dopiero
# wtedy, gdy zawiedzie sama instalacja — brak narzędzia nie jest zarzutem.
PYTEST = "/danaco/programy/srodowiska/narzedzia/bin/pytest"
UV = shutil.which("uv") or "/danaco/programy/bin/uv"
# Środowisko i pamięć podręczna uv pod /danaco/programy, żeby odtworzenie działało
# bez sieci i nie sięgało dysku systemowego (START.md).
SRODOWISKO_UV = {
    "UV_PYTHON_INSTALL_DIR": "/danaco/programy/uv/python",
    "UV_CACHE_DIR": "/danaco/programy/uv/cache",
    "UV_PROJECT_ENVIRONMENT": "/danaco/programy/srodowiska/bramka-testy",
}
KATALOGI_TESTOW = ("kod", "produkcja")
# „N passed" z ogona podsumowania pytest — ile testów przebiegło.
RE_PRZEBIEGLO = re.compile(r"(\d+)\s+passed")


def polecenie_testow(pytest_istnieje: bool) -> tuple[list[str], dict, str]:
    """Polecenie uruchomienia testów i etykieta stanu środowiska.

    Rozdzielone od uruchomienia, żeby dało się sprawdzić decyzję testem bez
    dotykania współdzielonego środowiska narzędziowego serwera.
    """
    if pytest_istnieje:
        return [PYTEST], {}, "obecne"
    srodowisko = dict(os.environ, **SRODOWISKO_UV)
    return [UV, "run", "--frozen", "--group", "test", "pytest"], srodowisko, "odtworzone"


def wynik_testow() -> tuple[list[str], dict]:
    """Testy jednostkowe jako warta bramki, z automatyką zależną (pkt 4).

    Zwraca (zarzuty, {srodowisko, przebieglo}). Nieudana instalacja środowiska —
    zarzut. Czerwone testy — zarzut. Zielone — bez zarzutu, z liczbą przebiegłych.
    """
    katalogi = [str(KORZEN / k) for k in KATALOGI_TESTOW if (KORZEN / k).exists()]
    if not katalogi:
        return [], {"srodowisko": "brak", "przebieglo": 0}
    polecenie, srodowisko, etykieta = polecenie_testow(os.path.exists(PYTEST))
    if etykieta == "odtworzone" and not (shutil.which("uv") or Path(UV).exists()):
        return (["nie udało się odtworzyć środowiska testowego: brak uv"],
                {"srodowisko": "brak", "przebieglo": 0})
    try:
        proces = subprocess.run(
            [*polecenie, *katalogi, "-q", "--no-header"],
            capture_output=True, text=True, check=False, cwd=str(KORZEN),
            env=srodowisko or None,
        )
    except OSError as blad:
        return (["nie udało się uruchomić testów (%s): %s" % (etykieta, blad)],
                {"srodowisko": "brak", "przebieglo": 0})
    wyjscie = proces.stdout + proces.stderr
    trafienie = RE_PRZEBIEGLO.search(wyjscie)
    przebieglo = int(trafienie.group(1)) if trafienie else 0
    stan = {"srodowisko": etykieta, "przebieglo": przebieglo}
    # Kod 2 przy odtwarzaniu to najczęściej porażka `uv` (instalacja), nie test.
    if etykieta == "odtworzone" and przebieglo == 0 and proces.returncode not in (0, 1):
        ogon = wyjscie.strip().splitlines()
        return (["nie udało się odtworzyć środowiska testowego: %s"
                 % (ogon[-1] if ogon else "bez wyjaśnienia")], {"srodowisko": "brak", "przebieglo": 0})
    if proces.returncode == 0:
        return [], stan
    ogon = wyjscie.strip().splitlines()
    return ["testy jednostkowe czerwone: %s" % (ogon[-1] if ogon else "bez wyjaśnienia")], stan


def zarzuty_dokumentacji(kandydat: Path) -> list[str]:
    """Czy dokumentacja podaje liczby zgodne z bazą, którą właśnie wdrażamy.

    Brak narzędzia liczącego nie jest już cichym pominięciem (pkt 5): bramka
    powołuje się na tę kontrolę, więc jej brak to zarzut, a nie stan neutralny.
    """
    if not ODSWIEZ_LICZBY.exists():
        return ["brak narzędzia kontroli dokumentacji: %s" % ODSWIEZ_LICZBY]
    pliki = [KORZEN / "README.md", KORZEN / "dokumentacja" / "WYSZUKIWARKA.md"]
    proces = subprocess.run(
        [sys.executable, str(ODSWIEZ_LICZBY), "--baza", str(kandydat), "--na-sucho",
         *[str(p) for p in pliki if p.exists()]],
        capture_output=True, text=True, check=False,
    )
    if proces.returncode == 0:
        return []
    ogon = proces.stderr.strip().splitlines()
    return ["dokumentacja rozjechana z bazą: %s" % (ogon[-1] if ogon else "bez wyjaśnienia")]


# Zapytania, które muszą trafić w indeks pełnotekstowy. Każde niesie polską
# literę składaną do postaci uproszczonej — jeżeli indeks zapisano bez uproszczenia,
# silnik mija się z większością polskich nazw urzędowych.
FRAZY_KONTROLNE = (
    ('nazwa:"kolegium odwolawcze"', 40),
    ('nazwa:"sad okregowy"', 40),
    ("wroclaw", 20),
)


def odcisk_pelnotekstowy(polaczenie) -> int:
    """Suma trafień fraz kontrolnych — znamię zmiany treści indeksu."""
    suma = 0
    for fraza, _ in FRAZY_KONTROLNE:
        try:
            suma += polaczenie.execute(
                "SELECT COUNT(*) FROM karty_szukaj WHERE karty_szukaj MATCH ?", (fraza,)
            ).fetchone()[0]
        except sqlite3.DatabaseError:
            return -1
    return suma


def zarzuty_pelnotekstowe(polaczenie) -> list[str]:
    """Indeks pełnotekstowy musi odpowiadać na nazwy z polskimi literami."""
    zarzuty = []
    for fraza, minimum in FRAZY_KONTROLNE:
        try:
            ile = polaczenie.execute(
                "SELECT COUNT(*) FROM karty_szukaj WHERE karty_szukaj MATCH ?", (fraza,)
            ).fetchone()[0]
        except sqlite3.DatabaseError as blad:
            zarzuty.append(f"indeks pełnotekstowy nie odpowiada na {fraza}: {blad}")
            continue
        if ile < minimum:
            zarzuty.append(
                f"indeks pełnotekstowy: {fraza} → {ile} trafień, oczekiwano co najmniej {minimum}"
            )
    return zarzuty


def odcisk_katalogu(polaczenie) -> int:
    """Suma liczników rodzajów — tanie znamię zmiany niewidocznej w liczbie wierszy."""
    try:
        return polaczenie.execute("SELECT COALESCE(SUM(liczba), -1) FROM katalog").fetchone()[0]
    except sqlite3.DatabaseError:
        return -1


def rozjazd_licznikow(polaczenie) -> int:
    """Ile rodzajów katalogu podaje inną liczbę, niż wynika z przynależności.

    Zwraca -1, gdy katalog jest nieczytelny (pkt 5): to zarzut po stronie
    wywołującego, nie ciche zero, które udaje zgodność.
    """
    try:
        polaczenie.execute("SELECT 1 FROM karty_katalog LIMIT 1").fetchone()
        zrodlo = ("SELECT COUNT(*) FROM karty_katalog"
                  " WHERE karty_katalog.tree = k.tree")
    except sqlite3.DatabaseError:
        zrodlo = "SELECT COUNT(*) FROM karty WHERE karty.tree = k.tree"
    try:
        return polaczenie.execute(
            "SELECT COUNT(*) FROM katalog k WHERE k.liczba <> (%s)" % zrodlo
        ).fetchone()[0]
    except sqlite3.DatabaseError:
        return -1


def odcisk_schematu(polaczenie: sqlite3.Connection) -> str:
    """Znamię schematu z pełnej treści `sqlite_master.sql` (pkt 35).

    Liczby wierszy milczą, gdy zmieni się sam układ: zdjęcie kolumny `krs`
    czytało się jako bieg pusty. Wcześniej liczyliśmy odcisk z `PRAGMA table_info`
    i wykazu indeksów, więc warunki `CHECK`, klucze obce, wyzwalacze i definicje
    widoków zostawały poza znamieniem. Pełny `sql` obejmuje wszystko naraz.
    """
    czesci = []
    for typ, nazwa, opis in polaczenie.execute(
        "SELECT type, name, COALESCE(sql, '') FROM sqlite_master"
        " WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ):
        czesci.append(f"{typ}:{nazwa}:{' '.join(opis.split())}")
    return hashlib.sha256("\n".join(czesci).encode("utf-8")).hexdigest()[:16]


# Tabele, których treść liczy się do znamienia biegu. Karty i warstwy, które
# poprawki zmieniają wartościami, nie liczbą wierszy.
TABELE_ZNAMIENIA = ("karty", *TABELE_TRESCI)

# Znamię treści osobno dla każdej z tych tabel (pkt 3): warstwa scalona, którą
# poprawki i bieg zmieniają wartościami. Osobne odciski pozwalają wskazać, która
# tabela się zmieniła, i rozstrzygnąć, czy zmiana mieści się w zakresie biegu.
TABELE_ODCISKU = (
    "karty", "osoby", "komorki", "wlasciwosc", "rachunki", "powiazania",
    "jednostki", "urzedy", "wydzialy",
    "sciezki_odwolawcze", "przedrostki_nazw", "podstawy_prawne",
    "terminy_zaskarzenia", "opisy_rodzajow",
)


def odcisk_tabeli(polaczenie: sqlite3.Connection, tabela: str) -> str:
    """Skrót treści jednej tabeli — pusty łańcuch, gdy tabeli nie ma."""
    kol = kolumny(polaczenie, tabela)
    if not kol:
        return ""
    sklejka = " || '\x1f' || ".join("COALESCE(CAST(%s AS TEXT), '')" % k for k in kol)
    skrot = hashlib.sha256()
    try:
        for (wiersz,) in polaczenie.execute(
            "SELECT %s AS t FROM %s ORDER BY t" % (sklejka, tabela)
        ):
            skrot.update(wiersz.encode("utf-8"))
            skrot.update(b"\x1e")
    except sqlite3.DatabaseError:
        return ""
    return skrot.hexdigest()[:16]


def odciski_tabel(polaczenie: sqlite3.Connection) -> dict:
    """Znamię treści osobno dla każdej tabeli z `TABELE_ODCISKU` (pkt 3)."""
    return {t: odcisk_tabeli(polaczenie, t) for t in TABELE_ODCISKU}


def odcisk_tresci(polaczenie: sqlite3.Connection) -> str:
    """Zbiorcze znamię treści kart i tabel treści — zgodne z dawną bramką."""
    skrot = hashlib.sha256()
    puste = True
    for tabela in TABELE_ZNAMIENIA:
        czesc = odcisk_tabeli(polaczenie, tabela)
        if not czesc and not kolumny(polaczenie, tabela):
            continue
        puste = False
        skrot.update(tabela.encode("utf-8"))
        skrot.update(czesc.encode("utf-8"))
    return "" if puste else skrot.hexdigest()[:16]


def odcisk_nazw(polaczenie: sqlite3.Connection, tabela: str) -> str:
    """Skrót par (id, nazwa) — znamię zmiany samych nazw, nie pól kontaktowych."""
    if "nazwa" not in kolumny(polaczenie, tabela):
        return ""
    skrot = hashlib.sha256()
    try:
        for ident, nazwa in polaczenie.execute(
            f"SELECT id, COALESCE(nazwa, '') FROM {tabela} ORDER BY id"
        ):
            skrot.update(f"{ident}\x1f{nazwa}\x1e".encode("utf-8"))
    except sqlite3.DatabaseError:
        return ""
    return skrot.hexdigest()[:16]


# Zakres biegu kwartalnego (pkt 3). Bieg wolno zmienić wyłącznie dane kontaktowe,
# adresowe i identyfikacyjne oraz osoby funkcyjne. Poniższe kategorie zmieniać
# się nie mogą — zmiana każdej jest zarzutem.
STRUKTURA_TABELE = ("karty", "jednostki", "urzedy", "wydzialy", "komorki")
NAZWY_TABELE = ("karty", "jednostki", "urzedy")
WARSTWY_PRAWNE_TABELE = (
    "sciezki_odwolawcze", "przedrostki_nazw", "podstawy_prawne", "terminy_zaskarzenia",
    "opisy_rodzajow", "wlasciwosc", "wlasciwosc_miejscowa", "urzedy_wlasciwosc_miejscowa",
    "slownik_wlasciwosci_rzeczowej", "zakres_spraw_jednostki",
)


def zarzuty_zakresu_biegu(kandydat: sqlite3.Connection,
                          biezaca: sqlite3.Connection | None) -> list[str]:
    """Czy bieg zmienił tylko to, co mu wolno (pkt 3).

    Nazwy, struktura (liczba instytucji i wydziałów) i warstwy prawne muszą
    zostać nietknięte; wolno ruszyć wyłącznie pola kontaktowe, adresowe,
    identyfikacyjne i osoby funkcyjne.
    """
    if biezaca is None:
        return []
    zarzuty = []
    for t in STRUKTURA_TABELE:
        a, b = licz(biezaca, t), licz(kandydat, t)
        if a >= 0 and b >= 0 and a != b:
            zarzuty.append(
                "bieg zmienił strukturę tabeli %s: %d → %d wierszy"
                " (bieg nie dodaje ani nie kasuje instytucji i wydziałów)" % (t, a, b))
    for t in NAZWY_TABELE:
        oa, ob = odcisk_nazw(biezaca, t), odcisk_nazw(kandydat, t)
        if oa and ob and oa != ob:
            zarzuty.append("bieg zmienił nazwy w tabeli %s (bieg nie aktualizuje nazw)" % t)
    for t in WARSTWY_PRAWNE_TABELE:
        oa, ob = odcisk_tabeli(biezaca, t), odcisk_tabeli(kandydat, t)
        if oa and ob and oa != ob:
            zarzuty.append("bieg zmienił warstwę prawną: %s (poza zakresem biegu)" % t)
    return zarzuty


def raport_zmian_tabel(kandydat: sqlite3.Connection,
                       biezaca: sqlite3.Connection | None) -> dict:
    """Zmiany tabela po tabeli z liczbą wierszy — do wydania korekt (pkt 3)."""
    raport = {}
    for t in TABELE_ODCISKU:
        b = licz(kandydat, t)
        a = licz(biezaca, t) if biezaca is not None else None
        if a is None and b < 0:
            continue
        tresc_zmieniona = (
            biezaca is not None
            and odcisk_tabeli(kandydat, t) != odcisk_tabeli(biezaca, t))
        if a != b or tresc_zmieniona:
            raport[t] = {"biezaca": a, "kandydat": b, "tresc_zmieniona": tresc_zmieniona}
    return raport


# Pola kontaktowe kart, które bieg wolno podmienić, ale nie opróżnić (pkt 86).
POLA_KONTAKTOWE_KART = (
    "telefon", "faks", "email", "www", "epuap", "edoreczenia",
    "nip", "regon", "ulica", "kod_pocztowy", "miejscowosc",
)


def zarzuty_zakazu_usuwania(kandydat_p: Path, biezaca_p: Path | None) -> list[str]:
    """Warta zakazu usuwania w biegu (pkt 86).

    Żadna tabela nie traci wiersza, żadne pole nie przechodzi z wartości w pustkę.
    Porównanie po `id` — dlatego dołączamy bazę bieżącą do połączenia kandydata,
    obie wyłącznie do odczytu.
    """
    if biezaca_p is None:
        return []
    zarzuty = []
    pol = polacz(kandydat_p)
    try:
        pol.execute("ATTACH DATABASE ? AS biez", (f"file:{biezaca_p}?mode=ro",))
    except sqlite3.Error as blad:
        pol.close()
        return ["nie udało się porównać z bazą bieżącą (zakaz usuwania): %s" % blad]
    def licz_s(schemat: str, tabela: str) -> int:
        try:
            return int(pol.execute(
                'SELECT COUNT(*) FROM %s."%s"' % (schemat, tabela)).fetchone()[0])
        except sqlite3.Error:
            return -1

    def kolumny_s(schemat: str, tabela: str) -> list[str]:
        try:
            return [w[1] for w in pol.execute('PRAGMA %s.table_info("%s")' % (schemat, tabela))]
        except sqlite3.DatabaseError:
            return []

    try:
        wspolne = {r[0] for r in pol.execute(
            "SELECT name FROM main.sqlite_master WHERE type='table'")} & {
            r[0] for r in pol.execute("SELECT name FROM biez.sqlite_master WHERE type='table'")}
        for t in sorted(wspolne):
            if t.startswith("sqlite_"):
                continue
            a = licz_s("biez", t)
            b = licz_s("main", t)
            if a > b >= 0:
                zarzuty.append("bieg usunął wiersze z tabeli %s: %d → %d" % (t, a, b))
        kol = (set(kolumny_s("main", "karty")) & set(kolumny_s("biez", "karty"))
               & set(POLA_KONTAKTOWE_KART))
        oproznione = 0
        for k in sorted(kol):
            with contextlib.suppress(sqlite3.DatabaseError):
                oproznione += pol.execute(
                    "SELECT COUNT(*) FROM main.karty m JOIN biez.karty b ON b.id = m.id"
                    " WHERE COALESCE(b.%s, '') <> '' AND COALESCE(m.%s, '') = ''" % (k, k)
                ).fetchone()[0]
        if oproznione:
            zarzuty.append(
                "bieg opróżnił pola kart (wartość → pustka): %d — zakaz z pkt 86" % oproznione)
    finally:
        pol.close()
    return zarzuty


def zarzuty_zrodla_prawdy(kandydat_p: Path, buduj=None) -> tuple[list[str], str | None]:
    """Warta: produkcja == zbudowane ze źródła prawdy (pkt 91).

    Buduje bazę ze źródła prawdy (część 4, `kod/zrodlo.zbuduj_baze`) i porównuje
    treść z kandydatem; rozjazd tabeli jest zarzutem. Dopóki część 4 nie wpięła
    źródła prawdy, warta zwraca uwagę zamiast zarzutu — nie ma z czym porównać.
    `buduj` wstrzykiwane w teście na atrapie.
    """
    if buduj is None:
        sys.path.insert(0, str(KORZEN / "kod"))
        try:
            from zrodlo import zbuduj_baze as buduj  # type: ignore
        except Exception:
            return [], "źródło prawdy jeszcze nie wpięte (część 4) — warta pominięta"
    katalog = Path(tempfile.mkdtemp(prefix="zrodlo-prawdy-"))
    cel = katalog / "ze-zrodla.db"
    try:
        buduj(cel)
    except Exception as blad:
        shutil.rmtree(katalog, ignore_errors=True)
        return ["budowa bazy ze źródła prawdy nie powiodła się: %s" % blad], None
    zarzuty = []
    try:
        ze_zrodla = polacz(cel)
        kand = polacz(kandydat_p)
        for t in TABELE_ODCISKU:
            oz, ok = odcisk_tabeli(ze_zrodla, t), odcisk_tabeli(kand, t)
            if oz and ok and oz != ok:
                zarzuty.append(
                    "produkcja różni się od zbudowanej ze źródła prawdy: tabela %s" % t)
        ze_zrodla.close()
        kand.close()
    finally:
        shutil.rmtree(katalog, ignore_errors=True)
    return zarzuty, None


def zarzuty_kolejnosci_korekt() -> list[str]:
    """Warta: `KOLEJNOSC` zgodna z plikami w `kod/korekty/` (pkt 69).

    Moduł korekty dopisany bez wpisu w `KOLEJNOSC` nie byłby uruchamiany;
    wpis bez pliku wywróciłby bieg korekt. Warta pilnuje obu kierunków.
    """
    korekty = KORZEN / "kod" / "korekty"
    if not korekty.exists():
        return []
    infrastruktura = {"__init__", "nanies"}
    pliki = {p.stem for p in korekty.glob("*.py")} - infrastruktura
    sys.path.insert(0, str(korekty))
    try:
        import nanies
    except Exception as blad:
        return ["nie udało się wczytać wykazu korekt (nanies.py): %s" % blad]
    w_kolejnosci = [nazwa for nazwa, _ in nanies.KOLEJNOSC]
    zbior_kolejnosci = set(w_kolejnosci)
    zarzuty = []
    brak_pliku = zbior_kolejnosci - pliki
    if brak_pliku:
        zarzuty.append("KOLEJNOSC wskazuje moduł bez pliku: %s" % ", ".join(sorted(brak_pliku)))
    poza_kolejnoscia = pliki - zbior_kolejnosci
    if poza_kolejnoscia:
        zarzuty.append("moduł korekty poza KOLEJNOSC: %s" % ", ".join(sorted(poza_kolejnoscia)))
    if len(w_kolejnosci) != len(zbior_kolejnosci):
        powtorki = sorted({n for n in w_kolejnosci if w_kolejnosci.count(n) > 1})
        zarzuty.append("moduł powtórzony w KOLEJNOSC: %s" % ", ".join(powtorki))
    return zarzuty


# Rejestr TERYT (pkt 29). Część 3 składa go w `dane/teryt/` z GUS: SIMC —
# miejscowości, TERC — jednostki podziału. Warta czyta CSV o nagłówku z tymi
# kolumnami; brak rejestru to uwaga, nie zarzut (automatyka zależna go pobierze).
TERYT_SIMC = KORZEN / "dane" / "teryt" / "simc.csv"
TERYT_TERC = KORZEN / "dane" / "teryt" / "terc.csv"


def _wczytaj_csv(sciezka: Path) -> tuple[list[str], list[dict]]:
    with sciezka.open(encoding="utf-8", newline="") as plik:
        proba = plik.read(4096)
        plik.seek(0)
        rozdzielnik = ";" if proba.count(";") >= proba.count(",") else ","
        czytnik = csv.DictReader(plik, delimiter=rozdzielnik)
        wiersze = list(czytnik)
        return (czytnik.fieldnames or []), wiersze


def _kolumna(naglowki: list[str], *kandydaci: str) -> str | None:
    male = {h.lower(): h for h in naglowki}
    for k in kandydaci:
        if k.lower() in male:
            return male[k.lower()]
    return None


def zarzuty_teryt(kandydat: sqlite3.Connection, simc: Path | None = None,
                  terc: Path | None = None) -> tuple[list[str], str | None]:
    """Warta TERYT (pkt 29): kod siedziby istnieje w SIMC, nazwa gminy zgodna z TERC.

    Dotąd 22 446 kodów siedzib nigdy nie porównano z rejestrem. Warta czyta kod
    `teryt_siedziby` karty i sprawdza go wobec rejestru; brak rejestru — uwaga.
    """
    simc = simc or TERYT_SIMC
    terc = terc or TERYT_TERC
    if not simc.exists():
        return [], "rejestr TERYT (SIMC) niewpięty: %s — warta pominięta" % simc
    naglowki, wiersze = _wczytaj_csv(simc)
    kol_simc = _kolumna(naglowki, "sym", "simc", "kod")
    if not kol_simc:
        return ["rejestr SIMC bez rozpoznanej kolumny kodu (nagłówki: %s)"
                % ", ".join(naglowki)], None
    znane = {str(w[kol_simc]).strip().zfill(7) for w in wiersze if w.get(kol_simc)}
    zarzuty = []
    try:
        kody = [str(r[0]).strip() for r in kandydat.execute(
            "SELECT teryt_siedziby FROM karty WHERE COALESCE(teryt_siedziby,'') <> ''")]
    except sqlite3.DatabaseError as blad:
        return ["nie udało się odczytać teryt_siedziby: %s" % blad], None
    obce = [k for k in kody if k.zfill(7) not in znane]
    if obce:
        zarzuty.append("kody TERYT siedziby spoza rejestru SIMC: %d (np. %s)"
                       % (len(obce), ", ".join(sorted(set(obce))[:3])))
    return zarzuty, None


# Jednostki systemd w repozytorium (pkt 61). Warta porównuje ich treść z jednostką
# działającą, czytaną `systemctl cat` — wyłącznie odczyt, nic nie zmienia.
KATALOG_SYSTEMD = KORZEN / "kod" / "aktualizacja" / "systemd"


def istotne_wiersze(tresc: str) -> list[str]:
    """Wiersze znaczące jednostki: bez komentarzy, pustych linii i nagłówka `# /ścieżka`."""
    wynik = []
    for wiersz in tresc.splitlines():
        obciety = wiersz.strip()
        if not obciety or obciety.startswith("#"):
            continue
        wynik.append(obciety)
    return wynik


def porownaj_jednostke(tresc_repo: str, tresc_systemowa: str) -> bool:
    """Czy jednostka w repozytorium zgadza się z działającą — po wierszach znaczących."""
    return istotne_wiersze(tresc_repo) == istotne_wiersze(tresc_systemowa)


def _systemctl_cat(nazwa: str) -> str | None:
    try:
        proces = subprocess.run(["systemctl", "cat", nazwa],
                                capture_output=True, text=True, check=False)
    except OSError:
        return None
    return proces.stdout if proces.returncode == 0 else None


def zarzuty_jednostek_systemd(cat=_systemctl_cat) -> tuple[list[str], str | None]:
    """Warta: jednostki systemd w repozytorium zgodne z działającymi (pkt 61).

    Wyłącznie odczyt (`systemctl cat`), nic nie zmienia. Jednostka niezainstalowana
    na serwerze — uwaga; jednostka o innej treści — zarzut. `cat` wstrzykiwane w teście.
    """
    if not KATALOG_SYSTEMD.exists():
        return [], "brak katalogu jednostek w repozytorium — warta pominięta"
    zarzuty, pominiete = [], []
    for plik in sorted(KATALOG_SYSTEMD.glob("*")):
        if plik.suffix not in (".service", ".timer"):
            continue
        systemowa = cat(plik.name)
        if systemowa is None:
            pominiete.append(plik.name)
            continue
        if not porownaj_jednostke(plik.read_text(encoding="utf-8"), systemowa):
            zarzuty.append("jednostka systemd rozjechana z działającą: %s" % plik.name)
    uwaga = ("jednostki nieobecne na serwerze (bieg poza serwerem?): %s" % ", ".join(pominiete)
             if pominiete else None)
    return zarzuty, uwaga


# Jeden format każdego pola (pkt 101). Wzory kanoniczne z KONTRAKTY.md K4.
RE_NIP = re.compile(r"^\d{10}$")
RE_REGON = re.compile(r"^(\d{9}|\d{14})$")
RE_TERYT = re.compile(r"^\d{7}$")
# Telefon: `+48 22 270 70 69` (stacjonarny) albo `+48 660 558 097` (komórkowy);
# kilka numerów rozdzielonych `; `.
RE_TELEFON = re.compile(r"^\+48 (\d{2} \d{3} \d{2} \d{2}|\d{3} \d{3} \d{3})$")

# Kolumna → wzór. Sprawdzane w kartach; puste pole nie jest naruszeniem formatu.
FORMATY_POL = (
    ("karty", "nip", RE_NIP, "NIP — 10 cyfr"),
    ("karty", "regon", RE_REGON, "REGON — 9 albo 14 cyfr"),
    ("karty", "teryt_siedziby", RE_TERYT, "TERYT — 7 cyfr"),
    ("karty", "telefon", RE_TELEFON, "telefon — +48 z odstępami, kilka po „; ”"),
)


def _wartosci_wielokrotne(wartosc: str) -> list[str]:
    """Pole wielokrotne rozdzielone `; ` — każdy człon sprawdzany osobno (pkt 87, 101)."""
    return [c.strip() for c in str(wartosc).split(";") if c.strip()]


def zarzuty_formatow(kandydat: sqlite3.Connection) -> list[str]:
    """Warta jednego formatu pola (pkt 101).

    Wartość niepusta niezgodna ze wzorem kanonicznym jest zarzutem — to warunek
    wymuszonego wzoru wpisu w wyszukiwarce (pkt 39). Telefon i inne pola
    wielokrotne sprawdzane człon po członie.
    """
    zarzuty = []
    for tabela, kolumna, wzor, opis in FORMATY_POL:
        if kolumna not in kolumny(kandydat, tabela):
            continue
        niezgodne = 0
        przyklad = None
        try:
            wiersze = kandydat.execute(
                "SELECT %s FROM %s WHERE COALESCE(%s,'') <> ''" % (kolumna, tabela, kolumna))
        except sqlite3.DatabaseError:
            continue
        for (wartosc,) in wiersze:
            czlony = (_wartosci_wielokrotne(wartosc) if kolumna == "telefon"
                      else [str(wartosc).strip()])
            if any(not wzor.match(c) for c in czlony):
                niezgodne += 1
                if przyklad is None:
                    przyklad = str(wartosc)[:40]
        if niezgodne:
            zarzuty.append("%s.%s poza formatem (%s): %d (np. „%s”)"
                           % (tabela, kolumna, opis, niezgodne, przyklad))
    return zarzuty


def rozdziel_spadki(spadki: list[str], kandydat: sqlite3.Connection,
                    biezaca: sqlite3.Connection | None) -> tuple[list[str], list[str]]:
    """Dzieli spadki na te, które zgoda wolno znieść, i te, których nie wolno.

    Zwraca (płytkie, głębokie). Głęboki to spadek ponad `PROG_SPADKU_BEZWZGLEDNY`
    — przy takim ubytku nie mówimy o wydaniu korekt, tylko o urwanym potoku.
    """
    if biezaca is None:
        return spadki, []
    plytkie, glebokie = [], []
    for wpis in spadki:
        tabela = wpis.split(":", 1)[0].strip()
        stara, nowa = licz(biezaca, tabela), licz(kandydat, tabela)
        if stara > 0 and nowa < stara * (1 - PROG_SPADKU_BEZWZGLEDNY):
            glebokie.append(
                "%s: %d → %d — spadek ponad %d %%, zgoda na zmianę składu tego nie znosi"
                % (tabela, stara, nowa, int(PROG_SPADKU_BEZWZGLEDNY * 100)))
        else:
            plytkie.append(wpis)
    return plytkie, glebokie


def porownanie(kandydat: sqlite3.Connection,
               biezaca: sqlite3.Connection | None) -> tuple[list[str], list[str], dict, bool]:
    """Liczby kandydata wobec bazy bieżącej. Zwraca też, czy bieg jest pusty."""
    zarzuty, liczby = [], {}
    # Warstwa prawna (pkt 2) obok tabel `WYMAGANE`: cztery tabele spoza wykazu,
    # dotąd bez żadnego progu spadku.
    tabele = [t for t in WYMAGANE if not t.startswith("v_")] + list(TABELE_WARSTWY_PRAWNEJ)
    spadki: list[str] = []
    bez_zmian = True
    for t in tabele:
        nowa = licz(kandydat, t)
        stara = licz(biezaca, t) if biezaca is not None else None
        liczby[t] = {"kandydat": nowa, "biezaca": stara}
        if stara is None or stara <= 0:
            bez_zmian = False
            continue
        if nowa != stara:
            bez_zmian = False
        if nowa < stara * (1 - PROG_SPADKU):
            spadki.append(
                f"{t}: {stara} → {nowa} (spadek ponad {int(PROG_SPADKU * 100)} %)")
    liczniki_k = odcisk_katalogu(kandydat)
    liczniki_b = odcisk_katalogu(biezaca) if biezaca is not None else None
    liczby["katalog_liczniki"] = {"kandydat": liczniki_k, "biezaca": liczniki_b}
    if liczniki_b is not None and liczniki_k != liczniki_b:
        bez_zmian = False
    for tabela in TABELE_TRESCI:
        nowa = licz(kandydat, tabela)
        stara = licz(biezaca, tabela) if biezaca is not None else None
        liczby[tabela] = {"kandydat": nowa, "biezaca": stara}
        if stara is not None and nowa != stara:
            bez_zmian = False

    tresc_k = odcisk_tresci(kandydat)
    tresc_b = odcisk_tresci(biezaca) if biezaca is not None else None
    liczby["odcisk_tresci"] = {"kandydat": tresc_k, "biezaca": tresc_b}
    if tresc_b and tresc_k != tresc_b:
        bez_zmian = False

    schemat_k = odcisk_schematu(kandydat)
    schemat_b = odcisk_schematu(biezaca) if biezaca is not None else None
    liczby["odcisk_schematu"] = {"kandydat": schemat_k, "biezaca": schemat_b}
    if schemat_b is not None and schemat_k != schemat_b:
        bez_zmian = False
    fts_k = odcisk_pelnotekstowy(kandydat)
    fts_b = odcisk_pelnotekstowy(biezaca) if biezaca is not None else None
    liczby["odcisk_pelnotekstowy"] = {"kandydat": fts_k, "biezaca": fts_b}
    if fts_b is not None and fts_k != fts_b:
        bez_zmian = False
    # pkt 5: odcisk pełnotekstowy zwracał -1 przy nieczytelnym indeksie i był
    # po cichu czytany jako „zmiana", nigdy jako zarzut — teraz jest wadą.
    if fts_k < 0:
        zarzuty.append("indeks pełnotekstowy nieczytelny — nie da się policzyć odcisku")
    zarzuty += zarzuty_pelnotekstowe(kandydat)
    zarzuty += zarzuty_warstwy_prawnej(kandydat)
    rozjazd = rozjazd_licznikow(kandydat)
    if rozjazd > 0:
        zarzuty.append(f"liczniki katalogu rozjechane z liczbą kart: {rozjazd} rodzajów")
    elif rozjazd < 0:
        zarzuty.append("katalog nieczytelny — nie da się sprawdzić liczników")

    for tabela, podloga in PODLOGI.items():
        ile = liczby.get(tabela, {}).get("kandydat")
        if ile is None:
            ile = licz(kandydat, tabela)
        if ile < podloga:
            zarzuty.append(f"{tabela}: {ile} wierszy, podłoga {podloga}")
    return zarzuty, spadki, liczby, bez_zmian


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kandydat", required=True)
    ap.add_argument("--biezaca", default=None)
    ap.add_argument("--tryb", choices=("bieg", "wydanie"), default="wydanie",
                    help="bieg — kandydat z biegu kwartalnego (zakres pól wymuszony); "
                         "wydanie — ręczne wydanie korekt")
    ap.add_argument("--wynik", default=None, help="gdzie zapisać werdykt w JSON")
    ap.add_argument(
        "--bez-testow", action="store_true",
        help="pomiń testy jednostkowe — do kroku potwierdzenia po podmianie")
    ap.add_argument(
        "--powod-skladu", default="",
        help="uzasadnienie zgody na zmianę składu — idzie do wyniku i do dziennika")
    ap.add_argument(
        "--zmiana-skladu", action="store_true",
        help="świadome wydanie zmieniające skład kart — spadek liczebności staje się uwagą")
    a = ap.parse_args()

    kandydat_p = Path(a.kandydat)
    if not kandydat_p.exists():
        print(json.dumps({"werdykt": "czerwony",
                          "zarzuty": [f"nie ma pliku {kandydat_p}"]}, ensure_ascii=False))
        return 2

    pol_k = polacz(kandydat_p)
    pol_b = None
    biezaca_p = None
    if a.biezaca and Path(a.biezaca).exists():
        biezaca_p = Path(a.biezaca)
        pol_b = polacz(biezaca_p)

    if a.zmiana_skladu and not a.powod_skladu.strip():
        print(json.dumps({"werdykt": "czerwony", "zarzuty": [
            "zgoda na zmianę składu bez podanego powodu — podaj --powod-skladu"],
            "uwagi": [], "liczby": {}}, ensure_ascii=False, indent=1))
        return 2

    zarzuty = sprawnosc(pol_k)
    zarzuty += wpiecie(pol_k)
    zarzuty_w, czasy = wyswietlanie(pol_k)
    zarzuty += zarzuty_w
    zarzuty_s, czasy_s = wyszukiwarka(kandydat_p)
    zarzuty += zarzuty_s
    zarzuty += zarzuty_trafnosci(kandydat_p)
    zarzuty += zarzuty_formatow(pol_k)
    zarzuty += zarzuty_kolejnosci_korekt()
    czasy.update(czasy_s)
    uwagi = uwagi_korekt(pol_k)

    testy = {"srodowisko": "pominiete", "przebieglo": 0}
    if not a.bez_testow:
        zarzuty_t, testy = wynik_testow()
        zarzuty += zarzuty_t
    zarzuty += zarzuty_dokumentacji(kandydat_p)

    zarzuty_zp, uwaga_zp = zarzuty_zrodla_prawdy(kandydat_p)
    zarzuty += zarzuty_zp
    if uwaga_zp:
        uwagi.append(uwaga_zp)
    zarzuty_t29, uwaga_t29 = zarzuty_teryt(pol_k)
    zarzuty += zarzuty_t29
    if uwaga_t29:
        uwagi.append(uwaga_t29)
    zarzuty_j, uwaga_j = zarzuty_jednostek_systemd()
    zarzuty += zarzuty_j
    if uwaga_j:
        uwagi.append(uwaga_j)

    zarzuty_p, spadki, liczby, pusty = porownanie(pol_k, pol_b)
    zarzuty += zarzuty_p

    if a.tryb == "bieg":
        # Bieg kwartalny: zakres pól wymuszony, zakaz usuwania (pkt 3, 86).
        zarzuty += zarzuty_zakresu_biegu(pol_k, pol_b)
        zarzuty += zarzuty_zakazu_usuwania(kandydat_p, biezaca_p)
        zarzuty += spadki
    elif a.zmiana_skladu:
        plytkie, glebokie = rozdziel_spadki(spadki, pol_k, pol_b)
        uwagi += plytkie
        uwagi.append("zgoda na zmianę składu, powód: %s" % a.powod_skladu.strip())
        zarzuty += glebokie
        liczby["zmiany_tabel"] = raport_zmian_tabel(pol_k, pol_b)
    else:
        zarzuty += spadki
        liczby["zmiany_tabel"] = raport_zmian_tabel(pol_k, pol_b)

    werdykt = "czerwony" if zarzuty else ("bez zmian" if pusty else "zielony")
    wynik = {
        "kandydat": str(kandydat_p),
        "biezaca": a.biezaca,
        "tryb": a.tryb,
        "werdykt": werdykt,
        "zarzuty": zarzuty,
        "uwagi": uwagi,
        "liczby": liczby,
        "testy": testy,
        "czasy_zapytan_s": czasy,
        "sprawdzono": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    tekst = json.dumps(wynik, ensure_ascii=False, indent=1)
    if a.wynik:
        Path(a.wynik).parent.mkdir(parents=True, exist_ok=True)
        Path(a.wynik).write_text(tekst + "\n", encoding="utf-8")
    print(tekst)
    return 0 if werdykt == "zielony" else (1 if werdykt == "bez zmian" else 2)


def uwagi_korekt(polaczenie) -> list[str]:
    """Zastrzeżenia zgłoszone przez moduły korekt, zapisane w metryce bazy.

    To uwaga, nie zarzut — zastrzeżenie znaczy „sprawdź", a nie „nie wydawaj".
    """
    try:
        wiersz = polaczenie.execute(
            "SELECT wartosc FROM metryka WHERE klucz = 'korekty_zastrzezenia'"
        ).fetchone()
        moduly = polaczenie.execute(
            "SELECT wartosc FROM metryka WHERE klucz = 'korekty_moduly_z_uwagami'"
        ).fetchone()
    except sqlite3.DatabaseError:
        return []
    if not wiersz or not (wiersz[0] or "").strip().isdigit() or int(wiersz[0]) == 0:
        return []
    return ["korekty zgłosiły %s zastrzeżeń (%s)"
            % (wiersz[0], (moduly[0] if moduly else "") or "moduły nieznane")]


if __name__ == "__main__":
    sys.exit(main())
