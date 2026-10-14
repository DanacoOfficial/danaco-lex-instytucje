"""Kandydat biegu: baza ze źródła prawdy z naniesionym zestawem zmian, bez zapisu do źródła.

Bieg kwartalny (część 2) składa kandydata jako „źródło + zestaw” (R7 części 1):
zestaw nanosimy na kopię źródła prawdy w warstwie roboczej, budujemy z niej bazę
i kopię usuwamy. Źródło prawdy zmienia dopiero ręczne zatwierdzenie
(`zastosuj_zestaw`, pkt 2.1, 3.7, 96).

    python3 -m kod.zrodlo.zbuduj_kandydata --zestaw <zestaw.jsonl> --cel <baza>

Wynik na standardowe wyjście (JSON): baza, liczba naniesionych i odrzuconych
pozycji zestawu. Kod 0 — kandydat zbudowany, inny — awaria.
"""

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from kod import ustawienia as ust
from kod import zrodlo
from kod.zrodlo.buduj import zbuduj_baze
from kod.zrodlo.zestaw import zastosuj_zestaw


def zbuduj_kandydata(zestaw, cel, korzen=None, robocze=None):
    """Buduje bazę `cel` ze źródła prawdy `korzen` z naniesionym zestawem. Zwraca raport."""
    korzen = Path(korzen or zrodlo.korzen())
    robocze = Path(robocze or ust.KATALOG_KANDYDATA)
    robocze.mkdir(parents=True, exist_ok=True)
    katalog = Path(tempfile.mkdtemp(prefix="kandydat-zrodlo-", dir=str(robocze)))
    try:
        kopia = katalog / "zrodlo-prawdy"
        shutil.copytree(korzen, kopia, ignore=shutil.ignore_patterns(".git"))
        rewizja, raport = zastosuj_zestaw(str(kopia), str(zestaw), "bieg", "kandydat biegu",
                                          w_git=False)
        Path(cel).parent.mkdir(parents=True, exist_ok=True)
        zbuduj_baze(str(kopia), str(cel))
    finally:
        shutil.rmtree(katalog, ignore_errors=True)
    return {"baza": str(cel), "rewizja_robocza": rewizja,
            "naniesione": raport["naniesione"], "odrzucone": len(raport["odrzucone"]),
            "odrzucone_pozycje": raport["odrzucone"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--zestaw", required=True, help="zestaw zmian biegu (K4)")
    parser.add_argument("--cel", required=True, help="ścieżka bazy kandydata")
    parser.add_argument("--korzen", default=None, help="źródło prawdy (domyślnie z ustawień)")
    argumenty = parser.parse_args(argv)
    if not Path(argumenty.zestaw).exists():
        print("nie ma zestawu zmian: %s" % argumenty.zestaw, file=sys.stderr)
        return 2
    raport = zbuduj_kandydata(argumenty.zestaw, argumenty.cel, argumenty.korzen)
    print(json.dumps(raport, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
