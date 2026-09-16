"""Zasięg roli „właściwa dla siedziby" po rozszerzeniu wykazu rodzajów.

Rola prowadziła dotąd do sześciu rodzajów, bo wykaz `RODZAJE_WLASCIWE` był
zamknięty. Karta gminy milczała o sądzie okręgowym i prokuraturze okręgowej,
choć baza znała ich obszar właściwości co do gminy. Test pilnuje, żeby wykaz
znów się nie zamknął — i żeby nie otworzył się na rodzaje, o których
właściwości baza nic nie wie.
"""

import os
import sqlite3
import sys

import pytest

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(KORZEN, "kod", "scalanie"))

import scal_bazy  # noqa: E402

KARTY = (
    (1, "Urząd Gminy Bolesławiec", "Urzędy gmin", "0201022"),
    (2, "Sąd Rejonowy w Bolesławcu", "Sądy rejonowe", "0201011"),
    (3, "Sąd Okręgowy w Jeleniej Górze", "Sądy okręgowe", "0261011"),
    (4, "Prokuratura Okręgowa w Jeleniej Górze", "Prokuratury okręgowe", "0261011"),
    (5, "Powiatowy Urząd Pracy w Bolesławcu", "Powiatowe Urzędy Pracy", "0201022"),
    (6, "Komornik Sądowy przy Sądzie Rejonowym w Bolesławcu", "Komornicy sądowi", "0201022"),
)

# Sąd okręgowy i prokuratura okręgowa mają obszar gminny tak samo jak sąd
# rejonowy — tym właśnie różnią się od urzędu pracy, którego baza nie zna.
OBSZARY = (
    (1, "Bolesławiec", "gmina", "0201022"),
    (2, "Bolesławiec", "gmina", "0201022"),
    (3, "Bolesławiec", "gmina", "0201022"),
    (4, "Bolesławiec", "gmina", "0201022"),
)


@pytest.fixture
def baza(tmp_path):
    sciezka = tmp_path / "scalona.db"
    polaczenie = sqlite3.connect(sciezka)
    polaczenie.executescript(scal_bazy.SCHEMAT)
    for ident, nazwa, rodzaj, teryt in KARTY:
        polaczenie.execute(
            "INSERT INTO karty(id, nazwa, rodzaj, gmina, teryt_siedziby)"
            " VALUES (?,?,?,'Bolesławiec',?)",
            (ident, nazwa, rodzaj, teryt),
        )
    polaczenie.executemany("INSERT INTO wlasciwosc VALUES (?,?,?,?,'')", OBSZARY)
    polaczenie.commit()
    return polaczenie


def test_wykaz_rodzajow_bierze_sie_z_bazy(baza):
    """Rodzaj z obszarem gminnym wchodzi do wykazu, rodzaj bez obszaru — nie."""
    wykaz = scal_bazy.rodzaje_wlasciwe(baza)
    assert "Sądy okręgowe" in wykaz
    assert "Prokuratury okręgowe" in wykaz
    assert "Powiatowe Urzędy Pracy" not in wykaz
    # Porządek zostaje: sąd rejonowy przed sądem okręgowym, który doszedł.
    assert wykaz["Sądy rejonowe"] < wykaz["Sądy okręgowe"]


def test_rola_dla_siedziby_siega_sadu_okregowego(baza):
    """Karta komornika ma prowadzić i do sądu rejonowego, i do okręgowego."""
    scal_bazy.zwiaz_obszary(baza)
    cele = {
        w[0]
        for w in baza.execute(
            "SELECT cel_nazwa FROM powiazania WHERE instytucja_id = 6"
            " AND rola = 'właściwa dla siedziby'"
        )
    }
    assert "Sąd Rejonowy w Bolesławcu" in cele
    assert "Sąd Okręgowy w Jeleniej Górze" in cele
    assert "Prokuratura Okręgowa w Jeleniej Górze" in cele
    assert "Powiatowy Urząd Pracy w Bolesławcu" not in cele
