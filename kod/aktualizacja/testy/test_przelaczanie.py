"""Testy przestawiania wskaźników — odmowa bez zatwierdzenia, przedsionek, cofnięcie (pkt 30, 83)."""
from __future__ import annotations

import pytest
from przybory_wydania import mala_baza, srodowisko  # noqa: F401

import przelaczanie
import wydania


def _wydanie(tmp_path, srodowisko, werdykt, data):  # noqa: F811
    baza = mala_baza(tmp_path / f"b-{data}.db")
    return wydania.zbuduj_wydanie(baza, werdykt=werdykt, data=data)


def test_odmowa_podmiany_bez_zatwierdzajacego(srodowisko, tmp_path):  # noqa: F811
    w = _wydanie(tmp_path, srodowisko, "pomaranczowy", "2026-09-18")
    with pytest.raises(PermissionError):
        przelaczanie.podmien_produkcje(w, zatwierdzajacy="", powod="x", restartuj=False)


def test_przedsionek_zastepuje_pomaranczowy(srodowisko, tmp_path):  # noqa: F811
    w1 = _wydanie(tmp_path, srodowisko, "pomaranczowy", "2026-09-18")
    przelaczanie.postaw_przedsionek(w1)
    w2 = _wydanie(tmp_path, srodowisko, "pomaranczowy", "2026-09-19")
    stan = przelaczanie.postaw_przedsionek(w2)
    assert stan.get("zastapiony") == w1.name
    assert wydania.czytaj_manifest(w1)["werdykt"] == "zastapiony"
    assert wydania.wskazywane(srodowisko.PRZEDSIONEK).resolve() == w2.resolve()


def test_podmiana_produkcji_i_dziennik(srodowisko, tmp_path):  # noqa: F811
    w = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-18")
    stan = przelaczanie.podmien_produkcje(w, zatwierdzajacy="operator",
                                          powod="pierwsze", restartuj=False)
    assert stan["udane"] is True
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w.resolve()
    dziennik = wydania.ust.dziennik_wydania(w) / "dziennik.jsonl"
    assert dziennik.exists() and "produkcja" in dziennik.read_text(encoding="utf-8")


def test_cofniecie_wraca_do_poprzedniego(srodowisko, tmp_path):  # noqa: F811
    w1 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-18")
    przelaczanie.podmien_produkcje(w1, zatwierdzajacy="op", powod="1", restartuj=False)
    w2 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-19")
    przelaczanie.podmien_produkcje(w2, zatwierdzajacy="op", powod="2", restartuj=False)
    stan = przelaczanie.cofnij(zatwierdzajacy="op", powod="regres", restartuj=False)
    assert stan["udane"] is True
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w1.resolve()


def test_cofniecie_bez_poprzedniego(srodowisko, tmp_path):  # noqa: F811
    w1 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-18")
    przelaczanie.podmien_produkcje(w1, zatwierdzajacy="op", powod="1", restartuj=False)
    stan = przelaczanie.cofnij(zatwierdzajacy="op", powod="regres", restartuj=False)
    assert stan["udane"] is False
