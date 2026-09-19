"""Budowa bazy wyłącznie ze źródła prawdy (pkt 90).

`zbuduj_baze` odtwarza z plików źródła prawdy bazę o tym samym schemacie co
produkcja: wczytuje dane merytoryczne, a tabele indeksu i wyszukiwarki odtwarza
regułami potoku. Baza zbudowana tą drogą jest treściowo równa produkcji
(dowód: kod/zrodlo/testy/test_rownosc.py, pkt 91).
"""

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

KATALOG_KODU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "scalanie"))
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "szukaj"))
sys.path.insert(0, KATALOG_KODU)

import scal_bazy  # noqa: E402
from schemat_bazy import utworz_indeksy_i_widoki, utworz_tabele, wczytaj_schemat  # noqa: E402
from uklad import DZIECI_KARTY, KATALOG, KATALOG_KARTY, ODTWARZANE  # noqa: E402
from wczytaj import czytaj_karty, wczytaj, wczytaj_katalog_json  # noqa: E402


def _wstaw(baza, tabela, wiersze):
    """Wstawia wiersze (słowniki) do tabeli wedle jej rzeczywistych kolumn."""
    kolumny = [w[1] for w in baza.execute("PRAGMA table_info('%s')" % tabela)]
    if not kolumny or not wiersze:
        return 0
    sql = "INSERT INTO \"%s\" (%s) VALUES (%s)" % (
        tabela, ", ".join('"%s"' % k for k in kolumny), ",".join("?" * len(kolumny)),
    )
    dane = [[w.get(k) for k in kolumny] for w in wiersze]
    baza.executemany(sql, dane)
    return len(dane)


def _wczytaj_karty_i_dzieci(baza, korzen):
    """Wstawia karty, ich dzieci i przynależność katalogową z plików gałęzi."""
    karty, dzieci, przynaleznosc = [], {t: [] for t, _ in DZIECI_KARTY}, []
    for obiekt in czytaj_karty(korzen):
        karty.append(obiekt["karta"])
        for tabela, _ in DZIECI_KARTY:
            dzieci[tabela].extend(obiekt.get(tabela, []))
        przynaleznosc.extend(obiekt.get("galezie", []))
    _wstaw(baza, "karty", karty)
    for tabela, _ in DZIECI_KARTY:
        _wstaw(baza, tabela, dzieci[tabela])
    _wstaw(baza, KATALOG_KARTY[0], przynaleznosc)
    return len(karty)


def _odtworz_indeksy(baza):
    """Odtwarza tabele indeksu i wyszukiwarki regułami potoku."""
    for tabela in ("slowa", "slowa_pelne"):
        baza.execute('DELETE FROM "%s"' % tabela)
    baza.execute("INSERT INTO karty_szukaj(karty_szukaj) VALUES ('delete-all')")
    scal_bazy.zindeksuj(baza)
    scal_bazy.zbuduj_przedrostki(baza)
    baza.execute("ANALYZE")


def zbuduj_baze(korzen, cel, rewizja=None):
    """Buduje bazę SQLite ze źródła prawdy w `korzen`. Zwraca ścieżkę bazy."""
    cel = str(cel)
    for ogon in ("", "-wal", "-shm"):
        if os.path.exists(cel + ogon):
            os.remove(cel + ogon)
    schemat = wczytaj_schemat(korzen)
    dane = wczytaj_katalog_json(korzen)
    baza = sqlite3.connect(cel)
    baza.execute("PRAGMA foreign_keys=OFF")
    utworz_tabele(baza, schemat)

    _wstaw(baza, KATALOG, wczytaj(korzen, KATALOG))
    _wczytaj_karty_i_dzieci(baza, korzen)
    for tabela in dane.get("tabele_pomocnicze", []):
        if tabela in ODTWARZANE:
            continue
        baza.execute('DELETE FROM "%s"' % tabela)  # tabele cienia FTS powstają puste
        _wstaw(baza, tabela, wczytaj(korzen, tabela))

    _odtworz_indeksy(baza)
    try:
        utworz_indeksy_i_widoki(baza, schemat)
    except sqlite3.OperationalError:
        _utworz_pojedynczo(baza, schemat)
    if rewizja:
        baza.execute("INSERT OR REPLACE INTO metryka VALUES ('rewizja_zrodla', ?)", (str(rewizja),))
    baza.commit()
    baza.execute("VACUUM")
    baza.close()
    return Path(cel)


def _utworz_pojedynczo(baza, schemat):
    """Tworzy indeksy i widoki po jednym, pomijając już istniejące."""
    for wpis in schemat["indeksy"] + schemat["widoki"]:
        try:
            baza.execute(wpis["sql"])
        except sqlite3.OperationalError:
            continue


def main():
    parser = argparse.ArgumentParser(description="Budowa bazy ze źródła prawdy")
    parser.add_argument("--korzen", required=True)
    parser.add_argument("--baza", required=True)
    parser.add_argument("--rewizja", default=None)
    argumenty = parser.parse_args()
    sciezka = zbuduj_baze(argumenty.korzen, argumenty.baza, argumenty.rewizja)
    print(json.dumps({"baza": str(sciezka)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
