"""Testy przestawiania wskaźników — odmowa bez zatwierdzenia, przedsionek, cofnięcie (pkt 30, 83)."""
from __future__ import annotations

import pytest
from przybory_wydania import mala_baza, srodowisko  # noqa: F401

import przelaczanie
import wydania


def _wydanie(tmp_path, srodowisko, werdykt, data):  # noqa: F811
    baza = mala_baza(tmp_path / f"b-{data}.db")
    # Wydanie sprawne (zielone) niesie w manifeście zapis zatwierdzenia — inaczej
    # podmiana produkcji odmawia (pkt 83); wydania z biegu takiego zapisu nie mają.
    zatwierdzajacy = "operator" if werdykt == "zielony" else None
    return wydania.zbuduj_wydanie(baza, werdykt=werdykt, data=data,
                                  zatwierdzajacy=zatwierdzajacy)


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


def test_odmowa_wydania_bez_zapisu_zatwierdzenia(srodowisko, tmp_path):  # noqa: F811
    """Napis zatwierdzajacy nie otwiera drogi wydaniu czerwonemu (Z5, pkt 83)."""
    w = _wydanie(tmp_path, srodowisko, "czerwony", "2026-09-18")
    with pytest.raises(PermissionError):
        przelaczanie.podmien_produkcje(w, zatwierdzajacy="bieg_kwartalny",
                                       powod="automat", restartuj=False)


def test_odmowa_na_niezmigrowanym_ukladzie_bez_zatrzymania(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Produkcja jako katalog (stary układ) → odmowa bez wywołania 'stop' (Z8, pkt 104)."""
    w = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-18")
    # Stary układ: produkcja/ to zwykły katalog stanu, nie wskaźnik.
    srodowisko.PRODUKCJA.mkdir(parents=True, exist_ok=True)
    wolania = []
    monkeypatch.setattr(przelaczanie.U, "uslugi", lambda co: wolania.append(co) or {})
    with pytest.raises(RuntimeError):
        przelaczanie.podmien_produkcje(w, zatwierdzajacy="operator", powod="t", restartuj=True)
    assert "stop" not in wolania  # usług nie zatrzymano


def test_nieudana_podmiana_zdejmuje_zielony_i_cofa(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Nieudana podmiana: wydanie traci „zielony”, poprzednie_sprawne pomija je (Z6, pkt 30, 99)."""
    monkeypatch.setattr(przelaczanie.time, "sleep", lambda *_: None)
    monkeypatch.setattr(przelaczanie.U, "uslugi", lambda co: {})
    monkeypatch.setattr(przelaczanie.U, "stanely", lambda *a, **k: [])
    monkeypatch.setattr(przelaczanie.U, "odpytaj_zdrowie", lambda: {"api": "bez odpowiedzi"})
    monkeypatch.setattr(przelaczanie.U, "usluga_zywa", lambda *a, **k: True)
    monkeypatch.setattr(przelaczanie.U, "chore_uslugi", lambda z: ["api"])  # kontrola zdrowia pada
    w0 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-01")
    przelaczanie.podmien_produkcje(w0, zatwierdzajacy="op", powod="1", restartuj=False)
    wc = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-27")
    stan = przelaczanie.podmien_produkcje(wc, zatwierdzajacy="op", powod="kandydat", restartuj=True)
    assert stan["udane"] is False
    assert stan.get("auto_cofniecie") == w0.name
    # Nieudane wydanie nie jest już sprawne (werdykt zdjęty) i ma wpis w dzienniku.
    assert wydania.czytaj_manifest(wc)["werdykt"] == "nieudany"
    dziennik = (wydania.ust.dziennik_wydania(wc) / "dziennik.jsonl").read_text(encoding="utf-8")
    assert "nieudana podmiana" in dziennik
    # Kolejne udane wydanie: poprzednie_sprawne pomija nieudane, wskazuje w0.
    w2 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-28")
    przelaczanie.podmien_produkcje(w2, zatwierdzajacy="op", powod="2", restartuj=False)
    assert wydania.poprzednie_sprawne(w2).resolve() == w0.resolve()
