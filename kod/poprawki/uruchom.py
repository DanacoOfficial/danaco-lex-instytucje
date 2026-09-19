"""Uruchamia wszystkie generatory części 5 i waliduje wytworzone zestawy zmian.

Zestawy i wykazy trafiają do katalogu danych roboczych części 5 (poza gitem
kodu). Wartości ustalone ze źródeł publicznych trzymane są w plikach wejściowych
`.dane-robocze/czesc-5/wejscie/*` i rejestrach `.dane-robocze/czesc-5/rejestry/*`
— nie w kodzie (K2.4).

Walidacja pilnuje kontraktu K4: komplet pól, brak podmian na wartość pustą,
poprawny JSON, oraz **brak kolizji między zestawami** — to samo pole tej samej
pozycji nie może mieć dwóch różnych wartości docelowych w dwóch zestawach.

    python3 -m kod.poprawki.uruchom [<baza>] [<katalog_wyjscia>]
"""

import json
import os
import sys

from kod.poprawki import gen_dublety
from kod.poprawki import gen_edoreczenia
from kod.poprawki import gen_gminy
from kod.poprawki import gen_regon
from kod.poprawki import gen_rozjazdy
from kod.poprawki import gen_sady_teryt
from kod.poprawki import gen_telefon
from kod.poprawki import gen_terminy
from kod.poprawki import gen_teryt
from kod.poprawki import gen_wiazanie
from kod.poprawki import gen_zakres

BAZA_DOMYSLNA = ("/danaco/projekty/danaco-lex-instytucje/.galezie/czesc-5/"
                 "produkcja/biezaca/instytucje.db")
WYJSCIE_DOMYSLNE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"

POLA_ZMIANY = {"id_zmiany", "tabela", "klucz", "pole", "przed", "po",
               "zrodlo_domena", "dowod", "ustalono", "autor", "uwagi"}


def _klucze_zestawu(sciezka):
    """Zbiór (tabela, klucz, pole) i mapa na wartość docelową jednego zestawu."""
    klucze = {}
    with open(sciezka, encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            wgz = json.loads(linia)
            klucze[(wgz["tabela"], wgz["klucz"], wgz["pole"])] = wgz["po"]
    return klucze


def _waliduj(katalog):
    bledy = []
    widziane: dict = {}  # (tabela,klucz,pole) -> (plik, po)
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.startswith("zestaw-") or not nazwa.endswith(".jsonl"):
            continue
        with open(os.path.join(katalog, nazwa), encoding="utf-8") as f:
            for i, linia in enumerate(f, 1):
                if not linia.strip():
                    continue
                try:
                    wgz = json.loads(linia)
                except json.JSONDecodeError as e:
                    bledy.append(f"{nazwa}:{i} zły JSON: {e}")
                    continue
                brak = POLA_ZMIANY - set(wgz)
                if brak:
                    bledy.append(f"{nazwa}:{i} brak pól {brak}")
                if not str(wgz.get("po", "")).strip():
                    bledy.append(f"{nazwa}:{i} pusta wartość docelowa")
                if not str(wgz.get("dowod", "")).strip():
                    bledy.append(f"{nazwa}:{i} brak dowodu")
                klucz = (wgz.get("tabela"), wgz.get("klucz"), wgz.get("pole"))
                if klucz in widziane:
                    plik0, po0 = widziane[klucz]
                    if po0 != wgz.get("po"):
                        bledy.append(
                            f"KOLIZJA: {klucz} — {plik0} ('{po0}') vs {nazwa} "
                            f"('{wgz.get('po')}')")
                else:
                    widziane[klucz] = (nazwa, wgz.get("po"))
    return bledy


def main():
    baza = sys.argv[1] if len(sys.argv) > 1 else BAZA_DOMYSLNA
    katalog = sys.argv[2] if len(sys.argv) > 2 else WYJSCIE_DOMYSLNE
    licz = {}

    def zapisz(poz, z, w=None):
        z.zapisz(katalog)
        if w is not None:
            w.zapisz(katalog)
        licz[poz] = (len(z), len(w) if w is not None else 0)

    zapisz(9, *gen_gminy.generuj(baza, katalog))
    zapisz(10, *gen_wiazanie.generuj(baza, katalog))
    zapisz(11, *gen_edoreczenia.generuj(baza, katalog))
    zapisz(12, *gen_sady_teryt.generuj(baza, katalog))
    zapisz(13, *gen_zakres.generuj(baza, katalog))
    # pkt 16 przed 101 — jego pola są wykluczane z pkt 101 (jedna wartość docelowa)
    z16, w16 = gen_rozjazdy.generuj(baza, katalog)
    zapisz(16, z16, w16)
    wyklucz = {(wg["tabela"], wg["klucz"], wg["pole"]) for wg in z16.wiersze}
    zapisz(17, *gen_regon.generuj(baza, katalog))
    zapisz(100, *gen_teryt.generuj(baza, katalog))
    zapisz(101, *gen_telefon.generuj(baza, katalog, wyklucz=wyklucz))
    zapisz(15, gen_terminy.generuj(katalog))
    zz, ww, dedup = gen_dublety.generuj(baza)
    gen_dublety.zapisz_dedup(dedup, katalog)
    zapisz(18, zz, ww)

    bledy = _waliduj(katalog)
    for poz in sorted(licz):
        zmian, wykaz = licz[poz]
        print(f"  pkt {poz:>3}: zmian={zmian:>6}  wykaz={wykaz:>6}")
    if bledy:
        print("\nBŁĘDY WALIDACJI:")
        for b in bledy[:50]:
            print("  ", b)
        return 1
    print("\nwalidacja: zestawy zgodne z K4, bez kolizji między zestawami")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
