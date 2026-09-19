"""Generator zestawu zmian dla pkt 15 — brakujące tryby w `terminy_zaskarzenia`.

Tabela `terminy_zaskarzenia` opisuje termin i podstawę prawną każdego środka
zaskarżenia, po `tryb`. Ścieżki odwoławcze (`sciezki_odwolawcze`) posługują się
11 trybami, których w tabeli terminów nie ma — usługa nie wyda dla nich terminu,
a asystent bierze fakty wyłącznie z bazy (pkt 42), więc nie odpowie o termin.

To dane referencyjne prawa, nie dane instytucji: termin i podstawa wynikają z
ustaw i rozporządzeń. Wartości — z adresem aktu (Dz.U. tekst jednolity) i
dosłownym cytatem przepisu — trzymane są w pliku wejściowym
`wejscie/pkt15-terminy.jsonl` (poza kodem, K2.4), a cytaty pozyskano z tekstów
jednolitych przez API eLI Sejmu (isap.sejm.gov.pl). Nowy wiersz zapisany jako
zestaw zmian keyowany po `tryb`; część 4 zakłada wiersz w źródle prawdy.

Uruchomienie:
    python3 kod/poprawki/gen_terminy.py <katalog_wyjscia>
"""

import json
import os
import sys

from zestaw import Zestaw

POLA = ("nazwa", "termin", "liczony_od", "podstawa_prawna", "uwaga")


def _wczytaj(katalog):
    sciezka = os.path.join(katalog, "wejscie", "pkt15-terminy.jsonl")
    with open(sciezka, encoding="utf-8") as f:
        return [json.loads(w) for w in f if w.strip()]


def generuj(katalog):
    z = Zestaw(15)
    for r in _wczytaj(katalog):
        dowod = f"{r['akt']}; {r['cytat']}"
        for pole in POLA:
            z.dodaj("terminy_zaskarzenia", r["tryb"], pole, "", r[pole],
                    r["domena"], dowod,
                    uwagi="nowy wiersz keyowany po tryb (pkt 15)")
    return z


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    z = generuj(sys.argv[1])
    sz = z.zapisz(sys.argv[1])
    print(f"pkt 15: {len(z)} zmian → {sz}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
