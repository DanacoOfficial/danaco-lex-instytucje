"""Testy raportu zmian — programu, który ma wyłącznie czytać.

Najważniejsza kontrola jest tu jedna: raport nie może dotknąć bazy. Reszta
sprawdza, czy nazywa rzeczy tak, jak człowiek będzie ich szukał, podejmując
decyzję o założeniu albo wykreśleniu karty.
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from kod.aktualizacja.testy.przybory_aktualizacji import zapisz_zrodla

KORZEN = Path(__file__).resolve().parents[3]
PROGRAM = [sys.executable, "-m", "kod.aktualizacja.raport_zmian"]


def uruchom(baza: Path, zrodla: Path) -> dict:
    md = baza.parent / "RAPORT.md"
    jsonl = baza.parent / "wykaz.jsonl"
    proces = subprocess.run(
        [*PROGRAM, "--baza", str(baza), "--zrodla", str(zrodla),
         "--raport", str(md), "--wykaz", str(jsonl)],
        capture_output=True, text=True, check=False, cwd=KORZEN)
    assert proces.returncode == 0, proces.stderr
    return {"podsumowanie": json.loads(proces.stdout),
            "md": md.read_text(encoding="utf-8"),
            "wykaz": [json.loads(w) for w in jsonl.read_text(encoding="utf-8").splitlines() if w.strip()]}


def odcisk(sciezka: Path) -> str:
    return hashlib.sha256(sciezka.read_bytes()).hexdigest()


def test_raport_nie_pisze_do_bazy(baza, zrodla):
    przed = odcisk(baza)
    uruchom(baza, zrodla)
    assert odcisk(baza) == przed, "raport zmienił plik bazy"
    for ogon in ("-wal", "-shm", "-journal"):
        assert not baza.with_name(baza.name + ogon).exists(), f"raport zostawił {ogon}"


def test_nowa_u_wydawcy_jest_wskazana_bez_zakladania_karty(baza, tmp_path):
    zrodla = zapisz_zrodla(tmp_path / "zr", [
        {"kind": "sady", "zrodlo_id": 101, "tree": "wsr_1", "nazwa": "Sąd Rejonowy w Białogardzie"},
        {"kind": "sady", "zrodlo_id": 999, "tree": "wsr_1", "nazwa": "Sąd Rejonowy w Nowem"},
    ])
    przed = odcisk(baza)
    wynik = uruchom(baza, zrodla)
    assert wynik["podsumowanie"]["nowe_u_wydawcy"] == 1
    assert "Sąd Rejonowy w Nowem" in wynik["md"]
    assert odcisk(baza) == przed


def test_brak_u_wydawcy_jest_wskazany_tylko_w_pobranych_galeziach(baza, tmp_path):
    """Karta 202 leży w gałęzi, której pobranie nie obejmuje — nie wolno jej zgłosić."""
    zrodla = zapisz_zrodla(tmp_path / "zr", [
        {"kind": "sady", "zrodlo_id": 555, "tree": "wsr_1", "nazwa": "Sąd Rejonowy w Koszalinie"},
    ])
    wynik = uruchom(baza, zrodla)
    assert wynik["podsumowanie"]["brak_u_wydawcy"] == 1
    stany = {w["stan"]: w for w in wynik["wykaz"]}
    assert stany["brak u wydawcy"]["zrodlo_id"] == 101


def test_zmieniona_nazwa_jest_wskazana_osobno(baza, tmp_path):
    zrodla = zapisz_zrodla(tmp_path / "zr", [
        {"kind": "sady", "zrodlo_id": 101, "tree": "wsr_1", "nazwa": "Sąd Rejonowy Białogard"},
    ])
    wynik = uruchom(baza, zrodla)
    assert wynik["podsumowanie"]["zmieniona_nazwa"] == 1
    assert wynik["podsumowanie"]["nowe_u_wydawcy"] == 0
    przemianowane = [w for w in wynik["wykaz"] if w["stan"] == "zmieniona nazwa"]
    assert przemianowane[0]["w_bazie"] == "Sąd Rejonowy w Białogardzie"
    assert przemianowane[0]["u_wydawcy"] == "Sąd Rejonowy Białogard"


def test_raport_mowi_wprost_ze_niczego_nie_zmienia(baza, zrodla):
    assert "niczego nie zmienia" in uruchom(baza, zrodla)["md"]
