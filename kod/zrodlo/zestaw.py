"""Zastosowanie zestawu zmian w źródle prawdy (pkt 96, 97).

Zestaw zmian to plik JSONL, wiersz:
`{"id_zmiany","tabela","klucz","pole","przed","po","zrodlo_domena","dowod",...}`
(interfejs K4). `zastosuj_zestaw` nanosi zmiany na pliki źródła prawdy z bramką
na wartość „przed" (nie nadpisuje, gdy stan już inny), zapisuje rewizję do
dziennika i zwraca jej numer. Odrzucone pozycje wracają z powodem — weryfikacja
pozycja po pozycji (pkt 97) należy do warstwy wołającej.
"""

import argparse
import hashlib
import json
import os
import time

import kodek
from uklad import DZIECI_KARTY
from wczytaj import czytaj_karty, wczytaj_katalog_json

DZIECI_NAZWY = {t for t, _ in DZIECI_KARTY}


def _rowne(a, b):
    """Porównanie wartości „przed" ze stanem: puste i brak traktujemy jednakowo."""
    return (a if a is not None else "") == (b if b is not None else "")


def _nowa_rewizja(zmiany, zatwierdzajacy):
    znacznik = "%s|%s|%s" % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                             zatwierdzajacy, len(zmiany))
    return "r" + hashlib.sha256(znacznik.encode("utf-8")).hexdigest()[:12]


def zastosuj_zestaw(korzen, sciezka_zestawu, zatwierdzajacy, powod):
    """Nanosi zestaw zmian na źródło prawdy. Zwraca (rewizja, raport)."""
    zmiany = []
    with open(sciezka_zestawu, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if wiersz:
                zmiany.append(json.loads(wiersz))

    karty = {obiekt["karta"]["id"]: obiekt for obiekt in czytaj_karty(korzen)}
    naniesione, odrzucone = [], []
    dotkniete = set()

    for zmiana in zmiany:
        tabela = zmiana.get("tabela")
        pole = zmiana.get("pole")
        try:
            klucz = int(zmiana.get("klucz"))
        except (TypeError, ValueError):
            odrzucone.append({**zmiana, "powod": "klucz nie jest numerem karty"})
            continue
        obiekt = karty.get(klucz)
        if obiekt is None:
            odrzucone.append({**zmiana, "powod": "brak karty o tym kluczu"})
            continue
        if tabela == "karty":
            biezace = obiekt["karta"].get(pole)
            if not _rowne(biezace, zmiana.get("przed")):
                odrzucone.append({**zmiana, "powod": "stan inny niz wartosc przed", "stan": biezace})
                continue
            obiekt["karta"][pole] = zmiana.get("po")
            naniesione.append(zmiana)
            dotkniete.add(klucz)
        elif tabela in DZIECI_NAZWY:
            odrzucone.append({**zmiana, "powod": "zmiana dziecka karty wymaga lokatora wiersza"})
        else:
            odrzucone.append({**zmiana, "powod": "tabela pomocnicza — poza zakresem tego zestawu"})

    rewizja = _nowa_rewizja(naniesione, zatwierdzajacy)
    if naniesione:
        _przepisz_galezie(korzen, karty, dotkniete)
        _zapisz_rewizje(korzen, rewizja, zatwierdzajacy, powod, naniesione)
    raport = {
        "rewizja": rewizja,
        "naniesione": len(naniesione),
        "odrzucone": odrzucone,
    }
    return rewizja, raport


def _przepisz_galezie(korzen, karty, dotkniete):
    """Przepisuje pliki gałęzi zawierające zmienione karty."""
    dane = wczytaj_katalog_json(korzen)
    sciezka_wg_tree = {g["tree"]: g["sciezka"] for g in dane["galezie"]}
    # Grupujemy karty wedle gałęzi głównej (tam leży pełny obiekt karty).
    wg_galezi = {}
    for obiekt in karty.values():
        przynaleznosc = obiekt.get("galezie", [])
        glowna = next((p["tree"] for p in przynaleznosc if p.get("glowna")),
                      obiekt["karta"].get("tree"))
        wg_galezi.setdefault(glowna, []).append(obiekt)
    do_przepisania = {
        obiekt.get("galezie") and next((p["tree"] for p in obiekt["galezie"] if p.get("glowna")),
                                       obiekt["karta"].get("tree"))
        for obiekt in (karty[k] for k in dotkniete)
    }
    for tree in do_przepisania:
        sciezka = sciezka_wg_tree.get(tree)
        if not sciezka:
            continue
        plik = os.path.join(korzen, sciezka, "instytucje.jsonl")
        odeslania = _zachowaj_odeslania(plik)
        with open(plik, "w", encoding="utf-8") as strumien:
            for obiekt in wg_galezi.get(tree, []):
                strumien.write(kodek.zapisz(obiekt) + "\n")
            for wiersz in odeslania:
                strumien.write(wiersz + "\n")


def _zachowaj_odeslania(plik):
    """Zwraca wiersze odesłań z pliku gałęzi, do zapisania po kartach."""
    zachowane = []
    if not os.path.exists(plik):
        return zachowane
    with open(plik, encoding="utf-8") as strumien:
        for wiersz in strumien:
            wiersz = wiersz.strip()
            if wiersz and "odeslanie" in kodek.wczytaj_wiersz(wiersz):
                zachowane.append(wiersz)
    return zachowane


def _zapisz_rewizje(korzen, rewizja, zatwierdzajacy, powod, naniesione):
    wpis = {
        "rewizja": rewizja,
        "kiedy": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "zatwierdzajacy": zatwierdzajacy,
        "powod": powod,
        "zmiany": naniesione,
    }
    with open(os.path.join(korzen, "rewizje.jsonl"), "a", encoding="utf-8") as plik:
        plik.write(kodek.zapisz(wpis) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Zastosowanie zestawu zmian w źródle prawdy")
    parser.add_argument("--korzen", required=True)
    parser.add_argument("--zestaw", required=True)
    parser.add_argument("--zatwierdzajacy", required=True)
    parser.add_argument("--powod", required=True)
    argumenty = parser.parse_args()
    rewizja, raport = zastosuj_zestaw(
        argumenty.korzen, argumenty.zestaw, argumenty.zatwierdzajacy, argumenty.powod
    )
    print(json.dumps(raport, ensure_ascii=False))


if __name__ == "__main__":
    main()
