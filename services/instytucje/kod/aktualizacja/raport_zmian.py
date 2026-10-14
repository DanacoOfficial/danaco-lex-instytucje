"""Kwartalny raport o powstaniu i zniknięciu jednostek — bez zapisu do bazy.

Program wyłącznie porównuje i opisuje. Zestawia wykaz jednostek u wydawcy
z kartami w bazie i wskazuje: co u wydawcy przybyło, czego u niego nie ma,
a co w bazie jest. Żadnego wiersza nie dodaje ani nie kasuje — zakładanie
i wykreślanie kart należy do człowieka, a to jest materiał do jego decyzji.
"""

import argparse
import glob
import json
import os
import sqlite3
from datetime import datetime, timezone


def wykaz_zrodla(katalog_zrodel):
    """Tożsamości i nazwy jednostek z pobrania — z kart pobranych, po jednej na jednostkę."""
    wykaz = {}
    for plik in sorted(glob.glob(os.path.join(katalog_zrodel, "*.jsonl"))):
        with open(plik, encoding="utf-8") as strumien:
            wiersze = strumien.readlines()
        for wiersz in wiersze:
            rekord = json.loads(wiersz)
            if rekord.get("zrodlo_id") is None:
                continue
            wykaz[(rekord.get("kind", ""), rekord["zrodlo_id"])] = {
                "nazwa": rekord.get("nazwa", ""),
                "tree": rekord.get("tree", ""),
            }
    return wykaz


def wykaz_bazy(sciezka_bazy):
    baza = sqlite3.connect("file:%s?mode=ro" % sciezka_bazy, uri=True)
    wykaz = {}
    for kind, zrodlo_id, nazwa, tree, rodzaj in baza.execute(
        "SELECT kind, zrodlo_id, nazwa, tree, rodzaj FROM karty WHERE zrodlo_id IS NOT NULL"
    ):
        wykaz[(kind, zrodlo_id)] = {"nazwa": nazwa, "tree": tree, "rodzaj": rodzaj}
    rodzaje = dict(baza.execute("SELECT tree, rodzaj FROM katalog"))
    baza.close()
    return wykaz, rodzaje


def raport(sciezka_bazy, katalog_zrodel, plik_md, plik_jsonl):
    zrodlo = wykaz_zrodla(katalog_zrodel)
    baza, rodzaje = wykaz_bazy(sciezka_bazy)
    if not zrodlo:
        raise SystemExit("brak wykazów pobrania (*.wykaz.json) w %s" % katalog_zrodel)

    nowe = [(k, v) for k, v in zrodlo.items() if k not in baza]
    zniknione = [(k, v) for k, v in baza.items() if k not in zrodlo and v["tree"] in {x["tree"] for x in zrodlo.values()}]
    przemianowane = [
        (k, baza[k]["nazwa"], v["nazwa"])
        for k, v in zrodlo.items()
        if k in baza and v["nazwa"] and baza[k]["nazwa"] != v["nazwa"]
    ]

    wiersze = [
        "# Raport zmian w wykazie jednostek",
        "",
        "Zestawienie wykazu wydawcy z kartami w bazie. **Raport niczego nie zmienia** —",
        "zakładanie i wykreślanie kart pozostaje decyzją człowieka.",
        "",
        "| Miara | Liczba |",
        "|---|---:|",
        "| jednostek w wykazie wydawcy | %d |" % len(zrodlo),
        "| kart w bazie z tożsamością pobrania | %d |" % len(baza),
        "| **nowe u wydawcy, brak w bazie** | **%d** |" % len(nowe),
        "| **brak u wydawcy, są w bazie** | **%d** |" % len(zniknione),
        "| zmieniona nazwa | %d |" % len(przemianowane),
        "",
        "sprawdzono: %s" % datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    ]

    for tytul, pozycje, opis in (
        ("Nowe u wydawcy — do rozważenia założenia karty", nowe, "rodzaj katalogowy"),
        ("Brak u wydawcy — do sprawdzenia, czy jednostka zniesiona", zniknione, "rodzaj w bazie"),
    ):
        wiersze += ["", "## %s (%d)" % (tytul, len(pozycje)), ""]
        if not pozycje:
            wiersze.append("Brak.")
            continue
        wiersze += ["| Nazwa | %s | Tożsamość |" % opis, "|---|---|---|"]
        for klucz, dane in sorted(pozycje, key=lambda x: (x[1]["tree"], x[1]["nazwa"]))[:500]:
            wiersze.append(
                "| %s | %s | %s/%s |"
                % (dane["nazwa"], dane.get("rodzaj") or rodzaje.get(dane["tree"], dane["tree"]), klucz[0], klucz[1])
            )
        if len(pozycje) > 500:
            wiersze.append("")
            wiersze.append("Wypisano 500 z %d — komplet w pliku jsonl." % len(pozycje))

    if przemianowane:
        wiersze += ["", "## Zmieniona nazwa (%d)" % len(przemianowane), "", "| W bazie | U wydawcy |", "|---|---|"]
        for _, stara, nowa in sorted(przemianowane, key=lambda x: x[1])[:200]:
            wiersze.append("| %s | %s |" % (stara, nowa))

    with open(plik_md, "w", encoding="utf-8") as plik:
        plik.write("\n".join(wiersze) + "\n")
    if plik_jsonl:
        with open(plik_jsonl, "w", encoding="utf-8") as plik:
            for klucz, dane in nowe:
                plik.write(json.dumps({"stan": "nowa u wydawcy", "kind": klucz[0], "zrodlo_id": klucz[1], **dane}, ensure_ascii=False) + "\n")
            for klucz, dane in zniknione:
                plik.write(json.dumps({"stan": "brak u wydawcy", "kind": klucz[0], "zrodlo_id": klucz[1], **dane}, ensure_ascii=False) + "\n")
            for klucz, stara, nowa in przemianowane:
                plik.write(json.dumps({"stan": "zmieniona nazwa", "kind": klucz[0], "zrodlo_id": klucz[1], "w_bazie": stara, "u_wydawcy": nowa}, ensure_ascii=False) + "\n")
    return len(nowe), len(zniknione), len(przemianowane)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baza", required=True)
    parser.add_argument("--zrodla", required=True)
    parser.add_argument("--raport", required=True)
    parser.add_argument("--wykaz", default="")
    argumenty = parser.parse_args()
    nowe, zniknione, przemianowane = raport(
        argumenty.baza, argumenty.zrodla, argumenty.raport, argumenty.wykaz
    )
    print(
        json.dumps(
            {"nowe_u_wydawcy": nowe, "brak_u_wydawcy": zniknione, "zmieniona_nazwa": przemianowane},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
