"""Testy zastosowania zestawu zmian w źródle prawdy."""

import json
import os
import sys

KATALOG_KODU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KATALOG_KODU)
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "scalanie"))
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "szukaj"))

from test_round_trip import _syntetyczna_baza  # noqa: E402
from wczytaj import wczytaj  # noqa: E402
from wypis_zrodla import wypisz  # noqa: E402
from zestaw import zastosuj_zestaw  # noqa: E402


def _zrodlo(tmp_path):
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    return korzen


def test_zestaw_nanosi_i_bramkuje(tmp_path):
    korzen = _zrodlo(tmp_path)
    zestaw = str(tmp_path / "zestaw.jsonl")
    with open(zestaw, "w", encoding="utf-8") as plik:
        # Poprawny (przed zgadza się ze stanem).
        plik.write(json.dumps({"id_zmiany": "z1", "tabela": "karty", "klucz": 1,
                               "pole": "nip", "przed": "1112223344", "po": "9998887766",
                               "zrodlo_domena": "bip.testowo.pl", "dowod": "BIP",
                               "autor": "test"}, ensure_ascii=False) + "\n")
        # Odrzucony (przed nie zgadza się).
        plik.write(json.dumps({"id_zmiany": "z2", "tabela": "karty", "klucz": 2,
                               "pole": "nip", "przed": "000", "po": "111",
                               "autor": "test"}, ensure_ascii=False) + "\n")
    rewizja, raport = zastosuj_zestaw(korzen, zestaw, "operator", "korekta NIP")
    assert rewizja.startswith("r")
    assert raport["naniesione"] == 1
    assert len(raport["odrzucone"]) == 1
    karty = {k["id"]: k for k in wczytaj(korzen, "karty")}
    assert karty[1]["nip"] == "9998887766"
    assert karty[2]["nip"] == "5556667788"  # niezmieniona


def test_zestaw_zapisuje_rewizje(tmp_path):
    korzen = _zrodlo(tmp_path)
    zestaw = str(tmp_path / "zestaw.jsonl")
    with open(zestaw, "w", encoding="utf-8") as plik:
        plik.write(json.dumps({"id_zmiany": "z1", "tabela": "karty", "klucz": 1,
                               "pole": "telefon", "przed": "", "po": "+48 22 111 22 33",
                               "autor": "test"}, ensure_ascii=False) + "\n")
    rewizja, _ = zastosuj_zestaw(korzen, zestaw, "operator", "telefon")
    dziennik = os.path.join(korzen, "rewizje.jsonl")
    assert os.path.exists(dziennik)
    with open(dziennik, encoding="utf-8") as plik:
        wpis = json.loads(plik.readline())
    assert wpis["rewizja"] == rewizja
    assert wpis["zatwierdzajacy"] == "operator"
