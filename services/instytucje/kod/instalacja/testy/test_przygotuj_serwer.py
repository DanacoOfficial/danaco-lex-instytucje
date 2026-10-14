"""Tryb --proba skryptu roota (pkt 111): wypisuje kroki, niczego nie zmienia."""

import os
import subprocess
from pathlib import Path

SKRYPT = Path(__file__).resolve().parents[1] / "przygotuj_serwer.sh"


def _uruchom(tmp_path, *argumenty):
    klucz = tmp_path / "mapy-google.env"
    klucz.write_text("GOOGLE_MAPS_EMBED_KEY=proba\n")
    srodowisko = dict(
        os.environ,
        KLUCZ_TYMCZASOWY=str(klucz),
        KLUCZ_DOCELOWY=str(tmp_path / "etc" / "mapy-google.env"),
        GFR_KATALOG=str(tmp_path / "git-filter-repo"),
        PAKIET_PRZELACZENIA=str(tmp_path / "brak.sh"),
        # Próba nie może zależeć od tego, czy narzędzie jest już na serwerze.
    )
    wynik = subprocess.run(
        ["bash", str(SKRYPT), *argumenty],
        capture_output=True,
        text=True,
        env=srodowisko,
        check=False,
    )
    return wynik, klucz


def test_proba_wypisuje_kroki_i_nic_nie_zmienia(tmp_path):
    wynik, klucz = _uruchom(tmp_path, "--proba")
    assert wynik.returncode == 0, wynik.stderr
    # Po przeprowadzce (10.2026) katalogów uv na serwerze nie zakładamy — testy na nexusie.
    assert "/danaco/programy" not in wynik.stdout
    assert "testy_zdalne.sh" in wynik.stdout
    # Klucz: grupa admin (usługa 8773), katalog /etc/danaco bez zmian.
    assert "-g admin -m 640" in wynik.stdout
    assert "install -d -o root" not in wynik.stdout
    assert "git-filter-repo" in wynik.stdout
    assert "67447413e273fc76809289111748870b6f6072f08b17efe94863a92d810b7d94" in wynik.stdout
    assert "nic nie zmieniono" in wynik.stdout
    assert klucz.exists()
    assert not (tmp_path / "etc").exists()


def test_bez_gfr_katalogu_krok_3_pominiety(tmp_path):
    srodowisko = dict(os.environ, KLUCZ_TYMCZASOWY=str(tmp_path / "x"),
                      KLUCZ_DOCELOWY=str(tmp_path / "y"),
                      PAKIET_PRZELACZENIA=str(tmp_path / "brak.sh"))
    srodowisko.pop("GFR_KATALOG", None)
    wynik = subprocess.run(["bash", str(SKRYPT), "--proba"], capture_output=True,
                           text=True, env=srodowisko, check=False)
    assert wynik.returncode == 0, wynik.stderr
    assert "git-filter-repo: pominięty (danaco-nexus)" in wynik.stdout


def test_proba_z_pakietem_zglasza_brak_skryptu_pakietu(tmp_path):
    wynik, _ = _uruchom(tmp_path, "--proba", "--z-pakietem")
    assert wynik.returncode == 0
    assert "brak skryptu pakietu" in wynik.stderr


def test_wywolanie_pakietu_w_probie(tmp_path):
    pakiet = tmp_path / "pakiet.sh"
    pakiet.write_text('echo "pakiet $*"\n')
    wynik, _ = _uruchom(tmp_path, "--proba", "--z-pakietem")
    assert "brak skryptu" in wynik.stderr
    srodowisko = dict(
        os.environ,
        PAKIET_PRZELACZENIA=str(pakiet),
        KLUCZ_TYMCZASOWY=str(tmp_path / "x"),
        KLUCZ_DOCELOWY=str(tmp_path / "y"),
        GFR_KATALOG=str(tmp_path / "git-filter-repo"),
    )
    wynik = subprocess.run(
        ["bash", str(SKRYPT), "--proba", "--z-pakietem"],
        capture_output=True,
        text=True,
        env=srodowisko,
        check=False,
    )
    assert wynik.returncode == 0
    assert f"[proba] bash {pakiet} --proba" in wynik.stdout


def test_bez_roota_i_bez_proby_odmawia(tmp_path):
    if os.geteuid() == 0:
        return
    wynik, klucz = _uruchom(tmp_path)
    assert wynik.returncode == 1
    assert "prawdziwego roota" in wynik.stderr
    assert klucz.exists()


def test_nieznany_argument(tmp_path):
    wynik, _ = _uruchom(tmp_path, "--cos")
    assert wynik.returncode == 2
