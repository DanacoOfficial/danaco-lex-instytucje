"""Test bazy kandydującej — sprawność, poprawność wpięcia, wyświetlanie i wyszukiwanie.

Uruchamiany na pliku z przedsionka, zanim ten wejdzie na produkcję. Nie dotyka
bazy bieżącej i niczego nie zapisuje poza własnym wynikiem.

Trzy grupy kontroli, wedle zlecenia Operatora:

* **sprawność** — plik się otwiera, ma wszystkie tabele i widoki, których żąda
  `api_instytucje.py`, a zapytania wracają w czasie znośnym dla usługi;
* **poprawność wpięcia** — zero bytów osieroconych, zero rekordów bez źródła,
  liczby nie spadły wobec bazy bieżącej poniżej progu;
* **poprawność wyświetlania i wyszukiwania** — zapytania odpowiadające trasom API
  (`/szukaj`, `/jednostka`, `/komornicy`, `/wlasciwosc`, `/urzedy`, `/urzad`,
  `/wlasciwosc_urzedow`) zwracają wynik, indeks pełnotekstowy odpowiada na
  zapytanie bez znaków diakrytycznych, a `silnik.szukaj()` — ten sam kod, który
  obsługuje wyszukiwarkę na 8773 — zwraca trafienia i kartę pierwszego z nich.

Werdykt: `zielony` (wolno synchronizować), `czerwony` (pogorszenie — cofnąć),
`pusty` (kandydat nie różni się od bieżącej — nie ma czego wpuszczać).

    python3 test_bazy.py --kandydat produkcja/przedsionek/instytucje.db \
                         --biezaca produkcja/biezaca/instytucje.db
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import contextlib
import hashlib
import os
import subprocess
import sys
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

# Ubytek liczby rekordów, powyżej którego bieg uznajemy za pogorszenie. Próg niższy
# niż w biegu miesięcznym (0,20): przy 22 tysiącach instytucji dwadzieścia procent
# to ponad cztery tysiące zniknięć bez alarmu.
PROG_SPADKU = 0.02

# Sufit bezwzględny. `--zmiana-skladu` znosi próg 2 %, bo wydanie korekt
# scalających dublety musi zmniejszyć liczby. Nie znosi jednak wszystkiego:
# poniżej tego progu mówimy o urwanym potoku, nie o korekcie, i żadna flaga
# nie ma prawa tego przepuścić. Audyt z 17.09.2026 wykazał, że flaga stała
# na sztywno w `wdroz_wytwor.sh`, więc próg spadku nie obowiązywał na żadnym
# wdrożeniu — baza okrojona do 19 001 kart przeszłaby jako zielona.
PROG_SPADKU_BEZWZGLEDNY = 0.10

# Sufit czasu jednego zapytania wyszukiwarki. Usługa odpowiada klientom na żywo,
# więc kandydat wolniejszy od tego progu jest wadliwy, choćby dane miał dobre.
SUFIT_ZAPYTANIA_S = 1.5

# Podłogi liczności warstwy scalonej. Próg spadku porównuje kandydata z bazą
# bieżącą i milknie, gdy bieżącej nie ma albo jest sama okrojona; podłoga trzyma
# wtedy wartę. Wartości to około 80 % stanu z 16.09.2026 (karty 24 637,
# słowa 1 051 314) — niżej kandydat nie jest już tą samą bazą.
# Podłogi liczności — wartości brane z rzędu wielkości po korektach (23 913 kart,
# 452 793 wpisy indeksu), obniżone o jedną piątą. Indeks chudł dwa razy z zamysłu:
# odsiew szumu z treści stron, a potem zdjęcie odpadu po pobraniu z pola `tekst`.
# Podłoga opisuje stan bieżący, nie historyczny — inaczej broniłaby liczby, której
# już nie ma, i zatrzymywałaby każde wydanie po oczyszczeniu.
PODLOGI = {"karty": 19000, "slowa": 360000}

# Zapytania przepuszczane przez `silnik.szukaj()`. Stary indeks `szukaj` obsługuje
# warstwę zastaną; wyszukiwarka na 8773 czyta warstwę scaloną własnym silnikiem
# i to jego trzeba sprawdzić, bo to on odpowiada klientom.
PROBY_SILNIKA = ("bialogard", "sąd rejonowy wrocław", "prokuratura")

# Progi miernika trafności. Trzy audyty z rzędu zgłaszały to samo: bramka
# sprawdzała wyłącznie, czy zapytanie coś zwraca, a nie czy zwraca właściwe.
# Regresja rankingu — zmiana wagi pola, mnożnika, progu pospolitości —
# przechodziła na zielono. Progi są niższe od wartości zmierzonych
# (MRR 96,6 %, P@5 97,7 %) o zapas na jedno zapytanie kontrolne.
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

    # Odsyłacz do karty, której nie ma — w każdej relacji warstwy scalonej,
    # nie w jednej. Pierwsza wersja tej kontroli pilnowała wyłącznie
    # `karty_katalog`, bo taki właśnie wiersz raz przeszedł przez bramkę;
    # naprawiono wtedy przypadek, a nie klasę. Odbiór z 18.09.2026 wykazał,
    # że baza z czterdziestoma krokami odwoławczymi wskazującymi nieistniejący
    # organ dostaje werdykt zielony, a w produkcji siedzi dziesięć sierot
    # w `przedrostki_nazw`, których nikt nie liczył.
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
    # Komórka wskazuje jednostkę, która rozpoznaje odwołania od jej
    # rozstrzygnięć — 2 195 wskazań, dotąd poza wykazem.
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
            # Indeks jest znormalizowany bez znaków diakrytycznych — zapytanie
            # „lodz" ma znaleźć Łódź. To jedyna kontrola, która sprawdza sam
            # indeks, a nie tabelę pod nim.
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
    """Kontrola przez `silnik.szukaj()` — tą samą drogą, którą idzie usługa 8773.

    Kandydat z nienaruszonym indeksem `szukaj`, ale pustą albo rozjechaną warstwą
    `slowa`/`karty` przechodziłby poprzednie kontrole i dopiero na produkcji
    okazywał się niemy. Tu pyta go ten sam kod, co klienta.
    """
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
    # Karta pierwszego trafienia — usługa podaje ją zaraz po liście wyników.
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
# zmyśloną podstawę „art. 999 k.p.a.", a werdykt wyszedł zielony. Objętość się
# zgadzała, więc bramka nie miała czego zauważyć. Poniżej warta treści.
#
# Wykaz podstaw prawnych jest zamknięty świadomie: dopisanie nowej ścieżki
# wymaga dopisania jej podstawy tutaj, a to jest dokładnie ten moment, w którym
# ktoś powinien sprawdzić przepis.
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
    # Zaskarżenie czynności zawodów prawniczych — droga sądowa, nie
    # administracyjna: skarga na komornika i zażalenie na odmowę czynności
    # notarialnej. Dopisane świadomie wraz z modułem
    # `kod/korekty/sciezki_zawody_prawnicze.py`.
    "art. 767 § 1 k.p.c.",
    # Ubezpieczenia społeczne, orzekanie o niepełnosprawności i decyzje
    # zarządcy drogi — moduł `kod/korekty/sciezki_ubezpieczenia_i_orzekanie.py`.
    "art. 83 ust. 2 ustawy o systemie ubezpieczeń społecznych",
    "art. 36 ust. 3 ustawy o ubezpieczeniu społecznym rolników",
    "art. 6a ust. 1 ustawy o rehabilitacji zawodowej i społecznej",
    "art. 6b(3) ust. 1 ustawy o rehabilitacji zawodowej i społecznej",
    "art. 17 § 1 pkt 1 k.p.a. w związku z ustawą o drogach publicznych",
    # Służby i inspekcje — moduł `kod/korekty/sciezki_sluzby_i_inspekcje.py`.
    "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 1 ustawy o Inspekcji Weterynaryjnej",
    "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 2 ustawy o Inspekcji Weterynaryjnej",
    "art. 127 § 2 k.p.a. w związku z art. 11a ust. 1 ustawy o Państwowej Straży Pożarnej",
    "art. 127 § 2 k.p.a. w związku z art. 6 ust. 1 ustawy o Policji",
    "art. 127 § 2 k.p.a. w związku z art. 35 ust. 2 ustawy o lasach",
    "art. 127 § 2 k.p.a. w związku z art. 78 ust. 1 ustawy o ochronie roślin przed agrofagami",
    "art. 99 k.p.w.",
    # Wody Polskie, prokuratury, ARiMR, zakłady karne — moduł
    # `kod/korekty/sciezki_pozostale_organy.py`.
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
    # Zaskarżenie czynności zawodów prawniczych — droga sądowa, nie
    # administracyjna: skarga na komornika i zażalenie na odmowę czynności
    # notarialnej. Dopisane świadomie wraz z modułem
    # `kod/korekty/sciezki_zawody_prawnicze.py`.
    "art. 767 § 1 k.p.c.",
    # Ubezpieczenia społeczne, orzekanie o niepełnosprawności i decyzje
    # zarządcy drogi — moduł `kod/korekty/sciezki_ubezpieczenia_i_orzekanie.py`.
    "art. 83 ust. 2 ustawy o systemie ubezpieczeń społecznych",
    "art. 36 ust. 3 ustawy o ubezpieczeniu społecznym rolników",
    "art. 6a ust. 1 ustawy o rehabilitacji zawodowej i społecznej",
    "art. 6b(3) ust. 1 ustawy o rehabilitacji zawodowej i społecznej",
    "art. 17 § 1 pkt 1 k.p.a. w związku z ustawą o drogach publicznych",
    # Służby i inspekcje — moduł `kod/korekty/sciezki_sluzby_i_inspekcje.py`.
    "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 1 ustawy o Inspekcji Weterynaryjnej",
    "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 2 ustawy o Inspekcji Weterynaryjnej",
    "art. 127 § 2 k.p.a. w związku z art. 11a ust. 1 ustawy o Państwowej Straży Pożarnej",
    "art. 127 § 2 k.p.a. w związku z art. 6 ust. 1 ustawy o Policji",
    "art. 127 § 2 k.p.a. w związku z art. 35 ust. 2 ustawy o lasach",
    "art. 127 § 2 k.p.a. w związku z art. 78 ust. 1 ustawy o ochronie roślin przed agrofagami",
    "art. 99 k.p.w.",
    # Wody Polskie, prokuratury, ARiMR, zakłady karne — moduł
    # `kod/korekty/sciezki_pozostale_organy.py`.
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
    """Czy ścieżki odwoławcze i podstawy prawne niosą to, co powinny."""
    zarzuty = []
    try:
        podstawy = [
            w[0] for w in polaczenie.execute(
                "SELECT DISTINCT podstawa_prawna FROM sciezki_odwolawcze")
        ]
    except sqlite3.DatabaseError:
        return []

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
    """Miernik trafności jako warta bramki, nie jako narzędzie pomocnicze.

    Bramka sprawdzała dotąd wyłącznie, czy zapytanie coś zwraca. Zmiana wagi
    pola albo progu pospolitości potrafi zostawić wszystkie zapytania niepuste
    i jednocześnie zepsuć kolejność — a to jest cała wartość wyszukiwarki.
    """
    if not KONTROLA_TRAFNOSCI.exists():
        return ["brak miernika trafności: %s" % KONTROLA_TRAFNOSCI]
    polecenie = [sys.executable, str(KONTROLA_TRAFNOSCI), "--baza", str(kandydat),
                 "--prog-mrr", str(PROG_MRR), "--prog-p5", str(PROG_P5)]
    if ODNIESIENIE_TRAFNOSCI.exists():
        # Próg bezwzględny się starzeje: po podniesieniu MRR do 98 % nadal
        # przepuściłby spadek do 92 %. Odniesienie broni poziomu osiągniętego,
        # a nie liczby wymyślonej kiedyś przy pisaniu bramki.
        polecenie += ["--odniesienie", str(ODNIESIENIE_TRAFNOSCI)]
    proces = subprocess.run(polecenie, capture_output=True, text=True, check=False)
    if proces.returncode == 0:
        return []
    ogon = (proces.stdout + proces.stderr).strip().splitlines()
    return ["miernik trafności poniżej progu (MRR %.0f %%, P@5 %.0f %%): %s"
            % (PROG_MRR * 100, PROG_P5 * 100, " | ".join(ogon[-3:]) or "brak wyjaśnienia")]


PYTEST = "/danaco/programy/srodowiska/narzedzia/bin/pytest"
# Wykaz obejmował dwa katalogi, więc testy korekt i eksportu nie były przez
# bramkę uruchamiane w ogóle — istniały, a nikt ich nie wołał.
# Katalogi, nie wykaz plików. Wskazanie plików po kolei zmienia sposób, w jaki
# pytest ustala korzeń i ścieżkę przywozu, i oprawy `conftest` o tej samej
# nazwie znów zaczynają się mylić.
#
# `produkcja` dopisane 18.09.2026: bramka potwierdzała jakość warstwy HTTP,
# której nie uruchamiała — dwadzieścia prób nagłówków, wstrzyknięć i wycieku
# śladu stosu leżało poza biegiem, bo stała mówiła sam `kod`.
KATALOGI_TESTOW = ("kod", "produkcja")


def uwagi_korekt(polaczenie) -> list[str]:
    """Zastrzeżenia zgłoszone przez moduły korekt, zapisane w metryce bazy.

    Moduł, który zgłasza wątpliwość, nie różnił się dla bramki od modułu
    czystego: liczba zastrzeżeń szła do metryki i nikt jej nie czytał.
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


def zarzuty_testow() -> list[str]:
    """Testy jednostkowe jako warta bramki.

    Zestaw testów stał obok potoku i nikt go nie uruchamiał: przez jedną
    poprawkę indeksu był czerwony przez cały cykl audytowy i nikt się nie
    dowiedział. Test, którego nie uruchamia bramka, jest dokumentacją, nie wartą.
    """
    if not os.path.exists(PYTEST):
        return []
    katalogi = [str(KORZEN / k) for k in KATALOGI_TESTOW if (KORZEN / k).exists()]
    if not katalogi:
        return []
    proces = subprocess.run(
        [PYTEST, *katalogi, "-q", "--no-header"],
        capture_output=True, text=True, check=False, cwd=str(KORZEN),
    )
    if proces.returncode == 0:
        return []
    ogon = (proces.stdout + proces.stderr).strip().splitlines()
    return ["testy jednostkowe czerwone: %s" % (ogon[-1] if ogon else "bez wyjaśnienia")]


def zarzuty_dokumentacji(kandydat: Path) -> list[str]:
    """Czy dokumentacja podaje liczby zgodne z bazą, którą właśnie wdrażamy.

    Odniesieniem jest kandydat, nie baza serwowana — inaczej kontrola mierzy
    dokumentację wobec stanu, który za chwilę przestanie obowiązywać, i przy
    każdej zmianie liczebności odrzuca wdrożenie mimo poprawnej dokumentacji.
    """
    if not ODSWIEZ_LICZBY.exists():
        return []
    pliki = [KORZEN / "README.md", KORZEN / "dokumentacja" / "WYSZUKIWARKA.md"]
    proces = subprocess.run(
        [sys.executable, str(ODSWIEZ_LICZBY), "--baza", str(kandydat), "--na-sucho",
         *[str(p) for p in pliki if p.exists()]],
        capture_output=True, text=True, check=False,
    )
    if proces.returncode == 0:
        return []
    return ["dokumentacja rozjechana z bazą: %s" % proces.stderr.strip().splitlines()[-1]]


# Zapytania, które muszą trafić w indeks pełnotekstowy. Każde niesie polską
# literę składaną do postaci uproszczonej („ł" → „l", „ą" → „a"): tokenizator
# FTS sam jej nie składa, więc jeżeli indeks zapisano bez uproszczenia, silnik
# mija się z większością polskich nazw urzędowych i te zapytania zwracają zero.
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

    Jednostka bywa w dwóch gałęziach naraz (izba komornicza stoi i pod
    „Sądy i komornicy", i pod korporacjami zawodowymi), więc liczby biorą się
    z tablicy `karty_katalog`, a nie z kolumny `tree` samej karty. Gdy tablicy
    nie ma — baza starszego pokolenia — liczymy po staremu.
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
        return 0


def odcisk_schematu(polaczenie: sqlite3.Connection) -> str:
    """Znamię układu tabel, kolumn i indeksów — zmiana schematu też jest zmianą.

    Liczby wierszy milczą, gdy zmieni się sam układ kolumn: zdjęcie kolumny
    `krs` z 23 913 kart czytało się jako bieg pusty, więc wejście na produkcję
    odmawiało podmiany i poprawka nie miała jak wejść. To samo dotyczy
    indeksów: dołożenie indeksu na wyrażeniu skróciło trasę właściwości z 21 ms
    na 7,5 ms, a bramka odczytała bieg jako pusty, bo indeks nie zmienia ani
    jednego wiersza.
    """
    czesci = []
    for (nazwa,) in polaczenie.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        " ORDER BY name"
    ):
        kolumny = ",".join(w[1] for w in polaczenie.execute(f"PRAGMA table_info({nazwa})"))
        czesci.append(f"{nazwa}({kolumny})")
    for (nazwa, opis) in polaczenie.execute(
        "SELECT name, COALESCE(sql, '') FROM sqlite_master WHERE type='index'"
        " AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ):
        czesci.append(f"indeks {nazwa}: {' '.join(opis.split())}")
    return hashlib.sha256("|".join(czesci).encode("utf-8")).hexdigest()[:16]


# Tabele, których treść liczy się do znamienia biegu. Karty i warstwy, które
# poprawki zmieniają wartościami, nie liczbą wierszy.
TABELE_ZNAMIENIA = ("karty", *TABELE_TRESCI)


def odcisk_tresci(polaczenie: sqlite3.Connection) -> str:
    """Znamię wartości w tabelach treści — poprawka pola też jest zmianą.

    Liczniki wierszy, liczniki katalogu i odcisk schematu milczą, gdy poprawka
    zmienia samą treść kolumny: wydzielenie adresu wklejonego w nazwę zmieniło
    135 kart, a przepisanie organu w ścieżce odwoławczej 6 233 kroki — bramka
    odczytała oba biegi jako puste i odmówiła podmiany. Skrót liczony z treści
    zamyka tę lukę.
    """
    skrot = hashlib.sha256()
    puste = True
    for tabela in TABELE_ZNAMIENIA:
        try:
            kolumny = [w[1] for w in polaczenie.execute(f"PRAGMA table_info({tabela})")]
        except sqlite3.DatabaseError:
            continue
        if not kolumny:
            continue
        puste = False
        sklejka = " || '\x1f' || ".join(
            "COALESCE(CAST(%s AS TEXT), '')" % k for k in kolumny)
        skrot.update(tabela.encode("utf-8"))
        # Porządek po samej sklejce, nie po `rowid`: część tabel jest bez
        # rowidu, a skrót ma zależeć od treści, nie od układu na dysku.
        for (wiersz,) in polaczenie.execute(
            "SELECT %s AS t FROM %s ORDER BY t" % (sklejka, tabela)
        ):
            skrot.update(wiersz.encode("utf-8"))
            skrot.update(b"\x1e")
    return "" if puste else skrot.hexdigest()[:16]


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


def porownanie(kandydat: sqlite3.Connection, biezaca: sqlite3.Connection | None) -> tuple[list[str], dict, bool]:
    """Liczby kandydata wobec bazy bieżącej. Zwraca też, czy bieg jest pusty."""
    zarzuty, liczby = [], {}
    tabele = [t for t in WYMAGANE if not t.startswith("v_")]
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
    # Bieg bywa niepusty, choć liczby wierszy się nie zmieniły — poprawka może
    # dotyczyć wartości w kolumnie. Liczniki katalogu prowadzą drzewo do klikania,
    # więc ich rozjazd jest zmianą, a nie brakiem zmiany.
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
    zarzuty += zarzuty_pelnotekstowe(kandydat)
    zarzuty += zarzuty_warstwy_prawnej(kandydat)
    rozjazd = rozjazd_licznikow(kandydat)
    if rozjazd:
        zarzuty.append(f"liczniki katalogu rozjechane z liczbą kart: {rozjazd} rodzajów")

    for tabela, podloga in PODLOGI.items():
        ile = liczby.get(tabela, {}).get("kandydat", -1)
        if ile < podloga:
            zarzuty.append(f"{tabela}: {ile} wierszy, podłoga {podloga}")
    # Dwie osobne listy, bo tryb świadomej zmiany składu ucisza wyłącznie
    # pierwszą. Podłoga jest ostatnią wartą i nie milknie nigdy — inaczej
    # kandydat pozbawiony dziewięciu dziesiątych kart przechodzi na zielono.
    return zarzuty, spadki, liczby, bez_zmian


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kandydat", required=True)
    ap.add_argument("--biezaca", default=None)
    ap.add_argument("--wynik", default=None, help="gdzie zapisać werdykt w JSON")
    ap.add_argument(
        "--bez-testow", action="store_true",
        help="pomiń testy jednostkowe — do kroku potwierdzenia po podmianie, "
        "gdzie liczą się kontrole danych, a nie powtórzenie tego samego zestawu")
    ap.add_argument(
        "--powod-skladu", default="",
        help="uzasadnienie zgody na zmianę składu — idzie do wyniku i do dziennika")
    ap.add_argument(
        "--zmiana-skladu",
        action="store_true",
        help="świadome wydanie zmieniające skład kart — spadek liczebności staje się uwagą, "
        "kontrole sprawności, wpięcia i wyszukiwania działają bez zmian",
    )
    a = ap.parse_args()

    kandydat_p = Path(a.kandydat)
    if not kandydat_p.exists():
        print(json.dumps({"werdykt": "czerwony",
                          "zarzuty": [f"nie ma pliku {kandydat_p}"]}, ensure_ascii=False))
        return 2

    pol_k = polacz(kandydat_p)
    pol_b = None
    if a.biezaca and Path(a.biezaca).exists():
        pol_b = polacz(Path(a.biezaca))

    zarzuty = sprawnosc(pol_k)
    zarzuty += wpiecie(pol_k)
    zarzuty_w, czasy = wyswietlanie(pol_k)
    zarzuty += zarzuty_w
    zarzuty_s, czasy_s = wyszukiwarka(kandydat_p)
    zarzuty += zarzuty_s
    zarzuty += zarzuty_trafnosci(kandydat_p)
    # Testy jednostkowe stoją na bazie syntetycznej, więc ich wynik nie zależy
    # od kandydata. Przy potwierdzeniu po podmianie liczą się kontrole danych,
    # a nie powtórzenie tego samego zestawu — bieg trwał przez to dwa razy
    # dłużej i nic nowego nie sprawdzał.
    if not a.bez_testow:
        zarzuty += zarzuty_testow()
    zarzuty += zarzuty_dokumentacji(kandydat_p)
    czasy.update(czasy_s)
    if a.zmiana_skladu and not a.powod_skladu.strip():
        # Zgoda bez uzasadnienia nie zostawia śladu, kto i po co ją dał.
        # Wymóg stał dotąd wyłącznie w skrypcie powłoki, więc wywołanie bramki
        # wprost omijało go w całości — warunek ma stać w mechanizmie.
        print(json.dumps({"werdykt": "czerwony", "zarzuty": [
            "zgoda na zmianę składu bez podanego powodu — podaj --powod-skladu"],
            "uwagi": [], "liczby": {}}, ensure_ascii=False, indent=1))
        return 2
    zarzuty_p, spadki, liczby, pusty = porownanie(pol_k, pol_b)
    zarzuty += zarzuty_p
    uwagi = uwagi_korekt(pol_k)
    if a.zmiana_skladu:
        # Wydanie korekt zmienia skład kart z zamysłu: scalone dublety i usunięte
        # byty nieistniejące muszą zmniejszyć liczby. Próg spadku opisuje bieg
        # odświeżenia pól, nie wydanie — spadek płytki zostaje uwagą. Głęboki
        # zostaje zarzutem mimo zgody: tam nie ma już mowy o scaleniu dubletów.
        # Uwagi korekt dopisujemy, a nie nadpisujemy — wcześniej ginęły.
        plytkie, glebokie = rozdziel_spadki(spadki, pol_k, pol_b)
        uwagi += plytkie
        uwagi.append("zgoda na zmianę składu, powód: %s" % a.powod_skladu.strip())
        zarzuty += glebokie
    else:
        zarzuty += spadki

    werdykt = "czerwony" if zarzuty else ("pusty" if pusty else "zielony")
    wynik = {
        "kandydat": str(kandydat_p),
        "biezaca": a.biezaca,
        "werdykt": werdykt,
        "zarzuty": zarzuty,
        "uwagi": uwagi,
        "liczby": liczby,
        "czasy_zapytan_s": czasy,
        "sprawdzono": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    tekst = json.dumps(wynik, ensure_ascii=False, indent=1)
    if a.wynik:
        Path(a.wynik).parent.mkdir(parents=True, exist_ok=True)
        Path(a.wynik).write_text(tekst + "\n", encoding="utf-8")
    print(tekst)
    return 0 if werdykt == "zielony" else (1 if werdykt == "pusty" else 2)


if __name__ == "__main__":
    sys.exit(main())
