"""Migracja żywego układu na układ wydań wzorem Vercela (plan pkt 104).

**Przygotowana, nieuruchomiona.** Skrypt przekształca dotychczasowy układ
(``produkcja/biezaca``, ``produkcja/przedsionek``, ``produkcja/kopia-bezpieczenstwa``,
luźne pliki w ``produkcja/aktualizacje``) na docelowy: ``wydania/<data>-<nr>``,
``robocze/`` i wskaźniki ``produkcja`` oraz ``przedsionek``. Domyślnie tylko
wypisuje plan; przełącznik ``--wykonaj`` wykonuje go i wolno go podać **wyłącznie
na kopii** — nigdy na żywym katalogu produkcyjnym (K2, uwagi części 2).

Co robi (na kopii):

1. składa pierwsze wydanie ``<data>-01`` z bieżącej bazy produkcyjnej, migawki
   ``kod/`` i ``produkcja/usluga/`` oraz podglądu; werdykt „zielony” (to jest
   stan, który dziś obowiązuje na produkcji);
2. luźne pliki ``produkcja/aktualizacje/`` przenosi do dziennika tego wydania —
   porządkuje 17 plików w miejsce, którego dotyczą (pkt 104);
3. zakłada ``robocze/`` (następca zniesionego ``wytwor/``);
4. archiwizuje dawny katalog ``produkcja/`` jako ``stan-dawny-produkcja/`` i stawia
   w jego miejsce wskaźnik ``produkcja`` → ``wydania/<data>-01``.

Czego NIE rozstrzyga sam (do uzgodnienia z częścią 7 i scaleniem): docelowe
miejsce kodu usług — czy ``produkcja/usluga`` zostaje w repozytorium kodu, czy
usługi biegną wyłącznie z ``wydania/<nr>/kod``. Migawka usług jest w wydaniu,
więc wydanie jest samowystarczalne; archiwum trzyma oryginał do decyzji.

    python3 migracja_ukladu.py --korzen /ścieżka/do/kopii            # tylko plan
    python3 migracja_ukladu.py --korzen /ścieżka/do/kopii --wykonaj --rozumiem-ze-to-kopia
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wydania  # noqa: E402

# Główny katalog projektu na serwerze — na nim skrypt nie ruszy nawet z --wykonaj.
GLOWNY_KATALOG = Path("/danaco/projekty/danaco-lex-instytucje")


def _symlink_wzgledny(wskaznik: Path, cel: Path) -> None:
    cel = cel.resolve()
    wzgledny = os.path.relpath(cel, wskaznik.parent)
    if wskaznik.is_symlink() or wskaznik.exists():
        wskaznik.unlink()
    wskaznik.symlink_to(wzgledny)


def plan_migracji(korzen: Path, data: str) -> list[str]:
    baza = korzen / "produkcja" / "biezaca" / "instytucje.db"
    kroki = [
        f"wydanie {data}-01 z bazy {baza} + migawka kod/ i produkcja/usluga/",
        "luźne pliki produkcja/aktualizacje/ → wydania/<nr>/dziennik/aktualizacje-dawne/",
        "założenie robocze/",
        "archiwizacja produkcja/ → stan-dawny-produkcja/",
        "wskaźnik produkcja → wydania/<nr>",
    ]
    return kroki


def wykonaj(korzen: Path, data: str) -> dict:
    korzen = korzen.resolve()
    baza = korzen / "produkcja" / "biezaca" / "instytucje.db"
    if not baza.exists():
        raise SystemExit(f"nie ma bazy produkcyjnej {baza} — nie ma czego migrować")
    korzen_wydan = korzen / "wydania"
    if korzen_wydan.exists():
        raise SystemExit(f"{korzen_wydan} już istnieje — układ wydań wygląda na założony")

    usluga_zrodlo = korzen / "produkcja" / "usluga"
    podglad_zrodlo = korzen / "produkcja" / "podglad"
    wydanie = wydania.zbuduj_wydanie(
        baza, werdykt="zielony", bieg=None,
        kod_zrodlo=korzen / "kod",
        podglad_zrodlo=podglad_zrodlo if podglad_zrodlo.is_dir() else None,
        data=data, korzen_wydan=korzen_wydan,
        dodatki_manifestu={"pochodzenie": "migracja układu na wzór Vercela"})

    # Kod usług do migawki wydania — usługa wydania biegnie z niej (pkt 21).
    if usluga_zrodlo.is_dir():
        shutil.copytree(usluga_zrodlo, wydanie / wydania.ust.PODKAT_KOD / "usluga",
                        ignore=wydania.POMIJANE_W_KODZIE, dirs_exist_ok=True)

    # Luźne pliki aktualizacji → dziennik wydania, którego dotyczą.
    aktualizacje = korzen / "produkcja" / "aktualizacje"
    if aktualizacje.is_dir():
        cel = wydania.ust.dziennik_wydania(wydanie) / "aktualizacje-dawne"
        cel.mkdir(parents=True, exist_ok=True)
        for plik in aktualizacje.iterdir():
            if plik.is_file():
                shutil.copy2(plik, cel / plik.name)

    (korzen / "robocze").mkdir(exist_ok=True)

    # Archiwizacja dawnej produkcji i wskaźnik w jej miejsce.
    archiwum = korzen / "stan-dawny-produkcja"
    shutil.move(str(korzen / "produkcja"), str(archiwum))
    _symlink_wzgledny(korzen / "produkcja", wydanie)

    return {"wydanie": wydanie.name, "wskaznik_produkcja": str(korzen / "produkcja"),
            "archiwum": str(archiwum), "robocze": str(korzen / "robocze")}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--korzen", required=True, help="katalog projektu (kopia!) do migracji")
    ap.add_argument("--data", default=wydania.dzis(), help="data pierwszego wydania")
    ap.add_argument("--wykonaj", action="store_true", help="wykonaj migrację (inaczej tylko plan)")
    ap.add_argument("--rozumiem-ze-to-kopia", action="store_true",
                    help="potwierdzenie, że --korzen to kopia, nie żywa produkcja")
    a = ap.parse_args()

    korzen = Path(a.korzen).resolve()
    if not korzen.is_dir():
        print(f"nie ma katalogu {korzen}", file=sys.stderr)
        return 2

    if not a.wykonaj:
        print(json.dumps({"tryb": "plan", "korzen": str(korzen),
                          "kroki": plan_migracji(korzen, a.data)}, ensure_ascii=False, indent=1))
        return 0

    if korzen == GLOWNY_KATALOG:
        print("odmowa: --wykonaj wskazuje główny katalog produkcyjny; migruj kopię",
              file=sys.stderr)
        return 2
    if not a.rozumiem_ze_to_kopia:
        print("odmowa: --wykonaj wymaga --rozumiem-ze-to-kopia (skrypt zmienia układ na miejscu)",
              file=sys.stderr)
        return 2

    wynik = wykonaj(korzen, a.data)
    print(json.dumps({"tryb": "wykonano", **wynik}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
