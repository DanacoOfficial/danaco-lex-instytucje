"""Dowód pkt 91: baza zbudowana ze źródła prawdy == produkcja (treściowo).

Wypis produkcji → budowa ze źródła → porównanie treści tabela po tabeli.
Bez kopii produkcji (`produkcja/biezaca/instytucje.db`, K1) test się pomija —
to nie jest zielony wynik, tylko brak materiału.

Jedyna dopuszczona różnica to `przedrostki_nazw` — indeks podpowiedzi odtwarzany
regułą (pkt 22). Produkcja trzyma go nieodświeżonego, bo `zbuduj_przedrostki`
nie był wpięty w potok; budowa ze źródła daje wartość wedle bieżącej reguły.
"""

import os
import sqlite3
import sys

import pytest

KATALOG_KODU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KATALOG_KODU)

from buduj import zbuduj_baze  # noqa: E402
from odcisk import odcisk_tabeli  # noqa: E402
from wypis_zrodla import wypisz  # noqa: E402

KORZEN_PROJEKTU = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
KOPIA_PRODUKCJI = os.path.join(KORZEN_PROJEKTU, "produkcja", "biezaca", "instytucje.db")
ODTWARZANY_INDEKS = {"przedrostki_nazw"}


@pytest.fixture(scope="module")
def zbudowana(tmp_path_factory):
    if not os.path.exists(KOPIA_PRODUKCJI):
        pytest.skip("brak kopii produkcji (K1) — test pominięty, nie zielony")
    katalog = tmp_path_factory.mktemp("rownosc")
    korzen = str(katalog / "zrodlo-prawdy")
    wypisz(KOPIA_PRODUKCJI, korzen)
    cel = str(katalog / "zbudowana.db")
    zbuduj_baze(korzen, cel)
    return cel


def _tabele(baza):
    return sorted(
        n for (n,) in baza.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    )


def test_ten_sam_zbior_tabel(zbudowana):
    p = sqlite3.connect(KOPIA_PRODUKCJI)
    z = sqlite3.connect(zbudowana)
    assert _tabele(p) == _tabele(z)


def test_tresc_tabel_zgodna(zbudowana):
    p = sqlite3.connect(KOPIA_PRODUKCJI)
    z = sqlite3.connect(zbudowana)
    rozne = [t for t in _tabele(p) if odcisk_tabeli(p, t) != odcisk_tabeli(z, t)]
    assert set(rozne) <= ODTWARZANY_INDEKS, "różnice poza indeksem podpowiedzi: %s" % rozne


def test_karty_i_dzieci_zgodne_co_do_bajtu(zbudowana):
    p = sqlite3.connect(KOPIA_PRODUKCJI)
    z = sqlite3.connect(zbudowana)
    for t in ("karty", "komorki", "osoby", "wlasciwosc", "rachunki",
              "powiazania", "podstawy_prawne", "karty_katalog", "katalog"):
        assert odcisk_tabeli(p, t) == odcisk_tabeli(z, t), t


def test_warstwa_zastana_zgodna(zbudowana):
    p = sqlite3.connect(KOPIA_PRODUKCJI)
    z = sqlite3.connect(zbudowana)
    for t in ("urzedy", "jednostki", "wydzialy", "osoby_funkcyjne",
              "wlasciwosc_miejscowa", "adwokaci", "radcowie_prawni"):
        assert odcisk_tabeli(p, t) == odcisk_tabeli(z, t), t


def test_indeks_wyszukiwarki_odtworzony_zgodnie(zbudowana):
    p = sqlite3.connect(KOPIA_PRODUKCJI)
    z = sqlite3.connect(zbudowana)
    for t in ("slowa", "slowa_pelne", "karty_szukaj"):
        assert odcisk_tabeli(p, t) == odcisk_tabeli(z, t), t


def test_przedrostki_odtworzone_biezaca_regula(zbudowana):
    z = sqlite3.connect(zbudowana)
    liczba = z.execute("SELECT COUNT(*) FROM przedrostki_nazw").fetchone()[0]
    assert liczba > 0
