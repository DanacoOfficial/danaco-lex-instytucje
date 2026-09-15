#!/usr/bin/env python3
"""Kontrola repozytorium: zerwane odnośniki, sieroty, puste strony.

Repozytorium ma 22 tys. stron i nikt ich nie obejrzy ręcznie, więc kontrola musi być maszynowa:
każdy odnośnik wewnętrzny ma prowadzić do istniejącego pliku, każda strona szczegółów ma być
osiągalna z któregoś drzewa (inaczej istnieje, ale nikt do niej nie dojdzie), a żadna strona
nie może być pusta.
"""
import argparse
import json
import os
import re
from collections import Counter
from urllib.parse import unquote

ODNOSNIK = re.compile(r'(?:href|src)="([^"#?]+)"')


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", required=True)
    a = p.parse_args()
    korzen = os.path.abspath(a.repo)

    strony, zasoby = [], set()
    for sciezka, _, pliki in os.walk(korzen):
        for n in pliki:
            pelna = os.path.join(sciezka, n)
            zasoby.add(os.path.relpath(pelna, korzen))
            if n.endswith(".html"):
                strony.append(pelna)

    zerwane, wskazane, puste = Counter(), set(), []
    for pelna in strony:
        with open(pelna, encoding="utf-8") as f:
            tresc = f.read()
        if len(tresc) < 400:
            puste.append(os.path.relpath(pelna, korzen))
        katalog = os.path.dirname(pelna)
        for cel in ODNOSNIK.findall(tresc):
            if cel.startswith(("http://", "https://", "mailto:", "tel:", "//")):
                continue
            docelowy = os.path.normpath(os.path.join(katalog, unquote(cel)))
            wzgledny = os.path.relpath(docelowy, korzen)
            if wzgledny not in zasoby:
                zerwane[f"{os.path.relpath(pelna, korzen)} → {cel}"] += 1
            elif wzgledny.startswith("i" + os.sep):
                wskazane.add(wzgledny)

    szczegoly = {z for z in zasoby if z.startswith("i" + os.sep) and z.endswith(".html")}
    sieroty = sorted(szczegoly - wskazane)

    wynik = {
        "stron": len(strony), "plikow": len(zasoby),
        "stron_szczegolow": len(szczegoly), "osiagalnych_z_drzew": len(wskazane),
        "sierot": len(sieroty), "zerwanych_odnosnikow": sum(zerwane.values()),
        "pustych_stron": len(puste),
        "przyklady_zerwanych": list(zerwane)[:10],
        "przyklady_sierot": sieroty[:10],
        "przyklady_pustych": puste[:10],
    }
    print(json.dumps(wynik, ensure_ascii=False, indent=2))
    return 0 if not zerwane and not sieroty and not puste else 1


if __name__ == "__main__":
    raise SystemExit(main())
