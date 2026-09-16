#!/usr/bin/env python3
"""Wczytanie wszystkich zbiorów zewnętrznych jedną drogą.

Każdy zbiór ma własny moduł rozpoznający jego osobliwości, ale droga do bazy
jest wspólna: sprawdzenie tożsamości, dopisanie karty, przypisanie do gałęzi
katalogu, a na końcu — raz dla całości — przebudowa indeksu i przeliczenie
liczników. Moduł, który robił to po swojemu, gubił któryś z kroków: karty
wchodziły do tabeli, ale nie do drzewa katalogowego, liczniki pokazywały zera,
a wyszukiwarka ich nie znajdowała, bo czyta `slowa`, a nie samą tabelę kart.

Zbiór uzupełnień (e-Doręczenia) idzie osobną drogą, bo nie zakłada kart.
"""

import argparse
import json
import os
import sqlite3
import sys

KATALOG = os.path.dirname(os.path.abspath(__file__))
KORZEN = os.path.dirname(os.path.dirname(KATALOG))
sys.path.insert(0, KATALOG)
sys.path.insert(0, os.path.join(KORZEN, "kod", "szukaj"))
sys.path.insert(0, os.path.join(KORZEN, "kod", "korekty"))

from normalizacja import bez_znakow  # noqa: E402
from pola_tekstowe import kanoniczny_telefon  # noqa: E402
from wspolne import (  # noqa: E402
    dopisz_karte,
    przelicz_liczniki,
    uporzadkuj,
    wczytaj_jsonl,
    zaindeksuj,
    zapewnij_galaz,
)

# Zbiór → gałąź katalogu. Klucz `tree` budujemy z rodzaju, żeby gałąź dało się
# wskazać w adresie usługi i w drzewie podglądu.
def galaz(rodzaj):
    return "zew_" + bez_znakow(rodzaj).replace(" ", "_").replace("-", "_")[:40]


# Pola komórki organizacyjnej — rekord ze wskazaniem `komorka_w` nie zakłada
# karty, tylko wpis w tabeli komórek jednostki macierzystej. Zarząd dróg bywa
# odrębną jednostką z własnym REGON-em, a bywa wydziałem starostwa; oddział
# terenowy ośrodka ruchu drogowego nie jest osobnym ośrodkiem.
POLA_KOMORKI = ("nazwa", "rodzaj_spraw", "ulica", "kod_pocztowy", "miejscowosc",
                "telefon", "faks", "email", "www", "uwagi", "zrodla")


def _dopisz_komorke(baza, rekord, bez_znakow):
    macierzysta = baza.execute(
        "SELECT id FROM karty WHERE nazwa_norm = ?",
        (bez_znakow(rekord.get("komorka_w") or ""),)).fetchone()
    if not macierzysta:
        return False
    nazwa_norm = bez_znakow(rekord.get("nazwa") or "")
    juz = baza.execute(
        "SELECT 1 FROM komorki WHERE instytucja_id = ? AND nazwa_norm = ?",
        (macierzysta[0], nazwa_norm)).fetchone()
    if juz:
        return False
    wartosci = {pole: (rekord.get(pole) or "") for pole in POLA_KOMORKI}
    wartosci["instytucja_id"] = macierzysta[0]
    wartosci["nazwa_norm"] = nazwa_norm
    baza.execute(
        "INSERT INTO komorki (%s) VALUES (%s)"
        % (", ".join(wartosci), ", ".join("?" * len(wartosci))),
        list(wartosci.values()),
    )
    return True


# Komórki odkładamy na drugie przejście: jednostka macierzysta bywa w tym samym
# zbiorze, tylko niżej, więc przy jednym przejściu 37 komórek nie miało jeszcze
# do czego się przypiąć.
def wczytaj_zbior(baza, sciezka, opis_zbioru, odlozone_komorki):
    liczby = {"dopisane": 0, "juz_byly": 0, "bez_nazwy": 0}
    for rekord in wczytaj_jsonl(sciezka):
        rekord = uporzadkuj(rekord, kanoniczny_telefon)
        if not (rekord.get("nazwa") or "").strip():
            liczby["bez_nazwy"] += 1
            continue
        if (rekord.get("komorka_w") or "").strip():
            odlozone_komorki.append(rekord)
            continue
        rodzaj = (rekord.get("rodzaj") or "").strip() or opis_zbioru
        grupa = (rekord.get("grupa") or "").strip() or "Instytucje spoza drzewa katalogowego"
        tree = galaz(rodzaj)
        zapewnij_galaz(baza, tree, grupa, rekord.get("podgrupa") or "", rodzaj)
        numer, nowa = dopisz_karte(baza, rekord, tree, bez_znakow)
        liczby["dopisane" if nowa else "juz_byly"] += 1
        # Obszar właściwości opisany słownie — zasięg nadleśnictwa czy okręg
        # konsularny nie pokrywa się z podziałem gminnym, więc zapisujemy go
        # jako opis, a nie jako kod TERYT.
        obszar = (rekord.get("obszar") or "").strip()
        if nowa and obszar:
            baza.execute(
                "INSERT INTO wlasciwosc(instytucja_id, obszar, rodzaj_obszaru, teryt, zakres)"
                " VALUES (?,?,?,'','')", (numer, obszar, "obszar opisowy"))
            liczby["obszary"] = liczby.get("obszary", 0) + 1
    return liczby


# Rejestry nazywają organ prowadzący jednostką samorządu („Powiat Płocki",
# „Miasto Stołeczne Warszawa"), a baza zna jego urząd („Starostwo Powiatowe
# w Płocku"). Bez tego przełożenia 548 kart pomocy społecznej zostawało bez
# zwierzchnika, choć wiadomo, kto je prowadzi.
PRZEDROSTKI_SAMORZADU = (
    ("miasto stoleczne ", "gmina"),
    ("miasto i gmina ", "gmina"),
    ("gmina miejska ", "gmina"),
    ("gmina wiejska ", "gmina"),
    ("gmina ", "gmina"),
    ("miasto ", "gmina"),
    ("powiat ", "powiat"),
)


def _urzad_samorzadu(baza, nazwa, bez_znakow):
    """Odnajduje urząd jednostki samorządu wskazanej nazwą organu."""
    uproszczona = bez_znakow(nazwa or "").strip()
    for przedrostek, szczebel in PRZEDROSTKI_SAMORZADU:
        if not uproszczona.startswith(przedrostek):
            continue
        reszta = uproszczona[len(przedrostek):].strip()
        if not reszta:
            return None
        if szczebel == "powiat":
            # „Powiat Płocki" → powiat „płocki"; przymiotnik bierzemy wprost
            # z kolumny powiatu, więc odmiany nie zgadujemy.
            wiersz = baza.execute(
                "SELECT id FROM karty WHERE rodzaj LIKE 'Starostwa powiatowe%'"
                " AND lower(powiat) = ? LIMIT 1", (reszta,)).fetchone()
        else:
            wiersz = baza.execute(
                "SELECT id FROM karty WHERE (rodzaj LIKE 'Urzędy gmin%'"
                "   OR rodzaj LIKE 'Urzędy miast%')"
                " AND lower(gmina) = ? LIMIT 1", (reszta,)).fetchone()
        if wiersz:
            return wiersz[0]
    return None


def zwiaz_nadrzedne(baza):
    """Wiąże karty z jednostką nadrzędną wskazaną nazwą, nie numerem.

    Zbiory zewnętrzne nie znają naszych numerów, więc podają nazwę. Wiązanie
    wykonujemy po wczytaniu wszystkich zbiorów — nadrzędna bywa w innym zbiorze
    niż podrzędna (nadleśnictwo i jego dyrekcja regionalna).
    """
    numery = {}
    for ident, nazwa in baza.execute("SELECT id, nazwa FROM karty"):
        numery.setdefault(bez_znakow(nazwa or ""), ident)
    zwiazane = nieznalezione = 0
    for ident, nazwa_nadrzednej in baza.execute(
        "SELECT id, nadrzedna_nazwa FROM zasilanie_nadrzedne"
    ).fetchall():
        rodzic = numery.get(bez_znakow(nazwa_nadrzednej or ""))
        if not rodzic:
            rodzic = _urzad_samorzadu(baza, nazwa_nadrzednej, bez_znakow)
        if not rodzic or rodzic == ident:
            nieznalezione += 1
            continue
        baza.execute(
            "UPDATE karty SET jednostka_nadrzedna_id = ?"
            " WHERE id = ? AND jednostka_nadrzedna_id IS NULL", (rodzic, ident))
        baza.execute(
            "INSERT OR IGNORE INTO powiazania(instytucja_id, cel_id, rola)"
            " VALUES (?,?,'jednostka podległa')", (rodzic, ident))
        zwiazane += 1
    return {"zwiazane": zwiazane, "nieznalezione": nieznalezione}


def zapamietaj_nadrzedne(baza, sciezka):
    """Zapisuje wskazania nadrzędnych na czas wczytywania wszystkich zbiorów."""
    baza.execute(
        "CREATE TABLE IF NOT EXISTS zasilanie_nadrzedne"
        " (id INTEGER PRIMARY KEY, nadrzedna_nazwa TEXT)")
    for rekord in wczytaj_jsonl(sciezka):
        nazwa = (rekord.get("jednostka_nadrzedna") or "").strip()
        if not nazwa:
            continue
        wiersz = baza.execute(
            "SELECT id FROM karty WHERE nazwa_norm = ?",
            (bez_znakow(rekord.get("nazwa") or ""),)).fetchone()
        if wiersz:
            baza.execute(
                "INSERT OR REPLACE INTO zasilanie_nadrzedne VALUES (?,?)",
                (wiersz[0], nazwa))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baza", required=True)
    parser.add_argument("--katalog-zbiorow", required=True)
    parser.add_argument("--zbior", action="append", default=[],
                        help="nazwa pliku bez rozszerzenia; domyślnie wszystkie")
    argumenty = parser.parse_args()

    baza = sqlite3.connect(argumenty.baza)
    przed = baza.execute("SELECT COUNT(*) FROM karty").fetchone()[0]
    podsumowanie = {}
    pliki = sorted(
        n for n in os.listdir(argumenty.katalog_zbiorow)
        if n.endswith(".jsonl") and not n.startswith("edoreczenia")
        and (not argumenty.zbior or n[:-6] in argumenty.zbior)
    )
    odlozone_komorki = []
    for nazwa_pliku in pliki:
        sciezka = os.path.join(argumenty.katalog_zbiorow, nazwa_pliku)
        podsumowanie[nazwa_pliku] = wczytaj_zbior(
            baza, sciezka, nazwa_pliku[:-6], odlozone_komorki)
        zapamietaj_nadrzedne(baza, sciezka)
    baza.commit()

    komorki = {"dopisane": 0, "bez_jednostki": 0}
    for rekord in odlozone_komorki:
        if _dopisz_komorke(baza, rekord, bez_znakow):
            komorki["dopisane"] += 1
        else:
            komorki["bez_jednostki"] += 1
    podsumowanie["komórki organizacyjne"] = komorki
    baza.commit()

    podsumowanie["powiązania nadrzędnych"] = zwiaz_nadrzedne(baza)
    baza.execute("DROP TABLE IF EXISTS zasilanie_nadrzedne")
    przelicz_liczniki(baza)
    podsumowanie["wpisów indeksu"] = zaindeksuj(baza)
    baza.commit()

    po = baza.execute("SELECT COUNT(*) FROM karty").fetchone()[0]
    rozjazd = baza.execute(
        "SELECT COUNT(*) FROM katalog k WHERE k.liczba <>"
        " (SELECT COUNT(*) FROM karty_katalog WHERE karty_katalog.tree = k.tree)"
    ).fetchone()[0]
    bez_galezi = baza.execute(
        "SELECT COUNT(*) FROM karty k WHERE NOT EXISTS"
        " (SELECT 1 FROM karty_katalog kk WHERE kk.karta_id = k.id)").fetchone()[0]
    baza.close()

    print(json.dumps(podsumowanie, ensure_ascii=False, indent=1))
    print("kart: %d → %d" % (przed, po))
    print("rozjazd liczników: %d · kart poza katalogiem: %d" % (rozjazd, bez_galezi))
    return 1 if (rozjazd or bez_galezi) else 0


if __name__ == "__main__":
    raise SystemExit(main())
