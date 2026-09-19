"""Testy modelu wydań — nienaruszalność, manifest, wskaźniki, sprzątanie (pkt 21, 31, 33, 99, 104)."""
from __future__ import annotations

import os
import stat

from kod.aktualizacja.testy.przybory_wydania import mala_baza, srodowisko  # noqa: F401

from kod.aktualizacja import wydania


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


def _repo_z_dwoma_rewizjami(tmp_path):
    import subprocess
    repo = tmp_path / "repo-danych"
    repo.mkdir()
    for polecenie in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", "-C", str(repo), *polecenie], check=True)
    (repo / "a").write_text("1", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "pierwsza"], check=True)
    pierwsza = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    (repo / "b").write_text("2", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "druga"], check=True)
    return repo, pierwsza


def test_migawka_ma_kod_uslug(srodowisko, tmp_path):  # noqa: F811
    """Domyślne zbuduj_wydanie bierze kod usług do migawki — usługę da się z niego podnieść (Z10, pkt 21)."""
    baza = mala_baza(tmp_path / "b.db")
    w = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-18",
                               zatwierdzajacy="op")
    assert (w / "kod" / "usluga" / "api_instytucje.py").exists()
    assert (w / "kod" / "usluga" / "api_szukaj.py").exists()


def test_znacznik_na_rewizji_z_manifestu(srodowisko, tmp_path):  # noqa: F811
    """Znacznik siada na podanej rewizji (z manifestu), nie na bieżącym HEAD (Z11, Z76, pkt 76)."""
    import subprocess
    repo, pierwsza = _repo_z_dwoma_rewizjami(tmp_path)
    nazwa = wydania.znacznik_wydania("2026-09-27-01", rewizja=pierwsza, korzen=repo)
    wskazywana = subprocess.run(
        ["git", "-C", str(repo), "rev-list", "-n", "1", nazwa],
        capture_output=True, text=True, check=True).stdout.strip()
    assert wskazywana == pierwsza  # znacznik na rewizji z manifestu, nie na HEAD


def test_drzewo_brudne_i_rewizja_danych(srodowisko, tmp_path):  # noqa: F811
    """drzewo_brudne wykrywa zmiany niezatwierdzone; rewizja_danych czyta HEAD repo danych (Z11)."""
    repo, _ = _repo_z_dwoma_rewizjami(tmp_path)
    assert wydania.drzewo_brudne(repo) is False
    (repo / "a").write_text("zmiana", encoding="utf-8")
    assert wydania.drzewo_brudne(repo) is True
    assert wydania.rewizja_danych(repo) is not None
    assert wydania.rewizja_danych(tmp_path / "nie-repo") is None


def test_sprzatanie_zostawia_odrzucone_i_zastapione(srodowisko, tmp_path):  # noqa: F811
    """Świeżo odrzucony i zastąpiony kandydat zachowuje bazę (Z9, pkt 33, 83)."""
    baza = mala_baza(tmp_path / "b.db")
    czerwony = wydania.zbuduj_wydanie(baza, werdykt="czerwony", data="2026-09-10")
    zastapiony = wydania.zbuduj_wydanie(baza, werdykt="zastapiony", data="2026-09-11")
    wydania.sprzataj_ciezkie_bazy(zachowanych=3)
    assert wydania.ust.baza_wydania(czerwony).exists()
    assert wydania.ust.baza_wydania(zastapiony).exists()


def test_sprzataj_robocze_trzyma_trzy_ostatnie(srodowisko, tmp_path):  # noqa: F811
    """robocze/kandydat-* i podmiany-* poza trójką ostatnich schodzą (Z9, pkt 7)."""
    for i in range(5):
        (srodowisko.ROBOCZE / f"kandydat-2026092{i}").mkdir(parents=True)
        (srodowisko.ROBOCZE / f"podmiany-2026092{i}").mkdir(parents=True)
    usuniete = wydania.sprzataj_robocze(zachowanych=3)
    zostale = sorted(k.name for k in srodowisko.ROBOCZE.iterdir())
    assert len([k for k in zostale if k.startswith("kandydat-")]) == 3
    assert len(usuniete) == 4  # po dwa najstarsze z dwóch rodzajów


def test_przenies_slad_do_dziennika_wydania(srodowisko, tmp_path):  # noqa: F811
    """Log i list biegu, który zbudował wydanie, wędrują do jego dziennika (Z14, pkt 104)."""
    baza = mala_baza(tmp_path / "b.db")
    w = wydania.zbuduj_wydanie(baza, werdykt="pomaranczowy", bieg="B77", data="2026-09-27")
    log = srodowisko.DZIENNIKI / "bieg-B77.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("log biegu\n", encoding="utf-8")
    poczta = srodowisko.DZIENNIKI / "poczta-B77.txt"
    poczta.write_text("list\n", encoding="utf-8")
    nazwa = wydania.przenies_slad("B77", [log, poczta])
    assert nazwa == w.name
    assert (wydania.ust.dziennik_wydania(w) / "bieg-B77.log").exists()
    assert not log.exists()  # przeniesione, nie skopiowane
    # Bieg bez wydania — ślad zostaje w dzienniki/.
    assert wydania.przenies_slad("nie-ma-takiego", [poczta]) is None


def test_rewizja_danych_odmawia_podkatalogu_repo(srodowisko, tmp_path):  # noqa: F811
    """Gdy dane/ jest zwykłym PODKATALOGIEM repozytorium kodu (a nie korzeniem
    własnego repo), rewizja_danych zwraca None — nie HEAD kodu (zarzut 7, WYM 4.1)."""
    import subprocess
    repo = tmp_path / "repo-kodu"
    repo.mkdir()
    for polecenie in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", "-C", str(repo), *polecenie], check=True)
    dane = repo / "dane"  # dane/ to podkatalog repo KODU, nie własne repo danych
    dane.mkdir()
    (dane / "x").write_text("1", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "start"], check=True)
    # git rev-parse HEAD w dane/ zwróciłby HEAD kodu; rewizja_danych musi to odrzucić.
    assert wydania.rewizja_danych(dane) is None
    # Dla korzenia własnego repozytorium — zwraca rewizję.
    assert wydania.rewizja_danych(repo) is not None


def test_wersja_schematu_z_klucza_czesci_4(tmp_path):
    """Część 4 wpisuje wersję schematu pod `schemat_wersja` (pkt 36); ma pierwszeństwo."""
    import sqlite3
    baza = mala_baza(tmp_path / "b.db", schemat="stary-odcisk")
    pol = sqlite3.connect(baza)
    pol.execute("INSERT INTO metryka VALUES ('schemat_wersja', '2026.09.19')")
    pol.commit()
    pol.close()
    assert wydania.wersja_schematu(baza) == "2026.09.19"
