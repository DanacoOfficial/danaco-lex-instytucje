"""Kroki potoku po naniesieniu korekt: indeks, przedrostki, statystyki planisty.

Logika przeniesiona z heredoców `zloz_baze.sh` do pliku (pkt 25). Część korekt
zmienia nazwy i rodzaje, więc indeks trzeba przeliczyć po nich, a nie przed;
przy okazji odświeżamy przedrostki podpowiedzi (pkt 22) i statystyki planisty.
"""

import argparse
import os
import sqlite3
import sys

KATALOG_KODU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "zasilanie"))
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "szukaj"))
sys.path.insert(0, KATALOG_KODU)

import scal_bazy  # noqa: E402
from wspolne import zaindeksuj  # noqa: E402


def wykonaj(sciezka_bazy):
    """Przelicza indeks, przedrostki i statystyki po korektach. Zwraca liczby."""
    baza = sqlite3.connect(sciezka_bazy)
    wpisow = zaindeksuj(baza)
    przedrostkow = scal_bazy.zbuduj_przedrostki(baza)
    baza.execute(
        "INSERT OR REPLACE INTO metryka VALUES ('indeks_wersja', ?)",
        (scal_bazy.wersja_regul(),),
    )
    baza.execute("ANALYZE")
    baza.commit()
    baza.close()
    return {"wpisy_indeksu": wpisow, "przedrostki_podpowiedzi": przedrostkow}


def main():
    parser = argparse.ArgumentParser(description="Kroki potoku po korektach")
    parser.add_argument("baza")
    argumenty = parser.parse_args()
    liczby = wykonaj(argumenty.baza)
    print("indeks %(wpisy_indeksu)d, przedrostki %(przedrostki_podpowiedzi)d, "
          "statystyki planisty przeliczone" % liczby)


if __name__ == "__main__":
    main()
