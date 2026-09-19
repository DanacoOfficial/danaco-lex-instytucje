# -*- coding: utf-8 -*-
"""Porównanie wersjonowanych jednostek systemd z plikami czynnymi w /etc (pkt 61).

Wszystkie jednostki repozytorium leżą w jednym katalogu (ten). Plik czynny
każdej z nich leży w /etc/systemd/system. Ta warta mówi, gdzie repo rozjechało
się z /etc, i wskazuje pozostałości do usunięcia (np. `*.przed-procesami`).

Nie zmienia niczego w /etc — sam odczyt. Wynik ma czytać bramka (część 1) i
pakiet przełączenia; wdrożenie robi Operator ręcznie (`cp` + `daemon-reload`).

Użycie:
    python3 sprawdz_jednostki.py            # wypisz różnice, kod 0/1
    from sprawdz_jednostki import roznice    # lista rozjazdów dla bramki
"""

from __future__ import annotations

import glob
import os
import sys
from dataclasses import dataclass
from typing import Optional

KATALOG = os.path.dirname(os.path.abspath(__file__))
ETC = "/etc/systemd/system"

# repo (względem tego katalogu) -> plik czynny w /etc.
# Wzorzec szukaj wdraża się bez rozszerzenia `.wzor`.
MAPA = {
    "danaco-instytucje-api.service": "danaco-instytucje-api.service",
    "danaco-instytucje-api.service.d/pamiec.conf": "danaco-instytucje-api.service.d/pamiec.conf",
    "danaco-instytucje-szukaj.service.wzor": "danaco-instytucje-szukaj.service",
    "danaco-instytucje-szukaj.service.d/pamiec.conf": "danaco-instytucje-szukaj.service.d/pamiec.conf",
    "danaco-instytucje-podglad.service.wzor": "danaco-instytucje-podglad.service",
    "danaco-instytucje-raport.service": "danaco-instytucje-raport.service",
    "danaco-instytucje-raport.timer": "danaco-instytucje-raport.timer",
    "danaco-instytucje-aktualizacja.service": "danaco-instytucje-aktualizacja.service",
    "danaco-instytucje-aktualizacja.timer": "danaco-instytucje-aktualizacja.timer",
}


@dataclass
class Rozjazd:
    plik_repo: str
    plik_etc: str
    rodzaj: str          # "brak_w_etc" | "rozna_tresc" | "pozostalosc"
    szczegol: str = ""


def _czytaj(sciezka: str) -> Optional[str]:
    try:
        with open(sciezka, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def roznice(katalog_repo: str = KATALOG, etc: str = ETC) -> list[Rozjazd]:
    wynik: list[Rozjazd] = []
    for wzgledny, cel in MAPA.items():
        sciezka_repo = os.path.join(katalog_repo, wzgledny)
        sciezka_etc = os.path.join(etc, cel)
        tresc_repo = _czytaj(sciezka_repo)
        if tresc_repo is None:
            continue  # pliku nie ma w repo — nie nasza rzecz w tej warcie
        tresc_etc = _czytaj(sciezka_etc)
        if tresc_etc is None:
            wynik.append(Rozjazd(wzgledny, sciezka_etc, "brak_w_etc",
                                 "jednostka wersjonowana nie została wdrożona do /etc"))
        elif tresc_etc != tresc_repo:
            wynik.append(Rozjazd(wzgledny, sciezka_etc, "rozna_tresc",
                                 "treść w /etc różni się od wersjonowanej"))
    # Pozostałości: kopie zapasowe jednostek zostawione w /etc (np. przy zmianie
    # na wieloprocesowość powstał danaco-instytucje-szukaj.service.przed-procesami).
    for pozostalosc in sorted(glob.glob(os.path.join(etc, "danaco-instytucje-*.przed-*"))):
        wynik.append(Rozjazd("—", pozostalosc, "pozostalosc",
                             "kopia zapasowa jednostki do usunięcia po sprawdzeniu"))
    return wynik


def main() -> int:
    lista = roznice()
    if not lista:
        print("jednostki systemd: repo zgodne z /etc, brak pozostałości")
        return 0
    for r in lista:
        print(f"[{r.rodzaj}] {r.plik_repo} ↔ {r.plik_etc}: {r.szczegol}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
