"""Testy modelu wydań — nienaruszalność, manifest, wskaźniki, sprzątanie (pkt 21, 31, 33, 99, 104)."""
from __future__ import annotations

import os
import stat

from przybory_wydania import mala_baza, srodowisko  # noqa: F401

import wydania


def _kod(tmp_path):
    kat = tmp_path / "kodzik"
    kat.mkdir(exist_ok=True)
    (kat / "api.py").write_text("print('usługa')\n", encoding="utf-8")
    (kat / "__pycache__").mkdir(exist_ok=True)
    (kat / "__pycache__" / "x.pyc").write_text("śmieć", encoding="utf-8")
    return kat


def test_zbuduj_wydanie_manifest_i_niezmiennosc(srodowisko, tmp_path):  # noqa: F811
    baza = mala_baza(tmp_path / "b.db", user_version=20260918, kart=5)
    w = wydania.zbuduj_wydanie(baza, werdykt="pomaranczowy", bieg="20260918",
                               kod_zrodlo=_kod(tmp_path))
    manifest = wydania.czytaj_manifest(w)
    assert manifest["werdykt"] == "pomaranczowy"
    assert manifest["user_version"] == 20260918
    assert manifest["wersja_schematu"] == "e37d24d133b4"
    assert manifest["baza"]["liczby"]["karty"] == 5
    assert manifest["baza"]["integrity_check"] == "ok"
    assert len(manifest["baza"]["sha256"]) == 64
    # Baza wydania jest tylko do odczytu — nienaruszalna po zbudowaniu (pkt 104).
    assert not (wydania.ust.baza_wydania(w).stat().st_mode & stat.S_IWUSR)
    # Migawka kodu bez śmieci narzędzi.
    assert (w / "kod" / "api.py").exists()
    assert not (w / "kod" / "__pycache__").exists()
    # VACUUM INTO zachowuje user_version stempla (pkt 17 przechodzi do wydania).
    assert wydania.wersja_danych(wydania.ust.baza_wydania(w)) == 20260918


def test_numeracja_w_obrebie_dnia(srodowisko, tmp_path):  # noqa: F811
    baza = mala_baza(tmp_path / "b.db")
    w1 = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-12-27")
    w2 = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-12-27")
    assert w1.name == "2026-12-27-01"
    assert w2.name == "2026-12-27-02"


def test_wskaznik_wzgledny_i_atomowy(srodowisko, tmp_path):  # noqa: F811
    baza = mala_baza(tmp_path / "b.db")
    w = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-18")
    wydania.przestaw_wskaznik(srodowisko.PRODUKCJA, w)
    assert srodowisko.PRODUKCJA.is_symlink()
    # Zapis względny — nie zawiera bezwzględnej ścieżki katalogu tymczasowego.
    assert not os.readlink(srodowisko.PRODUKCJA).startswith("/")
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w.resolve()


def test_sprzatanie_zostawia_manifest_zdejmuje_baze(srodowisko, tmp_path):  # noqa: F811
    baza = mala_baza(tmp_path / "b.db")
    wyd = []
    for i in range(5):
        w = wydania.zbuduj_wydanie(baza, werdykt="zielony", data=f"2026-09-1{i}")
        wyd.append(w)
    wydania.przestaw_wskaznik(srodowisko.PRODUKCJA, wyd[-1])
    zdjete = wydania.sprzataj_ciezkie_bazy(zachowanych=3)
    # Cztery najstarsze poza trójką i wskaźnikiem tracą bazę; pięć wydań, więc dwa zdjęte.
    assert len(zdjete) == 2
    for w in wyd:
        assert wydania.ust.manifest_wydania(w).exists()  # manifest zostaje zawsze
    # Trzy najnowsze sprawne trzymają bazę.
    assert wydania.ust.baza_wydania(wyd[-1]).exists()
    assert not wydania.ust.baza_wydania(wyd[0]).exists()


def test_poprzednie_sprawne_pomija_biezace(srodowisko, tmp_path):  # noqa: F811
    baza = mala_baza(tmp_path / "b.db")
    w1 = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-10")
    w2 = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-11")
    wydania.przestaw_wskaznik(srodowisko.PRODUKCJA, w2)
    assert wydania.poprzednie_sprawne(w2).resolve() == w1.resolve()


def test_znacznik_wydania_w_repozytorium(srodowisko, tmp_path):  # noqa: F811
    import subprocess
    repo = tmp_path / "repo"
    repo.mkdir()
    for polecenie in (["init", "-q"], ["config", "user.email", "t@t"],
                      ["config", "user.name", "t"]):
        subprocess.run(["git", "-C", str(repo), *polecenie], check=True)
    (repo / "plik").write_text("x", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "start"], check=True)
    nazwa = wydania.znacznik_wydania("2026-12-27-01", korzen=repo)
    assert nazwa == "wydanie-2026-12-27-01"
    znaczniki = subprocess.run(["git", "-C", str(repo), "tag"],
                               capture_output=True, text=True, check=True).stdout
    assert "wydanie-2026-12-27-01" in znaczniki
