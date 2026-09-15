"""Wejście bazy na produkcję przez przedsionek — z migawką, potwierdzeniem i cofaniem.

Kolejność jest twarda i w środku nieodwracalna:

1. **przedsionek** — kandydat trafia do `produkcja/przedsionek/`; nic poza tym
   katalogiem nie jest jeszcze ruszone;
2. **test** — `test_bazy.py` na kandydacie wobec bazy bieżącej; werdykt `pusty`
   albo `czerwony` kończy bieg **przed** dotknięciem produkcji;
3. **kopia bezpieczeństwa** — dopiero po werdykcie zielonym, tuż przed podmianą;
   **nie powstaje przy biegu pustym**, bo nie ma czego chronić;
4. **podmiana** — usługa w dół, plik na miejsce, usługa w górę;
5. **potwierdzenie** — skrót testu na bazie już serwowanej; niepowodzenie cofa
   produkcję z kopii zdjętej w kroku 3;
6. **zapis** — źródło do `aktualizacje/dodane/<data>` albo `cofniete/<data>`
   i wiersz w dzienniku biegów.

Kopia bezpieczeństwa jest jedna i nadpisywana, z datą w manifeście — tak jak przy
bazie prawa. Poprzednie pokolenie zostaje obok do następnego udanego biegu.

    python3 wejscie_na_produkcje.py --kandydat wytwor/baza/instytucje-20260915.db
    python3 wejscie_na_produkcje.py --kandydat … --na-sucho
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
PRZEDSIONEK = KORZEN / "produkcja" / "przedsionek"
BIEZACA = KORZEN / "produkcja" / "biezaca" / "instytucje.db"
KOPIA = KORZEN / "produkcja" / "kopia-bezpieczenstwa"
AKTUALIZACJE = KORZEN / "produkcja" / "aktualizacje"
DZIENNIK = AKTUALIZACJE / "dziennik.jsonl"
TEST = Path(__file__).resolve().parent / "test_bazy.py"
USLUGA = "danaco-instytucje-api.service"


def teraz() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def dopisz_dziennik(wpis: dict) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    with DZIENNIK.open("a", encoding="utf-8") as f:
        f.write(json.dumps(wpis, ensure_ascii=False) + "\n")


def usluga(co: str) -> int:
    return subprocess.run(["sudo", "-n", "systemctl", co, USLUGA],
                          capture_output=True, check=False).returncode


def usluga_zywa() -> bool:
    return subprocess.run(["systemctl", "is-active", "--quiet", USLUGA],
                          check=False).returncode == 0


def uruchom_test(kandydat: Path, wynik: Path) -> tuple[str, dict]:
    proces = subprocess.run(
        [sys.executable, str(TEST), "--kandydat", str(kandydat),
         "--biezaca", str(BIEZACA), "--wynik", str(wynik)],
        capture_output=True, text=True, check=False)
    try:
        dane = json.loads(proces.stdout)
    except ValueError:
        return "czerwony", {"zarzuty": [f"test nie zwrócił wyniku: {proces.stderr[:300]}"]}
    return dane.get("werdykt", "czerwony"), dane


def zdejmij_kopie(bieg: str) -> Path:
    """Jedna kopia, nadpisywana, z datą w manifeście — jak przy bazie prawa."""
    KOPIA.mkdir(parents=True, exist_ok=True)
    cel = KOPIA / "instytucje.db"
    tymczasowy = KOPIA / "instytucje.db.nowa"
    shutil.copy2(BIEZACA, tymczasowy)
    os.replace(tymczasowy, cel)
    (KOPIA / "KOPIA.json").write_text(json.dumps({
        "bieg": bieg, "zdjeta": teraz(), "plik": cel.name,
        "bajtow": cel.stat().st_size,
        "zrodlo": str(BIEZACA),
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return cel


def podmien(kandydat: Path) -> None:
    usluga("stop")
    tymczasowy = BIEZACA.with_name(BIEZACA.name + ".nowa")
    shutil.copy2(kandydat, tymczasowy)
    os.replace(tymczasowy, BIEZACA)
    for ogon in ("-wal", "-shm"):
        resztka = BIEZACA.with_name(BIEZACA.name + ogon)
        if resztka.exists():
            resztka.unlink()
    usluga("start")
    time.sleep(3)


def odtworz_z_kopii() -> bool:
    zrodlo = KOPIA / "instytucje.db"
    if not zrodlo.exists():
        return False
    usluga("stop")
    shutil.copy2(zrodlo, BIEZACA)
    usluga("start")
    time.sleep(3)
    return usluga_zywa()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kandydat", required=True)
    ap.add_argument("--na-sucho", action="store_true",
                    help="przeprowadź test w przedsionku, nie dotykaj produkcji")
    a = ap.parse_args()

    bieg = time.strftime("%Y%m%dT%H%M%S")
    kandydat_zrodlowy = Path(a.kandydat)
    if not kandydat_zrodlowy.exists():
        print(f"nie ma pliku {kandydat_zrodlowy}", file=sys.stderr)
        return 2

    # 1. Przedsionek
    PRZEDSIONEK.mkdir(parents=True, exist_ok=True)
    w_przedsionku = PRZEDSIONEK / "instytucje.db"
    shutil.copy2(kandydat_zrodlowy, w_przedsionku)

    # 2. Test
    werdykt, wynik = uruchom_test(w_przedsionku, PRZEDSIONEK / "WYNIK-TESTU.json")
    wpis = {"bieg": bieg, "kandydat": str(kandydat_zrodlowy), "werdykt": werdykt,
            "zarzuty": wynik.get("zarzuty", []), "czas": teraz()}
    print(f"test: {werdykt}" + (f" — {'; '.join(wynik.get('zarzuty', []))}" if wynik.get("zarzuty") else ""))

    if a.na_sucho:
        wpis["decyzja"] = "na-sucho — produkcji nie dotykano"
        dopisz_dziennik(wpis)
        return 0 if werdykt == "zielony" else 1

    if werdykt == "pusty":
        # Wymaganie Operatora: przy biegu pustym nie ma migawki i nie ma podmiany.
        wpis["decyzja"] = "bez zmian — kandydat nie różni się od bazy bieżącej"
        dopisz_dziennik(wpis)
        return 0

    if werdykt == "czerwony":
        cel = AKTUALIZACJE / "cofniete" / bieg
        cel.mkdir(parents=True, exist_ok=True)
        shutil.copy2(w_przedsionku, cel / "instytucje.db")
        (cel / "POWOD.json").write_text(json.dumps(wynik, ensure_ascii=False, indent=1)
                                        + "\n", encoding="utf-8")
        wpis["decyzja"] = f"odrzucony przed wejściem → {cel}"
        dopisz_dziennik(wpis)
        return 2

    # 3-4. Kopia bezpieczeństwa i podmiana
    kopia = zdejmij_kopie(bieg)
    podmien(w_przedsionku)

    # 5. Potwierdzenie na bazie już serwowanej
    werdykt_po, wynik_po = uruchom_test(BIEZACA, PRZEDSIONEK / "WYNIK-POTWIERDZENIA.json")
    zywa = usluga_zywa()
    if not zywa or werdykt_po == "czerwony":
        odtworzona = odtworz_z_kopii()
        cel = AKTUALIZACJE / "cofniete" / bieg
        cel.mkdir(parents=True, exist_ok=True)
        shutil.copy2(w_przedsionku, cel / "instytucje.db")
        (cel / "POWOD.json").write_text(json.dumps(
            {"etap": "potwierdzenie po podmianie", "usluga_zywa": zywa,
             "wynik": wynik_po, "odtworzono_z_kopii": odtworzona},
            ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        wpis.update({"decyzja": f"cofnięty po podmianie → {cel}",
                     "odtworzono_z_kopii": odtworzona})
        dopisz_dziennik(wpis)
        return 2

    # 6. Zapis źródła przyjętego
    cel = AKTUALIZACJE / "dodane" / bieg
    cel.mkdir(parents=True, exist_ok=True)
    (cel / "WYNIK-TESTU.json").write_text(json.dumps(wynik, ensure_ascii=False, indent=1)
                                          + "\n", encoding="utf-8")
    (cel / "ZRODLO.txt").write_text(str(kandydat_zrodlowy.resolve()) + "\n", encoding="utf-8")
    wpis.update({"decyzja": f"weszła na produkcję, kopia w {kopia}",
                 "potwierdzenie": werdykt_po})
    dopisz_dziennik(wpis)
    print(f"weszła na produkcję; kopia bezpieczeństwa: {kopia}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
