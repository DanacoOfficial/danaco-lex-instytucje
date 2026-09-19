"""Wywołanie bramki bazy — jedno miejsce, spod którego woła je wejście i zatwierdzenie.

Bramkę utrzymuje część 1: docelowo ``bramka_bazy.py`` z przełącznikiem ``--tryb``
(kontrakt K4), dziś ``test_bazy.py``. Piszemy pod nowy interfejs, a gdy pliku
jeszcze nie ma, sięgamy po dawny — jeden i drugi zwraca ten sam werdykt, różnią
się tylko nazwą stanu „bez zmian”/„pusty”, który tutaj sprowadzamy do jednego.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

KATALOG = Path(__file__).resolve().parent

# Stan „nic się nie zmieniło” bramka część 1 nazywa „bez zmian”, dawny test —
# „pusty”. Na zewnątrz posługujemy się jedną nazwą, żeby reszta potoku nie
# rozgałęziała się na dwie pisownie tego samego.
BEZ_ZMIAN = "bez zmian"


def sciezka_bramki() -> tuple[Path, bool]:
    """Zwraca plik bramki i informację, czy to nowa bramka (przyjmuje ``--tryb``)."""
    nowa = KATALOG / "bramka_bazy.py"
    if nowa.exists():
        return nowa, True
    return KATALOG / "test_bazy.py", False


def uruchom(kandydat: Path, biezaca: Path, *, tryb: str, wynik: Path,
            zmiana_skladu: bool = False, powod_skladu: str = "",
            bez_testow: bool = False) -> tuple[str, dict]:
    """Uruchamia bramkę na kandydacie wobec bazy odniesienia.

    ``tryb`` to ``bieg`` albo ``wydanie`` (kontrakt K4). Dawna bramka nie zna
    tego przełącznika — wtedy go pomijamy. Werdykt „pusty” sprowadzamy do
    „bez zmian”. Brak czytelnego wyniku traktujemy jak werdykt czerwony, żeby
    milczenie bramki nigdy nie otwierało drogi na produkcję.
    """
    plik, nowa = sciezka_bramki()
    polecenie = [sys.executable, str(plik), "--kandydat", str(kandydat),
                 "--biezaca", str(biezaca), "--wynik", str(wynik)]
    if nowa:
        polecenie += ["--tryb", tryb]
    if zmiana_skladu:
        polecenie += ["--zmiana-skladu", "--powod-skladu", powod_skladu]
    if bez_testow:
        polecenie.append("--bez-testow")
    proces = subprocess.run(polecenie, capture_output=True, text=True, check=False)
    try:
        dane = json.loads(proces.stdout)
    except ValueError:
        return "czerwony", {"zarzuty": [f"bramka nie zwróciła wyniku: {proces.stderr[:300]}"]}
    werdykt = dane.get("werdykt", "czerwony")
    if werdykt == "pusty":
        werdykt = BEZ_ZMIAN
        dane["werdykt"] = BEZ_ZMIAN
    return werdykt, dane
