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

Stan zastany a regresja: warty formatów, TERYT oraz sum kontrolnych porównują
kandydata z bazą bieżącą — niezgodność obecna już w bazie bieżącej idzie do uwag
z liczbą, zarzutem jest tylko nowa. W trybie wydanie `--zestaw` każe warcie 91
zbudować „źródło prawdy + zestaw”, a `--swiadome-zmiany` (moduł `swiadome_zmiany`)
rozlicza każdą zmianę tabeli, schematu i jednostki systemd z jawnym powodem.
Testy biegną w piaskownicy położeń (`srodowisko_testow`), nigdy na danych projektu.

    python3 -m kod.aktualizacja.bramka_bazy --kandydat produkcja/przedsionek/instytucje.db \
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
from collections import Counter
from pathlib import Path

from kod.aktualizacja import swiadome_zmiany
from kod.aktualizacja.systemd import sprawdz_jednostki
from kod.poprawki.kontrola_skrzynki import niezgodnosci as niezgodnosci_skrzynek
from kod.poprawki.walidatory import nip_ok, regon_ok
from kod.zrodlo.formaty import sprawdziany_tabeli
from kod.zrodlo.uklad import POLA_UJEDNOLICONE, ZASTANA_KORZENIE

KORZEN = Path(__file__).resolve().parents[2]


def _ustawienia():
    """Moduł `kod/ustawienia.py` (część 2, K4) albo None, gdy jeszcze nie wpięty.

    Położenia (KATALOG_KANDYDATA, KATALOG_DANYCH, KATALOG_POBRAN) bierzemy stąd, nie na
    sztywno. Import z zapasem: do czasu scalenia części 2 moduł nie istnieje.
    """
    with contextlib.suppress(Exception):
        from kod import ustawienia  # type: ignore  # noqa: PLC0415 — awaria importu nie może zatrzymać bramki
        return ustawienia
    return None


_UST = _ustawienia()


def _polozenie(nazwa: str, zmienna: str, domyslne: Path) -> Path:
    """Położenie z `kod/ustawienia.py`, inaczej ze zmiennej środowiska, inaczej domyślne (R15)."""
    if _UST is not None and getattr(_UST, nazwa, None):
        return Path(getattr(_UST, nazwa))
    return Path(os.environ.get(zmienna, str(domyslne)))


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
    "terminy_zaskarzenia",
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
    zarzuty: list[str] = []
    czasy: dict = {}
    try:
        from kod.szukaj import silnik  # noqa: PLC0415 — awaria importu to zarzut, nie wyjątek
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
    polecenie = [sys.executable, "-m", "kod.szukaj.kontrola_trafnosci", "--baza", str(kandydat),
                 "--prog-mrr", str(PROG_MRR), "--prog-p5", str(PROG_P5)]
    if ODNIESIENIE_TRAFNOSCI.exists():
        polecenie += ["--odniesienie", str(ODNIESIENIE_TRAFNOSCI)]
    proces = subprocess.run(polecenie, capture_output=True, text=True, check=False, cwd=KORZEN)
    if proces.returncode == 0:
        return []
    ogon = (proces.stdout + proces.stderr).strip().splitlines()
    return ["miernik trafności poniżej progu (MRR %.0f %%, P@5 %.0f %%): %s"
            % (PROG_MRR * 100, PROG_P5 * 100, " | ".join(ogon[-3:]) or "brak wyjaśnienia")]


# Automatyka zależna testów (pkt 4). Gotowy interpreter środowiska narzędziowego
# stoi tu; przy jego braku bramka odtwarza środowisko z wersji zamrożonej w
# `uv.lock` przez `uv run --frozen`. Werdykt czerwony wolno podnieść dopiero
# wtedy, gdy zawiedzie sama instalacja — brak narzędzia nie jest zarzutem.
#
# Po przeprowadzce katalogów (10.2026) programy narzędziowe stoją wyłącznie na
# danaco-nexus; na danaco-server nie ma ani pytest, ani uv. Kolejność prób:
# gotowy pytest → uv tutaj → `testy_zdalne.sh` na hoście z narzędziami
# (DANACO_INSTYTUCJE_TESTY_HOST, domyślnie danaco-nexus; pusty wyłącza).


def _pierwsza_istniejaca(*sciezki: str) -> str:
    """Pierwsza istniejąca ścieżka z listy, a gdy żadnej nie ma — ostatnia."""
    return next((s for s in sciezki if s and os.path.exists(s)), sciezki[-1])


PYTEST = _pierwsza_istniejaca(
    os.environ.get("DANACO_INSTYTUCJE_PYTEST", ""),
    "/danaco-server/danaco-services/narzedzia-programistyczne/app/bin/pytest",
    "/danaco-nexus/danaco-programs/kod/python/srodowiska/narzedzia/bin/pytest")
# `shutil.which` łapie uv z PATH powłoki roboczej; przy biegu z systemd (PATH
# bez katalogów narzędzi) sięgamy pełną ścieżką.
UV = shutil.which("uv") or _pierwsza_istniejaca(
    "/danaco-server/danaco-services/narzedzia-programistyczne/app/bin/uv",
    "/danaco-nexus/danaco-programs/kod/python/uv/uv")


def _zapisywalny(sciezka: str) -> bool:
    """Czy uv może tu pisać: katalog istnieje i jest zapisywalny albo da się go założyć."""
    p = Path(sciezka)
    while not p.exists() and p != p.parent:
        p = p.parent
    return p.is_dir() and os.access(p, os.W_OK)


# Interpreter i pamięć podręczna uv z rejestru maszyny — tylko te położenia, w których
# uv może pisać. Położenie niezapisywalne pomijamy (uv bierze wtedy domyślne), bo
# wymuszone kończyło się błędem instalacji, a ten bramka liczy jako czerwień.
SRODOWISKO_UV = {k: v for k, v in {
    "UV_PYTHON_INSTALL_DIR": "/danaco-nexus/danaco-programs/kod/python/interpretery",
    "UV_CACHE_DIR": "/danaco-nexus/danaco-cache/uv",
    "UV_PROJECT_ENVIRONMENT": "/danaco-nexus/danaco-programs/kod/python/srodowiska/bramka-testy",
}.items() if _zapisywalny(v)}
TESTY_HOST = os.environ.get("DANACO_INSTYTUCJE_TESTY_HOST", "danaco-nexus")
TESTY_ZDALNE = KORZEN / "kod" / "aktualizacja" / "testy_zdalne.sh"
KATALOGI_TESTOW = ("kod",)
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


def _podsumowanie_pytest(wyjscie: str) -> bool:
    """Czy wyjście niesie podsumowanie pytest (passed/failed/error albo brak testów)."""
    return bool(re.search(r"\d+\s+(passed|failed|error)|no tests ran", wyjscie))


def _srodowisko_uszkodzone(rc: int | None, przebieglo: int, wyjscie: str, blad_os: str | None) -> bool:
    """Czy gotowe środowisko jest uszkodzone i trzeba przejść na `uv run --frozen` (R11a).

    Uszkodzenie: OSError (zły shebang), kod 126/127 (brak albo niewykonywalny plik),
    brak modułu pytest, albo brak podsumowania przy zerze przebiegłych. Zwykła
    czerwień testów (kod 1 z podsumowaniem) uszkodzeniem nie jest.
    """
    if blad_os is not None:
        return True
    if rc in (126, 127):
        return True
    if "No module named pytest" in wyjscie or "No module named 'pytest'" in wyjscie:
        return True
    return przebieglo == 0 and not _podsumowanie_pytest(wyjscie)


# Położenia projektu, które testy mogłyby odziedziczyć z otoczenia bramki (K4). Bieg
# wskazuje nimi prawdziwe repozytorium danych, wydania i dzienniki; test, który
# stawia próbne źródło prawdy pod `DANACO_INSTYTUCJE_DANE`, nadpisałby wtedy
# `dane/zrodlo-prawdy/katalog.json` (zdarzyło się 19.09.2026). Testy dostają
# piaskownicę; kod usług (`DANACO_INSTYTUCJE_USLUGA`) wraca do położenia domyślnego.
ZMIENNE_POLOZEN = ("DANE", "POBRANIA", "KATALOG_KANDYDATA", "WYDANIA", "PRZEDSIONEK",
                   "PRODUKCJA", "DZIENNIKI", "ODRZUCONE")


def srodowisko_testow(srodowisko: dict, piaskownica: Path) -> dict:
    """Otoczenie testów: położenia projektu przestawione do piaskownicy, nigdy odziedziczone."""
    wynik = dict(srodowisko)
    for nazwa in ZMIENNE_POLOZEN:
        wynik["DANACO_INSTYTUCJE_" + nazwa] = str(piaskownica / nazwa.lower())
    wynik["DANACO_INSTYTUCJE_ODRZUCONE"] = str(piaskownica / "odrzucone" / "odrzucone.jsonl")
    wynik.pop("DANACO_INSTYTUCJE_USLUGA", None)
    return wynik


def _uruchom_testy(polecenie: list[str], srodowisko: dict,
                   katalogi: list[str]) -> tuple[int | None, str, str | None]:
    """Uruchamia pytest w piaskownicy położeń; zwraca (kod, wyjście, błąd OSError | None)."""
    KATALOG_KANDYDATA.mkdir(parents=True, exist_ok=True)
    piaskownica = Path(tempfile.mkdtemp(prefix="testy-bramki-", dir=str(KATALOG_KANDYDATA)))
    try:
        proces = subprocess.run(
            [*polecenie, *katalogi, "-q", "--no-header"],
            capture_output=True, text=True, check=False, cwd=str(KORZEN),
            env=srodowisko_testow(dict(srodowisko or os.environ), piaskownica),
        )
    except OSError as blad:
        return None, "", str(blad)
    finally:
        shutil.rmtree(piaskownica, ignore_errors=True)
    return proces.returncode, proces.stdout + proces.stderr, None


def _werdykt_testow(rc: int | None, przebieglo: int, wyjscie: str, etykieta: str) -> tuple[list[str], dict]:
    stan = {"srodowisko": etykieta, "przebieglo": przebieglo}
    if rc == 0:
        return [], stan
    ogon = wyjscie.strip().splitlines()
    return ["testy jednostkowe czerwone: %s" % (ogon[-1] if ogon else "bez wyjaśnienia")], stan


def _przebieglo(wyjscie: str) -> int:
    trafienie = RE_PRZEBIEGLO.search(wyjscie)
    return int(trafienie.group(1)) if trafienie else 0


def wynik_testow(uruchom=_uruchom_testy) -> tuple[list[str], dict]:
    """Testy jednostkowe jako warta bramki, z automatyką zależną (pkt 4, R11a).

    Gotowe środowisko → testy w nim; **uszkodzone** gotowe (zły shebang, brak
    modułu pytest, kod 126/127, brak podsumowania) → przejście na `uv run --frozen`.
    Werdykt czerwony wyłącznie wtedy, gdy zawiedzie sama instalacja środowiska.
    `uruchom` wstrzykiwane w teście (decyzja bez dotykania środowiska serwera).
    """
    katalogi = [str(KORZEN / k) for k in KATALOGI_TESTOW if (KORZEN / k).exists()]
    if not katalogi:
        return [], {"srodowisko": "brak", "przebieglo": 0}

    if os.path.exists(PYTEST):
        polecenie, srodowisko, _ = polecenie_testow(True)
        rc, wyjscie, blad = uruchom(polecenie, srodowisko, katalogi)
        przebieglo = _przebieglo(wyjscie)
        if not _srodowisko_uszkodzone(rc, przebieglo, wyjscie, blad):
            return _werdykt_testow(rc, przebieglo, wyjscie, "obecne")
        # Gotowe środowisko uszkodzone — próba odtworzenia z uv (pkt 4).

    if not (shutil.which("uv") or Path(UV).exists()):
        if TESTY_HOST and TESTY_ZDALNE.exists():
            # Brak narzędzi na tej maszynie — testy na hoście z narzędziami (danaco-nexus).
            rc, wyjscie, blad = uruchom(["bash", str(TESTY_ZDALNE), TESTY_HOST], {}, katalogi)
            if blad is None and _podsumowanie_pytest(wyjscie):
                return _werdykt_testow(rc, _przebieglo(wyjscie), wyjscie, "zdalne")
            ogon = (blad or wyjscie).strip().splitlines()
            return (["nie udało się uruchomić testów na %s: %s"
                     % (TESTY_HOST, ogon[-1] if ogon else "bez wyjaśnienia")],
                    {"srodowisko": "brak", "przebieglo": 0})
        return (["nie udało się odtworzyć środowiska testowego: brak uv"],
                {"srodowisko": "brak", "przebieglo": 0})
    polecenie, srodowisko, _ = polecenie_testow(False)
    rc, wyjscie, blad = uruchom(polecenie, srodowisko, katalogi)
    if blad is not None:
        return (["nie udało się odtworzyć środowiska testowego: %s" % blad],
                {"srodowisko": "brak", "przebieglo": 0})
    przebieglo = _przebieglo(wyjscie)
    # Kod inny niż 0/1 bez podsumowania przy odtwarzaniu to porażka instalacji uv.
    if przebieglo == 0 and rc not in (0, 1) and not _podsumowanie_pytest(wyjscie):
        ogon = wyjscie.strip().splitlines()
        return (["nie udało się odtworzyć środowiska testowego: %s"
                 % (ogon[-1] if ogon else "bez wyjaśnienia")],
                {"srodowisko": "brak", "przebieglo": 0})
    return _werdykt_testow(rc, przebieglo, wyjscie, "odtworzone")


def zarzuty_dokumentacji(kandydat: Path) -> list[str]:
    """Czy dokumentacja podaje liczby zgodne z bazą, którą właśnie wdrażamy.

    Brak narzędzia liczącego nie jest już cichym pominięciem (pkt 5): bramka
    powołuje się na tę kontrolę, więc jej brak to zarzut, a nie stan neutralny.
    """
    if not ODSWIEZ_LICZBY.exists():
        return ["brak narzędzia kontroli dokumentacji: %s" % ODSWIEZ_LICZBY]
    pliki = [KORZEN / "README.md", KORZEN / "dokumentacja" / "WYSZUKIWARKA.md",
             KORZEN / "kod" / "korekty" / "README.md"]
    proces = subprocess.run(
        [sys.executable, "-m", "kod.dokumentacja.odswiez_liczby", "--baza", str(kandydat),
         "--na-sucho", *[str(p) for p in pliki if p.exists()]],
        capture_output=True, text=True, check=False, cwd=KORZEN,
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

# Odcisk liczymy dla KAŻDEJ tabeli danych (pkt 3, R6), z jawnymi wyjątkami:
# indeks pełnotekstowy i jego tabele cienia (pochodne warstwy scalonej), metryka
# (znaczniki budowy: data, rewizja — różne z definicji między budowami) i dziennik
# biegów. Dawny stały wykaz 22 tabel pomijał m.in. adwokatów i radców, więc
# UPDATE adwokaci SET nazwisko='X' czytał się jako „bez zmian".
WYJATKI_ODCISKU = frozenset({"metryka", "biegi_aktualizacji"})

# Bazowy wykaz — utrzymany dla zgodności i dla baz syntetycznych; przy realnej
# bazie warta liczy odcisk dla wszystkich tabel z `tabele_do_odciskow`.
TABELE_ODCISKU = (
    "karty", "osoby", "komorki", "wlasciwosc", "rachunki", "powiazania",
    "jednostki", "urzedy", "wydzialy",
    "sciezki_odwolawcze", "przedrostki_nazw", "podstawy_prawne",
    "terminy_zaskarzenia",
    "osoby_funkcyjne", "wlasciwosc_miejscowa", "urzedy_wlasciwosc_miejscowa",
    "urzedy_rachunki", "komornicy_dodatkowe", "izby_komornicze",
    "zakres_spraw_jednostki", "jednostki_identyfikatory",
    "adwokaci", "radcowie_prawni", "notariusze_izby", "notariusze_kin", "zus_placowki",
)


def tabele_do_odciskow(polaczenie: sqlite3.Connection) -> list[str]:
    """Wszystkie tabele danych do odcisku (R6): bez indeksów FTS i jawnych wyjątków."""
    try:
        nazwy = {r[0] for r in polaczenie.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    except sqlite3.DatabaseError:
        return list(TABELE_ODCISKU)
    return sorted(
        t for t in nazwy
        if not t.startswith("sqlite_")
        and not t.startswith("szukaj") and not t.startswith("karty_szukaj")
        and t not in WYJATKI_ODCISKU)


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
    """Znamię treści osobno dla każdej tabeli danych (pkt 3, R6)."""
    return {t: odcisk_tabeli(polaczenie, t) for t in tabele_do_odciskow(polaczenie)}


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


# Zakres biegu kwartalnego (pkt 3, `WYMAGANIA-STALE.md` 3.3). Dla każdej tabeli,
# którą bieg dotyka, wykaz kolumn, które bieg **wolno** zmienić: dane kontaktowe,
# adresowe, identyfikacyjne (także NIP i REGON) oraz osoby funkcyjne. Zmiana
# wartości w każdej innej kolumnie — nazwie, numerze, rodzaju, strukturze — jest
# zarzutem (Z2: „zakres biegu to lista pól dozwolonych, nie lista zakazów").
# Kolumny źródłowe (zrodlo_url, pobrano, zrodla…) i znaczniki czasu są dozwolone.
POLA_ADRES = ("ulica", "nr_domu", "kod_pocztowy", "miejscowosc", "miejscowosc_norm",
              "wojewodztwo", "powiat", "gmina", "pokoj")
POLA_KONTAKT = ("telefon", "faks", "email", "www", "epuap", "edoreczenia",
                "telefon_zrodlowy", "faks_zrodlowy")
POLA_IDENT = ("nip", "regon", "teryt_siedziby", "teryt_jednostki", "teryt_miejscowosci",
              "rachunki", "krs", "nip_jst", "regon_jst", "teryt_jst", "ade")
POLA_OSOBY = ("imie", "nazwisko", "tytul", "od_kiedy", "funkcja", "funkcja_norm",
              "kieruje", "przewodniczacy", "kierownik_sekretariatu")
# `aktywna` NIE jest polem dozwolonym w biegu (R3): usługa 8772 filtruje aktywna=1,
# więc aktywna=0 gasi instytucję bez usunięcia wiersza — to zmiana widoczności, czyli
# struktury, którą bieg zgłasza jako zarzut, a nie ciche pole źródłowe.
POLA_ZRODLO = ("zrodlo_url", "zrodla", "zrodlo_id", "pobrano", "utworzono", "zmieniono",
               "stan_danych", "zrodla_uzupelniajace", "potwierdzono",
               "szerokosc", "dlugosc", "dokladnosc_polozenia", "zrodlo_polozenia",
               "uwagi", "tekst")
_DOZWOLONE_WSPOLNE = frozenset(
    POLA_ADRES + POLA_KONTAKT + POLA_IDENT + POLA_OSOBY + POLA_ZRODLO)

# Tabela biegu → kolumna klucza łącząca wiersze bieżącej i kandydata. Wolno
# zmienić wyłącznie kolumny z `_DOZWOLONE_WSPOLNE`; każda inna kolumna (poza
# kluczem) to warstwa chroniona — jej zmiana wiersz w wiersz jest zarzutem.
ZAKRES_BIEGU = {
    "karty": "id",
    "jednostki": "id",
    "urzedy": "id",
    "wydzialy": "id",
    "komorki": "id",
    "osoby": "id",
    "osoby_funkcyjne": "id",
}
# Struktura (liczba instytucji i wydziałów) niezmienna — bieg nie dodaje ani nie
# kasuje wierszy tych tabel.
STRUKTURA_TABELE = ("karty", "jednostki", "urzedy", "wydzialy", "komorki")

# Tabele zastane niosące dane kontaktowe i identyfikacyjne instytucji spoza
# siedmiu rdzeniowych (R5): bieg wolno zmienić w nich kontakt/identyfikatory,
# ale nie nazwy (imię, nazwisko, nazwa kancelarii). Struktury pilnuje warta kluczy.
KONTAKT_ZASTANE = (
    "komornicy_dodatkowe", "notariusze_izby", "notariusze_kin", "adwokaci",
    "izby_komornicze", "radcowie_prawni", "urzedy_rachunki",
    "jednostki_identyfikatory", "rachunki", "zus_placowki",
)

# Wykaz kolumn, które bieg **wolno** zmienić w tabelach kontaktowych spoza rdzenia
# (R5, `WYMAGANIA-STALE.md` 3.3): kontakt, adres, identyfikatory, źródło. Kolumny
# spoza tego wykazu (i spoza klucza) są warstwą chronioną — ich zmiana wiersz w
# wiersz jest zarzutem. Nazwy (`KOLUMNY_NAZW`) też są chronione i raportowane
# osobnym komunikatem. Zakres biegu to lista pól dozwolonych, nie lista zakazów
# (Z2): numer, status, rewir, sąd, powiązanie (`sad_rejonowy_id`) są chronione.
# `rachunki` nie ma klucza jednoznacznego — pilnuje jej keyless-warta ubytku
# wartości w `zarzuty_zakazu_usuwania`, więc nie ma tu wpisu.
KONTAKT_ZASTANE_DOZWOLONE = {
    "komornicy_dodatkowe": frozenset({
        "telefony", "emaile", "rachunek_bankowy", "bank", "siedziba_kancelarii",
        "zrodlo_url", "pobrano"}),
    "notariusze_izby": frozenset({
        "adres_kancelarii", "telefon", "faks", "email", "zrodlo", "pobrano"}),
    "notariusze_kin": frozenset({
        "adres_kancelarii", "telefon", "faks", "email", "zrodlo", "pobrano"}),
    "adwokaci": frozenset({
        "url", "miejscowosc", "email", "miejsca_wykonywania", "zrodlo", "pobrano"}),
    "izby_komornicze": frozenset({
        "miejscowosc", "kod_pocztowy", "telefon", "email", "www",
        "zrodlo_url", "pobrano"}),
    "radcowie_prawni": frozenset({
        "miejscowosc", "strona", "zrodlo", "pobrano"}),
    "urzedy_rachunki": frozenset({
        "kod_urzedu", "zrodlo_url", "stan_danych", "pobrano"}),
    "jednostki_identyfikatory": frozenset({
        "teryt_siedziby", "ade", "krs", "kpp_id", "kpp_status",
        "zrodlo_url", "pobrano"}),
    "zus_placowki": frozenset({
        "kod_miejscowosc", "ulica", "telefon_jawny", "telefon_centrum_obslugi",
        "telefon_placowki_z_komentarza_html", "faks_z_komentarza_html", "ade",
        "uwaga", "zrodlo", "pobrano"}),
}

# Kolumny nazwy chronione w biegu we wszystkich tabelach — bieg nie rusza nazw
# (WYMAGANIA-STALE 3.3). Zmiana którejkolwiek wiersz w wiersz jest zarzutem.
KOLUMNY_NAZW = frozenset({
    "nazwa", "nazwa_glowna", "nazwa_skrocona", "nazwa_norm", "imie", "imie2",
    "imie_nazwisko", "nazwisko", "imiona", "nadrzedna", "nazwa_obszaru",
    "wspolnicy_spolki", "nazwa_urzedu",
})

# Tabele zamknięte w biegu (R5): warstwa prawna, właściwość, powiązania, katalogi
# pomocnicze. Bieg nie zmienia ich wcale — odcisk i liczebność muszą być równe
# bieżącej. Tabele pochodne (indeks pełnotekstowy, słowa, katalog liczników) i
# znaczniki budowy (metryka, dziennik biegów) pilnują inne warty, więc tu ich nie ma.
BIEG_TABELE_ZAMKNIETE = (
    "wlasciwosc", "wlasciwosc_miejscowa", "urzedy_wlasciwosc_miejscowa",
    "sciezki_odwolawcze", "podstawy_prawne", "przedrostki_nazw",
    "terminy_zaskarzenia", "zakres_spraw_jednostki", "slownik_wlasciwosci_rzeczowej",
    "opisy_rodzajow", "skroty", "powiazania",
)


def _attach_ro(kandydat_p: Path, biezaca_p: Path) -> sqlite3.Connection:
    """Połączenie kandydata (main) z dołączoną bazą bieżącą (biez), obie do odczytu."""
    pol = polacz(kandydat_p)
    pol.execute("ATTACH DATABASE ? AS biez", (f"file:{biezaca_p}?mode=ro",))
    return pol


def _kolumny_schematu(pol: sqlite3.Connection, schemat: str, tabela: str) -> list[str]:
    try:
        return [w[1] for w in pol.execute('PRAGMA %s.table_info("%s")' % (schemat, tabela))]
    except sqlite3.DatabaseError:
        return []


def _info_schematu(pol: sqlite3.Connection, schemat: str, tabela: str) -> list[tuple]:
    """PRAGMA table_info z flagą klucza głównego (kolumna 5 — pozycja w PK, 0 gdy nie)."""
    try:
        return list(pol.execute('PRAGMA %s.table_info("%s")' % (schemat, tabela)))
    except sqlite3.DatabaseError:
        return []


# Klucze naturalne tabel bez zadeklarowanego PRIMARY KEY i bez kolumny `id`
# (sprawdzone na schemacie produkcyjnym — każdy jest jednoznaczny). Bez tego
# wykazu 14 takich tabel dostawało zmyślony klucz „id", którego nie mają, i po
# cichu wypadało z warty zakazu usuwania (R1).
KLUCZE_NATURALNE = {
    "jednostki_identyfikatory": ("jednostka_id",),
    "zakres_spraw_jednostki": ("jednostka_id",),
    "komornicy_dodatkowe": ("jednostka_id",),
    "notariusze_izby": ("klucz",),
    "notariusze_kin": ("klucz",),
    "radcowie_prawni": ("numer_wpisu", "izba"),
    "urzedy_rachunki": ("urzad_id", "numer_rachunku", "rodzaj_rachunku"),
    "zus_placowki": ("nazwa",),
}


def klucz_tabeli(pol: sqlite3.Connection, schemat: str, tabela: str) -> tuple[str, ...]:
    """Kolumny klucza tabeli wedle rzeczywistego schematu (R1).

    Kolejno: zadeklarowany PRIMARY KEY (także złożony), klucz naturalny z wykazu,
    kolumna `id`. Pusta krotka znaczy „brak klucza" — takiej tabeli nie da się
    dopasować wiersz w wiersz, więc pilnujemy jej wyłącznie liczebnością i odciskiem.
    """
    info = _info_schematu(pol, schemat, tabela)
    if not info:
        return ()
    pk = [w[1] for w in sorted((c for c in info if c[5]), key=lambda c: c[5])]
    if pk:
        return tuple(pk)
    kolumny_zbior = {c[1] for c in info}
    naturalny = KLUCZE_NATURALNE.get(tabela)
    if naturalny and all(k in kolumny_zbior for k in naturalny):
        return naturalny
    if "id" in kolumny_zbior:
        return ("id",)
    return ()


def zarzuty_zakresu_biegu(kandydat_p: Path, biezaca_p: Path | None) -> list[str]:
    """Czy bieg zmienił tylko kolumny z zakresu biegu (pkt 3, Z2).

    Dla każdej tabeli biegu: struktura (liczba wierszy) nietknięta, a wiersz w
    wiersz — po kluczu — zmieniać się mogą wyłącznie kolumny dozwolone (kontakt,
    adres, identyfikatory, osoby funkcyjne). Zmiana każdej innej kolumny (nazwa,
    numer, rodzaj, drzewo) jest zarzutem. Obie bazy do odczytu, złączone ATTACH.
    """
    if biezaca_p is None:
        return []
    zarzuty = []
    pol = _attach_ro(kandydat_p, biezaca_p)
    try:
        for t in STRUKTURA_TABELE:
            a = _licz_schematu(pol, "biez", t)
            b = _licz_schematu(pol, "main", t)
            if a >= 0 and b >= 0 and a != b:
                zarzuty.append(
                    "bieg zmienił strukturę tabeli %s: %d → %d wierszy"
                    " (bieg nie dodaje ani nie kasuje instytucji i wydziałów)" % (t, a, b))
        for t, klucz in ZAKRES_BIEGU.items():
            wspolne = set(_kolumny_schematu(pol, "main", t)) & set(_kolumny_schematu(pol, "biez", t))
            if klucz not in wspolne:
                continue
            kontrolowane = sorted(wspolne - _DOZWOLONE_WSPOLNE - {klucz})
            for kol in kontrolowane:
                try:
                    ile = pol.execute(
                        'SELECT COUNT(*) FROM main."%s" m JOIN biez."%s" b ON b."%s" = m."%s"'
                        ' WHERE COALESCE(CAST(m."%s" AS TEXT),\'\')'
                        '    <> COALESCE(CAST(b."%s" AS TEXT),\'\')'
                        % (t, t, klucz, klucz, kol, kol)).fetchone()[0]
                except sqlite3.DatabaseError:
                    continue
                if ile:
                    zarzuty.append(
                        "bieg zmienił kolumnę spoza zakresu: %s.%s (%d wierszy) —"
                        " zmieniają się wyłącznie pola z zakresu biegu (pkt 86)" % (t, kol, ile))
    finally:
        pol.close()
    return zarzuty


def _licz_schematu(pol: sqlite3.Connection, schemat: str, tabela: str) -> int:
    try:
        return int(pol.execute('SELECT COUNT(*) FROM %s."%s"' % (schemat, tabela)).fetchone()[0])
    except sqlite3.Error:
        return -1


def raport_zmian_tabel(kandydat: sqlite3.Connection,
                       biezaca: sqlite3.Connection | None) -> dict:
    """Zmiany tabela po tabeli z liczbą wierszy — do wydania korekt (pkt 3, R6)."""
    raport = {}
    tabele = sorted(set(tabele_do_odciskow(kandydat))
                    | (set(tabele_do_odciskow(biezaca)) if biezaca is not None else set()))
    for t in tabele:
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


def _warunek_klucza(klucz: tuple[str, ...]) -> str:
    """Złączenie po surowych kolumnach klucza (także złożonego).

    Klucz to zadeklarowany PRIMARY KEY albo klucz naturalny z wykazu — kolumny
    niepuste i jednoznaczne. Surowe `m.k = b.k` pozwala SQLite użyć indeksu klucza
    (SEARCH b USING PRIMARY KEY) zamiast pełnego SCAN po obu stronach; owinięcie
    obu stron w COALESCE(CAST(…)) blokowało indeks i zawieszało bieg na tabeli
    `slowa` (482 tys. wierszy) — regresja W1.
    """
    return " AND ".join('m."%s" = b."%s"' % (k, k) for k in klucz)


def zarzuty_zakazu_usuwania(kandydat_p: Path, biezaca_p: Path | None) -> list[str]:
    """Warta zakazu usuwania w biegu (pkt 86, Z3, R1).

    Żadna tabela nie znika i nie traci wiersza; żadne pole żadnej tabeli nie
    przechodzi z wartości w pustkę (porównanie wiersz w wiersz po **rzeczywistym**
    kluczu, także złożonym, każda wspólna kolumna). Obie bazy wyłącznie do odczytu,
    złączone ATTACH.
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
    try:
        tabele_main = {r[0] for r in pol.execute(
            "SELECT name FROM main.sqlite_master WHERE type='table'")}
        tabele_biez = {r[0] for r in pol.execute(
            "SELECT name FROM biez.sqlite_master WHERE type='table'")}
        # (b) Tabela obecna w bieżącej, a nieobecna w kandydacie — usunięta w całości.
        znikniete = sorted(
            t for t in (tabele_biez - tabele_main)
            if not t.startswith("sqlite_") and not t.startswith("karty_szukaj_")
            and not t.startswith("szukaj_"))
        for t in znikniete:
            zarzuty.append("bieg usunął całą tabelę %s (zakaz usuwania, pkt 86)" % t)
        # Ubytek wierszy w tabelach wspólnych.
        wspolne = sorted(t for t in (tabele_main & tabele_biez) if not t.startswith("sqlite_"))
        for t in wspolne:
            a = _licz_schematu(pol, "biez", t)
            b = _licz_schematu(pol, "main", t)
            if a > b >= 0:
                zarzuty.append("bieg usunął wiersze z tabeli %s: %d → %d" % (t, a, b))
        # (a) „Wartość → pustka" — każda wspólna kolumna każdej wspólnej tabeli, po
        # kluczu rzeczywistym (R1). Tabele bez klucza (np. powiazania) pomijamy tu,
        # ale ubytek wierszy i odcisk trzymają je pod wartą.
        oproznione = 0
        for t in wspolne:
            if t.startswith("karty_szukaj") or t.startswith("szukaj"):
                continue
            klucz = klucz_tabeli(pol, "main", t)
            kol_wsp = set(_kolumny_schematu(pol, "main", t)) & set(_kolumny_schematu(pol, "biez", t))
            if not klucz or not all(k in kol_wsp for k in klucz):
                continue
            warunek = _warunek_klucza(klucz)
            for kol in sorted(kol_wsp - set(klucz)):
                with contextlib.suppress(sqlite3.DatabaseError):
                    oproznione += pol.execute(
                        'SELECT COUNT(*) FROM main."%s" m JOIN biez."%s" b ON %s'
                        ' WHERE COALESCE(CAST(b."%s" AS TEXT),\'\') <> \'\''
                        '   AND COALESCE(CAST(m."%s" AS TEXT),\'\') = \'\''
                        % (t, t, warunek, kol, kol)).fetchone()[0]
        # Tabele bez klucza (rachunki, powiazania, słowniki) nie dają się dopasować
        # wiersz w wiersz, więc keyed-warta je pomija. Ubytek liczby wartości
        # niepustych w kolumnie także znaczy „wartość → pustka" (R1, pkt 86):
        # rachunki nie mają klucza naturalnego, a bez tej warty UPDATE rachunki
        # SET numer='' przechodził po cichu.
        for t in wspolne:
            if t.startswith("karty_szukaj") or t.startswith("szukaj"):
                continue
            if klucz_tabeli(pol, "main", t):
                continue
            kol_wsp = (set(_kolumny_schematu(pol, "main", t))
                       & set(_kolumny_schematu(pol, "biez", t)))
            for kol in sorted(kol_wsp):
                with contextlib.suppress(sqlite3.DatabaseError):
                    nb = pol.execute(
                        'SELECT COUNT(*) FROM biez."%s"'
                        ' WHERE COALESCE(CAST("%s" AS TEXT),\'\') <> \'\''
                        % (t, kol)).fetchone()[0]
                    nk = pol.execute(
                        'SELECT COUNT(*) FROM main."%s"'
                        ' WHERE COALESCE(CAST("%s" AS TEXT),\'\') <> \'\''
                        % (t, kol)).fetchone()[0]
                    if nk < nb:
                        oproznione += nb - nk
        if oproznione:
            zarzuty.append(
                "bieg opróżnił pola (wartość → pustka): %d — zakaz z pkt 86" % oproznione)
        # (c) Klucze wierszy bieżącej muszą być obecne w kandydacie; w tabelach
        # struktury nie może pojawić się nowy klucz (R2, pkt 3.2, 86).
        zarzuty += _zarzuty_kluczy(pol, wspolne)
    finally:
        pol.close()
    return zarzuty


def _zarzuty_kluczy(pol: sqlite3.Connection, wspolne: list[str]) -> list[str]:
    """Znikające i nowe klucze (R2).

    Klucz obecny w bieżącej, a nieobecny w kandydacie, znaczy usunięty albo
    przenumerowany wiersz — zarzut dla każdej tabeli z kluczem. Nowy klucz
    w kandydacie jest zarzutem w tabelach struktury (bieg nie dodaje instytucji
    ani wydziałów), więc podmiana `id` przy tej samej liczbie wierszy nie ujdzie.
    """
    zarzuty = []
    for t in wspolne:
        if t.startswith("karty_szukaj") or t.startswith("szukaj"):
            continue
        klucz = klucz_tabeli(pol, "main", t)
        kol_wsp = set(_kolumny_schematu(pol, "main", t)) & set(_kolumny_schematu(pol, "biez", t))
        if not klucz or not all(k in kol_wsp for k in klucz):
            continue
        warunek = _warunek_klucza(klucz)
        # LEFT JOIN + IS NULL zamiast skorelowanego NOT EXISTS: pozwala SQLite
        # zbudować automatyczny indeks pokrywający na tabeli dołączanej (SEARCH m
        # USING AUTOMATIC COVERING INDEX) zamiast SCAN po obu stronach — regresja
        # W1 na radcowie_prawni (122,7 s) i adwokaci (43,7 s). Anty-złączenie po
        # pierwszej kolumnie klucza: k[0] jest niepuste, więc IS NULL oznacza brak
        # dopasowania, nie NULL w danych.
        k0 = klucz[0]
        with contextlib.suppress(sqlite3.DatabaseError):
            znikniete = pol.execute(
                'SELECT COUNT(*) FROM biez."%s" b LEFT JOIN main."%s" m ON %s'
                ' WHERE m."%s" IS NULL' % (t, t, warunek, k0)).fetchone()[0]
            if znikniete:
                zarzuty.append(
                    "bieg zgubił klucze wierszy tabeli %s: %d (usunięcie albo"
                    " przenumerowanie — zakaz z pkt 86, 3.2)" % (t, znikniete))
        if t in STRUKTURA_TABELE:
            with contextlib.suppress(sqlite3.DatabaseError):
                nowe = pol.execute(
                    'SELECT COUNT(*) FROM main."%s" m LEFT JOIN biez."%s" b ON %s'
                    ' WHERE b."%s" IS NULL' % (t, t, warunek, k0)).fetchone()[0]
                if nowe:
                    zarzuty.append(
                        "bieg dołożył klucze wierszy do tabeli struktury %s: %d"
                        " (bieg nie dodaje instytucji ani wydziałów — pkt 3.2)" % (t, nowe))
    return zarzuty


def zarzuty_tabel_zamknietych_biegu(kandydat_p: Path, biezaca_p: Path | None) -> list[str]:
    """Tabele zamknięte w biegu mają odcisk równy bieżącej (R5).

    Bieg zmienia wyłącznie kontakt, adres, identyfikatory i osoby funkcyjne (3.3).
    Warstwa prawna, właściwość i powiązania stoją nietknięte — każda zmiana treści
    albo liczby wierszy tych tabel jest zarzutem, także dopisany wiersz i podmiana
    kolumny spoza kontaktu (np. `sciezki_odwolawcze.organ_id`, `wlasciwosc.teryt`).
    """
    if biezaca_p is None:
        return []
    zarzuty = []
    kand = polacz(kandydat_p)
    biez = polacz(biezaca_p)
    try:
        obecne = obiekty(kand) | obiekty(biez)
        for t in BIEG_TABELE_ZAMKNIETE:
            if t not in obecne:
                continue
            a, b = licz(biez, t), licz(kand, t)
            if a >= 0 and b >= 0 and a != b:
                zarzuty.append(
                    "bieg zmienił liczbę wierszy tabeli zamkniętej %s: %d → %d"
                    " (bieg nie rusza warstwy prawnej ani właściwości — pkt 3)" % (t, a, b))
                continue
            if odcisk_tabeli(kand, t) != odcisk_tabeli(biez, t):
                zarzuty.append(
                    "bieg zmienił treść tabeli zamkniętej %s — poza zakresem biegu"
                    " (pkt 3: nie nazwy, nie struktura, nie warstwy prawne)" % t)
    finally:
        kand.close()
        biez.close()
    return zarzuty


def zarzuty_nazw_biegu(kandydat_p: Path, biezaca_p: Path | None) -> list[str]:
    """Bieg zmienia w tabelach kontaktowych spoza rdzenia tylko pola dozwolone (R5, 3.3).

    Rdzeniowe siedem tabel pilnuje `zarzuty_zakresu_biegu` (lista pól dozwolonych);
    tu — tabele kontaktowe spoza rdzenia (komornicy, notariusze, adwokaci, izby,
    radcowie, identyfikatory, ZUS). Zamiast samego zakazu nazw sprawdzamy **wykaz
    kolumn dozwolonych** (`KONTAKT_ZASTANE_DOZWOLONE`): kontakt, adres,
    identyfikatory, źródło wolno; każda inna kolumna (numer, status, rewir, sąd,
    powiązanie) jest chroniona. Nazwy raportujemy osobnym komunikatem.
    """
    if biezaca_p is None:
        return []
    zarzuty = []
    pol = _attach_ro(kandydat_p, biezaca_p)
    try:
        for t in KONTAKT_ZASTANE:
            klucz = klucz_tabeli(pol, "main", t)
            wspolne = set(_kolumny_schematu(pol, "main", t)) & set(_kolumny_schematu(pol, "biez", t))
            if not klucz or not all(k in wspolne for k in klucz):
                continue
            dozwolone = KONTAKT_ZASTANE_DOZWOLONE.get(t, frozenset())
            kontrolowane = sorted(wspolne - dozwolone - set(klucz))
            warunek = _warunek_klucza(klucz)
            for kol in kontrolowane:
                with contextlib.suppress(sqlite3.DatabaseError):
                    ile = pol.execute(
                        'SELECT COUNT(*) FROM main."%s" m JOIN biez."%s" b ON %s'
                        ' WHERE COALESCE(CAST(m."%s" AS TEXT),\'\')'
                        '    <> COALESCE(CAST(b."%s" AS TEXT),\'\')'
                        % (t, t, warunek, kol, kol)).fetchone()[0]
                    if ile:
                        if kol in KOLUMNY_NAZW:
                            zarzuty.append(
                                "bieg zmienił nazwę spoza zakresu: %s.%s (%d wierszy) —"
                                " bieg nie rusza nazw (pkt 3)" % (t, kol, ile))
                        else:
                            zarzuty.append(
                                "bieg zmienił kolumnę spoza zakresu: %s.%s (%d wierszy) —"
                                " tabele kontaktowe zmieniają tylko pola dozwolone (R5, pkt 3)"
                                % (t, kol, ile))
    finally:
        pol.close()
    return zarzuty


def zarzuty_schematu_biegu(kandydat_p: Path, biezaca_p: Path | None) -> list[str]:
    """Zmiana schematu w biegu to zarzut (R4, pkt 86).

    Bieg to podmiana wartości, nie przebudowa układu. Zdjęta kolumna (np.
    `karty.edoreczenia`) i każda inna zmiana `sqlite_master` są zarzutem; zdjęte
    kolumny wyliczamy z nazwy, resztę łapie różnica pełnego odcisku schematu.
    """
    if biezaca_p is None:
        return []
    zarzuty = []
    pol = polacz(kandydat_p)
    try:
        pol.execute("ATTACH DATABASE ? AS biez", (f"file:{biezaca_p}?mode=ro",))
    except sqlite3.Error:
        pol.close()
        return []
    try:
        wspolne = ({r[0] for r in pol.execute(
            "SELECT name FROM main.sqlite_master WHERE type='table'")}
            & {r[0] for r in pol.execute(
                "SELECT name FROM biez.sqlite_master WHERE type='table'")})
        znikniete_kol = []
        for t in sorted(w for w in wspolne if not w.startswith("sqlite_")):
            ubytek = set(_kolumny_schematu(pol, "biez", t)) - set(_kolumny_schematu(pol, "main", t))
            for kol in sorted(ubytek):
                znikniete_kol.append("%s.%s" % (t, kol))
        if znikniete_kol:
            zarzuty.append(
                "bieg zdjął kolumny: %s — zmiana schematu poza biegiem (pkt 86)"
                % ", ".join(znikniete_kol))
    finally:
        pol.close()
    if odcisk_schematu(polacz(kandydat_p)) != odcisk_schematu(polacz(biezaca_p)) and not zarzuty:
        zarzuty.append("bieg zmienił schemat bazy — poza zakresem biegu (pkt 35, 86)")
    return zarzuty


# Katalog roboczy wewnątrz projektu (K4: KATALOG_KANDYDATA z kod/ustawienia.py; do czasu
# jego scalenia — odpowiednik w projekcie). Baza ze źródła prawdy powstaje tu, nie
# w systemowym /tmp (WYMAGANIA-STALE.md 2.3, K2.4, Z4d).
KATALOG_KANDYDATA = _polozenie("KATALOG_KANDYDATA", "DANACO_INSTYTUCJE_KANDYDAT", KORZEN / "kandydat")

# Katalog źródła prawdy (część 4, `kod/zrodlo/`). Warta pomija się tylko wtedy,
# gdy tego katalogu jeszcze nie ma; każdy inny błąd modułu jest zarzutem (Z4c).
KATALOG_ZRODLA = KORZEN / "kod" / "zrodlo"

# Tabele wyłączone z porównania ze źródłem prawdy (Z4a) — z uzasadnieniem:
# indeksy pełnotekstowe i ich tabele cienia są pochodną warstwy scalonej (budowane
# z tych samych wierszy, ale jako indeks, nie dane), a `metryka` niesie znaczniki
# budowy (data, rewizja), które z definicji różnią się między dwiema budowami.
WYJATKI_ZRODLA_PRAWDY = frozenset({"metryka"})


def _tabele_do_porownania(pol: sqlite3.Connection) -> set[str]:
    nazwy = {r[0] for r in pol.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    return {
        t for t in nazwy
        if not t.startswith("sqlite_")
        and not t.startswith("szukaj_") and not t.startswith("karty_szukaj_")
        and t not in ("szukaj", "karty_szukaj")
        and t not in WYJATKI_ZRODLA_PRAWDY
    }


# Dziennik biegów: stempel biegu (`wejscie_na_produkcje.ostempluj`) dopisuje wiersz
# kandydatowi po zbudowaniu, więc warta 91 wymaga tu zawierania wierszy źródła,
# a wiersze dopisane wykazuje w uwadze (zatwierdzenie bada kandydata ze stemplem).
TABELE_DOPISYWANE = frozenset({"biegi_aktualizacji"})


def _wiersze_tabeli(pol: sqlite3.Connection, tabela: str) -> Counter:
    kol = kolumny(pol, tabela)
    sklejka = ", ".join('COALESCE(CAST("%s" AS TEXT), \'\')' % k for k in kol)
    return Counter(pol.execute('SELECT %s FROM "%s"' % (sklejka, tabela)).fetchall())


def _buduj_ze_zestawem(zestaw: Path):
    """Budowa „źródło prawdy + zestaw” tą samą drogą co kandydat biegu (R7, część 4)."""
    from kod.zrodlo.zbuduj_kandydata import zbuduj_kandydata  # noqa: PLC0415 — awaria importu to zarzut

    raport: dict = {}

    def buduj(cel):
        raport.update(zbuduj_kandydata(str(zestaw), str(cel), robocze=KATALOG_KANDYDATA))
        return Path(cel)

    return buduj, raport


def zarzuty_zrodla_prawdy(kandydat_p: Path, buduj=None,
                          zestaw: Path | None = None) -> tuple[list[str], str | None]:
    """Warta: produkcja == zbudowane ze źródła prawdy (pkt 91, Z4).

    Buduje bazę ze źródła prawdy (część 4, `kod/zrodlo.zbuduj_baze`) i porównuje
    treść **wszystkich** tabel obu baz (poza jawnymi wyjątkami); rozjazd tabeli
    albo tabela obecna tylko po jednej stronie jest zarzutem. Uwaga zamiast zarzutu
    wyłącznie wtedy, gdy nie ma katalogu `kod/zrodlo/`; każdy inny błąd importu lub
    budowy jest zarzutem. Baza ze źródła powstaje w katalogu projektu (KATALOG_KANDYDATA).
    `buduj` wstrzykiwane w teście na atrapie.

    Z `zestaw` warta buduje „źródło + zestaw” (`zbuduj_kandydata`) — kandydat
    wydania niesie zestaw jeszcze niezapisany w źródle prawdy (pkt 96), więc dowodem
    jest równość z tą budową: poza zestawem kandydat nie ma żadnej innej zmiany.
    """
    raport_zestawu: dict = {}
    if buduj is None:
        if not KATALOG_ZRODLA.exists():
            return [], "źródło prawdy jeszcze nie wpięte (brak %s) — warta pominięta" % KATALOG_ZRODLA
        try:
            if zestaw is not None:
                buduj, raport_zestawu = _buduj_ze_zestawem(Path(zestaw))
            else:
                from kod.zrodlo import zbuduj_baze as buduj  # type: ignore  # noqa: PLC0415 — awaria importu to zarzut
        except Exception as blad:  # noqa: BLE001 — każda awaria modułu części 4 to zarzut warty 91
            return ["moduł źródła prawdy (kod/zrodlo) nie daje się wczytać: %s" % blad], None
    KATALOG_KANDYDATA.mkdir(parents=True, exist_ok=True)
    katalog = Path(tempfile.mkdtemp(prefix="zrodlo-prawdy-", dir=str(KATALOG_KANDYDATA)))
    cel = katalog / "ze-zrodla.db"
    try:
        buduj(cel)
    except Exception as blad:  # noqa: BLE001 — każda awaria budowy to zarzut warty 91
        shutil.rmtree(katalog, ignore_errors=True)
        return ["budowa bazy ze źródła prawdy nie powiodła się: %s" % blad], None
    zarzuty: list[str] = []
    uwagi: list[str] = []
    try:
        ze_zrodla = polacz(cel)
        kand = polacz(kandydat_p)
        tab_z = _tabele_do_porownania(ze_zrodla)
        tab_k = _tabele_do_porownania(kand)
        for t in sorted(tab_z - tab_k):
            zarzuty.append("tabela ze źródła prawdy nieobecna w kandydacie: %s" % t)
        for t in sorted(tab_k - tab_z):
            zarzuty.append("tabela kandydata nieobecna w źródle prawdy: %s" % t)
        for t in sorted(tab_z & tab_k):
            if t in TABELE_DOPISYWANE:
                w_zrodle, w_kandydacie = _wiersze_tabeli(ze_zrodla, t), _wiersze_tabeli(kand, t)
                if w_zrodle - w_kandydacie:
                    zarzuty.append("produkcja różni się od zbudowanej ze źródła prawdy: tabela"
                                   " %s (brak %d wierszy źródła)"
                                   % (t, sum((w_zrodle - w_kandydacie).values())))
                elif w_kandydacie - w_zrodle:
                    uwagi.append("%s: %d wierszy dopisanych poza źródłem (stempel biegu)"
                                 % (t, sum((w_kandydacie - w_zrodle).values())))
                continue
            oz, ok = odcisk_tabeli(ze_zrodla, t), odcisk_tabeli(kand, t)
            if oz != ok:
                zarzuty.append(
                    "produkcja różni się od zbudowanej ze źródła prawdy: tabela %s" % t)
        ze_zrodla.close()
        kand.close()
    finally:
        shutil.rmtree(katalog, ignore_errors=True)
    if raport_zestawu and zestaw is not None:
        uwagi.insert(0, "warta źródła prawdy (pkt 91) wobec budowy „źródło + zestaw” %s:"
                        " naniesionych %s, odrzuconych %s"
                     % (Path(zestaw).name, raport_zestawu.get("naniesione"),
                        raport_zestawu.get("odrzucone")))
    return zarzuty, ("; ".join(uwagi) if uwagi else None)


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
    try:
        from kod.korekty import nanies  # noqa: PLC0415 — awaria importu to zarzut warty 69
    except Exception as blad:  # noqa: BLE001 — każda awaria wczytania wykazu to zarzut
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


# Rejestr TERYT (pkt 29, Z5, R8). Część 3 składa go z GUS w CSV (XML wyklucza
# .gitignore): TERC — jednostki podziału (gmina, powiat, województwo), SIMC —
# miejscowości. Położenie idzie za K4: <pobrania>/_calosc/teryt/<data>/TERC.csv
# i SIMC.csv (pkt 89), a KATALOG_POBRAN, KATALOG_DANYCH z kod/ustawienia.py; do
# czasu ich scalenia — ze zmiennych środowiska albo z projektu. Brak rejestru to
# uwaga, nie zarzut (automatyka zależna go pobierze).
KATALOG_DANYCH = _polozenie("KATALOG_DANYCH", "DANACO_INSTYTUCJE_DANE", KORZEN / "dane")
KATALOG_POBRAN = _polozenie("KATALOG_POBRAN", "DANACO_INSTYTUCJE_POBRANIA",
                            KORZEN / "kandydat" / "pobrania")
TERYT_SIMC = KATALOG_DANYCH / "teryt" / "simc.csv"
TERYT_TERC = KATALOG_DANYCH / "teryt" / "terc.csv"


def _znajdz_plik_teryt(nazwa: str) -> Path | None:
    """Najświeższy plik rejestru TERYT wedle układu K4 (pkt 89), po nazwie bez wielkości liter.

    Kolejność: `<pobrania>/_calosc/teryt/<data>/<NAZWA>` (najnowsza data), potem
    `KATALOG_DANYCH/teryt/<nazwa>` — zgodność z częścią 3 uzgodniona w raporcie.
    """
    kalendarz = KATALOG_POBRAN / "_calosc" / "teryt"
    if kalendarz.is_dir():
        for data in sorted((p for p in kalendarz.iterdir() if p.is_dir()), reverse=True):
            for plik in data.iterdir():
                if plik.is_file() and plik.name.lower() == nazwa.lower():
                    return plik
    plaski = KATALOG_DANYCH / "teryt" / nazwa.lower()
    return plaski if plaski.exists() else None


def _domyslny_terc() -> Path:
    return _znajdz_plik_teryt("TERC.csv") or TERYT_TERC


def _domyslny_simc() -> Path:
    return _znajdz_plik_teryt("SIMC.csv") or TERYT_SIMC


def _wczytaj_csv(sciezka: Path) -> tuple[list[str], list[dict]]:
    # utf-8-sig — urzędowe pliki GUS zaczynają się od BOM; bez tego pierwszy
    # nagłówek („WOJ") czytał się jako „﻿WOJ" i cała kolumna była nierozpoznana (R8).
    with sciezka.open(encoding="utf-8-sig", newline="") as plik:
        proba = plik.read(4096)
        plik.seek(0)
        rozdzielnik = ";" if proba.count(";") >= proba.count(",") else ","
        czytnik = csv.DictReader(plik, delimiter=rozdzielnik)
        wiersze = list(czytnik)
        return list(czytnik.fieldnames or []), wiersze


def _kolumna(naglowki: list[str], *kandydaci: str) -> str | None:
    male = {h.lower(): h for h in naglowki}
    for k in kandydaci:
        if k.lower() in male:
            return male[k.lower()]
    return None


def _norm_nazwa(wartosc) -> str:
    """Nazwa gminy/powiatu/województwa do porównania: bez obramowań, bez wielkości liter."""
    return " ".join(str(wartosc or "").split()).casefold()


def _wczytaj_terc(terc: Path) -> tuple[dict, dict, dict, str | None]:
    """Z TERC-a mapy: gmina (kod 7-cyfrowy → nazwa), powiat ((WOJ,POW) → nazwa),
    województwo (WOJ → nazwa). Kolumny wedle urzędowego pliku GUS
    (WOJ;POW;GMI;RODZ;NAZWA;NAZWA_DOD;STAN_NA)."""
    naglowki, wiersze = _wczytaj_csv(terc)
    kw = _kolumna(naglowki, "woj")
    kp = _kolumna(naglowki, "pow")
    kg = _kolumna(naglowki, "gmi")
    kr = _kolumna(naglowki, "rodz", "rodz_gmi")
    kn = _kolumna(naglowki, "nazwa")
    if not all((kw, kn)):
        return {}, {}, {}, ("rejestr TERC bez rozpoznanych kolumn (nagłówki: %s)"
                            % ", ".join(naglowki))
    gminy, powiaty, woj = {}, {}, {}
    for w in wiersze:
        woj_k = str(w.get(kw, "")).strip()
        pow_k = str(w.get(kp, "") if kp else "").strip()
        gmi_k = str(w.get(kg, "") if kg else "").strip()
        rodz_k = str(w.get(kr, "") if kr else "").strip()
        nazwa = str(w.get(kn, "")).strip()
        if not woj_k:
            continue
        if not pow_k and not gmi_k:
            woj[woj_k.zfill(2)] = nazwa
        elif pow_k and not gmi_k:
            powiaty[(woj_k.zfill(2), pow_k.zfill(2))] = nazwa
        elif gmi_k and rodz_k:
            kod = woj_k.zfill(2) + pow_k.zfill(2) + gmi_k.zfill(2) + rodz_k
            gminy[kod] = nazwa
    return gminy, powiaty, woj, None


def _karty_teryt(pol: sqlite3.Connection) -> dict:
    """Karta → (teryt_siedziby, gmina, wojewodztwo, powiat, teryt_miejscowosci) — teksty, bez NULL."""
    kol = kolumny(pol, "karty")
    pola = ["teryt_siedziby", "gmina", "wojewodztwo", "powiat", "teryt_miejscowosci"]
    wybor = ", ".join('COALESCE(CAST("%s" AS TEXT), \'\')' % k if k in kol else "''" for k in pola)
    return {r[0]: tuple(str(x).strip() for x in r[1:])
            for r in pol.execute("SELECT id, %s FROM karty" % wybor)}


# Pozycje wartości w krotce `_karty_teryt` dla rodzaju niezgodności TERC.
_POLE_TERYT = {"gmina": 1, "wojewodztwo": 2, "powiat": 3}


def _klasa_teryt(rodzaj: str, kod: str, karta_k: tuple, karta_b: tuple | None) -> str:
    """Czy niezgodność z rejestrem jest regresją (`nowa`), czy stanem bazy bieżącej.

    `zastana` — ten sam kod i ta sama nazwa w bazie bieżącej; `brak_nazwy` — nazwa
    pusta i niezmieniona, a kod nadany albo zmieniony (uzupełnienie, pkt 100);
    `sygnal` — nazwa niepusta i niezmieniona, a kod nadany albo zmieniony: do
    sprawdzenia w całości przy weryfikacji (pkt 109.2 p. 5). Każda niezgodność
    wywołana zmianą nazwy albo wartością, której baza bieżąca nie znała, jest nowa.
    """
    if karta_b is None:
        return "nowa"
    if rodzaj in ("spoza", "simc"):
        pozycja = 0 if rodzaj == "spoza" else 4
        return "zastana" if karta_b[pozycja].zfill(7) == kod else "nowa"
    pozycja = _POLE_TERYT[rodzaj]
    if karta_k[pozycja] != karta_b[pozycja]:
        return "nowa"
    if karta_b[0].zfill(7) == kod and karta_b[0]:
        return "zastana"
    return "brak_nazwy" if not karta_k[pozycja] else "sygnal"


def zarzuty_teryt(kandydat: sqlite3.Connection, simc: Path | None = None,
                  terc: Path | None = None,
                  biezaca: sqlite3.Connection | None = None) -> tuple[list[str], str | None]:
    """Warta TERYT (pkt 29, Z5).

    `teryt_siedziby` to kod gminy TERC (WOJ+POW+GMI+RODZ, 7 cyfr — Białogard
    `3201011`): sprawdzany wobec rejestru TERC, a nazwa gminy, województwo i powiat
    wobec kolumn karty (`gmina`, `wojewodztwo`, `powiat`). `teryt_miejscowosci` to
    kod SIMC (SYM — Białogard `0949690`): sprawdzany wobec rejestru SIMC. Brak
    rejestru — uwaga, nie zarzut. Kolumny wedle urzędowych plików GUS.

    Z bazą bieżącą zarzutem jest tylko niezgodność nowa (`_klasa_teryt`); stan
    zastany, brak nazwy przy nadanym kodzie i sygnał do weryfikacji idą do uwagi
    z liczbami — tak jak błąd zastany w warcie sum kontrolnych.
    """
    simc = simc or _domyslny_simc()
    terc = terc or _domyslny_terc()
    if not simc.exists() and not terc.exists():
        return [], "rejestr TERYT (TERC/SIMC) niewpięty: %s — warta pominięta" % terc.parent

    try:
        karty_k = _karty_teryt(kandydat)
        karty_b = _karty_teryt(biezaca) if biezaca is not None else {}
    except sqlite3.DatabaseError as blad:
        return ["nie udało się odczytać teryt_siedziby: %s" % blad], None
    zarzuty: list[str] = []
    klasy: dict[str, Counter] = {"zastana": Counter(), "brak_nazwy": Counter(),
                                 "sygnal": Counter()}

    def rozlicz(rodzaj: str, kid, kod: str, opis: str, nowe: list[str]) -> None:
        klasa = (_klasa_teryt(rodzaj, kod, karty_k[kid], karty_b.get(kid))
                 if biezaca is not None else "nowa")
        if klasa == "nowa":
            nowe.append(opis)
        else:
            klasy[klasa][rodzaj] += 1

    # ── TERC: kod gminy siedziby, nazwa gminy, województwo, powiat ──
    if terc.exists():
        gminy, powiaty, woj, blad_terc = _wczytaj_terc(terc)
        if blad_terc:
            zarzuty.append(blad_terc)
        else:
            spoza: list[str] = []
            zla: dict[str, list[str]] = {"gmina": [], "wojewodztwo": [], "powiat": []}
            for kid, (kod_r, gmina_k, woj_k, pow_k, _) in karty_k.items():
                if not kod_r:
                    continue
                kod = kod_r.zfill(7)
                if kod not in gminy:
                    rozlicz("spoza", kid, kod, kod, spoza)
                    continue
                wzorce = (("gmina", gmina_k, gminy[kod]),
                          ("wojewodztwo", woj_k, woj.get(kod[:2])),
                          ("powiat", pow_k, powiaty.get((kod[:2], kod[2:4]))))
                for rodzaj, wartosc, nazwa in wzorce:
                    if nazwa is not None and _norm_nazwa(wartosc) != _norm_nazwa(nazwa):
                        rozlicz(rodzaj, kid, kod, "%s: karta=%s TERC=%s" % (kod, wartosc, nazwa),
                                zla[rodzaj])
            if spoza:
                zarzuty.append("kody TERC siedziby spoza rejestru: %d (np. %s)"
                               % (len(spoza), ", ".join(sorted(set(spoza))[:3])))
            for rodzaj, tekst in (("gmina", "nazwa gminy niezgodna z TERC"),
                                  ("wojewodztwo", "województwo niezgodne z TERC"),
                                  ("powiat", "powiat niezgodny z TERC")):
                if zla[rodzaj]:
                    zarzuty.append("%s: %d (np. %s)"
                                   % (tekst, len(zla[rodzaj]), "; ".join(zla[rodzaj][:2])))

    # ── SIMC: kod miejscowości ──
    if simc.exists() and "teryt_miejscowosci" in kolumny(kandydat, "karty"):
        naglowki, wiersze = _wczytaj_csv(simc)
        kol_sym = _kolumna(naglowki, "sym")
        if not kol_sym:
            zarzuty.append("rejestr SIMC bez kolumny SYM (nagłówki: %s)" % ", ".join(naglowki))
        else:
            znane = {str(w[kol_sym]).strip().zfill(7) for w in wiersze if w.get(kol_sym)}
            obce: list[str] = []
            for kid, krotka in karty_k.items():
                kod = krotka[4].zfill(7)
                if krotka[4] and kod not in znane:
                    rozlicz("simc", kid, kod, kod, obce)
            if obce:
                zarzuty.append("kody SIMC miejscowości spoza rejestru: %d (np. %s)"
                               % (len(obce), ", ".join(sorted(set(obce))[:3])))

    uwaga = None
    if biezaca is not None and any(klasy.values()):
        opisy = {"zastana": "stan zastany (ta sama niezgodność w bazie bieżącej)",
                 "brak_nazwy": "brak nazwy przy nadanym albo zmienionym kodzie (pkt 100)",
                 "sygnal": "sygnał do weryfikacji — kod nadany albo zmieniony przy"
                           " niezmienionej nazwie niezgodnej z TERC (pkt 109.2 p. 5)"}
        czesci = []
        for klasa, licznik in klasy.items():
            if licznik:
                czesci.append("%s: %s" % (opisy[klasa], ", ".join(
                    "%s %d" % (r, n) for r, n in sorted(licznik.items()))))
        uwaga = "TERYT bez regresji — " + "; ".join(czesci)
    return zarzuty, uwaga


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


def _jednostki_repo() -> list[Path]:
    """Pliki jednostek w repozytorium — z `git ls-files`, niezależnie od katalogu (Z6).

    Obejmuje `*.service`, `*.timer` i wzory `*.service.wzor`. Część 7 składa je
    w różnych katalogach (`kod/aktualizacja/systemd/`, `kod/usluga/`), więc
    warta nie może patrzeć w jeden katalog.
    """
    try:
        wyj = subprocess.run(
            ["git", "ls-files", "*.service", "*.timer", "*.service.wzor"],
            capture_output=True, text=True, check=False, cwd=str(KORZEN))
    except OSError:
        return []
    return [KORZEN / w for w in wyj.stdout.split() if w]


def _nazwa_jednostki(plik: Path) -> str:
    """Nazwa działającej jednostki: wzorzec `.service.wzor` traci przyrostek `.wzor`."""
    return plik.name[:-5] if plik.name.endswith(".wzor") else plik.name


def _dropiny_repo(plik: Path) -> list[Path]:
    """Drop-iny jednostki w repozytorium: `<nazwa jednostki>.d/*.conf` obok pliku (R9).

    `systemctl cat` skleja jednostkę główną z drop-inami, więc strona repozytorium
    musi je doliczyć — inaczej działająca jednostka z drop-inem pamięci (pkt 59)
    zawsze wygląda na rozjechaną.
    """
    katalog = plik.with_name(_nazwa_jednostki(plik) + ".d")
    if not katalog.is_dir():
        return []
    return sorted(p for p in katalog.iterdir() if p.suffix == ".conf" and p.is_file())


def zarzuty_jednostek_systemd(cat=_systemctl_cat, pliki=None,
                              dropiny=_dropiny_repo) -> tuple[list[str], str | None]:
    """Warta: jednostki systemd w repozytorium zgodne z działającymi (pkt 61, Z6, R9).

    Wyłącznie odczyt (`systemctl cat`), nic nie zmienia. Obejmuje każdą jednostkę
    w repozytorium (`git ls-files` po `*.service`, `*.timer`, `*.service.wzor`,
    z odwzorowaniem nazwy) **wraz z jej drop-inami** (`*.service.d/*.conf`), bo
    `systemctl cat` skleja je z jednostką główną. Jednostka niezainstalowana na
    serwerze — uwaga; inna treść — zarzut. `cat`, `pliki` i `dropiny` wstrzykiwane w teście.
    """
    pliki = _jednostki_repo() if pliki is None else pliki
    if not pliki:
        return [], "brak jednostek systemd w repozytorium — warta pominięta"
    zarzuty, pominiete = [], []
    for plik in sorted(pliki, key=lambda p: p.name):
        nazwa = _nazwa_jednostki(plik)
        systemowa = cat(nazwa)
        if systemowa is None:
            pominiete.append(nazwa)
            continue
        czesci = [plik.read_text(encoding="utf-8")]
        czesci += [d.read_text(encoding="utf-8") for d in dropiny(plik)]
        if istotne_wiersze("\n".join(czesci)) != istotne_wiersze(systemowa):
            zarzuty.append("jednostka systemd rozjechana z działającą: %s" % nazwa)
    uwaga = ("jednostki nieobecne na serwerze (bieg poza serwerem?): %s" % ", ".join(pominiete)
             if pominiete else None)
    return zarzuty, uwaga


def odciski_jednostek(cat=_systemctl_cat, pliki=None,
                      dropiny=_dropiny_repo) -> dict[str, tuple[str, str | None]]:
    """Nazwa jednostki → (odcisk z repozytorium, odcisk działającej) — do wykazu świadomych zmian.

    Te same wiersze znaczące, które porównuje `zarzuty_jednostek_systemd`: jednostka
    z drop-inami po stronie repozytorium, `systemctl cat` po stronie działającej.
    """
    pliki = _jednostki_repo() if pliki is None else pliki
    wynik = {}
    for plik in pliki:
        nazwa = _nazwa_jednostki(plik)
        czesci = [plik.read_text(encoding="utf-8")]
        czesci += [d.read_text(encoding="utf-8") for d in dropiny(plik)]
        systemowa = cat(nazwa)
        wynik[nazwa] = (swiadome_zmiany.odcisk_tekstu(istotne_wiersze("\n".join(czesci))),
                        None if systemowa is None
                        else swiadome_zmiany.odcisk_tekstu(istotne_wiersze(systemowa)))
    return wynik


# Jeden format każdego pola (pkt 101, Z8, R10). Wzory kanoniczne z WYMAGANIA-STALE.md 7.
# Pole wielokrotne rozdzielone dokładnie „; " — wzór obejmuje cały wpis, więc pilnuje
# separatora i nie obcina wartości: „a;b" (bez odstępu) i „ a" (odstęp na brzegu) są zarzutem.
RE_NIP = re.compile(r"^\d{10}$")
RE_REGON = re.compile(r"^(\d{9}|\d{14})$")
RE_TERYT = re.compile(r"^\d{7}$")
# TERYT jednostki (obszar właściwości) jest na poziomie TERC: województwo (2),
# powiat (4) albo gmina (7). Warta nie może czerwienić 314 poprawnych 4-cyfrowych
# kodów powiatów starostw (R10b); kilka po „; ".
_TJ = r"(?:\d{2}|\d{4}|\d{7})"
RE_TERYT_JEDN = re.compile(r"^%s(?:; %s)*$" % (_TJ, _TJ))
# E-mail (pkt 39): jeden adres bez odstępów i średnika; kilka po „; ".
_EMAIL = r"[^@\s;]+@[^@\s;]+\.[^@\s;]+"
RE_EMAIL = re.compile(r"^%s(?:; %s)*$" % (_EMAIL, _EMAIL))

# Skrytka ePUAP: ścieżka od ukośnika, człony bez odstępów. Adresy bywają
# dwu- i trzyczłonowe (`/nazwa`, `/nazwa/SkrytkaESP`, `/nazwa/Skrytka/Domy`),
# a jednostka miewa dwie skrytki naraz — rozdzielone „; ", jak telefony.
# Wada skrytek była powodem przeglądu z 21.09.2026 (cudze skrzynki na ośmiu
# kartach), a warta kształtu tych pól dotąd nie istniała.
# Cztery człony, choć najgłębsza spotykana skrytka ma trzy (`/UMKOLNO/Skrytka/Domy`):
# margines jednego członu, żeby reguła nie czerwieniła poprawnego adresu tylko
# dlatego, że urząd zagnieździł skrytkę o poziom głębiej. Wady, o które chodzi
# — adres pocztowy, e-mail, ukośnik odwrotny, pusty człon — łapie tak samo.
_EPUAP = r"/[A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+){0,3}"
RE_EPUAP = re.compile(r"^%s(?:; %s)*$" % (_EPUAP, _EPUAP))
# Adres do e-Doręczeń (ADE): AE:PL-NNNNN-NNNNN-LLLLL-NN.
_ADE = r"AE:PL-\d{5}-\d{5}-[A-Z]{5}-\d{2}"
RE_ADE = re.compile(r"^%s(?:; %s)*$" % (_ADE, _ADE))

# Dwucyfrowe strefy numeracyjne stacjonarne (plan numeracji krajowej). Numer
# zaczynający się od strefy grupujemy 2-3-2-2, każdy inny (komórkowy) 3-3-3 (R10c).
# Wykaz równy `kod/korekty/pola_tekstowe.KIERUNKOWE` i `kod/poprawki/telefon.py`
# (test zgodności): 26 (resort obrony) i 47 (Policja) to strefy stacjonarne.
STREFY_STACJONARNE = frozenset({
    "12", "13", "14", "15", "16", "17", "18", "22", "23", "24", "25", "26", "29",
    "32", "33", "34", "41", "42", "43", "44", "46", "47", "48", "52", "54", "55",
    "56", "58", "59", "61", "62", "63", "65", "67", "68", "71", "74", "75",
    "76", "77", "81", "82", "83", "84", "85", "86", "87", "89", "91", "94", "95",
})


def _telefon_kanoniczny(cyfry: str) -> str | None:
    """Kanoniczny zapis polskiego numeru z 9 cyfr wedle planu numeracji.

    Strefowy (dwie pierwsze cyfry to strefa stacjonarna) → `+48 22 270 70 69`
    (2-3-2-2); komórkowy → `+48 660 558 097` (3-3-3). Zwraca None dla wejścia,
    które nie jest 9 cyframi.
    """
    if len(cyfry) != 9 or not cyfry.isdigit():
        return None
    if cyfry[:2] in STREFY_STACJONARNE:
        return "+48 %s %s %s %s" % (cyfry[:2], cyfry[2:5], cyfry[5:7], cyfry[7:9])
    return "+48 %s %s %s" % (cyfry[:3], cyfry[3:6], cyfry[6:9])


def telefon_ok(wartosc: str) -> bool:
    """Czy wartość telefonu/faksu jest w formacie kanonicznym, z grupowaniem wedle planu (R10c).

    Każdy człon (rozdzielony dokładnie „; ") musi zaczynać się `+48 `, mieć 9 cyfr
    i być zgrupowany tak, jak wynika z planu numeracji dla jego strefy — zapis
    stacjonarny na numerze komórkowym (i odwrotnie) jest niezgodny.
    """
    tekst = str(wartosc)
    for czesc in tekst.split("; "):
        if not czesc.startswith("+48 "):
            return False
        cyfry = czesc[4:].replace(" ", "")
        if _telefon_kanoniczny(cyfry) != czesc:
            return False
    return True


def _re_ok(wzor):
    return lambda w: wzor.match(str(w)) is not None


_OPIS_TEL = "telefon — +48, strefowy 2-3-2-2 albo komórkowy 3-3-3, kilka po „; ”"
_OPIS_FAKS = "faks — +48, strefowy 2-3-2-2 albo komórkowy 3-3-3, kilka po „; ”"
_OPIS_MAIL = "e-mail — adres, kilka po „; ”"
_OPIS_EPUAP = "skrytka ePUAP — ścieżka od ukośnika, kilka po „; ”"
_OPIS_ADE = "adres e-Doręczeń — AE:PL-NNNNN-NNNNN-LLLLL-NN, kilka po „; ”"
# Tabele warstwy scalonej i zastanej niosące telefon/faks/e-mail. `osoby` i
# `osoby_funkcyjne` nie mają kolumny faks — warta pomija kolumny nieobecne.
_TABELE_KONTAKT = ("karty", "komorki", "wydzialy", "osoby",
                   "osoby_funkcyjne", "jednostki", "urzedy")


def _formaty_pol() -> tuple:
    """(tabela, kolumna, predykat, opis) dla każdego pola o formacie kanonicznym (R10).

    Predykat zwraca True dla wartości zgodnej. Objęte są też tabele zastane spoza
    warstwy scalonej: telefony/e-maile komorników, notariuszy, adwokatów, izb,
    a także identyfikatory JST urzędów i identyfikatory instytucji.
    """
    wykaz = []
    for t in _TABELE_KONTAKT:
        wykaz.append((t, "telefon", telefon_ok, _OPIS_TEL))
        wykaz.append((t, "faks", telefon_ok, _OPIS_FAKS))
        wykaz.append((t, "email", _re_ok(RE_EMAIL), _OPIS_MAIL))
    # Tabele zastane z polami kontaktowymi o własnych nazwach kolumn (R10a).
    wykaz.append(("komornicy_dodatkowe", "telefony", telefon_ok, _OPIS_TEL))
    wykaz.append(("komornicy_dodatkowe", "emaile", _re_ok(RE_EMAIL), _OPIS_MAIL))
    for t in ("notariusze_izby", "notariusze_kin"):
        wykaz.append((t, "telefon", telefon_ok, _OPIS_TEL))
        wykaz.append((t, "faks", telefon_ok, _OPIS_FAKS))
        wykaz.append((t, "email", _re_ok(RE_EMAIL), _OPIS_MAIL))
    wykaz.append(("adwokaci", "email", _re_ok(RE_EMAIL), _OPIS_MAIL))
    wykaz.append(("izby_komornicze", "telefon", telefon_ok, _OPIS_TEL))
    wykaz.append(("izby_komornicze", "email", _re_ok(RE_EMAIL), _OPIS_MAIL))
    # NIP i REGON — warstwa scalona i zastana (w tym identyfikatory JST urzędów).
    for t in ("karty", "jednostki", "urzedy"):
        wykaz.append((t, "nip", _re_ok(RE_NIP), "NIP — 10 cyfr"))
        wykaz.append((t, "regon", _re_ok(RE_REGON), "REGON — 9 albo 14 cyfr"))
    # Skrytki: ePUAP i adres e-Doręczeń — warstwa scalona i zastana.
    for t in ("karty", "jednostki", "urzedy"):
        wykaz.append((t, "epuap", _re_ok(RE_EPUAP), _OPIS_EPUAP))
    wykaz.append(("karty", "edoreczenia", _re_ok(RE_ADE), _OPIS_ADE))
    wykaz.append(("urzedy", "ade", _re_ok(RE_ADE), _OPIS_ADE))
    wykaz.append(("urzedy", "nip_jst", _re_ok(RE_NIP), "NIP JST — 10 cyfr"))
    wykaz.append(("urzedy", "regon_jst", _re_ok(RE_REGON), "REGON JST — 9 albo 14 cyfr"))
    # TERYT — siedziba i miejscowość 7 cyfr; jednostka (obszar) na poziomie TERC.
    for kol in ("teryt_siedziby", "teryt_miejscowosci"):
        wykaz.append(("karty", kol, _re_ok(RE_TERYT), "TERYT — 7 cyfr"))
    wykaz.append(("karty", "teryt_jednostki", _re_ok(RE_TERYT_JEDN),
                  "TERYT jednostki — 2, 4 albo 7 cyfr wedle poziomu"))
    for kol in ("teryt_siedziby", "teryt_jst"):
        wykaz.append(("urzedy", kol, _re_ok(RE_TERYT), "TERYT — 7 cyfr"))
    wykaz.append(("jednostki_identyfikatory", "teryt_siedziby", _re_ok(RE_TERYT), "TERYT — 7 cyfr"))
    # TERYT właściwości (obszar) na poziomie TERC: 2, 4 albo 7 cyfr, kilka po „; ”
    # (R10a). Sprawdzone na produkcji: 0 fałszywych trafień na 51 781 wartościach.
    for t in ("wlasciwosc", "wlasciwosc_miejscowa", "urzedy_wlasciwosc_miejscowa"):
        wykaz.append((t, "teryt", _re_ok(RE_TERYT_JEDN),
                      "TERYT właściwości — 2, 4 albo 7 cyfr wedle poziomu"))
    # Telefon centrum obsługi ZUS — ten sam format kanoniczny co pozostałe telefony (R10a).
    wykaz.append(("zus_placowki", "telefon_centrum_obslugi", telefon_ok, _OPIS_TEL))
    return tuple(wykaz)


FORMATY_POL = _formaty_pol()


def _reguly_formatow(kandydat: sqlite3.Connection) -> list[tuple]:
    """(tabela, kolumna, predykat, opis, z_warty_zrodla) każdego pola o formacie kanonicznym.

    Najpierw `FORMATY_POL`, potem kolumny, które warta formatów źródła prawdy
    (część 4, `sprawdziany_tabeli`) rozpoznaje po nazwie, a `FORMATY_POL` ich nie
    obejmuje — jedna niezgodność nie może dać dwóch zarzutów.
    """
    reguly = [(t, k, spr, opis, False) for t, k, spr, opis in FORMATY_POL
              if k in kolumny(kandydat, t)]
    objete = {(t, k) for t, k, *_ in FORMATY_POL}
    for (tabela,) in kandydat.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            " ORDER BY name"):
        for kolumna, sprawdzian in sorted(sprawdziany_tabeli(kandydat, tabela).items()):
            if (tabela, kolumna) not in objete:
                reguly.append((tabela, kolumna, sprawdzian, "", True))
    return reguly


def _niezgodne_wiersze(pol: sqlite3.Connection, tabela: str, kolumna: str, sprawdz,
                       klucz: tuple[str, ...]) -> Counter:
    """Licznik par (klucz wiersza, wartość) niezgodnych z formatem; bez klucza — sama wartość."""
    wynik: Counter = Counter()
    if kolumna not in kolumny(pol, tabela):
        return wynik
    wybor = ", ".join('"%s"' % k for k in klucz) if klucz else "NULL"
    try:
        wiersze = pol.execute('SELECT %s, "%s" FROM "%s" WHERE COALESCE("%s",\'\') <> \'\''
                              % (wybor, kolumna, tabela, kolumna))
        for *ident, wartosc in wiersze:
            if not sprawdz(wartosc):
                wynik[(tuple(str(i) for i in ident) if klucz else (), str(wartosc))] += 1
    except sqlite3.DatabaseError:
        return Counter()
    return wynik


def _wartosci_kart_zastanych(biezaca: sqlite3.Connection, tabela: str, kolumna: str) -> Counter:
    """Wartości pola karty bazy bieżącej przypisane wierszowi warstwy zastanej (pkt 90).

    Budowa ze źródła prawdy bierze pola kontaktowe `urzedy`, `jednostki` i
    `izby_komornicze` z karty, z którą wiersz jest związany (`tabela_zastana`,
    `id_zastany`). Wartość karty obecna w bazie bieżącej nie jest więc nowa — nowy
    jest tylko jej widok w warstwie 8772. Klucz zwrotny jak w `_niezgodne_wiersze`.
    """
    if tabela not in ZASTANA_KORZENIE or kolumna not in POLA_UJEDNOLICONE:
        return Counter()
    if not {"tabela_zastana", "id_zastany", kolumna} <= set(kolumny(biezaca, "karty")):
        return Counter()
    wynik: Counter = Counter()
    for ident, wartosc in biezaca.execute(
            'SELECT id_zastany, "%s" FROM karty WHERE tabela_zastana = ?'
            ' AND COALESCE("%s",\'\') <> \'\'' % (kolumna, kolumna), (tabela,)):
        wynik[((str(ident),), str(wartosc))] += 1
    return wynik


def zarzuty_formatow(kandydat: sqlite3.Connection, biezaca: sqlite3.Connection | None = None,
                     uwagi: list[str] | None = None) -> list[str]:
    """Warta jednego formatu pola (pkt 101, Z8, R10).

    Wartość niepusta niezgodna z formatem kanonicznym jest zarzutem — to warunek
    wymuszonego wzoru wpisu w wyszukiwarce (pkt 39). Predykat obejmuje cały wpis
    wraz z separatorem „; ", więc wartość jest sprawdzana bez obcinania i dzielenia.

    Z bazą bieżącą warta odróżnia regresję od stanu zastanego, tak jak warta sum
    kontrolnych: niezgodność w tym samym wierszu z tą samą wartością co w bazie
    bieżącej albo wartość karty bieżącej przeniesiona ujednoliceniem do warstwy
    zastanej (pkt 90) nie jest nowa — idzie do `uwagi` z liczbą. Zarzutem jest
    każda niezgodność, której baza bieżąca nie miała.
    """
    zarzuty: list[str] = []
    zastane_opis, z_kart_opis = [], []
    for tabela, kolumna, sprawdz, opis, z_warty in _reguly_formatow(kandydat):
        klucz = klucz_tabeli(kandydat, "main", tabela)
        if biezaca is not None and not all(k in kolumny(biezaca, tabela) for k in klucz):
            klucz = ()
        zle = _niezgodne_wiersze(kandydat, tabela, kolumna, sprawdz, klucz)
        if not zle:
            continue
        nowe = zle
        if biezaca is not None:
            zastane = zle & _niezgodne_wiersze(biezaca, tabela, kolumna, sprawdz, klucz)
            nowe = zle - zastane
            z_kart = (nowe & _wartosci_kart_zastanych(biezaca, tabela, kolumna)) if klucz else Counter()
            nowe = nowe - z_kart
            if zastane:
                zastane_opis.append("%s.%s: %d" % (tabela, kolumna, sum(zastane.values())))
            if z_kart:
                z_kart_opis.append("%s.%s: %d" % (tabela, kolumna, sum(z_kart.values())))
        ile = sum(nowe.values())
        if not ile:
            continue
        przyklad = min(nowe)[1][:40]
        dopisek = " — nowe wobec bazy bieżącej" if biezaca is not None else ""
        if z_warty:
            zarzuty.append("%s.%s poza formatem kanonicznym (warta źródła prawdy): %d (np. „%s”)%s"
                           % (tabela, kolumna, ile, przyklad, dopisek))
        else:
            zarzuty.append("%s.%s poza formatem (%s): %d (np. „%s”)%s"
                           % (tabela, kolumna, opis, ile, przyklad, dopisek))
    if uwagi is not None and zastane_opis:
        uwagi.append("pola poza formatem — stan zastany (ten sam wiersz i wartość w bazie"
                     " bieżącej, bez regresji): %s" % ", ".join(zastane_opis))
    if uwagi is not None and z_kart_opis:
        uwagi.append("pola poza formatem przeniesione z karty bazy bieżącej ujednoliceniem"
                     " warstwy zastanej (pkt 90, wartość już obecna w bazie): %s"
                     % ", ".join(z_kart_opis))
    return zarzuty


def _bledne_sumy(pol: sqlite3.Connection) -> set[tuple[str, str, str]]:
    """Wartości NIP i REGON o poprawnym kształcie, lecz błędnej cyfrze kontrolnej."""
    wynik = set()
    for tabela, kolumna, _, opis in FORMATY_POL:
        sprawdz = nip_ok if opis.startswith("NIP") else regon_ok if opis.startswith("REGON") else None
        if sprawdz is None or kolumna not in kolumny(pol, tabela):
            continue
        for (wartosc,) in pol.execute(
                'SELECT DISTINCT "%s" FROM "%s" WHERE COALESCE("%s",\'\') <> \'\''
                % (kolumna, tabela, kolumna)):
            tekst = str(wartosc)
            wzor = RE_NIP if opis.startswith("NIP") else RE_REGON
            if wzor.match(tekst) and not sprawdz(tekst):
                wynik.add((tabela, kolumna, tekst))
    return wynik


def zarzuty_sum_i_skrzynek(kandydat: sqlite3.Connection,
                           biezaca: sqlite3.Connection | None) -> tuple[list[str], list[str]]:
    """Warty z narzędzi części 5: cyfra kontrolna NIP i REGON (pkt 9, 17) oraz skrzynka
    e-Doręczeń oddziału zgodna z inspektoratem macierzystym (pkt 11).

    Błąd, którego nie ma w bazie bieżącej (nowy albo zmieniony), jest zarzutem —
    kandydat nie może go wnieść. Błąd zastany, identyczny w bazie bieżącej, idzie do
    uwag: naprawia go zestaw ze źródła (część 5), a pozycje nieustalone czekają na
    weryfikację w przedsionku — warta nie blokuje wydania, które ich nie pogarsza.
    """
    zarzuty: list[str] = []
    uwagi: list[str] = []
    sumy_k = _bledne_sumy(kandydat)
    sumy_b = _bledne_sumy(biezaca) if biezaca is not None else set()
    for tabela, kolumna, wartosc in sorted(sumy_k - sumy_b):
        zarzuty.append("%s.%s z błędną cyfrą kontrolną: %s" % (tabela, kolumna, wartosc))
    if sumy_k & sumy_b:
        uwagi.append("błędna cyfra kontrolna NIP/REGON zastana w bazie bieżącej: %d (np. %s)"
                     % (len(sumy_k & sumy_b), ", ".join(sorted(w for *_, w in sumy_k & sumy_b)[:3])))
    if not {"nazwa", "edoreczenia"} <= set(kolumny(kandydat, "karty")):
        uwagi.append("karty bez kolumny edoreczenia — kontrola skrzynek oddziałów pominięta")
        return zarzuty, uwagi
    try:
        skrzynki_k = set(niezgodnosci_skrzynek(kandydat))
        skrzynki_b = set(niezgodnosci_skrzynek(biezaca)) if biezaca is not None else set()
    except sqlite3.DatabaseError as blad:
        return zarzuty + ["kontrola skrzynek e-Doręczeń oddziałów nie przeszła: %s" % blad], uwagi
    for kid, ade, id_m, ade_m in sorted(skrzynki_k - skrzynki_b, key=str):
        zarzuty.append("skrzynka e-Doręczeń oddziału (karta %s: %s) inna niż inspektoratu "
                       "(karta %s: %s)" % (kid, ade, id_m, ade_m))
    if skrzynki_k & skrzynki_b:
        uwagi.append("skrzynki e-Doręczeń oddziałów niezgodne z inspektoratem, zastane: %d"
                     % len(skrzynki_k & skrzynki_b))
    return zarzuty, uwagi


def zarzuty_pozostalosci_jednostek(roznice=None) -> tuple[list[str], list[str]]:
    """Pozostałości jednostek w /etc (np. `*.przed-procesami`) — warta części 7 (pkt 61).

    Treść jednostek porównuje `zarzuty_jednostek_systemd`; stąd bierzemy wyłącznie
    to, czego tamta nie widzi: pliki-pozostałości (zarzut) i jednostki repozytorium
    niewdrożone do /etc (uwaga). Tylko odczyt.
    """
    rozjazdy = sprawdz_jednostki.roznice() if roznice is None else roznice
    zarzuty = ["pozostałość jednostki w /etc do usunięcia (pkt 61): %s" % r.plik_etc
               for r in rozjazdy if r.rodzaj == "pozostalosc"]
    brak = [r.plik_etc for r in rozjazdy if r.rodzaj == "brak_w_etc"]
    uwagi = (["jednostki repozytorium niewdrożone do /etc: %s" % ", ".join(brak)]
             if brak else [])
    return zarzuty, uwagi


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
    zarzuty: list[str] = []
    liczby: dict = {}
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

    # Odcisk osobny dla każdej tabeli z TABELE_ODCISKU (Z1). Zbiorczy odcisk_tresci
    # obejmuje tylko karty i tabele treści; zmiana samego komorki/wydzialy.telefon
    # albo osoby/osoby_funkcyjne.nazwisko była przezeń niewidziana i bieg przepadał
    # jako „bez zmian". Każda różnica treści dowolnej tabeli zdejmuje „bez zmian".
    if biezaca is not None:
        odc_k = odciski_tabel(kandydat)
        odc_b = odciski_tabel(biezaca)
        wszystkie = sorted(set(odc_k) | set(odc_b))
        liczby["odciski_tabel"] = {
            t: {"kandydat": odc_k.get(t, ""), "biezaca": odc_b.get(t, "")}
            for t in wszystkie
            if odc_k.get(t, "") or odc_b.get(t, "")
        }
        for t in wszystkie:
            ok, ob = odc_k.get(t, ""), odc_b.get(t, "")
            if ok and ob and ok != ob:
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


def _emituj(wynik: dict, sciezka: str | None) -> int:
    """Zapisuje wynik na `--wynik` (jeśli podano) i wypisuje na ekran; zwraca kod wyjścia.

    Zapis na każdej ścieżce wyjścia z kompletem kluczy K4 (Z9): część 2 czyta plik,
    więc nawet wynik czerwony przy braku kandydata musi na dysku powstać.
    """
    tekst = json.dumps(wynik, ensure_ascii=False, indent=1)
    if sciezka:
        Path(sciezka).parent.mkdir(parents=True, exist_ok=True)
        Path(sciezka).write_text(tekst + "\n", encoding="utf-8")
    print(tekst)
    werdykt = wynik.get("werdykt")
    return 0 if werdykt == "zielony" else (1 if werdykt == "bez zmian" else 2)


def _wynik_pelny(kandydat: str, biezaca, tryb: str, werdykt: str,
                 zarzuty: list[str], uwagi: list[str] | None = None,
                 liczby: dict | None = None, testy: dict | None = None,
                 czasy: dict | None = None) -> dict:
    """Wynik z kompletem kluczy K4 — używany także na wczesnych ścieżkach wyjścia (Z9)."""
    return {
        "kandydat": kandydat,
        "biezaca": biezaca,
        "tryb": tryb,
        "werdykt": werdykt,
        "zarzuty": zarzuty,
        "uwagi": uwagi or [],
        "liczby": liczby or {},
        "testy": testy or {"srodowisko": "pominiete", "przebieglo": 0},
        "czasy_zapytan_s": czasy or {},
        "sprawdzono": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kandydat", required=True)
    ap.add_argument("--biezaca", default=None)
    ap.add_argument("--tryb", choices=("bieg", "wydanie"), required=True,
                    help="bieg — kandydat z biegu kwartalnego (zakres pól wymuszony); "
                         "wydanie — ręczne wydanie korekt. Obowiązkowy (K4)")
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
    ap.add_argument(
        "--zestaw", default=None,
        help="zestaw zmian naniesiony na kandydata — warta 91 buduje „źródło + zestaw”")
    ap.add_argument(
        "--swiadome-zmiany", default=None,
        help="wykaz świadomych zmian (JSON, tylko tryb wydanie) — kod.aktualizacja.swiadome_zmiany")
    a = ap.parse_args()

    kandydat_p = Path(a.kandydat)
    if not kandydat_p.exists():
        return _emituj(_wynik_pelny(str(kandydat_p), a.biezaca, a.tryb, "czerwony",
                                    ["nie ma pliku %s" % kandydat_p]), a.wynik)

    if a.zmiana_skladu and not a.powod_skladu.strip():
        return _emituj(_wynik_pelny(
            str(kandydat_p), a.biezaca, a.tryb, "czerwony",
            ["zgoda na zmianę składu bez podanego powodu — podaj --powod-skladu"]), a.wynik)

    # Wykaz świadomych zmian wyłącznie przy ręcznym wydaniu: bieg z zegara nie ma
    # zmian poza zakresem pól, więc nie ma czego deklarować (pkt 83, 86).
    deklaracje: dict | None = None
    if a.swiadome_zmiany:
        if a.tryb != "wydanie":
            return _emituj(_wynik_pelny(
                str(kandydat_p), a.biezaca, a.tryb, "czerwony",
                ["wykaz świadomych zmian dopuszczalny wyłącznie w trybie wydanie"]), a.wynik)
        deklaracje, bledy_deklaracji = swiadome_zmiany.wczytaj(Path(a.swiadome_zmiany))
        if bledy_deklaracji:
            return _emituj(_wynik_pelny(str(kandydat_p), a.biezaca, a.tryb, "czerwony",
                                        bledy_deklaracji), a.wynik)
    if a.zestaw and not Path(a.zestaw).exists():
        return _emituj(_wynik_pelny(str(kandydat_p), a.biezaca, a.tryb, "czerwony",
                                    ["nie ma zestawu zmian %s" % a.zestaw]), a.wynik)

    # Baza bieżąca: w trybie bieg jest obowiązkowa (Z3c). Brak --biezaca albo
    # nieistniejąca ścieżka wyłączałyby po cichu warty 3 i 86 — teraz to zarzut.
    biezaca_p = None
    if a.biezaca and Path(a.biezaca).exists():
        biezaca_p = Path(a.biezaca)
    if a.tryb == "bieg" and biezaca_p is None:
        powod = ("nie podano --biezaca" if not a.biezaca
                 else "baza bieżąca nie istnieje: %s" % a.biezaca)
        return _emituj(_wynik_pelny(
            str(kandydat_p), a.biezaca, a.tryb, "czerwony",
            ["tryb bieg wymaga czytelnej bazy bieżącej (%s) — bez niej warty zakresu"
             " i zakazu usuwania nie działają (pkt 3, 86)" % powod]), a.wynik)

    pol_k = polacz(kandydat_p)
    pol_b = polacz(biezaca_p) if biezaca_p is not None else None

    zarzuty = sprawnosc(pol_k)
    zarzuty += wpiecie(pol_k)
    zarzuty_w, czasy = wyswietlanie(pol_k)
    zarzuty += zarzuty_w
    zarzuty_s, czasy_s = wyszukiwarka(kandydat_p)
    zarzuty += zarzuty_s
    zarzuty += zarzuty_trafnosci(kandydat_p)
    uwagi = uwagi_korekt(pol_k)
    # Z bazą bieżącą warta formatów zgłasza tylko niezgodności nowe; stan zastany
    # idzie do uwag z liczbą (pkt 101, jak warta sum kontrolnych części 5).
    zarzuty += (zarzuty_formatow(pol_k, pol_b, uwagi=uwagi) if pol_b is not None
                else zarzuty_formatow(pol_k))
    zarzuty += zarzuty_kolejnosci_korekt()
    czasy.update(czasy_s)
    zarzuty_5, uwagi_5 = zarzuty_sum_i_skrzynek(pol_k, pol_b)
    zarzuty += zarzuty_5
    uwagi += uwagi_5

    testy = {"srodowisko": "pominiete", "przebieglo": 0}
    if not a.bez_testow:
        zarzuty_t, testy = wynik_testow()
        zarzuty += zarzuty_t
    zarzuty += zarzuty_dokumentacji(kandydat_p)

    # Warta źródła prawdy (pkt 91) porównuje kandydata z bazą zbudowaną ze źródła
    # BEZ zestawu zmian. W biegu kandydat to źródło z naniesionym zestawem, więc
    # różnica jest oczekiwana — warta czerwieniłaby poprawny bieg (R7). Uruchamiamy
    # ją zatem wyłącznie w trybie wydanie; w biegu zgodność ze źródłem sprawdza
    # część 2, składając kandydata jako źródło + zestaw (patrz raport, „Zmiany u innych").
    if a.tryb == "wydanie":
        zarzuty_zp, uwaga_zp = (zarzuty_zrodla_prawdy(kandydat_p, zestaw=Path(a.zestaw))
                                if a.zestaw else zarzuty_zrodla_prawdy(kandydat_p))
        zarzuty += zarzuty_zp
        if uwaga_zp:
            uwagi.append(uwaga_zp)
    else:
        uwagi.append("warta źródła prawdy (pkt 91) pominięta w trybie bieg —"
                     " kandydat = źródło + zestaw; zgodność sprawdza część 2 (R7)")
    zarzuty_t29, uwaga_t29 = (zarzuty_teryt(pol_k, biezaca=pol_b) if pol_b is not None
                              else zarzuty_teryt(pol_k))
    zarzuty += zarzuty_t29
    if uwaga_t29:
        uwagi.append(uwaga_t29)
    zarzuty_j, uwaga_j = zarzuty_jednostek_systemd()
    if uwaga_j:
        uwagi.append(uwaga_j)
    if a.tryb == "wydanie":
        zarzuty_pj, uwagi_pj = zarzuty_pozostalosci_jednostek()
        zarzuty_j += zarzuty_pj
        uwagi += uwagi_pj
    swiadome: list[dict] = []
    if deklaracje is not None and zarzuty_j:
        # Rozjazd jednostki wdrażanej dopiero pakietem przełączenia — zgoda tylko przy
        # zgodnych odciskach obu stron (kod.aktualizacja.swiadome_zmiany).
        zarzuty_j, uwagi_j, rozliczone_j = swiadome_zmiany.rozlicz_zarzuty_uslug(
            zarzuty_j, deklaracje, odciski_jednostek())
        uwagi += uwagi_j
        swiadome += rozliczone_j
    zarzuty += zarzuty_j

    zarzuty_p, spadki, liczby, pusty = porownanie(pol_k, pol_b)
    zarzuty += zarzuty_p

    if a.tryb == "bieg":
        # Bieg kwartalny: zakres pól wymuszony, zakaz usuwania, tabele zamknięte,
        # nazwy zastane i schemat (pkt 3, 35, 86; R2, R4, R5).
        zarzuty += zarzuty_zakresu_biegu(kandydat_p, biezaca_p)
        zarzuty += zarzuty_zakazu_usuwania(kandydat_p, biezaca_p)
        zarzuty += zarzuty_tabel_zamknietych_biegu(kandydat_p, biezaca_p)
        zarzuty += zarzuty_nazw_biegu(kandydat_p, biezaca_p)
        zarzuty += zarzuty_schematu_biegu(kandydat_p, biezaca_p)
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

    if deklaracje is not None:
        # Każda zmiana tabeli i schematu ma deklarację z klasą i powodem, zgodną co
        # do liczby wierszy i odcisku — inaczej zarzut (pkt 83, 85).
        zarzuty_d, uwagi_d, rozliczone_d = swiadome_zmiany.rozlicz_tabele(
            deklaracje.get("tabele", []), liczby.get("zmiany_tabel", {}))
        schemat = liczby.get("odcisk_schematu", {})
        zarzuty_s2, uwagi_s2, rozliczone_s2 = swiadome_zmiany.rozlicz_schemat(
            deklaracje.get("schemat"), schemat.get("biezaca"), schemat.get("kandydat", ""))
        zarzuty += zarzuty_d + zarzuty_s2
        uwagi += uwagi_d + uwagi_s2
        swiadome += rozliczone_s2 + rozliczone_d

    werdykt = "czerwony" if zarzuty else ("bez zmian" if pusty else "zielony")
    wynik = _wynik_pelny(str(kandydat_p), a.biezaca, a.tryb, werdykt,
                         zarzuty, uwagi, liczby, testy, czasy)
    if deklaracje is not None:
        wynik["swiadome"] = swiadome
    return _emituj(wynik, a.wynik)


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
