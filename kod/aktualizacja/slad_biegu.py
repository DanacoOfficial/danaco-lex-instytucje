"""Domknięcie biegu: ślad (log, list) do dziennika wydania, jeśli bieg je zbudował.

Wydzielone z ``bieg_kwartalny.sh`` (dawny heredoc Pythona w powłoce, pkt 25):
logika w pliku ``.py`` jest czytelna, sprawdzalna testem i podlega kontroli ruff,
inaczej niż kod wklejony do skryptu powłoki.

Dopóki bieg nie ma wydania (przerwany, „bez zmian”), ślad zostaje w ``dzienniki/``;
gdy wydanie powstało, ślad wędruje do ``wydania/<nr>/dziennik/`` (pkt 104).

    python3 slad_biegu.py <bieg> <plik-logu> [<plik-listu> …]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wydania  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("użycie: slad_biegu.py <bieg> [<plik> …]", file=sys.stderr)
        return 2
    bieg, *pliki = argv
    cel = wydania.przenies_slad(bieg, pliki)
    print(cel or "brak wydania dla tego biegu — ślad zostaje w dzienniki/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
