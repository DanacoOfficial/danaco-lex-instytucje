"""Świeżość źródeł — czy wydawcy opublikowali dane nowsze niż te, z których złożono bazę.

Bieg cotygodniowy odświeża z sieci trzy rodzaje z 81 (sądy, prokuratury, komornicy).
Pozostałe 78 rodzajów — urzędy — stoją na plikach pobranych jednorazowo i wymienionych
w `zrodla.tsv` kompletu wykazów. Ten program nie aktualizuje danych: dla każdego zbioru
dane.gov.pl pyta o najnowszy zasób i porównuje jego datę ze stanem danych w bazie,
żeby list po biegu mówił wprost, które źródła się zestarzały.

Niczego nie zapisuje poza własnym wynikiem i nie zmienia kodu wyjścia biegu — brak
sieci albo odmowa API trafiają do wyniku jako błąd pozycji, nie jako awaria.

    python3 sprawdz_swiezosc.py --wynik produkcja/aktualizacje/swiezosc-<bieg>.json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLA = KORZEN / "robocza" / "zrodla" / "2026-09-14-wykazy" / "zrodla.tsv"
API = "https://api.dane.gov.pl/1.4/datasets/{}/resources?sort=-created&per_page=20"
LIMIT_S = 20
DATA = re.compile(r"\d{4}-\d{2}-\d{2}")
ZBIOR = re.compile(r"zbi[oó]r\s+(\d+)")


def pozycje_zrodel(sciezka: Path) -> list[dict]:
    """Wiersze `zrodla.tsv` z numerem zbioru dane.gov.pl; pozostałe nie mają czego odpytać."""
    wynik = []
    with sciezka.open(encoding="utf-8", newline="") as plik:
        for w in csv.DictReader(plik, delimiter="\t"):
            zbior = ZBIOR.search(w.get("zrodlo", "")) or ZBIOR.search(w.get("licencja", ""))
            if not zbior:
                continue
            # Zbiór złożony z kilku plików ma kilka dat; baza jest tak świeża jak najnowszy z nich.
            daty = DATA.findall(w.get("stan_danych", "")) or DATA.findall(w.get("pobrano", ""))
            wynik.append({"zbior": int(zbior.group(1)), "zrodlo": w["zrodlo"],
                          "uzycie": w.get("uzycie", ""), "stan_w_bazie": max(daty) if daty else None})
    return wynik


def najnowszy_zasob(zbior: int) -> dict:
    zadanie = urllib.request.Request(API.format(zbior), headers={
        "Accept": "application/json", "User-Agent": "danaco-lex-instytucje/1.0 (sprawdz_swiezosc)"})
    with urllib.request.urlopen(zadanie, timeout=LIMIT_S) as odp:
        dane = json.load(odp)
    najlepszy = None
    for zasob in dane.get("data", []):
        atr = zasob.get("attributes", {})
        data = (atr.get("data_date") or atr.get("created") or "")[:10]
        if DATA.fullmatch(data) and (najlepszy is None or data > najlepszy["data"]):
            najlepszy = {"data": data, "tytul": atr.get("title"), "zasob": zasob.get("id")}
    return najlepszy or {}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zrodla", default=str(ZRODLA))
    ap.add_argument("--wynik", default=None, help="gdzie zapisać wynik w JSON")
    a = ap.parse_args()

    pozycje = pozycje_zrodel(Path(a.zrodla))
    for p in pozycje:
        try:
            z = najnowszy_zasob(p["zbior"])
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as blad:
            p.update(status="blad", blad=str(blad)[:200])
            continue
        p.update(dostepne=z.get("data"), tytul_zasobu=z.get("tytul"), zasob=z.get("zasob"))
        if not z:
            p["status"] = "brak-zasobow"
        elif p["stan_w_bazie"] and z["data"] > p["stan_w_bazie"]:
            p["status"] = "nowsze"
        else:
            p["status"] = "aktualne"

    podsumowanie = {s: sum(1 for p in pozycje if p["status"] == s)
                    for s in ("aktualne", "nowsze", "blad", "brak-zasobow")}
    wynik = {"sprawdzono": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "podsumowanie": podsumowanie,
             "pozycje": pozycje}
    tekst = json.dumps(wynik, ensure_ascii=False, indent=1)
    if a.wynik:
        Path(a.wynik).parent.mkdir(parents=True, exist_ok=True)
        Path(a.wynik).write_text(tekst + "\n", encoding="utf-8")
    print(json.dumps(podsumowanie, ensure_ascii=False))
    for p in pozycje:
        if p["status"] != "aktualne":
            print(f"  {p['status']}: zbiór {p['zbior']} — {p['zrodlo'][:70]} "
                  f"(w bazie {p['stan_w_bazie']}, dostępne {p.get('dostepne')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
