"""Test walidatora zestawów zmian (runner części 5)."""

import json

from kod.poprawki.uruchom import _waliduj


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


def _wiersz(poz, klucz, pole, po):
    return {"id_zmiany": f"{poz}-1", "tabela": "karty", "klucz": klucz,
            "pole": pole, "przed": "", "po": po, "zrodlo_domena": "d",
            "dowod": "cyt", "ustalono": "2026-09-19", "autor": "czesc-5",
            "uwagi": ""}


def test_walidator_wykrywa_kolizje_miedzy_zestawami(tmp_path):
    # to samo pole tej samej pozycji w dwóch zestawach z różnym `po` = kolizja
    for poz, po in (("p16", "+48 52 341 00 01"), ("p101", "+48 477 515 010")):
        with open(tmp_path / f"zestaw-{poz}.jsonl", "w", encoding="utf-8") as f:
            f.write(json.dumps(_wiersz(poz, "1148", "telefon", po),
                               ensure_ascii=False) + "\n")
    bledy = _waliduj(str(tmp_path))
    assert any("KOLIZJA" in b for b in bledy)


def test_walidator_dopuszcza_te_sama_wartosc_w_dwoch_zestawach(tmp_path):
    for poz in ("p16", "p101"):
        with open(tmp_path / f"zestaw-{poz}.jsonl", "w", encoding="utf-8") as f:
            f.write(json.dumps(_wiersz(poz, "1148", "telefon", "+48 52 341 00 01"),
                               ensure_ascii=False) + "\n")
    assert not any("KOLIZJA" in b for b in _waliduj(str(tmp_path)))
