# -*- coding: utf-8 -*-
"""Wspólne normalizatory tekstu i czasu dla warstwy usługowej.

Dawniej `norm()` i `teraz()` mieszkały w `instytucje_db.py` razem z klasą
`BazaInstytucji`, która przy tworzeniu wykonuje schemat (zapis do bazy). Usługa
serwująca (`api_instytucje.py`) potrzebuje wyłącznie `norm()` do zapytań tylko
do odczytu, a przywożąc ją z `instytucje_db` ładowała też kod zdolny do zapisu
schematu. Wydzielenie tych dwóch funkcji tutaj daje jedno źródło reguły i
odcina usługę serwującą od kodu piszącego (pkt 73 planu).
"""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone
from typing import Optional


def teraz() -> str:
    """Znacznik czasu UTC w ISO 8601 (z zegara systemowego, nie z szacunku)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def norm(tekst: Optional[str]) -> str:
    """Normalizacja tekstu do klucza naturalnego: bez ogonków, małymi, jedna spacja.

    Ta sama reguła służy jako funkcja SQL `norm` w usłudze i jako klucz naturalny
    przy zapisie. Zmiana tutaj zmienia oba miejsca naraz — to jest cel wydzielenia.
    """
    if not tekst:
        return ""
    t = unicodedata.normalize("NFKD", str(tekst))
    t = t.replace("ł", "l").replace("Ł", "L")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.lower()
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()
