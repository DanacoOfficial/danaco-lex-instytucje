"""Testy ręcznego wydania — zielony tylko ręcznie, bramka i bramka produkcji (pkt 84, 96, 97)."""
from __future__ import annotations

from przybory_wydania import mala_baza, srodowisko  # noqa: F401

import wydania
import zatwierdzenie


def _przygotuj(srodowisko, tmp_path, przy_produkcji):  # noqa: F811
    baza0 = mala_baza(tmp_path / "prod.db")
    w0 = wydania.zbuduj_wydanie(baza0, werdykt="zielony", data="2026-09-01")
    wydania.przestaw_wskaznik(srodowisko.PRODUKCJA, w0)
    bazak = mala_baza(tmp_path / "kand.db", user_version=20260927)
    wc = wydania.zbuduj_wydanie(bazak, werdykt="pomaranczowy", bieg="20260927",
                                data="2026-09-27",
                                dodatki_manifestu={"przy_produkcji": przy_produkcji})
    wydania.przestaw_wskaznik(srodowisko.PRZEDSIONEK, wc)
    return w0, wc


def test_zatwierdzenie_promuje_kandydata(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    kod = zatwierdzenie.main()
    assert kod == 0
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == wc.resolve()
    assert wydania.czytaj_manifest(wc)["werdykt"] == "zielony"  # zielony nadał człowiek
    assert wydania.czytaj_manifest(wc)["zatwierdzajacy"] == "operator"


def test_odmowa_gdy_produkcja_sie_zmienila(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-08-15-01")
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--bez-restartu", "--bez-znacznika"])
    kod = zatwierdzenie.main()
    assert kod == 2  # wydanie cofnęłoby zmiany z międzyczasu (pkt 84)
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w0.resolve()


def test_odmowa_gdy_bramka_czerwona(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("czerwony", {"zarzuty": ["spadek"]}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--bez-restartu", "--bez-znacznika"])
    kod = zatwierdzenie.main()
    assert kod == 2
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w0.resolve()


def test_odrzucone_podmiany_zapisane(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    lista = tmp_path / "odrzucone.txt"
    lista.write_text("zm-1\nzm-2\n", encoding="utf-8")
    plik_odrzuconych = tmp_path / "odrzucone-podmiany.jsonl"
    monkeypatch.setattr(zatwierdzenie, "ODRZUCONE", plik_odrzuconych)
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--bez-restartu", "--bez-znacznika",
                         "--odrzucone", str(lista)])
    kod = zatwierdzenie.main()
    assert kod == 0
    tresc = plik_odrzuconych.read_text(encoding="utf-8")
    assert "zm-1" in tresc and "zm-2" in tresc  # automat nie zaproponuje ich znów (pkt 97)
