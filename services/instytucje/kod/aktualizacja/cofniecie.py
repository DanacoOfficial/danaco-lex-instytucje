"""Ręczne cofnięcie produkcji na poprzednie sprawne wydanie (plan pkt 30).

Jedno polecenie: przestawia produkcję na poprzednie sprawne wydanie — **kod
i baza razem** — sprawdza, że usługi stanęły (pkt 7), restartuje je, potwierdza
zdrowie, zapisuje w dzienniku. Nic nie jest kopiowane: cofnięcie to przestawienie
wskaźnika, więc trwa tyle, co jego zmiana (wzór Vercela, pkt 104).

    kod/aktualizacja/cofnij.sh --powod "8773 zwraca puste karty"
    kod/aktualizacja/cofnij.sh --do 2026-09-18-01 --powod "…"
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

from kod.aktualizacja import powiadom
from kod.aktualizacja import przelaczanie
from kod.aktualizacja import wydania

from kod import ustawienia as ust


def teraz() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--powod", required=True, help="dlaczego cofamy — trafia do dziennika")
    ap.add_argument("--do", default=None, help="nazwa wydania docelowego; bez niej — poprzednie sprawne")
    ap.add_argument("--zatwierdzajacy", default=None)
    ap.add_argument("--bez-restartu", action="store_true")
    ap.add_argument("--bez-powiadomienia", action="store_true", help="nie wysyłaj listu")
    a = ap.parse_args()

    # Bez domyślnego getpass.getuser(): cofnięcie produkcji to ręczna decyzja
    # człowieka, więc zatwierdzający musi być podany wprost (pkt 83).
    zatwierdzajacy = a.zatwierdzajacy or os.environ.get("DANACO_ZATWIERDZAJACY")
    if not zatwierdzajacy:
        print("cofnięcie wymaga --zatwierdzajacy (albo DANACO_ZATWIERDZAJACY)", file=sys.stderr)
        return 2
    # Cel cofnięcia leży w ``wydania/`` — to skład baz zastąpionych na produkcji
    # i jedyne, na co wolno się cofnąć (pkt 30). Szukamy po numerze, nie po ścieżce.
    do = wydania.znajdz_wydanie(a.do) if a.do else None
    if a.do and (do is None or not do.is_dir()):
        print(f"nie ma wydania {a.do}", file=sys.stderr)
        return 2

    try:
        stan = przelaczanie.cofnij(zatwierdzajacy=zatwierdzajacy, powod=a.powod,
                                   do=do, restartuj=not a.bez_restartu)
    except (PermissionError, RuntimeError) as blad:
        print(str(blad), file=sys.stderr)
        return 2
    ust.DZIENNIK_BIEGOW.parent.mkdir(parents=True, exist_ok=True)
    with ust.DZIENNIK_BIEGOW.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"czas": teraz(), "zdarzenie": "cofnięcie", **stan},
                           ensure_ascii=False) + "\n")
    # Powiadomienie o cofnięciu — pkt 30 wymaga tego wprost.
    if not a.bez_powiadomienia:
        try:
            powiadom.powiadom_o_cofnieciu(stan)
        except Exception as blad:  # noqa: BLE001
            print(f"powiadomienie o cofnięciu nie powiodło się: {blad}", file=sys.stderr)
    print(json.dumps({"udane": stan.get("udane"), "decyzja": stan.get("decyzja"),
                      "wydanie": stan.get("wydanie")}, ensure_ascii=False))
    return 0 if stan.get("udane") else 2


if __name__ == "__main__":
    sys.exit(main())
