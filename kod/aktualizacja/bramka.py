"""Wywołanie bramki bazy — jedno miejsce, spod którego woła je wejście i zatwierdzenie.

Bramkę utrzymuje część 1: moduł ``kod.aktualizacja.bramka_bazy`` z obowiązkowym
przełącznikiem ``--tryb`` (kontrakt K4), uruchamiany jako moduł pakietu z katalogu
drzewa kodu (pkt 66). Stan „pusty” dawnej bramki ``test_bazy.py`` sprowadzamy do
„bez zmian”, żeby reszta potoku nie rozgałęziała się na dwie pisownie.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

# Katalog drzewa kodu (ten, w którym leży `kod/`) — z niego bramka startuje jako moduł.
KORZEN = Path(__file__).resolve().parents[2]

BEZ_ZMIAN = "bez zmian"


def polecenie_bramki() -> list[str]:
    """Polecenie uruchamiające bramkę części 1 jako moduł pakietu."""
    return [sys.executable, "-m", "kod.aktualizacja.bramka_bazy"]


def uruchom(kandydat: Path, biezaca: Path, *, tryb: str, wynik: Path,
            zmiana_skladu: bool = False, powod_skladu: str = "",
            bez_testow: bool = False, zestaw: Path | None = None,
            swiadome_zmiany: Path | None = None) -> tuple[str, dict]:
    """Uruchamia bramkę na kandydacie wobec bazy odniesienia.

    ``tryb`` to ``bieg`` albo ``wydanie`` (kontrakt K4). Werdykt „pusty”
    sprowadzamy do „bez zmian”. Brak czytelnego wyniku traktujemy jak werdykt
    czerwony, żeby milczenie bramki nigdy nie otwierało drogi na produkcję.
    ``zestaw`` — zestaw naniesiony na kandydata (warta 91 buduje „źródło + zestaw”);
    ``swiadome_zmiany`` — wykaz świadomych zmian wydania (tylko tryb ``wydanie``).
    """
    polecenie = [*polecenie_bramki(), "--kandydat", str(kandydat),
                 "--biezaca", str(biezaca), "--wynik", str(wynik), "--tryb", tryb]
    if zmiana_skladu:
        polecenie += ["--zmiana-skladu", "--powod-skladu", powod_skladu]
    if zestaw is not None:
        polecenie += ["--zestaw", str(zestaw)]
    if swiadome_zmiany is not None:
        polecenie += ["--swiadome-zmiany", str(swiadome_zmiany)]
    if bez_testow:
        polecenie.append("--bez-testow")
    proces = subprocess.run(polecenie, capture_output=True, text=True, check=False,
                            cwd=KORZEN)
    try:
        dane = json.loads(proces.stdout)
    except ValueError:
        return "czerwony", {"zarzuty": [f"bramka nie zwróciła wyniku: {proces.stderr[:300]}"]}
    werdykt = dane.get("werdykt", "czerwony")
    if werdykt == "pusty":
        werdykt = BEZ_ZMIAN
        dane["werdykt"] = BEZ_ZMIAN
    return werdykt, dane
