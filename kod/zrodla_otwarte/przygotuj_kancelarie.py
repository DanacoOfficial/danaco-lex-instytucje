"""Wytwarza zestaw dopisania kart kancelarii adwokackich i radcowskich (pkt 38).

    python3 kod/zrodla_otwarte/przygotuj_kancelarie.py --baza <db> --wyjscie <katalog>

Czyta tabele `adwokaci` i `radcowie_prawni` (dane z rejestrów otwartych), grupuje
adwokatów w kancelarie (wieloosobowe i spółki — pod jednym adresem) i zapisuje
zestaw dopisania kart do wskazanego katalogu (domyślnie `.dane-robocze/czesc-3`).
**Kart nie dopisuje** — to robi człowiek po zatwierdzeniu (WYMAGANIA-STALE 2.1).
"""

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

_TU = os.path.dirname(os.path.abspath(__file__))
if _TU not in sys.path:
    sys.path.insert(0, _TU)

import kancelarie  # noqa: E402
import polozenia  # noqa: E402


def _wiersze(baza, tabela):
    polaczenie = sqlite3.connect("file:%s?mode=ro" % baza, uri=True)
    polaczenie.row_factory = sqlite3.Row
    try:
        for wiersz in polaczenie.execute("SELECT * FROM %s" % tabela):
            yield dict(wiersz)
    finally:
        polaczenie.close()


def _zapisz(sciezka, wiersze):
    liczba = 0
    with open(sciezka, "w", encoding="utf-8") as plik:
        for wiersz in wiersze:
            plik.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
            liczba += 1
    return liczba


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baza", required=True)
    parser.add_argument("--wyjscie", default="")
    argumenty = parser.parse_args(argv)

    wyjscie = Path(argumenty.wyjscie) if argumenty.wyjscie \
        else polozenia.dane_robocze_czesci() / "kancelarie"
    wyjscie.mkdir(parents=True, exist_ok=True)

    adw = _zapisz(wyjscie / "kancelarie-adwokackie.jsonl",
                  kancelarie.zestaw_adwokacki(_wiersze(argumenty.baza, "adwokaci")))
    rad = _zapisz(wyjscie / "kancelarie-radcowskie.jsonl",
                  kancelarie.zestaw_radcowski(_wiersze(argumenty.baza, "radcowie_prawni")))
    podsumowanie = {"kart_adwokackich": adw, "kart_radcowskich": rad,
                    "razem": adw + rad, "wyjscie": str(wyjscie)}
    (wyjscie / "podsumowanie.json").write_text(
        json.dumps(podsumowanie, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(podsumowanie, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
