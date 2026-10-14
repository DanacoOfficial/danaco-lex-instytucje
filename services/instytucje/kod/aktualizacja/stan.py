"""Stan układu wydań — co leży w przedsionku, na produkcji i w wydaniach.

Jedno polecenie odpowiadające na pytanie „co to za katalog i co w nim jest”::

    python3 -m kod.aktualizacja.stan
    python3 -m kod.aktualizacja.stan --json

Nic nie zmienia — sam odczyt. Kolejność wypisu idzie za drogą bazy:
przedsionek (weryfikacja) → produkcja (baza serwowana) → wydania (zastąpione,
droga cofnięcia).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from kod.aktualizacja import wydania

from kod import ustawienia as ust


def _opis(wydanie: Path) -> dict:
    manifest = wydania.czytaj_manifest(wydanie)
    baza = ust.baza_wydania(wydanie)
    return {
        "numer": wydania.nazwa_wydania(wydanie),
        "werdykt": manifest.get("werdykt"),
        "bieg": manifest.get("bieg"),
        "stan_na": manifest.get("stan_na"),
        "rewizja_kodu": manifest.get("rewizja_kodu"),
        "rewizja_zrodla_prawdy": manifest.get("rewizja_zrodla_prawdy"),
        "zatwierdzajacy": manifest.get("zatwierdzajacy"),
        "zeszlo_z_produkcji": manifest.get("zeszlo_z_produkcji"),
        "zastapione_przez": manifest.get("zastapione_przez"),
        "baza_bajtow": baza.stat().st_size if baza.exists() else None,
    }


def zbierz() -> dict:
    produkcja = wydania.wydanie_produkcyjne()
    czekajacy = wydania.kandydat_przedsionka()
    return {
        "przedsionek": {
            "katalog": str(ust.PRZEDSIONEK),
            "opis": "bazy w weryfikacji; tu i tylko tu składa bieg aktualizacji",
            "czeka_na_czlowieka": wydania.nazwa_wydania(czekajacy) if czekajacy else None,
            "wydania": [_opis(k) for k in wydania.kandydaci_przedsionka()],
        },
        "produkcja": {
            "katalog": str(ust.PRODUKCJA),
            "opis": "baza najnowsza, ta serwowana przez usługi",
            "wydanie": _opis(produkcja) if produkcja else None,
            "uklad_zmigrowany": ust.uklad_zmigrowany(),
        },
        "wydania": {
            "katalog": str(ust.WYDANIA),
            "opis": "bazy zastąpione na produkcji — droga cofnięcia, trzy ostatnie z bazą",
            "wydania": [_opis(w) for w in wydania.lista_wydan()],
            "cel_cofniecia": (lambda c: wydania.nazwa_wydania(c) if c else None)(
                wydania.poprzednie_sprawne(produkcja)),
        },
    }


def _wiersz(w: dict) -> str:
    # „bez bazy” to nie awaria: sprzątanie zdejmuje ciężką bazę spoza trójki,
    # a manifest i dziennik zostają na zawsze (pkt 33).
    waga = ("bez bazy" if w["baza_bajtow"] is None
            else f"baza {w['baza_bajtow'] / (1 << 20):.0f} MB")
    czesci = [f"{w['numer']}  {w['werdykt'] or '—':<13} {waga}"]
    if w.get("zastapione_przez"):
        czesci.append(f"zastąpione przez {w['zastapione_przez']}")
    return "    " + ", ".join(czesci)


def wypisz(stan: dict) -> None:
    p = stan["przedsionek"]
    print(f"przedsionek/  {p['opis']}")
    if not p["wydania"]:
        print("    (pusty — nic nie czeka na weryfikację)")
    for w in p["wydania"]:
        print(_wiersz(w))
    if p["czeka_na_czlowieka"]:
        print(f"    → na człowieka czeka {p['czeka_na_czlowieka']}")

    prod = stan["produkcja"]
    print(f"\nprodukcja/    {prod['opis']}")
    if prod["wydanie"]:
        print(_wiersz(prod["wydanie"]))
    elif prod["uklad_zmigrowany"]:
        print("    (pusta — żadne wydanie nie weszło jeszcze na produkcję)")
    else:
        print("    (układ sprzed migracji — baza w produkcja/biezaca, nie katalog wydania)")

    wyd = stan["wydania"]
    print(f"\nwydania/      {wyd['opis']}")
    if not wyd["wydania"]:
        print("    (puste — nic jeszcze nie zeszło z produkcji)")
    for w in wyd["wydania"]:
        print(_wiersz(w))
    if wyd["cel_cofniecia"]:
        print(f"    → cofnięcie wróci na {wyd['cel_cofniecia']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true", help="wypis maszynowy zamiast czytelnego")
    a = ap.parse_args(argv)
    stan = zbierz()
    if a.json:
        print(json.dumps(stan, ensure_ascii=False, indent=1))
    else:
        wypisz(stan)
    return 0


if __name__ == "__main__":
    sys.exit(main())
