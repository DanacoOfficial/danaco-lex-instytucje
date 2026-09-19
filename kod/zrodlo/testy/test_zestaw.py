"""Testy zastosowania zestawu zmian w źródle prawdy (pkt 96)."""

import json
import os
import subprocess
import sys

KATALOG_KODU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KATALOG_KODU)
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "scalanie"))
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "szukaj"))

import sqlite3

from buduj import zbuduj_baze
from test_round_trip import _syntetyczna_baza
from wypis_zrodla import wypisz
from zestaw import zastosuj_zestaw


def _zrodlo(tmp_path):
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    return korzen


def _zapisz_zestaw(sciezka, zmiany):
    with open(sciezka, "w", encoding="utf-8") as plik:
        for zmiana in zmiany:
            plik.write(json.dumps(zmiana, ensure_ascii=False) + "\n")


def test_karty_bramka_na_przed(tmp_path):
    korzen = _zrodlo(tmp_path)
    zestaw = str(tmp_path / "z.jsonl")
    _zapisz_zestaw(zestaw, [
        {"id_zmiany": "z1", "tabela": "karty", "klucz": 1, "pole": "nip",
         "przed": "1112223344", "po": "9998887766", "autor": "test"},
        {"id_zmiany": "z2", "tabela": "karty", "klucz": 2, "pole": "nip",
         "przed": "zły", "po": "111", "autor": "test"},
    ])
    _, raport = zastosuj_zestaw(korzen, zestaw, "operator", "korekta NIP")
    assert raport["naniesione"] == 1
    assert raport["odrzucone"][0]["powod"] == "stan inny niz wartosc przed"
    cel = str(tmp_path / "b.db")
    zbuduj_baze(korzen, cel)
    b = sqlite3.connect(cel)
    assert b.execute("SELECT nip FROM karty WHERE id=1").fetchone()[0] == "9998887766"


def test_zmiana_komorki_i_osoby_po_id(tmp_path):
    korzen = _zrodlo(tmp_path)
    zestaw = str(tmp_path / "z.jsonl")
    _zapisz_zestaw(zestaw, [
        {"id_zmiany": "k1", "tabela": "komorki", "klucz": 1, "pole": "telefon",
         "przed": "", "po": "+48 22 500 60 70", "autor": "test"},
        {"id_zmiany": "o1", "tabela": "osoby", "klucz": 1, "pole": "email",
         "przed": "", "po": "prezes@sad.pl", "autor": "test"},
    ])
    _, raport = zastosuj_zestaw(korzen, zestaw, "operator", "kontakt wydziału")
    assert raport["naniesione"] == 2
    cel = str(tmp_path / "b.db")
    zbuduj_baze(korzen, cel)
    b = sqlite3.connect(cel)
    assert b.execute("SELECT telefon FROM komorki WHERE id=1").fetchone()[0] == "+48 22 500 60 70"
    assert b.execute("SELECT email FROM osoby WHERE id=1").fetchone()[0] == "prezes@sad.pl"


def test_zmiana_warstwy_zastanej_po_kluczu(tmp_path):
    korzen = _zrodlo(tmp_path)
    zestaw = str(tmp_path / "z.jsonl")
    # Pole spoza ujednolicanych (kod_pocztowy) — zmiana przetrwa budowę.
    _zapisz_zestaw(zestaw, [
        {"id_zmiany": "u1", "tabela": "urzedy", "klucz": "100001", "pole": "kod_pocztowy",
         "przed": "00-001", "po": "00-999", "autor": "test"},
    ])
    _, raport = zastosuj_zestaw(korzen, zestaw, "operator", "adres izby")
    assert raport["naniesione"] == 1
    cel = str(tmp_path / "b.db")
    zbuduj_baze(korzen, cel)
    b = sqlite3.connect(cel)
    assert b.execute("SELECT kod_pocztowy FROM urzedy WHERE id='100001'").fetchone()[0] == "00-999"


def test_zmiana_telefonu_karty_widoczna_w_urzedy(tmp_path):
    # 8772 i 8773 podają te same dane: zmiana telefonu karty przez zestaw musi
    # być widoczna w warstwie zastanej (`urzedy`) po zbuduj_baze (pkt 90).
    korzen = _zrodlo(tmp_path)
    from test_round_trip import TELEFON_KARTY  # noqa: PLC0415
    zestaw = str(tmp_path / "z.jsonl")
    _zapisz_zestaw(zestaw, [
        {"id_zmiany": "t1", "tabela": "karty", "klucz": 1, "pole": "telefon",
         "przed": TELEFON_KARTY, "po": "+48 22 999 88 77", "autor": "test"},
    ])
    _, raport = zastosuj_zestaw(korzen, zestaw, "operator", "korekta telefonu")
    assert raport["naniesione"] == 1
    cel = str(tmp_path / "b.db")
    zbuduj_baze(korzen, cel)
    b = sqlite3.connect(cel)
    assert b.execute("SELECT telefon FROM karty WHERE id=1").fetchone()[0] == "+48 22 999 88 77"
    assert b.execute("SELECT telefon FROM urzedy WHERE id='100001'").fetchone()[0] == "+48 22 999 88 77"


def test_pole_spoza_kolumn_odrzucone(tmp_path):
    korzen = _zrodlo(tmp_path)
    zestaw = str(tmp_path / "z.jsonl")
    _zapisz_zestaw(zestaw, [
        {"id_zmiany": "x1", "tabela": "karty", "klucz": 1, "pole": "telefonn",
         "przed": "", "po": "+48 22 111 11 11", "autor": "test"},
    ])
    _, raport = zastosuj_zestaw(korzen, zestaw, "operator", "literówka pola")
    assert raport["naniesione"] == 0
    assert raport["odrzucone"][0]["powod"] == "pole spoza kolumn tabeli"


def test_zapis_atomowy_nie_zostawia_plikow(tmp_path):
    korzen = _zrodlo(tmp_path)
    zestaw = str(tmp_path / "z.jsonl")
    _zapisz_zestaw(zestaw, [
        {"id_zmiany": "z1", "tabela": "karty", "klucz": 1, "pole": "nip",
         "przed": "1112223344", "po": "9998887766", "autor": "test"},
    ])
    zastosuj_zestaw(korzen, zestaw, "operator", "korekta")
    resztki = []
    for _kat, _dirs, pliki in os.walk(korzen):
        resztki += [p for p in pliki if p.startswith(".") and p.endswith(".tmp")]
    assert resztki == []


def test_zatwierdzenie_w_git(tmp_path):
    korzen = _zrodlo(tmp_path)
    subprocess.run(["git", "-C", korzen, "init", "-q"], check=True)
    subprocess.run(["git", "-C", korzen, "config", "user.email", "t@t.pl"], check=True)
    subprocess.run(["git", "-C", korzen, "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "-C", korzen, "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", korzen, "commit", "-qm", "start"], check=True, capture_output=True)
    zestaw = str(tmp_path / "z.jsonl")
    _zapisz_zestaw(zestaw, [
        {"id_zmiany": "z1", "tabela": "karty", "klucz": 1, "pole": "nip",
         "przed": "1112223344", "po": "9998887766", "autor": "test"},
    ])
    rewizja, raport = zastosuj_zestaw(korzen, zestaw, "operator", "korekta NIP")
    assert raport["naniesione"] == 1
    glowa = subprocess.run(
        ["git", "-C", korzen, "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert rewizja == glowa
    opis = subprocess.run(
        ["git", "-C", korzen, "log", "-1", "--pretty=%B"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert "operator" in opis and "korekta NIP" in opis
