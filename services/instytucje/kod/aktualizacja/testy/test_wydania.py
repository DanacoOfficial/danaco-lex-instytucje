"""Testy modelu wydań — nienaruszalność, manifest, cykl życia, sprzątanie (pkt 21, 31, 33, 99, 104)."""
from __future__ import annotations

import stat

from kod.aktualizacja.testy.przybory_wydania import mala_baza, srodowisko  # noqa: F401

from kod.aktualizacja import wydania
import subprocess
import sqlite3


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


def test_wejscie_na_produkcje_jest_przeniesieniem(srodowisko, tmp_path):  # noqa: F811
    """Kandydat buduje się w przedsionku i PRZEPROWADZA na produkcję (układ Operatora)."""
    baza = mala_baza(tmp_path / "b.db")
    w = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-18")
    assert w.parent == srodowisko.PRZEDSIONEK       # bieg składa w przedsionku
    assert not srodowisko.WYDANIA.is_dir() or list(srodowisko.WYDANIA.iterdir()) == []

    ruch = wydania.ustaw_produkcje(w)
    assert ruch["wypchniete"] is None               # nie było czego zastępować
    assert not srodowisko.PRODUKCJA.is_symlink()    # katalog, nie dowiązanie
    assert srodowisko.baza_produkcji().exists()
    assert not w.exists()                           # kandydat opuścił przedsionek
    assert wydania.nazwa_wydania(srodowisko.PRODUKCJA) == "2026-09-18-01"
    assert not srodowisko.WYDANIA.is_dir() or list(srodowisko.WYDANIA.iterdir()) == []


def test_zastapiona_produkcja_idzie_do_wydan(srodowisko, tmp_path):  # noqa: F811
    """Do `wydania/` trafia wyłącznie to, co zeszło z produkcji (układ Operatora)."""
    baza = mala_baza(tmp_path / "b.db")
    pierwsze = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-18")
    wydania.ustaw_produkcje(pierwsze)
    drugie = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-19")

    ruch = wydania.ustaw_produkcje(drugie)
    assert ruch["wypchniete"].name == "2026-09-18-01"
    assert ruch["wypchniete"].parent == srodowisko.WYDANIA
    assert srodowisko.baza_wydania(ruch["wypchniete"]).exists()   # droga cofnięcia
    assert wydania.nazwa_wydania(srodowisko.PRODUKCJA) == "2026-09-19-01"
    m = wydania.czytaj_manifest(ruch["wypchniete"])
    assert m["zastapione_przez"] == "2026-09-19-01" and m["zeszlo_z_produkcji"]


def test_w_wydaniach_zostaja_trzy_ostatnie_bazy(srodowisko, tmp_path):  # noqa: F811
    """„Zawsze 3 ostatnie wersje bazy, które zostały zastąpione" (Operator, 21.09)."""
    baza = mala_baza(tmp_path / "b.db")
    for i in range(5):
        w = wydania.zbuduj_wydanie(baza, werdykt="zielony", data=f"2026-09-1{i}")
        wydania.ustaw_produkcje(w)
    # Cztery zeszły z produkcji, piąte stoi na niej.
    zastapione = wydania.lista_wydan()
    assert [w.name for w in zastapione] == ["2026-09-13-01", "2026-09-12-01",
                                            "2026-09-11-01", "2026-09-10-01"]
    # Trymowanie robi sama podmiana, w chwili gdy coś wpada do składu zastąpionych
    # — bieg aktualizacji do tego katalogu nie zagląda w ogóle (polecenie Operatora).
    assert not wydania.ust.baza_wydania(zastapione[-1]).exists()
    zdjete = wydania.sprzataj_wydania(zachowanych=3)
    assert zdjete == []                          # nie ma już czego zdejmować
    for w in zastapione:
        assert wydania.ust.manifest_wydania(w).exists()   # manifest zostaje zawsze
    for w in zastapione[:3]:
        assert wydania.ust.baza_wydania(w).exists()       # trzy ostatnie z bazą
    assert srodowisko.baza_produkcji().exists()  # produkcji sprzątanie nie dotyka


def test_poprzednie_sprawne_to_zastapione_nie_produkcja(srodowisko, tmp_path):  # noqa: F811
    """Cofnąć wolno się tylko na bazę z `wydania/` — produkcja celem nie jest."""
    baza = mala_baza(tmp_path / "b.db")
    w1 = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-10")
    wydania.ustaw_produkcje(w1)
    w2 = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-11")
    wydania.ustaw_produkcje(w2)
    cel = wydania.poprzednie_sprawne(srodowisko.PRODUKCJA)
    assert cel.parent == srodowisko.WYDANIA and cel.name == "2026-09-10-01"


def test_znacznik_wydania_w_repozytorium(srodowisko, tmp_path):  # noqa: F811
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
    wydania.sprzataj_przedsionek(zachowanych=3)   # oba zostają w przedsionku
    assert wydania.ust.baza_wydania(czerwony).exists()
    assert wydania.ust.baza_wydania(zastapiony).exists()


def test_sprzataj_robocze_trzyma_trzy_ostatnie(srodowisko, tmp_path):  # noqa: F811
    """kandydat/kandydat-* i podmiany-* poza trójką ostatnich schodzą (Z9, pkt 7)."""
    for i in range(5):
        (srodowisko.KATALOG_KANDYDATA / f"kandydat-2026092{i}").mkdir(parents=True)
        (srodowisko.KATALOG_KANDYDATA / f"podmiany-2026092{i}").mkdir(parents=True)
    usuniete = wydania.sprzataj_robocze(zachowanych=3)
    zostale = sorted(k.name for k in srodowisko.KATALOG_KANDYDATA.iterdir())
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
    baza = mala_baza(tmp_path / "b.db", schemat="stary-odcisk")
    pol = sqlite3.connect(baza)
    pol.execute("INSERT INTO metryka VALUES ('schemat_wersja', '2026.09.19')")
    pol.commit()
    pol.close()
    assert wydania.wersja_schematu(baza) == "2026.09.19"


def test_po_cofnieciu_starszy_numer_nie_traci_bazy(srodowisko, tmp_path):  # noqa: F811
    """Skład zastąpionych porządkuje chwila zejścia z produkcji, nie numer wydania.

    Po cofnięciu na produkcji stoi wydanie o starszym numerze. Gdy je zastąpić,
    schodzi do wydań jako OSTATNIE zastąpione — i musi zachować bazę, bo to ono
    jest najbliższą drogą powrotu. Porządek po numerze zdejmowałby mu ją od razu.
    """
    baza = mala_baza(tmp_path / "b.db")
    numery = ["2026-09-10", "2026-09-11", "2026-09-12", "2026-09-13"]
    for data in numery:
        wydania.ustaw_produkcje(wydania.zbuduj_wydanie(baza, werdykt="zielony", data=data))
    # Na produkcji 09-13; w wydaniach 09-12, 09-11, 09-10 (09-10 bez bazy).
    wydania.ustaw_produkcje(wydania.znajdz_wydanie("2026-09-11-01"))   # cofnięcie
    assert wydania.nazwa_wydania(srodowisko.PRODUKCJA) == "2026-09-11-01"

    # Nowe wydanie zastępuje 09-11: ono schodzi ostatnie, więc zostaje z bazą.
    wydania.ustaw_produkcje(wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-20"))
    zeszlo_ostatnie = wydania.znajdz_wydanie("2026-09-11-01")
    assert zeszlo_ostatnie.parent == srodowisko.WYDANIA
    assert wydania.ust.baza_wydania(zeszlo_ostatnie).exists()
    assert wydania.poprzednie_sprawne(srodowisko.PRODUKCJA).name == "2026-09-11-01"
