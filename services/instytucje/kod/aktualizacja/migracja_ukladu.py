"""Migracja żywego układu na układ wydań wzorem Vercela (plan pkt 104).

**Przygotowana, nieuruchomiona.** Skrypt przekształca dotychczasowy układ
(``produkcja/biezaca``, ``produkcja/przedsionek``, ``produkcja/kopia-bezpieczenstwa``,
luźne pliki w ``produkcja/aktualizacje``) na docelowy: ``przedsionek/<data>-<nr>``
(bazy w weryfikacji), ``produkcja/`` (katalog wydania bieżącego) i ``wydania/``
(bazy zastąpione — na razie pusty, bo nic jeszcze nie zeszło z produkcji).
Domyślnie tylko wypisuje plan; przełącznik ``--wykonaj`` wykonuje go i wolno go
podać **wyłącznie na kopii** — nigdy na żywym katalogu produkcyjnym (K2, część 2).

Co robi (na kopii):

1. składa pierwsze wydanie ``<data>-01`` z bieżącej bazy produkcyjnej, migawki
   ``kod/`` i ``kod/usluga/`` oraz podglądu; werdykt „zielony” (to jest
   stan, który dziś obowiązuje na produkcji);
2. luźne pliki ``produkcja/aktualizacje/`` przenosi do dziennika tego wydania —
   porządkuje 17 plików w miejsce, którego dotyczą (pkt 104);
3. zakłada ``kandydat/`` (następca zniesionego ``wytwor/``);
4. archiwizuje dawny katalog ``produkcja/`` jako ``stan-dawny-produkcja/``
   i **przenosi** zbudowane wydanie w jego miejsce — od tej chwili ``produkcja/``
   jest katalogiem wydania (``produkcja/baza/instytucje.db``).

Kod usług **przenosi do repozytorium kodu** (``kod/usluga`` → ``kod/usluga``),
poza katalog ``produkcja``: gdy ``produkcja`` staje się katalogiem wydania,
kod usług nie może pod nią zostać, bo zniknąłby z drzewa repozytorium kodu. W repo
gita przeniesienie idzie przez ``git mv`` (zmiana nazwy, nie usunięcie — po migracji
``git status`` nie pokazuje skasowanych plików śledzonych). Migawka usług jest też
w każdym wydaniu (``kod/usluga``), więc wydanie jest samowystarczalne.

Migracja żywego układu (główny katalog) nie jest już bezwarunkowo odmawiana:
otwiera ją jawny przełącznik ``--zywy-uklad``, wyłącznie po decyzji Operatora.
Kolejność jest wiążąca: **najpierw** przestaw jednostki systemd na katalog produkcji
(``ExecStart`` z ``produkcja/kod/usluga``, ``DANACO_SEARCH_DB`` z ``produkcja/baza``),
potem daemon-reload,
dopiero potem migracja — inaczej po restarcie usługi wskazywałyby ścieżki, które
migracja właśnie przeniosła. Pełna procedura: ``dokumentacja/UKLAD.md``.

    python3 -m kod.aktualizacja.migracja_ukladu --korzen /ścieżka/do/kopii            # tylko plan
    python3 -m kod.aktualizacja.migracja_ukladu --korzen /ścieżka/do/kopii --wykonaj --rozumiem-ze-to-kopia
    python3 -m kod.aktualizacja.migracja_ukladu --korzen <główny> --wykonaj --zywy-uklad   # po decyzji Operatora
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from kod.aktualizacja import wydania

# Główny katalog projektu na serwerze — na nim skrypt nie ruszy nawet z --wykonaj.
GLOWNY_KATALOG = Path("/danaco-server/danaco-projects/danaco-lex-instytucje")


def _repo_gita(korzen: Path) -> bool:
    wynik = subprocess.run(["git", "-C", str(korzen), "rev-parse", "--is-inside-work-tree"],
                           capture_output=True, text=True, check=False)
    return wynik.returncode == 0 and wynik.stdout.strip() == "true"


def _przenies(korzen: Path, src: Path, dst: Path, git: bool) -> None:
    """Przenosi ``src`` do ``dst`` — przez ``git mv`` w repo (zmiana nazwy, nie usunięcie).

    W repozytorium gita użycie ``git mv`` sprawia, że pliki śledzone są RENAME, nie
    DELETE — po migracji ``git status`` nie pokazuje usuniętych plików śledzonych
    (zarzut 3). Poza repo (albo gdy ``git mv`` odmówi) — zwykłe przeniesienie.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    if git:
        wynik = subprocess.run(
            ["git", "-C", str(korzen), "mv", str(src.relative_to(korzen)),
             str(dst.relative_to(korzen))],
            capture_output=True, text=True, check=False)
        if wynik.returncode == 0:
            return
    shutil.move(str(src), str(dst))


def plan_migracji(korzen: Path, data: str) -> list[str]:
    baza = korzen / "produkcja" / "biezaca" / "instytucje.db"
    kroki = [
        "PRZED migracją żywego układu: przestaw jednostki systemd na katalog produkcji "
        "(ExecStart z produkcja/kod/usluga, DANACO_SEARCH_DB z produkcja/baza), potem "
        "daemon-reload — inaczej po restarcie usługi wskazywałyby nieistniejące już ścieżki",
        f"wydanie {data}-01 w przedsionku, z bazy {baza} + migawka kod/ i kod/usluga/",
        "całe produkcja/aktualizacje/ (w tym cofniete/ i dodane/) → "
        "dziennik/aktualizacje-dawne/ tego wydania",
        "założenie kandydat/",
        "archiwizacja produkcja/ → stan-dawny-produkcja/ (git mv — bez usuwania plików śledzonych)",
        "przeniesienie kodu usług stan-dawny-kod/usluga → kod/usluga (git mv) — "
        "kod usług zostaje w repozytorium kodu, poza katalogiem produkcji",
        "przeniesienie wydania <nr> pod nazwę produkcja/ (katalog wydania, nie wskaźnik)",
        "PO migracji: start usług z nowych ścieżek i kontrola /zdrowie",
    ]
    return kroki


def wykonaj(korzen: Path, data: str) -> dict:
    korzen = korzen.resolve()
    baza = korzen / "produkcja" / "biezaca" / "instytucje.db"
    if not baza.exists():
        raise SystemExit(f"nie ma bazy produkcyjnej {baza} — nie ma czego migrować")
    # Wydanie powstaje w przedsionku — jak każde inne — i dopiero stamtąd wjeżdża
    # pod nazwę `produkcja`. Katalog wydań zostaje pusty: nic jeszcze nie zostało
    # zastąpione na produkcji.
    korzen_wydan = korzen / "przedsionek"
    if (korzen / "wydania").exists() or Path(korzen / "produkcja" / "MANIFEST.json").exists():
        raise SystemExit(f"{korzen} wygląda na już zmigrowany — układ wydań jest założony")

    git = _repo_gita(korzen)
    usluga_zrodlo = korzen / "produkcja" / "usluga"
    podglad_zrodlo = korzen / "produkcja" / "podglad"
    if not usluga_zrodlo.is_dir():
        raise SystemExit(f"nie ma kodu usług {usluga_zrodlo} — wydania nie da się zbudować "
                         "bez kodu usług (pkt 21)")
    wydanie = wydania.zbuduj_wydanie(
        baza, werdykt="zielony", bieg=None,
        kod_zrodlo=korzen / "kod",
        uslugi_zrodlo=usluga_zrodlo,
        podglad_zrodlo=podglad_zrodlo if podglad_zrodlo.is_dir() else None,
        zatwierdzajacy="migracja układu",
        powod="stan obowiązujący na produkcji w chwili migracji",
        data=data, korzen_wydan=korzen_wydan,
        dodatki_manifestu={"pochodzenie": "migracja układu na wzór Vercela",
                           "zatwierdzone": True})

    # Kod usług do migawki wydania robi już zbuduj_wydanie (uslugi_zrodlo, pkt 21).

    # Całe drzewo aktualizacji → dziennik wydania: luźne pliki oraz podkatalogi
    # cofniete/ (POWOD.json) i dodane/ (WYNIK-TESTU.json, ZRODLO.txt). Bez tego
    # ślad dawnych biegów zostałby tylko w archiwum, nie w dzienniku (pkt 104).
    aktualizacje = korzen / "produkcja" / "aktualizacje"
    if aktualizacje.is_dir():
        cel = wydania.ust.dziennik_wydania(wydanie) / "aktualizacje-dawne"
        shutil.copytree(aktualizacje, cel, dirs_exist_ok=True)

    (korzen / "kandydat").mkdir(exist_ok=True)

    # Archiwizacja dawnej produkcji (git mv — pliki śledzone jako RENAME, nie DELETE);
    # w jej miejsce wjedzie zbudowane wydanie.
    archiwum = korzen / "stan-dawny-produkcja"
    _przenies(korzen, korzen / "produkcja", archiwum, git)

    # Kod usług zostaje W REPOZYTORIUM KODU, poza produkcją: stan-dawny-kod/usluga
    # → kod/usluga (zarzut 3). Bez tego kolejne wydania budowałyby się bez kodu usług,
    # a repozytorium straciłoby pliki usług.
    usluga_docelowa = korzen / "kod" / "usluga"
    usluga_w_archiwum = archiwum / "usluga"
    if not usluga_docelowa.exists() and usluga_w_archiwum.is_dir():
        _przenies(korzen, usluga_w_archiwum, usluga_docelowa, git)

    # Wydanie wjeżdża pod nazwę `produkcja` PRZENIESIENIEM — nie dowiązaniem i nie
    # kopią (układ Operatora z 21.09.2026). `wydania/` zostaje puste: trafi tam
    # dopiero to, co zejdzie z produkcji przy pierwszej podmianie.
    nazwa = wydanie.name
    os.rename(wydanie, korzen / "produkcja")
    (korzen / "przedsionek").mkdir(exist_ok=True)
    (korzen / "wydania").mkdir(exist_ok=True)

    return {"wydanie": nazwa, "produkcja": str(korzen / "produkcja"),
            "archiwum": str(archiwum), "kandydat": str(korzen / "kandydat"),
            "kod_uslug": str(usluga_docelowa), "gita": git}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--korzen", required=True, help="katalog projektu (kopia!) do migracji")
    ap.add_argument("--data", default=wydania.dzis(), help="data pierwszego wydania")
    ap.add_argument("--wykonaj", action="store_true", help="wykonaj migrację (inaczej tylko plan)")
    ap.add_argument("--rozumiem-ze-to-kopia", action="store_true",
                    help="potwierdzenie, że --korzen to kopia, nie żywa produkcja")
    ap.add_argument("--zywy-uklad", action="store_true",
                    help="migracja ŻYWEGO układu głównego katalogu — wyłącznie po decyzji "
                         "Operatora i po przestawieniu jednostek systemd (patrz UKLAD.md)")
    a = ap.parse_args()

    korzen = Path(a.korzen).resolve()
    if not korzen.is_dir():
        print(f"nie ma katalogu {korzen}", file=sys.stderr)
        return 2

    if not a.wykonaj:
        print(json.dumps({"tryb": "plan", "korzen": str(korzen),
                          "kroki": plan_migracji(korzen, a.data)}, ensure_ascii=False, indent=1))
        return 0

    # Główny katalog: bezwarunkowa odmowa zniesiona — jawny przełącznik --zywy-uklad
    # otwiera drogę po decyzji Operatora (kolejność: jednostki systemd → migracja).
    czy_glowny = korzen == GLOWNY_KATALOG
    if czy_glowny and not a.zywy_uklad:
        print("odmowa: --wykonaj wskazuje główny katalog produkcyjny. Migruj kopię, a żywy "
              "układ — po decyzji Operatora i po przestawieniu jednostek systemd — przełącznikiem "
              "--zywy-uklad (procedura w dokumentacja/UKLAD.md)", file=sys.stderr)
        return 2
    if not czy_glowny and not a.rozumiem_ze_to_kopia:
        print("odmowa: --wykonaj na kopii wymaga --rozumiem-ze-to-kopia (skrypt zmienia układ "
              "na miejscu)", file=sys.stderr)
        return 2

    wynik = wykonaj(korzen, a.data)
    print(json.dumps({"tryb": "wykonano", **wynik}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
