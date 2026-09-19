"""Test walidatora zestawów zmian (runner części 5)."""

import json
import os

from uruchom import _waliduj


def test_walidator_wykrywa_pusta_wartosc_i_brak_dowodu(tmp_path):
    zly = tmp_path / "zestaw-p999.jsonl"
    wiersze = [
        {"id_zmiany": "x", "tabela": "karty", "klucz": "1", "pole": "nip",
         "przed": "", "po": "", "zrodlo_domena": "d", "dowod": "d",
         "ustalono": "2026-09-19", "autor": "czesc-5", "uwagi": ""},
        {"id_zmiany": "y", "tabela": "karty", "klucz": "2", "pole": "nip",
         "przed": "", "po": "5213199092", "zrodlo_domena": "d", "dowod": "",
         "ustalono": "2026-09-19", "autor": "czesc-5", "uwagi": ""},
    ]
    with open(zly, "w", encoding="utf-8") as f:
        for w in wiersze:
            f.write(json.dumps(w, ensure_ascii=False) + "\n")
    bledy = _waliduj(str(tmp_path))
    assert any("pusta wartość" in b for b in bledy)
    assert any("brak dowodu" in b for b in bledy)


def test_walidator_przepuszcza_poprawny(tmp_path):
    dobry = tmp_path / "zestaw-p998.jsonl"
    w = {"id_zmiany": "x", "tabela": "karty", "klucz": "1", "pole": "nip",
         "przed": "", "po": "5213199092", "zrodlo_domena": "d", "dowod": "cyt",
         "ustalono": "2026-09-19", "autor": "czesc-5", "uwagi": ""}
    with open(dobry, "w", encoding="utf-8") as f:
        f.write(json.dumps(w, ensure_ascii=False) + "\n")
    assert _waliduj(str(tmp_path)) == []
