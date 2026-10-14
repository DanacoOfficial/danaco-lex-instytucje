"""Testy main() bramki (Z9, Z10): werdykt, --tryb obowiązkowy, zapis --wynik.

Ścieżki wczesnego wyjścia sprawdzane podprocesem (to interfejs, którym woła część 2);
pełny przebieg „bez zmian" — w procesie z wyciszonymi wartami, żeby zmierzyć samo
złożenie werdyktu, nie stan syntetycznej bazy.
"""
import json
import subprocess
import sys
from pathlib import Path
from kod.aktualizacja import bramka_bazy
from kod.aktualizacja.testy import przybory_bazy as pb

KORZEN = Path(__file__).resolve().parents[3]


SKRYPT = [sys.executable, "-m", "kod.aktualizacja.bramka_bazy"]
KLUCZE_K4 = {"kandydat", "biezaca", "tryb", "werdykt", "zarzuty",
             "uwagi", "liczby", "testy", "czasy_zapytan_s", "sprawdzono"}


def _wycisz_warty(monkeypatch):
    for nazwa in ("sprawnosc", "wpiecie", "zarzuty_trafnosci", "zarzuty_formatow",
                  "zarzuty_kolejnosci_korekt", "zarzuty_dokumentacji"):
        monkeypatch.setattr(bramka_bazy, nazwa, lambda *a, **k: [])
    monkeypatch.setattr(bramka_bazy, "wyswietlanie", lambda *a: ([], {}))
    monkeypatch.setattr(bramka_bazy, "wyszukiwarka", lambda *a: ([], {}))
    monkeypatch.setattr(bramka_bazy, "uwagi_korekt", lambda *a: [])
    monkeypatch.setattr(bramka_bazy, "zarzuty_zrodla_prawdy", lambda *a, **k: ([], None))
    monkeypatch.setattr(bramka_bazy, "zarzuty_teryt", lambda *a, **k: ([], None))
    monkeypatch.setattr(bramka_bazy, "zarzuty_jednostek_systemd", lambda *a, **k: ([], None))
    monkeypatch.setattr(bramka_bazy, "zarzuty_pozostalosci_jednostek", lambda *a, **k: ([], []))
    monkeypatch.setattr(bramka_bazy, "zarzuty_sum_i_skrzynek", lambda *a, **k: ([], []))
    monkeypatch.setattr(bramka_bazy, "porownanie", lambda *a: ([], [], {"tabela": 1}, True))


def test_main_bez_zmian_kod_1(tmp_path, monkeypatch, capsys):
    """Z10: kandydat równy bieżącej → werdykt „bez zmian", kod wyjścia 1, komplet kluczy."""
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    _wycisz_warty(monkeypatch)
    wynik = tmp_path / "w.json"
    monkeypatch.setattr(sys, "argv", [
        "bramka", "--kandydat", str(kand), "--biezaca", str(biez),
        "--tryb", "wydanie", "--bez-testow", "--wynik", str(wynik)])
    kod = bramka_bazy.main()
    assert kod == 1
    dane = json.loads(wynik.read_text(encoding="utf-8"))
    assert dane["werdykt"] == "bez zmian"
    assert KLUCZE_K4 <= set(dane)
    assert "srodowisko" in dane["testy"] and "przebieglo" in dane["testy"]


def test_main_zielony_kod_0(tmp_path, monkeypatch):
    """Zmiana treści bez zarzutów → zielony, kod 0."""
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    _wycisz_warty(monkeypatch)
    monkeypatch.setattr(bramka_bazy, "porownanie", lambda *a: ([], [], {"t": 1}, False))
    monkeypatch.setattr(sys, "argv", [
        "bramka", "--kandydat", str(kand), "--biezaca", str(biez),
        "--tryb", "wydanie", "--bez-testow"])
    assert bramka_bazy.main() == 0


def test_main_tryb_obowiazkowy(tmp_path):
    """Z9b: wywołanie bez --tryb kończy się błędem."""
    kand = pb.zbuduj_pelna(tmp_path / "kand.db")
    proces = subprocess.run(
        [*SKRYPT, "--kandydat", str(kand), "--bez-testow"],
        capture_output=True, text=True, check=False, cwd=KORZEN)
    assert proces.returncode != 0
    assert "tryb" in (proces.stderr + proces.stdout)


def test_main_brak_kandydata_zapisuje_wynik(tmp_path):
    """Z9a: brak pliku kandydata → powstaje --wynik z werdyktem czerwonym i kluczami K4."""
    wynik = tmp_path / "w.json"
    proces = subprocess.run(
        [*SKRYPT, "--kandydat", str(tmp_path / "nie-ma.db"),
         "--tryb", "bieg", "--wynik", str(wynik)],
        capture_output=True, text=True, check=False, cwd=KORZEN)
    assert proces.returncode == 2
    assert wynik.exists()
    dane = json.loads(wynik.read_text(encoding="utf-8"))
    assert dane["werdykt"] == "czerwony"
    assert KLUCZE_K4 <= set(dane)


def test_main_bieg_bez_biezacej_czerwony(tmp_path):
    """Z3c: tryb bieg bez czytelnej bazy bieżącej → zarzut."""
    kand = pb.zbuduj_pelna(tmp_path / "kand.db")
    wynik = tmp_path / "w.json"
    proces = subprocess.run(
        [*SKRYPT, "--kandydat", str(kand), "--tryb", "bieg",
         "--bez-testow", "--wynik", str(wynik)],
        capture_output=True, text=True, check=False, cwd=KORZEN)
    assert proces.returncode == 2
    dane = json.loads(wynik.read_text(encoding="utf-8"))
    assert dane["werdykt"] == "czerwony"
    assert any("bieżąc" in z for z in dane["zarzuty"])


def test_main_bieg_nieistniejaca_biezaca_czerwony(tmp_path):
    """Z3c: --biezaca ze ścieżką, której nie ma → zarzut, nie ciche None."""
    kand = pb.zbuduj_pelna(tmp_path / "kand.db")
    wynik = tmp_path / "w.json"
    proces = subprocess.run(
        [*SKRYPT, "--kandydat", str(kand), "--tryb", "bieg",
         "--biezaca", str(tmp_path / "nie-ma.db"), "--bez-testow", "--wynik", str(wynik)],
        capture_output=True, text=True, check=False, cwd=KORZEN)
    assert proces.returncode == 2
    dane = json.loads(wynik.read_text(encoding="utf-8"))
    assert any("bieżąc" in z for z in dane["zarzuty"])
