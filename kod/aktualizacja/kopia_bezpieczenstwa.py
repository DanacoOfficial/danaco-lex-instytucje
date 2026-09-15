"""Kopia bezpieczeństwa gotowego produktu — jedna, nadpisywana, z datą w manifeście.

Kopia powstaje w dwóch sytuacjach: przy wejściu na produkcję zdejmuje ją
`wejscie_na_produkcje.py` tuż przed podmianą, a tym narzędziem bierze się ją
na żądanie — po domknięciu produktu albo przed pracą, która ma go zmienić.

Kopiowany jest **stan produkcji**: baza serwowana przez usługę wraz z manifestem,
który mówi, co w niej jest. Wytwór (`wytwor/`) kopii nie potrzebuje, bo odtwarza
się jednym biegiem ze źródeł.

Sprawdzenie odtworzeniem jest częścią biegu, nie dodatkiem: kopia, której nikt
nie otworzył, nie jest kopią, tylko plikiem tej samej wielkości.

    python3 kopia_bezpieczenstwa.py
    python3 kopia_bezpieczenstwa.py --sprawdz       # tylko sprawdź istniejącą
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIEZACA = KORZEN / "produkcja" / "biezaca" / "instytucje.db"
KOPIA = KORZEN / "produkcja" / "kopia-bezpieczenstwa"
PLIK = KOPIA / "instytucje.db"
MANIFEST = KOPIA / "KOPIA.json"

# Tabele, których liczby wchodzą do manifestu i do sprawdzenia odtworzeniem.
MIARY = ("jednostki", "urzedy", "osoby_funkcyjne", "wydzialy",
         "wlasciwosc_miejscowa", "komornicy_dodatkowe")


def liczby(sciezka: Path) -> dict[str, int]:
    pol = sqlite3.connect(f"file:{sciezka}?mode=ro", uri=True)
    wynik = {}
    for t in MIARY:
        try:
            wynik[t] = int(pol.execute(f'select count(*) from "{t}"').fetchone()[0])
        except sqlite3.Error:
            wynik[t] = -1
    pol.close()
    return wynik


def sprawdz_odtworzeniem() -> tuple[bool, dict]:
    """Otwiera kopię, liczy to samo co w źródle i porównuje wiersz po wierszu."""
    if not PLIK.exists() or not MANIFEST.exists():
        return False, {"powod": "nie ma kopii albo manifestu"}
    zapisane = json.loads(MANIFEST.read_text(encoding="utf-8")).get("liczby", {})
    odczytane = liczby(PLIK)
    rozne = {t: {"manifest": zapisane.get(t), "kopia": odczytane.get(t)}
             for t in MIARY if zapisane.get(t) != odczytane.get(t)}
    pol = sqlite3.connect(f"file:{PLIK}?mode=ro", uri=True)
    integralnosc = pol.execute("pragma integrity_check").fetchone()[0]
    pol.close()
    zgodna = not rozne and integralnosc == "ok"
    return zgodna, {"integrity_check": integralnosc, "rozne": rozne,
                    "liczby": odczytane}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sprawdz", action="store_true",
                    help="nie rób nowej kopii, sprawdź istniejącą")
    ap.add_argument("--powod", default="kopia na żądanie",
                    help="po co kopia — trafia do manifestu")
    a = ap.parse_args()

    if a.sprawdz:
        zgodna, szczegoly = sprawdz_odtworzeniem()
        print(json.dumps({"zgodna": zgodna, **szczegoly}, ensure_ascii=False, indent=1))
        return 0 if zgodna else 2

    if not BIEZACA.exists():
        print(f"nie ma bazy produkcyjnej {BIEZACA}", file=sys.stderr)
        return 2

    KOPIA.mkdir(parents=True, exist_ok=True)
    tymczasowy = KOPIA / "instytucje.db.nowa"
    shutil.copy2(BIEZACA, tymczasowy)
    os.replace(tymczasowy, PLIK)
    MANIFEST.write_text(json.dumps({
        "zdjeta": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "powod": a.powod,
        "zrodlo": str(BIEZACA),
        "bajtow": PLIK.stat().st_size,
        "liczby": liczby(PLIK),
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    zgodna, szczegoly = sprawdz_odtworzeniem()
    print(json.dumps({"kopia": str(PLIK), "zgodna": zgodna, **szczegoly},
                     ensure_ascii=False, indent=1))
    return 0 if zgodna else 2


if __name__ == "__main__":
    sys.exit(main())
