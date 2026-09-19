"""Oprawa testów źródeł otwartych: katalog pakietu i katalog `kod/` na ścieżce."""

import sys
from pathlib import Path

PAKIET = Path(__file__).resolve().parents[1]
KOD = PAKIET.parent
