"""Oprawa testów źródeł otwartych: katalog pakietu i katalog `kod/` na ścieżce."""

import sys
from pathlib import Path

PAKIET = Path(__file__).resolve().parents[1]
KOD = PAKIET.parent
for sciezka in (str(PAKIET), str(KOD / "szukaj"), str(KOD / "korekty"), str(KOD / "zasilanie")):
    if sciezka not in sys.path:
        sys.path.insert(0, sciezka)
