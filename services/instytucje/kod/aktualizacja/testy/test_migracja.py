"""Test skryptu migracji układu — na kopii, nigdy na produkcji (pkt 104, K2)."""
from __future__ import annotations

import pytest
from kod.aktualizacja.testy.przybory_wydania import mala_baza

from kod.aktualizacja import migracja_ukladu as m
from kod.aktualizacja import wydania
import subprocess


def _stary_uklad(tmp_path):
    """Kopia żywego układu: baza, kod, usługi (api_instytucje i api_szukaj) oraz
    aktualizacje z podkatalogami cofniete/ (POWOD.json) i dodane/ (WYNIK-TESTU.json)."""
    proj = tmp_path / "kopia-projektu"
    (proj / "kod").mkdir(parents=True)
    (proj / "kod" / "api.py").write_text("print('x')\n", encoding="utf-8")
    (proj / "produkcja" / "biezaca").mkdir(parents=True)
    mala_baza(proj / "produkcja" / "biezaca" / "instytucje.db")
    (proj / "produkcja" / "usluga").mkdir(parents=True)
    (proj / "produkcja" / "usluga" / "api_instytucje.py").write_text("x\n", encoding="utf-8")
    (proj / "produkcja" / "usluga" / "api_szukaj.py").write_text("y\n", encoding="utf-8")
    akt = proj / "produkcja" / "aktualizacje"
    akt.mkdir(parents=True)
    (akt / "bieg-dawny.log").write_text("log\n", encoding="utf-8")
    (akt / "cofniete" / "20260916T210500").mkdir(parents=True)
    (akt / "cofniete" / "20260916T210500" / "POWOD.json").write_text("{}\n", encoding="utf-8")
    (akt / "dodane" / "20260917T083719Z").mkdir(parents=True)
    (akt / "dodane" / "20260917T083719Z" / "WYNIK-TESTU.json").write_text("{}\n", encoding="utf-8")
    return proj


def test_migracja_na_kopii_daje_uklad_wydan(tmp_path):
    proj = _stary_uklad(tmp_path)
    wynik = m.wykonaj(proj, "2026-09-18")
    # Stan obowiązujący na produkcji staje się KATALOGIEM PRODUKCJI, nie wpisem
    # w wydaniach: do `wydania/` trafia wyłącznie to, co z produkcji zeszło.
    wyd = proj / "produkcja"
    assert wyd.is_dir() and not wyd.is_symlink()
    assert list((proj / "wydania").iterdir()) == []
    assert list((proj / "przedsionek").iterdir()) == []
    assert (wyd / "baza" / "instytucje.db").exists()
    assert (wyd / "kod" / "api.py").exists()
    assert (wyd / "kod" / "usluga" / "api_instytucje.py").exists()
    assert (wyd / "kod" / "usluga" / "api_szukaj.py").exists()
    assert wydania.czytaj_manifest(wyd)["werdykt"] == "zielony"
    # Migracyjne wydanie ma zapis zatwierdzenia — inaczej cofnięcie by go odmówiło.
    assert wydania.czytaj_manifest(wyd)["zatwierdzajacy"] == "migracja układu"
    # Całe drzewo aktualizacji (w tym cofniete/ i dodane/) w dzienniku wydania (Z15, pkt 104).
    dawne = wyd / "dziennik" / "aktualizacje-dawne"
    assert (dawne / "bieg-dawny.log").exists()
    assert (dawne / "cofniete" / "20260916T210500" / "POWOD.json").exists()
    assert (dawne / "dodane" / "20260917T083719Z" / "WYNIK-TESTU.json").exists()
    assert wydania.nazwa_wydania(wyd) == "2026-09-18-01"
    assert (proj / "stan-dawny-produkcja").is_dir()
    assert (proj / "kandydat").is_dir()
    assert wynik["wydanie"] == "2026-09-18-01"


def test_migracja_odmawia_gdy_juz_zmigrowano(tmp_path):
    proj = _stary_uklad(tmp_path)
    m.wykonaj(proj, "2026-09-18")
    with pytest.raises(SystemExit):
        m.wykonaj(proj, "2026-09-19")


def test_plan_niczego_nie_zmienia(tmp_path, monkeypatch, capsys):
    proj = _stary_uklad(tmp_path)
    monkeypatch.setattr("sys.argv", ["migracja", "--korzen", str(proj)])
    assert m.main() == 0
    assert not (proj / "wydania").exists()  # tryb planu nie tworzy wydań
    assert not (proj / "przedsionek").exists()


def test_wykonaj_odmawia_na_glownym_katalogu(tmp_path, monkeypatch):
    # Podstawiamy katalog tymczasowy pod GLOWNY_KATALOG (zarzut 9c): test nie podaje
    # prawdziwego głównego katalogu produkcyjnego z --wykonaj. Odmowa zapada przed
    # jakąkolwiek zmianą układu, więc katalog może pozostać pusty.
    glowny = tmp_path / "niby-glowny"
    glowny.mkdir()
    monkeypatch.setattr(m, "GLOWNY_KATALOG", glowny.resolve())
    monkeypatch.setattr("sys.argv",
                        ["migracja", "--korzen", str(glowny), "--wykonaj",
                         "--rozumiem-ze-to-kopia"])
    # Główny katalog bez --zywy-uklad: odmowa mimo potwierdzenia kopii.
    assert m.main() == 2
    assert not (glowny / "wydania").exists()  # odmowa przed jakąkolwiek zmianą


def test_zywy_uklad_otwiera_droge_po_decyzji(tmp_path, monkeypatch):
    """Przełącznik --zywy-uklad zdejmuje bezwarunkową odmowę na głównym katalogu (Z15)."""
    proj = _stary_uklad(tmp_path)
    # Udajemy, że kopia jest „głównym katalogiem”, żeby przejść ścieżką żywego układu
    # bez dotykania prawdziwej produkcji.
    monkeypatch.setattr(m, "GLOWNY_KATALOG", proj.resolve())
    monkeypatch.setattr("sys.argv",
                        ["migracja", "--korzen", str(proj), "--wykonaj", "--zywy-uklad"])
    assert m.main() == 0
    # Numer z dnia uruchomienia — produkcja jest katalogiem wydania, nie dowiązaniem.
    assert wydania.nazwa_wydania(proj / "produkcja") == f"{wydania.dzis()}-01"
    assert not (proj / "produkcja").is_symlink()
    # Bez --zywy-uklad ta sama ścieżka nadal odmawia.
    proj2 = _stary_uklad(tmp_path / "druga")
    monkeypatch.setattr(m, "GLOWNY_KATALOG", proj2.resolve())
    monkeypatch.setattr("sys.argv",
                        ["migracja", "--korzen", str(proj2), "--wykonaj", "--rozumiem-ze-to-kopia"])
    assert m.main() == 2


def _stary_uklad_git(tmp_path):
    """Kopia żywego układu w repozytorium gita: kod, usługi (api_*), baza — wszystko
    śledzone i zatwierdzone, żeby sprawdzić, że migracja nie usuwa plików śledzonych."""
    proj = _stary_uklad(tmp_path)
    for polecenie in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", "-C", str(proj), *polecenie], check=True)
    subprocess.run(["git", "-C", str(proj), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(proj), "commit", "-qm", "stan przed migracją"], check=True)
    return proj


def test_migracja_git_bez_usunietych_plikow_sledzonych(tmp_path):
    """Migracja kopii z gita: git status nie pokazuje usuniętych plików śledzonych
    (git mv = RENAME, nie DELETE), a kod usług trafia do kod/usluga (zarzut 3)."""
    proj = _stary_uklad_git(tmp_path)
    m.wykonaj(proj, "2026-09-18")
    porcelain = subprocess.run(["git", "-C", str(proj), "status", "--porcelain"],
                               capture_output=True, text=True, check=True).stdout
    usuniete = [w for w in porcelain.splitlines()
                if w[:2] in (" D", "D ") or w.startswith("D")]
    assert usuniete == [], f"migracja zostawiła usunięte pliki śledzone: {usuniete}"
    # Kod usług jest w repozytorium kodu (kod/usluga), poza wskaźnikiem produkcji.
    assert (proj / "kod" / "usluga" / "api_instytucje.py").exists()
    assert (proj / "kod" / "usluga" / "api_szukaj.py").exists()
    # Następne wydanie zbudowane z migawki kod/ niesie kod usług (nie „po cichu” bez usług).
    baza = mala_baza(tmp_path / "nowa.db")
    nowe = wydania.zbuduj_wydanie(
        baza, werdykt="pomaranczowy", data="2026-09-19",
        kod_zrodlo=proj / "kod", uslugi_zrodlo=proj / "kod" / "usluga",
        korzen_wydan=proj / "wydania")
    assert (nowe / "kod" / "usluga" / "api_instytucje.py").exists()
    assert (nowe / "kod" / "usluga" / "api_szukaj.py").exists()
