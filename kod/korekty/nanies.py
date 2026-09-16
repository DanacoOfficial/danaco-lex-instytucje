"""Nałożenie korekt na bazę scaloną — kolejność ma znaczenie.

Korekty idą w kolejności wymuszonej zależnościami: najpierw znika to, czego
w bazie być nie powinno, potem porządkujemy zapis pól, potem scalamy karty
(bo scalanie porównuje nazwy, które dopiero co uporządkowano), a na końcu
wiążemy relacje i ludzi — te moduły wiążą po nazwie, więc muszą widzieć nazwy
ostateczne i karty już scalone.
"""

import argparse
import importlib
import json
import sqlite3
import sys
from pathlib import Path

KOLEJNOSC = (
    ("esad_i_wydzialy", "komórki nieistniejące i sklejone adresy"),
    ("pola_tekstowe", "zapis nazw, adresów, telefonów i rachunków"),
    ("teryt_i_dublety", "tożsamość terytorialna i scalenie dubletów"),
    ("dublety_adresowe", "karty rozdzielone zapisem adresu"),
    ("odwolawczosc", "droga odwoławcza i nadrzędność"),
    ("katalog_i_wlodarze", "etykiety katalogu i organy wykonawcze gmin"),
    ("kierownictwo_sadow", "kierownictwo sądów"),
    ("pochodzenie", "odpad po pobraniu i znaki obcego wydawcy"),
)


def nanies(sciezka_bazy, tylko=()):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    baza = sqlite3.connect(sciezka_bazy)
    dziennik = {}
    zastrzezenia = {}
    for nazwa, opis in KOLEJNOSC:
        if tylko and nazwa not in tylko:
            continue
        modul = importlib.import_module(nazwa)
        liczby = modul.zastosuj(baza)
        baza.commit()
        uwagi = modul.sprawdz(baza)
        dziennik[nazwa] = {"opis": opis, "liczby": liczby}
        if uwagi:
            zastrzezenia[nazwa] = uwagi
        print("%-22s %s" % (nazwa, json.dumps(liczby, ensure_ascii=False)), flush=True)
        for uwaga in uwagi:
            print("%-22s zastrzeżenie: %s" % ("", uwaga), flush=True)
    # Liczniki katalogu opisują stan sprzed korekt: scalenie dubletów i usunięcie
    # bytów nieistniejących zmienia liczebność rodzajów, a drzewo do klikania
    # czyta właśnie te liczby. Przeliczamy na końcu, po wszystkich modułach.
    przed = baza.execute(
        "SELECT COUNT(*) FROM katalog k WHERE k.liczba <> (SELECT COUNT(*) FROM karty WHERE karty.tree = k.tree)"
    ).fetchone()[0]
    baza.execute(
        "UPDATE katalog SET liczba = (SELECT COUNT(*) FROM karty WHERE karty.tree = katalog.tree)"
    )
    dziennik["liczniki_katalogu"] = {"opis": "przeliczenie liczebności rodzajów", "liczby": {"poprawionych": przed}}
    print("%-22s %s" % ("liczniki_katalogu", json.dumps({"poprawionych": przed}, ensure_ascii=False)), flush=True)
    baza.commit()
    baza.close()
    return dziennik, zastrzezenia


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baza", required=True)
    parser.add_argument("--tylko", default="", help="wykaz modułów po przecinku")
    parser.add_argument("--dziennik", default="")
    argumenty = parser.parse_args()
    tylko = tuple(x for x in argumenty.tylko.split(",") if x)
    dziennik, zastrzezenia = nanies(argumenty.baza, tylko)
    if argumenty.dziennik:
        with open(argumenty.dziennik, "w", encoding="utf-8") as plik:
            json.dump(
                {"korekty": dziennik, "zastrzezenia": zastrzezenia}, plik, ensure_ascii=False, indent=1
            )
    print("korekt nałożonych: %d, modułów z zastrzeżeniami: %d" % (len(dziennik), len(zastrzezenia)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
