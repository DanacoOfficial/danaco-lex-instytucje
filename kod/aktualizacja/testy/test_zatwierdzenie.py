"""Testy ręcznego wydania — zielony tylko ręcznie, źródło prawdy, bramka, stempel (pkt 84, 96, 97, 17)."""
from __future__ import annotations

import json
import sqlite3
import sys
import types
from pathlib import Path

from kod.aktualizacja.testy.przybory_wydania import mala_baza, srodowisko  # noqa: F401

from kod.aktualizacja import wydania
from kod.aktualizacja import zatwierdzenie
from kod.zrodla_otwarte import odrzucone as lista_odrzucen
from kod.aktualizacja import wejscie_na_produkcje as wp
import os as _os


def _przygotuj(srodowisko, tmp_path, przy_produkcji, *, stan_na="2026-09-27"):  # noqa: F811
    baza0 = mala_baza(tmp_path / "prod.db")
    w0 = wydania.zbuduj_wydanie(baza0, werdykt="zielony", data="2026-09-01",
                                zatwierdzajacy="operator")
    wydania.przestaw_wskaznik(srodowisko.PRODUKCJA, w0)
    bazak = mala_baza(tmp_path / "kand.db", user_version=20260927)
    wc = wydania.zbuduj_wydanie(bazak, werdykt="pomaranczowy", bieg="20260927",
                                data="2026-09-27",
                                dodatki_manifestu={"przy_produkcji": przy_produkcji,
                                                   "stan_na": stan_na})
    wydania.przestaw_wskaznik(srodowisko.PRZEDSIONEK, wc)
    return w0, wc


def _falszywy_zrodlo(tmp_path, monkeypatch, dziennik: dict):
    """Rejestruje atrapę modułu części 4 (``kod/zrodlo``) w ``sys.modules``.

    ``zastosuj_zestaw`` zapisuje przekazaną ścieżkę zestawu (do sprawdzenia, co
    naprawdę trafiło do źródła prawdy), ``zbuduj_baze`` składa świeżą małą bazę —
    bez stempla, żeby test sprawdził, że zatwierdzenie ją ostempluje (pkt 17).
    """
    mod = types.ModuleType("kod.zrodlo")

    def zastosuj_zestaw(sciezka, zatwierdzajacy, powod):
        dziennik["zestaw"] = sciezka
        dziennik["zatwierdzajacy"] = zatwierdzajacy
        return "rew-zp-1"

    def zbuduj_baze(cel, rewizja=None):
        dziennik["zbudowano"] = cel
        mala_baza(cel, user_version=0)  # bez stempla — user_version 0, brak stan_na
        return cel

    mod.zastosuj_zestaw = zastosuj_zestaw
    mod.zbuduj_baze = zbuduj_baze
    monkeypatch.setitem(sys.modules, "kod.zrodlo", mod)
    return dziennik


def _bez_modulu_zrodla(monkeypatch):
    """Droga zastępcza zatwierdzenia (moduł części 4 niedostępny, pkt 3 decyzji Operatora).

    Po scaleniu `kod.zrodlo` jest w drzewie, więc próby promocji tego samego kandydata
    odcinają moduł jawnie — sprawdzają mechanikę wydania, nie zapis do źródła prawdy.
    """
    monkeypatch.setattr(zatwierdzenie, "wczytaj_zrodlo", lambda: None)


def test_zatwierdzenie_promuje_kandydata(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    _bez_modulu_zrodla(monkeypatch)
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
    # Kandydat zszedł z przedsionka po zatwierdzeniu (pkt 84).
    assert wydania.wskazywane(srodowisko.PRZEDSIONEK) is None


def test_wejscie_potem_zatwierdzenie_bez_recznego_manifestu(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Wejście → zatwierdzenie bez ręcznego ustawiania przy_produkcji (zarzut Z1)."""
    _bez_modulu_zrodla(monkeypatch)
    # Produkcja: sprawne wydanie w0.
    w0 = wydania.zbuduj_wydanie(mala_baza(tmp_path / "prod.db"), werdykt="zielony",
                                data="2026-09-01", zatwierdzajacy="operator")
    wydania.przestaw_wskaznik(srodowisko.PRODUKCJA, w0)
    # Wejście stawia kandydata w przedsionku — przy_produkcji z manifestu, nie ręcznie.
    monkeypatch.setattr(wp.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": [], "liczby": {"karty": 5}}))
    kandydat = mala_baza(tmp_path / "kandydat.db", user_version=1, kart=5)
    monkeypatch.setattr("sys.argv",
                        ["wejscie", "--kandydat", str(kandydat), "--bieg", "20260927"])
    assert wp.main() == 0
    wc = wydania.wskazywane(srodowisko.PRZEDSIONEK)
    assert wydania.czytaj_manifest(wc)["przy_produkcji"] == w0.name  # numer wydania, nie „produkcja”
    # Zatwierdzenie bez ręcznego manifestu — kod 0, produkcja na kandydacie.
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 0
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == wc.resolve()


def test_odmowa_gdy_produkcja_sie_zmienila(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-08-15-01")
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    kod = zatwierdzenie.main()
    assert kod == 2  # wydanie cofnęłoby zmiany z międzyczasu (pkt 84)
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w0.resolve()


def test_odmowa_gdy_bramka_czerwona(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("czerwony", {"zarzuty": ["spadek"]}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    kod = zatwierdzenie.main()
    assert kod == 2
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w0.resolve()


def test_zrodlo_prawdy_pomija_odrzucone(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Zestaw zm-1..3 z odrzuconym zm-2 → do zastosuj_zestaw idą tylko zm-1 i zm-3 (Z3, pkt 3.6)."""
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    # Zestaw w dzienniku kandydata (tam kopiuje go wejście).
    zestaw = wydania.ust.dziennik_wydania(wc) / "zestaw-zmian.jsonl"
    zestaw.write_text("".join(
        json.dumps({"id_zmiany": f"zm-{i}", "tabela": "karty", "pole": "telefon"}) + "\n"
        for i in (1, 2, 3)), encoding="utf-8")
    lista = tmp_path / "odrzucone.txt"
    lista.write_text("zm-2\n", encoding="utf-8")
    dziennik = _falszywy_zrodlo(tmp_path, monkeypatch, {})
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika", "--odrzucone", str(lista)])
    assert zatwierdzenie.main() == 0
    przekazane = [json.loads(w) for w in
                  Path(dziennik["zestaw"]).read_text(encoding="utf-8").splitlines() if w.strip()]
    idy = [r["id_zmiany"] for r in przekazane]
    assert idy == ["zm-1", "zm-3"]  # zm-2 wyłączone ze źródła prawdy
    # Odrzucone zapisane, żeby automat ich nie proponował (pkt 97).
    assert "zm-2" in srodowisko.ODRZUCONE_PODMIANY.read_text(encoding="utf-8")


def test_bez_zestawu_z_modulem_odmawia(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Z modułem części 4, bez zestawu — odmowa, nie wydanie bazy kandydata (Z2, pkt 2.1, 3.7)."""
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    dziennik = _falszywy_zrodlo(tmp_path, monkeypatch, {})
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 2
    assert "zbudowano" not in dziennik  # bazy kandydata nie wydano
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w0.resolve()


def test_zrodlo_prawdy_stempluje_i_bramkuje(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Baza ze źródła prawdy dostaje user_version i stan_na oraz przechodzi bramkę (Z12, Z17)."""
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01",
                        stan_na="2026-09-27")
    zestaw = wydania.ust.dziennik_wydania(wc) / "zestaw-zmian.jsonl"
    zestaw.write_text(json.dumps({"id_zmiany": "zm-1", "tabela": "karty"}) + "\n",
                      encoding="utf-8")
    _falszywy_zrodlo(tmp_path, monkeypatch, {})
    puszczone = []
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda kandydat, *a, **k: (puszczone.append(kandydat) or
                                                   ("zielony", {"zarzuty": []})))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 0
    prod = wydania.wskazywane(srodowisko.PRODUKCJA)
    assert prod.name != wc.name  # nowe wydanie ze źródła prawdy
    baza = wydania.ust.baza_wydania(prod)
    assert wydania.wersja_danych(baza) == 20260927  # user_version ze stempla (pkt 17)
    pol = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    stan_na = pol.execute("SELECT wartosc FROM metryka WHERE klucz='stan_na'").fetchone()[0]
    pol.close()
    assert stan_na == "2026-09-27"
    # Bramka biegła także na bazie ze źródła prawdy (nie tylko na kandydacie).
    assert len(puszczone) >= 2
    # Kandydat zszedł z przedsionka jako „zatwierdzony”.
    assert wydania.czytaj_manifest(wc)["werdykt"] == "zatwierdzony"


def test_zielony_dopiero_po_udanej_podmianie(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Droga zastępcza (bez modułu części 4): przy nieudanej podmianie kandydat NIE
    dostaje „zielonego”, zostaje „zatwierdzany” i da się go zatwierdzić ponownie
    (zarzut 2a, pkt 83, 84)."""
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    # Brak modułu części 4 i brak odrzuconych → droga zastępcza (baza kandydata).
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    # Podmiana zawodzi (kontrola zdrowia): udane=False.
    monkeypatch.setattr(zatwierdzenie.przelaczanie, "podmien_produkcje",
                        lambda *a, **k: {"udane": False, "decyzja": "kontrola zdrowia padła"})
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 2
    manifest = wydania.czytaj_manifest(wc)
    assert manifest["werdykt"] != "zielony"  # zielony NIE nadany bez udanej podmiany
    assert manifest["werdykt"] == "pomaranczowy"  # nadal do zatwierdzenia
    # Kandydat wciąż w przedsionku — cel ponownego zatwierdzenia.
    assert wydania.wskazywane(srodowisko.PRZEDSIONEK).resolve() == wc.resolve()
    # Nie stał się celem cofnięcia: nie jest sprawny (nie „zielony”).
    assert wc.resolve() not in [w.resolve() for w in wydania.wydania_sprawne()]


def test_bez_podwojnego_zapisu_zrodla_przy_ponowieniu(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Po nieudanej podmianie ponowne zatwierdzenie NIE pisze zestawu do źródła prawdy
    drugi raz — odczytuje rewizję z manifestu i tylko odbudowuje bazę (zarzut 2b)."""
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    zestaw = wydania.ust.dziennik_wydania(wc) / "zestaw-zmian.jsonl"
    zestaw.write_text(json.dumps({"id_zmiany": "zm-1", "tabela": "karty"}) + "\n",
                      encoding="utf-8")
    licznik = {"zastosuj": 0}
    mod = types.ModuleType("kod.zrodlo")

    def zastosuj_zestaw(sciezka, zatwierdzajacy, powod):
        licznik["zastosuj"] += 1
        return "rew-zp-1"

    def zbuduj_baze(cel, rewizja=None):
        if _os.path.exists(cel):
            _os.unlink(cel)  # odbudowa nadpisuje poprzedni plik roboczy
        mala_baza(cel, user_version=0)
        return cel

    mod.zastosuj_zestaw = zastosuj_zestaw
    mod.zbuduj_baze = zbuduj_baze
    monkeypatch.setitem(sys.modules, "kod.zrodlo", mod)
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    # Pierwsze wejście: podmiana zawodzi PO zapisie do źródła prawdy.
    monkeypatch.setattr(zatwierdzenie.przelaczanie, "podmien_produkcje",
                        lambda *a, **k: {"udane": False, "decyzja": "padła"})
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 2
    assert licznik["zastosuj"] == 1
    assert wydania.czytaj_manifest(wc).get("zrodlo_zastosowane", {}).get("rewizja") == "rew-zp-1"
    # Ponowienie: podmiana się udaje; zastosuj_zestaw NIE wołane drugi raz.
    monkeypatch.setattr(zatwierdzenie.przelaczanie, "podmien_produkcje",
                        lambda wydanie, **k: (wydania.przestaw_wskaznik(srodowisko.PRODUKCJA, wydanie)
                                              or {"udane": True, "decyzja": "przestawiona"}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 0
    assert licznik["zastosuj"] == 1  # bez podwójnego zapisu do źródła prawdy


def test_wydanie_produkcyjne_z_migawki_kandydata(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Wydanie produkcyjne bierze kod i rewizję z MIGAWKI kandydata, nie z bieżącego
    stanu w chwili zatwierdzenia (zarzut 4, pkt 84)."""
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    # Znacznik w migawce kodu kandydata i jawna rewizja w jego manifeście.
    (wc / wydania.ust.PODKAT_KOD).mkdir(parents=True, exist_ok=True)
    (wc / wydania.ust.PODKAT_KOD / "ZNACZNIK-KANDYDATA.txt").write_text(
        "kod z migawki kandydata", encoding="utf-8")
    m = wydania.czytaj_manifest(wc)
    m["rewizja_kodu"] = "rew-kandydata-0000"
    wydania.zapisz_manifest(wc, m)
    zestaw = wydania.ust.dziennik_wydania(wc) / "zestaw-zmian.jsonl"
    zestaw.write_text(json.dumps({"id_zmiany": "zm-1", "tabela": "karty"}) + "\n",
                      encoding="utf-8")
    _falszywy_zrodlo(tmp_path, monkeypatch, {})
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 0
    prod = wydania.wskazywane(srodowisko.PRODUKCJA)
    assert prod.name != wc.name
    # Kod produkcyjnego wydania to migawka kandydata (znacznik przeniesiony).
    assert (prod / wydania.ust.PODKAT_KOD / "ZNACZNIK-KANDYDATA.txt").exists()
    # Rewizja kodu z manifestu kandydata, nie z bieżącego HEAD.
    assert wydania.czytaj_manifest(prod)["rewizja_kodu"] == "rew-kandydata-0000"


def test_zatwierdzenie_bez_zatwierdzajacego_konczy_kodem_2(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Wydanie na produkcję wymaga --zatwierdzajacy (albo DANACO_ZATWIERDZAJACY) —
    bez niego kod 2 (zarzut 5a/5b, pkt 83)."""
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    monkeypatch.delenv("DANACO_ZATWIERDZAJACY", raising=False)
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 2
    # Produkcji nie tknięto.
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w0.resolve()


def test_odmowa_na_niezmigrowanym_ukladzie_bez_zapisu_zrodla(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Stary układ (`produkcja/` to katalog): odmowa PRZED zapisem do źródła prawdy —
    `zastosuj_zestaw` nie wołane, brak `zrodlo_zastosowane` w manifeście (zarzut 2, pkt 104)."""
    # Kandydat pomarańczowy w przedsionku z zestawem zmian w dzienniku.
    bazak = mala_baza(tmp_path / "kand.db", user_version=20260927)
    wc = wydania.zbuduj_wydanie(bazak, werdykt="pomaranczowy", bieg="20260927",
                                data="2026-09-27",
                                dodatki_manifestu={"stan_na": "2026-09-27"})
    wydania.przestaw_wskaznik(srodowisko.PRZEDSIONEK, wc)
    zestaw = wydania.ust.dziennik_wydania(wc) / "zestaw-zmian.jsonl"
    zestaw.write_text(json.dumps({"id_zmiany": "zm-1", "tabela": "karty"}) + "\n",
                      encoding="utf-8")
    # Stary układ: produkcja/ to zwykły katalog stanu (biezaca/instytucje.db), nie wskaźnik.
    biezaca = srodowisko.PRODUKCJA / "biezaca"
    biezaca.mkdir(parents=True, exist_ok=True)
    mala_baza(biezaca / "instytucje.db")
    assert not srodowisko.uklad_zmigrowany()  # układ NIE zmigrowany — podmiana i tak odmówi
    # Atrapa części 4 licząca wywołania zastosuj_zestaw.
    licznik = {"zastosuj": 0}
    mod = types.ModuleType("kod.zrodlo")

    def zastosuj_zestaw(sciezka, zatwierdzajacy, powod):
        licznik["zastosuj"] += 1
        return "rew-zp-1"

    mod.zastosuj_zestaw = zastosuj_zestaw
    mod.zbuduj_baze = lambda cel, rewizja=None: mala_baza(cel, user_version=0)
    monkeypatch.setitem(sys.modules, "kod.zrodlo", mod)
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "op",
                         "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 2
    assert licznik["zastosuj"] == 0  # źródła prawdy nie tknięto
    assert "zrodlo_zastosowane" not in wydania.czytaj_manifest(wc)
    # Produkcja nietknięta — nadal stary katalog, nie wskaźnik na wydanie.
    assert not srodowisko.PRODUKCJA.is_symlink()


def test_zgoda_skladu_z_manifestu_idzie_do_bramki(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Zgoda na zmianę składu zapisana w manifeście kandydata trafia do ponownej bramki
    przy zatwierdzeniu (zarzut 5c, pkt 84)."""
    _bez_modulu_zrodla(monkeypatch)
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    m = wydania.czytaj_manifest(wc)
    m["zmiana_skladu"] = {"zgoda": True, "powod": "scalenie dubletów"}
    wydania.zapisz_manifest(wc, m)
    widziane = {}
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: (widziane.update(k) or ("zielony", {"zarzuty": []})))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 0
    assert widziane.get("zmiana_skladu") is True
    assert widziane.get("powod_skladu") == "scalenie dubletów"


def test_odrzucone_trafiaja_na_liste_biegu_w_formacie_czesci_3(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Odrzucenie przy zatwierdzeniu = wpis, po którym bieg pomija tę wartość (pkt 97, cz. 3)."""
    w0, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    zestaw = wydania.ust.dziennik_wydania(wc) / "zestaw-zmian.jsonl"
    zestaw.write_text(json.dumps({"id_zmiany": "zm-9", "tabela": "karty", "klucz": "7",
                                  "pole": "telefon", "przed": "", "po": "+48 22 111 11 11"})
                      + "\n", encoding="utf-8")
    lista = tmp_path / "odrzucone.txt"
    lista.write_text("zm-9\n", encoding="utf-8")
    _falszywy_zrodlo(tmp_path, monkeypatch, {})
    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom",
                        lambda *a, **k: ("zielony", {"zarzuty": []}))
    monkeypatch.setattr("sys.argv",
                        ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy", "operator",
                         "--bez-restartu", "--bez-znacznika", "--odrzucone", str(lista)])
    assert zatwierdzenie.main() == 0
    assert lista_odrzucen.polozenie_domyslne() == srodowisko.ODRZUCONE_PODMIANY
    klucze = lista_odrzucen.wczytaj(lista_odrzucen.polozenie_domyslne())
    assert lista_odrzucen.czy_odrzucona(klucze, "karty", "7", "telefon", "+48 22 111 11 11")


def test_bramka_kandydata_dostaje_zestaw_i_wykaz_swiadomych(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Ponowna bramka zatwierdzenia widzi zestaw z dziennika (warta 91: źródło + zestaw)
    i wykaz świadomych zmian, z którym kandydat stanął w przedsionku (pkt 83, 84, 91)."""
    _bez_modulu_zrodla(monkeypatch)
    _, wc = _przygotuj(srodowisko, tmp_path, przy_produkcji="2026-09-01-01")
    dziennik = wc / "dziennik"
    (dziennik / "zestaw-zmian.jsonl").write_text("{}\n", encoding="utf-8")
    (dziennik / "swiadome-zmiany.json").write_text("{}", encoding="utf-8")
    wywolania = []

    def uruchom(kandydat, odniesienie, **k):
        wywolania.append(k)
        return "czerwony", {"zarzuty": ["próba"]}

    monkeypatch.setattr(zatwierdzenie.bramka, "uruchom", uruchom)
    monkeypatch.setattr("sys.argv", ["zatwierdz", "--bieg", "20260927", "--zatwierdzajacy",
                                     "operator", "--bez-restartu", "--bez-znacznika"])
    assert zatwierdzenie.main() == 2
    assert wywolania[0]["zestaw"] == dziennik / "zestaw-zmian.jsonl"
    assert wywolania[0]["swiadome_zmiany"] == dziennik / "swiadome-zmiany.json"
