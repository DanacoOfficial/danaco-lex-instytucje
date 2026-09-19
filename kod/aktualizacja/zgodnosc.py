"""Zgodność kodu z bazą przy starcie usługi (plan pkt 98).

Kod zestawiony z niewłaściwą bazą podaje błędne wyniki, więc usługa sprawdza to,
zanim zacznie odpowiadać, i przy niezgodności odmawia startu z czytelnym
komunikatem. W układzie wydań kod i baza są zbudowane razem, a wersja schematu
stoi w ``MANIFEST.json`` obok kodu — usługa porównuje ją z wersją bazy, którą ma
serwować. Rozjazd oznacza, że wskaźnik wskazuje bazę spoza tego wydania.

Część 7 woła to na wejściu ``api_instytucje.py`` i ``api_szukaj.py``:

    from aktualizacja.zgodnosc import wymus_zgodnosc_albo_wyjdz
    wymus_zgodnosc_albo_wyjdz(sciezka_bazy)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wydania  # noqa: E402


def wersja_schematu_kodu(od: Path | None = None) -> str | None:
    """Wersja schematu, z którą zbudowano ten kod — z manifestu wydania.

    Idziemy w górę od pliku kodu, aż napotkamy ``MANIFEST.json`` wydania. Poza
    wydaniem (kod uruchamiany wprost z ``kod/``) manifestu nie ma — wtedy nie
    mamy z czym porównywać i zwracamy ``None``.
    """
    start = (od or Path(__file__)).resolve()
    for katalog in start.parents:
        manifest = katalog / "MANIFEST.json"
        if manifest.exists():
            try:
                return json.loads(manifest.read_text(encoding="utf-8")).get("wersja_schematu")
            except ValueError:
                return None
    return None


def sprawdz_zgodnosc(baza: Path, oczekiwana: str | None = None) -> str | None:
    """Zwraca komunikat o niezgodności albo ``None``, gdy kod pasuje do bazy.

    Gdy wersji oczekiwanej nie da się ustalić (kod poza wydaniem, brak klucza),
    nie blokujemy — nie ma podstawy do odmowy, a fałszywa odmowa zatrzymałaby
    sprawną usługę. Blokuje wyłącznie stwierdzony rozjazd.
    """
    baza = Path(baza)
    if not baza.exists():
        return f"nie ma pliku bazy {baza}"
    if oczekiwana is None:
        oczekiwana = wersja_schematu_kodu()
    if oczekiwana is None:
        return None
    odczytana = wydania.wersja_schematu(baza)
    if odczytana is None:
        return None
    if str(odczytana) != str(oczekiwana):
        return (f"kod oczekuje schematu {oczekiwana}, baza ma {odczytana} — "
                f"wskaźnik wskazuje bazę spoza tego wydania; usługa nie startuje")
    return None


def wymus_zgodnosc_albo_wyjdz(baza: Path, oczekiwana: str | None = None) -> None:
    """Kończy proces kodem 1, jeżeli kod nie pasuje do bazy (pkt 98)."""
    komunikat = sprawdz_zgodnosc(baza, oczekiwana)
    if komunikat:
        print(komunikat, file=sys.stderr)
        sys.exit(1)
