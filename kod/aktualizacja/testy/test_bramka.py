"""Testy adaptera bramki — sprowadzenie „pusty” do „bez zmian”, milczenie = czerwony."""
from __future__ import annotations

import sys

from kod.aktualizacja import bramka


def _fałszywa_bramka(tmp_path, tresc: str, nowa: bool = True):
    plik = tmp_path / "bramka_bazy.py"
    plik.write_text(tresc, encoding="utf-8")
    return plik, nowa


def test_pusty_sprowadzony_do_bez_zmian(tmp_path, monkeypatch):
    plik, _ = _fałszywa_bramka(
        tmp_path, "import json,sys; print(json.dumps({'werdykt':'pusty'}))")
    monkeypatch.setattr(bramka, "polecenie_bramki", lambda: [sys.executable, str(plik)])
    werdykt, dane = bramka.uruchom(tmp_path / "k.db", tmp_path / "b.db",
                                   tryb="bieg", wynik=tmp_path / "w.json")
    assert werdykt == bramka.BEZ_ZMIAN
    assert dane["werdykt"] == bramka.BEZ_ZMIAN


def test_zielony_przechodzi(tmp_path, monkeypatch):
    plik, _ = _fałszywa_bramka(
        tmp_path, "import json; print(json.dumps({'werdykt':'zielony','zarzuty':[]}))")
    monkeypatch.setattr(bramka, "polecenie_bramki", lambda: [sys.executable, str(plik)])
    werdykt, _ = bramka.uruchom(tmp_path / "k.db", tmp_path / "b.db",
                                tryb="wydanie", wynik=tmp_path / "w.json")
    assert werdykt == "zielony"


def test_milczenie_bramki_to_czerwony(tmp_path, monkeypatch):
    plik, _ = _fałszywa_bramka(tmp_path, "import sys; sys.exit(3)")
    monkeypatch.setattr(bramka, "polecenie_bramki", lambda: [sys.executable, str(plik)])
    werdykt, dane = bramka.uruchom(tmp_path / "k.db", tmp_path / "b.db",
                                   tryb="bieg", wynik=tmp_path / "w.json")
    assert werdykt == "czerwony"
    assert dane["zarzuty"]
