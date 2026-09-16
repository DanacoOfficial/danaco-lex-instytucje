"""Scalenie części liścia pobranych równolegle w jeden plik wykazu."""

import argparse
import glob
import json
import os
import re


def scal(katalog_zrodel):
    wzor = re.compile(r"^(.*)\.czesc\d+-\d+\.jsonl$")
    liscie = {}
    for sciezka in glob.glob(os.path.join(katalog_zrodel, "*.czesc*-*.jsonl")):
        nazwa = os.path.basename(sciezka)
        dopasowanie = wzor.match(nazwa)
        if dopasowanie:
            liscie.setdefault(dopasowanie.group(1), []).append(sciezka)

    podsumowanie = []
    for tree, czesci in sorted(liscie.items()):
        niedomkniete = [c for c in czesci if not os.path.exists(c + ".gotowe")]
        if niedomkniete:
            podsumowanie.append((tree, 0, "części niedomknięte: %d" % len(niedomkniete)))
            continue
        widziane = set()
        rekordy = []
        for czesc in sorted(czesci):
            with open(czesc, encoding="utf-8") as plik:
                for wiersz in plik:
                    rekord = json.loads(wiersz)
                    klucz = (rekord.get("kind"), rekord.get("zrodlo_id"))
                    if klucz in widziane:
                        continue
                    widziane.add(klucz)
                    rekordy.append(rekord)
        rekordy.sort(key=lambda r: r.get("zrodlo_id") or 0)
        cel = os.path.join(katalog_zrodel, "%s.jsonl" % tree)
        with open(cel, "w", encoding="utf-8") as plik:
            for rekord in rekordy:
                plik.write(json.dumps(rekord, ensure_ascii=False) + "\n")
        with open(cel + ".gotowe", "w"):
            pass
        for czesc in czesci:
            os.remove(czesc)
            os.remove(czesc + ".gotowe")
        podsumowanie.append((tree, len(rekordy), "scalono"))
    return podsumowanie


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zrodla", required=True)
    argumenty = parser.parse_args()
    for tree, ile, uwaga in scal(argumenty.zrodla):
        print("%-10s %6d  %s" % (tree, ile, uwaga))


if __name__ == "__main__":
    main()
