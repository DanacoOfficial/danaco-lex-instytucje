"""Wypis bazy do źródła prawdy: jedna instytucja jeden wiersz, układ drzewa.

Jednorazowy wypis aktualnych danych z produkcji (pkt 89). Karta i jej dzieci
(wydziały, osoby, właściwość, rachunki, droga odwoławcza, podstawy prawne) idą
w jednym wierszu pliku gałęzi. Karta obecna w kilku gałęziach zapisana jest raz,
w gałęzi głównej; w pozostałych zostaje odesłanie. Tabele niebędące kartą
(warstwa zastana, słowniki, wykazy) idą do `_tabele/`. Tabele indeksu i
wyszukiwarki nie są wypisywane — potok odtwarza je regułami (uklad.ODTWARZANE).
"""

import argparse
import json
import os
import sqlite3

import kodek
from schemat_bazy import kolumny_cienia, tabele_do_zapisania, zapisz_schemat
from uklad import DZIECI_KARTY, KATALOG, KATALOG_KARTY, czy_odtwarzana, sciezka_galezi

WERSJA_WYPISU = "1"


def _wiersze(baza, tabela, kolumny=None):
    if kolumny is None:
        kolumny = [w[1] for w in baza.execute("PRAGMA table_info('%s')" % tabela)]
    sql = "SELECT %s FROM \"%s\"" % (", ".join('"%s"' % k for k in kolumny), tabela)
    for wiersz in baza.execute(sql):
        yield dict(zip(kolumny, wiersz, strict=True))


def _zbierz_dzieci(baza):
    """Dzieci kart pogrupowane po karcie: {tabela: {karta_id: [wiersze]}}."""
    zbior = {}
    for tabela, klucz in DZIECI_KARTY + (KATALOG_KARTY,):
        wedle = {}
        for rekord in _wiersze(baza, tabela):
            wedle.setdefault(rekord[klucz], []).append(rekord)
        zbior[tabela] = wedle
    return zbior


def wypisz(sciezka_bazy, korzen):
    """Wypisuje bazę do katalogu `korzen` w układzie drzewa. Zwraca statystyki."""
    baza = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(sciezka_bazy), uri=True)
    baza.row_factory = None
    os.makedirs(korzen, exist_ok=True)
    zapisz_schemat(baza, os.path.join(korzen, "schemat.json"))

    galezie = {}
    zajete = {}
    kolejnosc_kolumn_katalog = [w[1] for w in baza.execute("PRAGMA table_info('%s')" % KATALOG)]
    for rekord in _wiersze(baza, KATALOG, kolejnosc_kolumn_katalog):
        rekord = dict(rekord)
        rekord["sciezka"] = sciezka_galezi(
            rekord["tree"], rekord.get("grupa"), rekord.get("podgrupa"),
            rekord.get("rodzaj"), zajete,
        )
        galezie[rekord["tree"]] = rekord

    dzieci = _zbierz_dzieci(baza)
    kolumny_kart = [w[1] for w in baza.execute("PRAGMA table_info('karty')")]

    # Uchwyty do plików gałęzi otwierane na żądanie.
    uchwyty = {}
    def uchwyt(tree):
        if tree not in uchwyty:
            galaz = galezie.get(tree)
            sciezka = galaz["sciezka"] if galaz else os.path.join("_bez_galezi", tree)
            katalog = os.path.join(korzen, sciezka)
            os.makedirs(katalog, exist_ok=True)
            uchwyty[tree] = open(os.path.join(katalog, "instytucje.jsonl"), "w", encoding="utf-8")
        return uchwyty[tree]

    liczba_kart = 0
    for karta in _wiersze(baza, "karty", kolumny_kart):
        karta_id = karta["id"]
        przynaleznosc = dzieci[KATALOG_KARTY[0]].get(karta_id, [])
        glowna = next((p["tree"] for p in przynaleznosc if p.get("glowna")), karta.get("tree"))
        obiekt = {"karta": karta}
        for tabela, _ in DZIECI_KARTY:
            obiekt[tabela] = dzieci[tabela].get(karta_id, [])
        obiekt["galezie"] = przynaleznosc
        uchwyt(glowna).write(kodek.zapisz(obiekt) + "\n")
        for wpis in przynaleznosc:
            if wpis["tree"] != glowna:
                uchwyt(wpis["tree"]).write(
                    kodek.zapisz({"odeslanie": karta_id, "z_galezi": glowna}) + "\n"
                )
        liczba_kart += 1
    for plik in uchwyty.values():
        plik.close()

    # Tabele pomocnicze (warstwa zastana, słowniki, cienie FTS) do `_tabele/`.
    katalog_tabel = os.path.join(korzen, "_tabele")
    os.makedirs(katalog_tabel, exist_ok=True)
    w_karcie = {"karty", KATALOG, KATALOG_KARTY[0]} | {t for t, _ in DZIECI_KARTY}
    pomocnicze = []
    for tabela in tabele_do_zapisania(baza):
        if tabela in w_karcie or czy_odtwarzana(tabela):
            continue
        typ = baza.execute(
            "SELECT sql FROM sqlite_master WHERE name=?", (tabela,)
        ).fetchone()[0]
        if (typ or "").upper().startswith("CREATE VIRTUAL TABLE"):
            for cien in kolumny_cienia(baza, tabela):
                _wypisz_tabele(baza, cien, katalog_tabel)
                pomocnicze.append(cien)
            continue
        _wypisz_tabele(baza, tabela, katalog_tabel)
        pomocnicze.append(tabela)

    katalog_json = {
        "wersja_wypisu": WERSJA_WYPISU,
        "galezie": [galezie[t] for t in sorted(galezie, key=lambda t: galezie[t].get("kolejnosc") or 0)],
        "tabele_pomocnicze": sorted(pomocnicze),
    }
    with open(os.path.join(korzen, "katalog.json"), "w", encoding="utf-8") as plik:
        json.dump(katalog_json, plik, ensure_ascii=False, indent=1)

    baza.close()
    return {"karty": liczba_kart, "galezie": len(galezie), "tabele_pomocnicze": len(pomocnicze)}


def _wypisz_tabele(baza, tabela, katalog_tabel):
    with open(os.path.join(katalog_tabel, tabela + ".jsonl"), "w", encoding="utf-8") as plik:
        for rekord in _wiersze(baza, tabela):
            plik.write(kodek.zapisz(rekord) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Wypis bazy do źródła prawdy")
    parser.add_argument("--baza", required=True, help="baza źródłowa (odczyt)")
    parser.add_argument("--korzen", required=True, help="katalog źródła prawdy")
    argumenty = parser.parse_args()
    statystyki = wypisz(argumenty.baza, argumenty.korzen)
    print(json.dumps(statystyki, ensure_ascii=False))


if __name__ == "__main__":
    main()
