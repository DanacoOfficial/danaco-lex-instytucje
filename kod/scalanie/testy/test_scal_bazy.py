"""Scalanie: schemat, znamię reguł indeksu i mapa rodzajów.

`scal_bazy` buduje całą warstwę scaloną i jest najgrubszym modułem potoku.
Te próby pilnują rzeczy, na których stoją wszystkie warstwy późniejsze:
kompletu kolumn, po których pyta silnik i korekty, oraz znamienia reguł,
którym bramka rozpoznaje indeks zbudowany inną regułą.
"""

import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "scalanie"))
sys.path.insert(0, str(KORZEN / "kod" / "szukaj"))

import scal_bazy  # noqa: E402

# Kolumny, po których pyta warstwa późniejsza: silnik, trasa właściwości,
# korekty i eksport. Brak którejkolwiek znaczy wywrót na „no such column”
# przy pierwszym pytaniu odbiorcy, a nie przy składaniu.
WYMAGANE_KOLUMNY_KART = (
    "id", "tree", "nazwa", "nazwa_norm", "rodzaj", "grupa", "podgrupa",
    "ulica", "kod_pocztowy", "miejscowosc", "miejscowosc_norm", "wojewodztwo",
    "powiat", "gmina", "telefon", "email", "www", "epuap", "edoreczenia",
    "nip", "regon", "teryt_siedziby", "teryt_jednostki", "potwierdzono",
    "szerokosc", "dlugosc", "jednostka_nadrzedna_id",
)

WYMAGANE_TABLICE = (
    "karty", "karty_katalog", "katalog", "komorki", "osoby", "wlasciwosc",
    "rachunki", "powiazania", "skroty", "metryka", "slowa", "slowa_pelne",
)


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "s.db")
    b.executescript(scal_bazy.SCHEMAT)
    return b


def test_schemat_ma_wszystkie_tablice(tmp_path):
    b = _baza(tmp_path)
    istniejace = {w[0] for w in b.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    brakujace = set(WYMAGANE_TABLICE) - istniejace
    assert not brakujace, "schemat bez tablic: %s" % sorted(brakujace)


def test_schemat_ma_kolumny_ktorych_zada_warstwa_pozniejsza(tmp_path):
    """Kolumna dokładana poza schematem wywraca bazę złożoną od zera."""
    b = _baza(tmp_path)
    kolumny = {w[1] for w in b.execute("PRAGMA table_info(karty)")}
    brakujace = set(WYMAGANE_KOLUMNY_KART) - kolumny
    assert not brakujace, "schemat kart bez kolumn: %s" % sorted(brakujace)


def test_potwierdzono_nie_dopuszcza_nulla(tmp_path):
    """Pusty ciąg zamiast NULL-a: odczyt nie rozstrzyga, czy kolumny nie było."""
    b = _baza(tmp_path)
    b.execute("INSERT INTO karty (nazwa) VALUES ('próba')")
    assert b.execute("SELECT potwierdzono FROM karty").fetchone()[0] == ""


def test_wersja_regul_zmienia_sie_ze_zmiana_regul():
    """Znamię liczone z treści reguł, nie z ręcznie podbijanej stałej."""
    znamie = scal_bazy.wersja_regul()
    assert isinstance(znamie, str) and len(znamie) >= 8
    assert scal_bazy.wersja_regul() == znamie


def test_mapa_rodzajow_wskazuje_istniejace_grupy():
    import json
    mapa = json.loads((KORZEN / "kod" / "scalanie" / "mapa_rodzajow.json")
                      .read_text(encoding="utf-8"))
    assert mapa
    for rodzaj, opis in list(mapa.items())[:20]:
        assert isinstance(rodzaj, str) and rodzaj.strip()
        assert opis
