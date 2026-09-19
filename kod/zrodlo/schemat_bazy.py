"""Odczyt i odtworzenie schematu bazy z zapisu w źródle prawdy.

Wypis zapamiętuje pełny DDL produkcji (tabele, tabele wirtualne, indeksy,
widoki) w `schemat.json`. Budowa odtwarza z niego dokładnie ten sam schemat,
żeby baza zbudowana ze źródła miała te same nazwy tabel, kolumn i widoków, co
produkcja — warunek pkt 90 (8772 i 8773 czytają te same tabele) i pkt 91
(porównanie treści produkcji z bazą zbudowaną ze źródła).
"""

import json
import os

from kod.zrodlo.uklad import ODTWARZANE


def _kategoria(nazwa, sql):
    tekst = (sql or "").upper()
    if "CREATE VIRTUAL TABLE" in tekst:
        return "wirtualne"
    return "tabele"


def zbierz_schemat(baza):
    """Zbiera DDL bazy w kolejności bezpiecznej do odtworzenia."""
    schemat: dict[str, list] = {"tabele": [], "wirtualne": [], "indeksy": [], "widoki": []}
    cienie: set = set()
    wpisy = baza.execute(
        "SELECT name, type, sql FROM sqlite_master WHERE sql IS NOT NULL "
        "AND name NOT LIKE 'sqlite_%' ORDER BY rowid"
    ).fetchall()
    wirtualne = [n for n, t, s in wpisy if t == "table" and _kategoria(n, s) == "wirtualne"]
    for nazwa in wirtualne:
        cienie.update(n for n, _, _ in wpisy if n.startswith(nazwa + "_"))
    for nazwa, typ, sql in wpisy:
        if typ == "table" and _kategoria(nazwa, sql) == "wirtualne":
            schemat["wirtualne"].append({"nazwa": nazwa, "sql": sql})
        elif typ == "table":
            if nazwa in cienie:
                continue  # tabele cienia tworzy silnik FTS wraz z tabelą wirtualną
            schemat["tabele"].append({"nazwa": nazwa, "sql": sql})
        elif typ == "index":
            schemat["indeksy"].append({"nazwa": nazwa, "sql": sql})
        elif typ == "view":
            schemat["widoki"].append({"nazwa": nazwa, "sql": sql})
    return schemat


def zapisz_schemat(baza, sciezka):
    with open(sciezka, "w", encoding="utf-8") as plik:
        json.dump(zbierz_schemat(baza), plik, ensure_ascii=False, indent=1)


def wczytaj_schemat(korzen):
    with open(os.path.join(korzen, "schemat.json"), encoding="utf-8") as plik:
        return json.load(plik)


def utworz_tabele(baza, schemat):
    """Tworzy tabele i tabele wirtualne (bez indeksów i widoków)."""
    for wpis in schemat["tabele"]:
        baza.execute(wpis["sql"])
    for wpis in schemat["wirtualne"]:
        baza.execute(wpis["sql"])


def utworz_indeksy_i_widoki(baza, schemat):
    for wpis in schemat["indeksy"]:
        baza.execute(wpis["sql"])
    for wpis in schemat["widoki"]:
        baza.execute(wpis["sql"])


def kolumny_cienia(baza, tabela_wirtualna):
    """Nazwy tabel cienia FTS danej tabeli wirtualnej."""
    return sorted(
        n for (n,) in baza.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE ? || '_%'",
            (tabela_wirtualna,),
        )
    )


def tabele_do_zapisania(baza):
    """Tabele merytoryczne do przechowania — bez tabel odtwarzanych regułami."""
    nazwy = [
        n for (n,) in baza.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    ]
    wynik = []
    for nazwa in nazwy:
        if nazwa in ODTWARZANE:
            continue
        wynik.append(nazwa)
    return wynik
