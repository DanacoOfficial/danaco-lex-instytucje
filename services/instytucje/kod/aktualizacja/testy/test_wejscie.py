"""Testy wejścia do przedsionka — werdykt pomarańczowy, odrzucenie, STOP, kody wyjścia (pkt 1, 6, 17, 83)."""
from __future__ import annotations

import sqlite3

from kod.aktualizacja.testy.przybory_wydania import mala_baza, srodowisko  # noqa: F401

from kod.aktualizacja import wejscie_na_produkcje as wp
from kod.aktualizacja import wydania


def _kod(tmp_path):
    kat = tmp_path / "kodzik"
    kat.mkdir(exist_ok=True)
    (kat / "api.py").write_text("print('x')\n", encoding="utf-8")
    return kat


def _uruchom(monkeypatch, tmp_path, werdykt, *dodatki):
    """Uruchamia main() z podstawioną bramką zwracającą zadany werdykt."""
    monkeypatch.setattr(wp.bramka, "uruchom",
                        lambda *a, **k: (werdykt, {"zarzuty": [], "liczby": {"karty": 5}}))
    kandydat = mala_baza(tmp_path / "kandydat.db", user_version=1, kart=5)
    argv = ["wejscie", "--kandydat", str(kandydat), "--bieg", "20260927",
            "--kod-zrodlo", str(_kod(tmp_path)), *dodatki]
    monkeypatch.setattr("sys.argv", argv)
    return wp.main()


def test_pomaranczowy_staje_w_przedsionku(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    kod = _uruchom(monkeypatch, tmp_path, "zielony")
    assert kod == 0  # pomarańczowy to normalny wynik biegu (pkt 1)
    kandydat = wydania.kandydat_przedsionka()
    assert kandydat is not None
    # Bieg składa bazę w przedsionku i NIGDZIE INDZIEJ — do wydań nie zagląda.
    assert kandydat.parent == srodowisko.PRZEDSIONEK
    assert not srodowisko.WYDANIA.is_dir() or list(srodowisko.WYDANIA.iterdir()) == []
    manifest = wydania.czytaj_manifest(kandydat)
    assert manifest["werdykt"] == "pomaranczowy"  # automat nie nadaje zielonego (pkt 83)
    # Produkcji bieg nie dotknął.
    assert wydania.wydanie_produkcyjne() is None
    # Stempel: user_version i stan_na ustawione razem (pkt 17).
    baza = wydania.ust.baza_wydania(kandydat)
    assert wydania.wersja_danych(baza) == 20260927
    pol = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    stan_na = pol.execute("SELECT wartosc FROM metryka WHERE klucz='stan_na'").fetchone()[0]
    pol.close()
    assert stan_na == "2026-09-27"


def test_czerwony_odrzucony_nie_czeka_w_przedsionku(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    kod = _uruchom(monkeypatch, tmp_path, "czerwony")
    assert kod == 2  # czerwony to kod różny od zera (pkt 1)
    assert wydania.kandydat_przedsionka() is None   # nic nie czeka na człowieka
    # Wydanie odrzucone zostaje w przedsionku z manifestem na zawsze (pkt 33);
    # do wydań nie trafia — nigdy nie było na produkcji.
    odrzucone = [w for w in wydania.kandydaci_przedsionka()
                 if wydania.czytaj_manifest(w)["werdykt"] == "czerwony"]
    assert len(odrzucone) == 1
    assert not srodowisko.WYDANIA.is_dir() or list(srodowisko.WYDANIA.iterdir()) == []


def test_czerwony_zachowuje_baze(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Po wejściu czerwonym baza wydania odrzuconego zostaje do wglądu (Z9, pkt 33, 83)."""
    _uruchom(monkeypatch, tmp_path, "czerwony")
    odrzucone = [w for w in wydania.kandydaci_przedsionka()
                 if wydania.czytaj_manifest(w)["werdykt"] == "czerwony"]
    assert len(odrzucone) == 1
    # Sprzątanie nie zdejmuje bazy świeżo odrzuconego kandydata.
    assert wydania.ust.baza_wydania(odrzucone[0]).exists()


def test_bez_zmian_nie_tworzy_wydania(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    # Najpierw produkcja, żeby „bez zmian” miało odniesienie.
    baza = mala_baza(tmp_path / "prod.db")
    prod = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-01")
    wydania.ustaw_produkcje(prod)
    kod = _uruchom(monkeypatch, tmp_path, wp.bramka.BEZ_ZMIAN)
    assert kod == 0
    assert wydania.kandydat_przedsionka() is None


def test_stop_wstrzymuje(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    (srodowisko.KORZEN / "STOP").write_text("stop", encoding="utf-8")
    try:
        kod = _uruchom(monkeypatch, tmp_path, "zielony")
        assert kod == 0
        assert wydania.kandydat_przedsionka() is None
    finally:
        (srodowisko.KORZEN / "STOP").unlink()


def test_na_sucho_nie_buduje(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    kod = _uruchom(monkeypatch, tmp_path, "zielony", "--na-sucho")
    assert kod == 0
    assert wydania.lista_wydan() == []


def test_stary_uklad_porownuje_z_biezaca(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Stary układ (produkcja/ to zwykły katalog): bramka porównuje kandydata z
    produkcja/biezaca/instytucje.db, a nie z samym sobą (zarzut 8, pkt 83, 104)."""
    # Produkcja jako zwykły katalog stanu ze starą bazą (przed migracją).
    stara = srodowisko.PRODUKCJA / "biezaca" / srodowisko.NAZWA_BAZY
    stara.parent.mkdir(parents=True, exist_ok=True)
    mala_baza(stara, kart=5)
    widziane = {}

    def przechwyc(kandydat, odniesienie, *a, **k):
        widziane["kandydat"] = kandydat
        widziane["odniesienie"] = odniesienie
        return ("zielony", {"zarzuty": [], "liczby": {"karty": 5}})

    monkeypatch.setattr(wp.bramka, "uruchom", przechwyc)
    kandydat = mala_baza(tmp_path / "kandydat.db", user_version=1, kart=5)
    monkeypatch.setattr("sys.argv",
                        ["wejscie", "--kandydat", str(kandydat), "--bieg", "20260927",
                         "--na-sucho"])
    assert wp.main() == 0
    # Odniesienie to stara baza produkcyjna, nie kandydat.
    assert wp.Path(widziane["odniesienie"]).resolve() == stara.resolve()
    assert wp.Path(widziane["odniesienie"]).resolve() != wp.Path(widziane["kandydat"]).resolve()


def test_wykaz_swiadomych_zmian_do_bramki_i_dziennika(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Wydanie z wykazem świadomych zmian: bramka go dostaje razem z zestawem, a wykaz
    trafia do dziennika wydania i manifestu (pkt 83, 85)."""
    widziane = {}

    def przechwyc(kandydat, odniesienie, **k):
        widziane.update(k)
        return ("zielony", {"zarzuty": [], "liczby": {"karty": 5},
                            "swiadome": [{"rodzaj": "tabela", "tabela": "karty"}]})

    monkeypatch.setattr(wp.bramka, "uruchom", przechwyc)
    kandydat = mala_baza(tmp_path / "kandydat.db", user_version=1, kart=5)
    zestaw = tmp_path / "zestaw.jsonl"
    zestaw.write_text("{}\n", encoding="utf-8")
    swiadome = tmp_path / "swiadome.json"
    swiadome.write_text('{"tabele": []}', encoding="utf-8")
    monkeypatch.setattr("sys.argv", [
        "wejscie", "--kandydat", str(kandydat), "--bieg", "20260919-02", "--tryb", "wydanie",
        "--kod-zrodlo", str(_kod(tmp_path)), "--zestaw", str(zestaw),
        "--swiadome-zmiany", str(swiadome)])
    assert wp.main() == 0
    assert widziane["zestaw"] == zestaw and widziane["swiadome_zmiany"] == swiadome
    wc = wydania.kandydat_przedsionka()
    assert (wc / "dziennik" / "swiadome-zmiany.json").exists()
    manifest = wydania.czytaj_manifest(wc)
    assert manifest["swiadome_zmiany"] == "swiadome-zmiany.json"
    assert manifest["swiadome"][0]["tabela"] == "karty"


def test_wydanie_bez_flagi_podgladu_ma_podglad(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Bez --podglad wejście bierze podgląd z położenia domyślnego — wydanie to kod, baza
    i podgląd razem (pkt 21, 104); dawniej przekazywało None i podgląd przepadał."""
    podglad = tmp_path / "podglad"
    podglad.mkdir()
    (podglad / "index.html").write_text("<html></html>\n", encoding="utf-8")
    zapisane = {}
    oryginal = wp.wydania.zbuduj_wydanie

    def zbuduj(*a, **k):
        zapisane.update(k)
        # W piaskownicy podstawiamy podgląd pod wartownik „weź domyślny”.
        if k.get("podglad_zrodlo") is wp.wydania.DOMYSLNE:
            k["podglad_zrodlo"] = podglad
        return oryginal(*a, **k)

    monkeypatch.setattr(wp.wydania, "zbuduj_wydanie", zbuduj)
    assert _uruchom(monkeypatch, tmp_path, "zielony") == 0
    # Bez --podglad idzie wartownik, nie ``None``: ``None`` znaczyłoby „bez podglądu”.
    assert zapisane["podglad_zrodlo"] is wp.wydania.DOMYSLNE
    wc = wydania.kandydat_przedsionka()
    assert (wc / "podglad" / "index.html").exists()
