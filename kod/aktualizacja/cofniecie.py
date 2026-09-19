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
import getpass
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import przelaczanie  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ustawienia as ust  # noqa: E402


def teraz() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--powod", required=True, help="dlaczego cofamy — trafia do dziennika")
    ap.add_argument("--do", default=None, help="nazwa wydania docelowego; bez niej — poprzednie sprawne")
    ap.add_argument("--zatwierdzajacy", default=None)
    ap.add_argument("--bez-restartu", action="store_true")
    a = ap.parse_args()

    zatwierdzajacy = (a.zatwierdzajacy or os.environ.get("DANACO_ZATWIERDZAJACY")
                      or getpass.getuser())
    do = (ust.WYDANIA / a.do) if a.do else None
    if do is not None and not do.is_dir():
        print(f"nie ma wydania {a.do}", file=sys.stderr)
        return 2

    stan = przelaczanie.cofnij(zatwierdzajacy=zatwierdzajacy, powod=a.powod,
                               do=do, restartuj=not a.bez_restartu)
    ust.DZIENNIK_BIEGOW.parent.mkdir(parents=True, exist_ok=True)
    with ust.DZIENNIK_BIEGOW.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"czas": teraz(), "zdarzenie": "cofnięcie", **stan},
                           ensure_ascii=False) + "\n")
    print(json.dumps({"udane": stan.get("udane"), "decyzja": stan.get("decyzja"),
                      "wydanie": stan.get("wydanie")}, ensure_ascii=False))
    return 0 if stan.get("udane") else 2


if __name__ == "__main__":
    sys.exit(main())
