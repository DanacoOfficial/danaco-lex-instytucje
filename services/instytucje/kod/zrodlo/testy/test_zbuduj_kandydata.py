"""Kandydat biegu = źródło prawdy + zestaw, bez zapisu do źródła (R7 części 1, bieg części 2)."""

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

from kod.zrodlo.testy.test_zestaw import _zapisz_zestaw, _zrodlo
from kod.zrodlo.zbuduj_kandydata import zbuduj_kandydata

KORZEN = Path(__file__).resolve().parents[3]


def _odcisk_katalogu(korzen):
    return sorted((str(p.relative_to(korzen)), p.read_bytes()) for p in Path(korzen).rglob("*")
                  if p.is_file())


def test_kandydat_niesie_zestaw_a_zrodlo_zostaje_nietkniete(tmp_path):
    korzen = _zrodlo(tmp_path)
    przed = _odcisk_katalogu(korzen)
    zestaw = tmp_path / "zestaw.jsonl"
    _zapisz_zestaw(zestaw, [
        {"id_zmiany": "z1", "tabela": "karty", "klucz": 1, "pole": "nip",
         "przed": "1112223344", "po": "9998887766", "autor": "bieg"},
        {"id_zmiany": "z2", "tabela": "karty", "klucz": 2, "pole": "nip",
         "przed": "zły", "po": "111", "autor": "bieg"},
    ])
    # Cel budowy i warstwa robocza to dwa różne katalogi: po sprzątnięciu kopii
    # roboczej ma tam nie zostać nic, a gotowa baza leży poza nią.
    cel = tmp_path / "wyjscie" / "instytucje.db"
    robocze = tmp_path / "robocza-biegu"
    raport = zbuduj_kandydata(zestaw, cel, korzen=korzen, robocze=robocze)
    assert raport["naniesione"] == 1 and raport["odrzucone"] == 1
    b = sqlite3.connect(cel)
    assert b.execute("SELECT nip FROM karty WHERE id=1").fetchone()[0] == "9998887766"
    b.close()
    # Źródło prawdy bez zmian, a kopia robocza sprzątnięta.
    assert _odcisk_katalogu(korzen) == przed
    assert list(robocze.iterdir()) == []


def test_wywolanie_jako_modul(tmp_path):
    korzen = _zrodlo(tmp_path)
    zestaw = tmp_path / "zestaw.jsonl"
    _zapisz_zestaw(zestaw, [])
    cel = tmp_path / "k.db"
    proces = subprocess.run(
        [sys.executable, "-m", "kod.zrodlo.zbuduj_kandydata", "--zestaw", str(zestaw),
         "--cel", str(cel), "--korzen", korzen],
        capture_output=True, text=True, check=False, cwd=KORZEN,
        env={"DANACO_INSTYTUCJE_KANDYDAT": str(tmp_path / "rob"), "PATH": "/usr/bin:/bin"})
    assert proces.returncode == 0, proces.stderr
    assert json.loads(proces.stdout)["baza"] == str(cel)
    assert cel.exists()
