"""Testy wchodzenia na produkcję — odmowa bez zatwierdzenia, przedsionek, cofnięcie (pkt 30, 83).

Wydanie przeprowadza się między katalogami, więc ścieżka zbudowanego wydania
przestaje istnieć, gdy tylko wejdzie na produkcję. Testy porównują więc NUMERY
wydań (``nazwa_wydania``), nie ścieżki — tak samo jak reszta kodu po zmianie.
"""
from __future__ import annotations

import pytest
from kod.aktualizacja.testy.przybory_wydania import mala_baza, srodowisko  # noqa: F401

from kod.aktualizacja import przelaczanie
from kod.aktualizacja import wydania


def _na_produkcji(srodowisko) -> str | None:  # noqa: F811
    """Numer wydania leżącego w ``produkcja/`` albo ``None``."""
    prod = wydania.wydanie_produkcyjne()
    return wydania.nazwa_wydania(prod) if prod else None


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
    # Obaj zostają w przedsionku; czekającym jest nowszy, starszy to już tylko ślad.
    assert wydania.kandydat_przedsionka().resolve() == w2.resolve()
    assert {k.name for k in wydania.kandydaci_przedsionka()} == {w1.name, w2.name}


def test_podmiana_produkcji_i_dziennik(srodowisko, tmp_path):  # noqa: F811
    w = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-18")
    stan = przelaczanie.podmien_produkcje(w, zatwierdzajacy="operator",
                                          powod="pierwsze", restartuj=False)
    assert stan["udane"] is True
    assert _na_produkcji(srodowisko) == w.name
    assert not w.exists()                       # katalog wyprowadził się z przedsionka
    dziennik = wydania.ust.dziennik_wydania(srodowisko.PRODUKCJA) / "dziennik.jsonl"
    assert dziennik.exists() and "produkcja" in dziennik.read_text(encoding="utf-8")


def test_cofniecie_wraca_do_poprzedniego(srodowisko, tmp_path):  # noqa: F811
    w1 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-18")
    przelaczanie.podmien_produkcje(w1, zatwierdzajacy="op", powod="1", restartuj=False)
    w2 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-19")
    przelaczanie.podmien_produkcje(w2, zatwierdzajacy="op", powod="2", restartuj=False)
    stan = przelaczanie.cofnij(zatwierdzajacy="op", powod="regres", restartuj=False)
    assert stan["udane"] is True
    assert _na_produkcji(srodowisko) == w1.name
    # Wydanie, z którego cofnięto, jest teraz w składzie zastąpionych.
    assert w2.name in {w.name for w in wydania.lista_wydan()}


def test_drugie_cofniecie_idzie_wstecz(srodowisko, tmp_path):  # noqa: F811
    """w0→w1→w2, cofnij→w1, cofnij→w0 — nie z powrotem na w2 (zarzut 1, pkt 30, 99)."""
    w0 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-01")
    przelaczanie.podmien_produkcje(w0, zatwierdzajacy="op", powod="0", restartuj=False)
    w1 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-02")
    przelaczanie.podmien_produkcje(w1, zatwierdzajacy="op", powod="1", restartuj=False)
    w2 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-03")
    przelaczanie.podmien_produkcje(w2, zatwierdzajacy="op", powod="2", restartuj=False)

    stan1 = przelaczanie.cofnij(zatwierdzajacy="op", powod="regres w2", restartuj=False)
    assert stan1["udane"] is True
    assert _na_produkcji(srodowisko) == w1.name
    # w2 zdjęte cofnięciem — już nie jest sprawne (nie policzy się do trójki, pkt 99).
    assert wydania.czytaj_manifest(wydania.znajdz_wydanie(w2.name))["werdykt"] == "cofniete"
    assert w2.name not in {w.name for w in wydania.wydania_sprawne()}

    stan2 = przelaczanie.cofnij(zatwierdzajacy="op", powod="regres w1", restartuj=False)
    assert stan2["udane"] is True
    # Drugie cofnięcie idzie WSTECZ na w0, nie wraca na w2 zdjęte pierwszym cofnięciem.
    assert _na_produkcji(srodowisko) == w0.name
    assert wydania.czytaj_manifest(wydania.znajdz_wydanie(w1.name))["werdykt"] == "cofniete"


def test_przerwanie_podmiany_podnosi_uslugi(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """KeyboardInterrupt w połowie podmiany nie zostawia usług w dół (zarzut 9a)."""
    monkeypatch.setattr(przelaczanie.time, "sleep", lambda *_: None)
    wolania = []
    monkeypatch.setattr(przelaczanie.U, "uslugi", lambda co: wolania.append(co) or {})
    monkeypatch.setattr(przelaczanie.U, "stanely", lambda *a, **k: [])
    w0 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-01")
    przelaczanie.podmien_produkcje(w0, zatwierdzajacy="op", powod="0", restartuj=False)
    wc = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-27")
    wolania.clear()

    # Przerwanie tuż po przeniesieniu katalogów, przy usługach jeszcze w dole:
    # obsługa musi wprowadzić z powrotem wydanie wypchnięte do `wydania/` i podnieść usługi.
    def przerwij():
        raise KeyboardInterrupt()

    monkeypatch.setattr(przelaczanie.U, "odpytaj_zdrowie", przerwij)
    with pytest.raises(KeyboardInterrupt):
        przelaczanie.podmien_produkcje(wc, zatwierdzajacy="op", powod="k", restartuj=True)
    # Ostatnie wołanie usług to „start” — usługi podniesione mimo przerwania.
    assert "start" in wolania and wolania[-1] == "start"
    # Produkcja wróciła na w0, wprowadzona z powrotem z katalogu wydań.
    assert _na_produkcji(srodowisko) == w0.name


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


def test_zatwierdzone_nie_otwiera_nieudanego(srodowisko, tmp_path):  # noqa: F811
    """Trwały znacznik `zatwierdzone` NIE autoryzuje podmiany wydania „nieudany”
    (regresja rundy 1): `cofnij(do=…)` z dowolnym zatwierdzającym → PermissionError.

    Kandydat drogą zastępczą dostaje `zatwierdzone: true`; gdy podmiana zawiedzie,
    `oznacz_nieudane` przestawia werdykt na „nieudany”, ale znacznik zostaje. Bez
    strażnika ktokolwiek przestawiłby na nie produkcję przez cofnięcie."""
    baza = mala_baza(tmp_path / "kand.db")
    wydanie = wydania.zbuduj_wydanie(baza, werdykt="pomaranczowy", data="2026-09-27",
                                     zatwierdzajacy="operator",
                                     dodatki_manifestu={"zatwierdzone": True})
    wydania.oznacz_nieudane(wydanie, "kontrola zdrowia padła")
    m = wydania.czytaj_manifest(wydanie)
    assert m["werdykt"] == "nieudany" and m.get("zatwierdzone") is True
    with pytest.raises(PermissionError):
        przelaczanie.cofnij(do=wydanie, zatwierdzajacy="ktokolwiek",
                            powod="regres", restartuj=False)
    # Produkcja nietknięta — cofnięcie odmówiło przed jakąkolwiek zmianą.
    assert wydania.wydanie_produkcyjne() is None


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
    assert _na_produkcji(srodowisko) == w0.name   # auto-cofnięcie wprowadziło w0 z powrotem
    # Nieudane wydanie nie jest już sprawne (werdykt zdjęty) i ma wpis w dzienniku.
    nieudane = wydania.znajdz_wydanie(wc.name)
    assert wydania.czytaj_manifest(nieudane)["werdykt"] == "nieudany"
    dziennik = (wydania.ust.dziennik_wydania(nieudane) / "dziennik.jsonl").read_text(encoding="utf-8")
    assert "nieudana podmiana" in dziennik
    # Kolejne udane wydanie: poprzednie_sprawne pomija nieudane, wskazuje w0.
    w2 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-28")
    przelaczanie.podmien_produkcje(w2, zatwierdzajacy="op", powod="2", restartuj=False)
    assert wydania.poprzednie_sprawne(srodowisko.PRODUKCJA).name == w0.name


def test_podmiana_odmawia_gdy_kopia_niezgodna_z_manifestem(srodowisko, tmp_path):  # noqa: F811
    """R12 części 1 / pkt 24: wydanie produkcyjne (kopia) sprawdzane przed podmianą."""
    w1 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-18")
    przelaczanie.podmien_produkcje(w1, zatwierdzajacy="op", powod="1", restartuj=False)
    m = wydania.czytaj_manifest(srodowisko.PRODUKCJA)
    m["baza"]["sha256"] = "0" * 64
    wydania.zapisz_manifest(srodowisko.PRODUKCJA, m)
    w2 = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-19")
    with pytest.raises(RuntimeError, match="niezgodne z manifestem"):
        przelaczanie.podmien_produkcje(w2, zatwierdzajacy="op", powod="2", restartuj=False)
    assert _na_produkcji(srodowisko) == w1.name
    # Cofnięcie kopii nie sprawdza — cofa się właśnie z wydania, które zawiodło.


def test_nieudane_pierwsze_wydanie_mowi_ze_nie_ma_na_co_cofnac(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Bez wydania zastąpionego nie ma drogi powrotu — komunikat ma to mówić wprost."""
    monkeypatch.setattr(przelaczanie.time, "sleep", lambda *_: None)
    monkeypatch.setattr(przelaczanie.U, "uslugi", lambda co: {})
    monkeypatch.setattr(przelaczanie.U, "stanely", lambda *a, **k: [])
    monkeypatch.setattr(przelaczanie.U, "odpytaj_zdrowie", lambda: {"api": "bez odpowiedzi"})
    monkeypatch.setattr(przelaczanie.U, "usluga_zywa", lambda *a, **k: True)
    monkeypatch.setattr(przelaczanie.U, "chore_uslugi", lambda z: ["api"])
    w = _wydanie(tmp_path, srodowisko, "zielony", "2026-09-18")
    stan = przelaczanie.podmien_produkcje(w, zatwierdzajacy="op", powod="pierwsze", restartuj=True)
    assert stan["udane"] is False
    assert "nie ma na co cofnąć" in stan["decyzja"]
    assert "auto_cofniecie" not in stan
    # Wydanie stoi na produkcji, ale z werdyktem „nieudany” — nie jest sprawne.
    assert _na_produkcji(srodowisko) == w.name
    assert wydania.czytaj_manifest(srodowisko.PRODUKCJA)["werdykt"] == "nieudany"
