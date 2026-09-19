"""Testy pkt 13 — pole zakres właściwości (tablica, urwane zdania, puste)."""

import json
import os
import re

import pytest

from kod.poprawki.gen_zakres import _TABLICA, _przytnij, generuj

# Nagłówek kolejnego punktu, paragraf, przypis, adres Dz. U. albo zakończenie
# dwukropkiem — brzmienie zakresu jednego sądu nie może zawierać tych fragmentów.
_OBCE_W_PO = re.compile(r"[;,] ?[0-9]+[a-z]?\) |§ ?[0-9]|Dz\. U\.|:$")
_URL = "https://api.sejm.gov.pl/eli/acts/DU/2026/492/text.pdf"

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_rozdziela_zdanie_i_tablice():
    m = _TABLICA.match('oraz rozpoznający sprawy ["cywilne", "karne"]')
    assert m.group(1).strip() == "oraz rozpoznający sprawy"
    assert json.loads(m.group(2)) == ["cywilne", "karne"]


def test_przytnij_usuwa_doklejone_fragmenty():
    baza = ("Sąd Rejonowy w Sokółce – dla gmin: Sokółka oraz do rozpoznawania "
            "spraw z zakresu prawa: cywilnego, karnego, a także do prowadzenia "
            "ksiąg wieczystych")
    # nagłówek kolejnego okręgu
    assert _przytnij(baza + "; 2) w obszarze właściwości Sądu Okręgowego w "
                     "Bielsku-Białej:") == baza
    # paragraf i ogon obwieszczenia
    assert _przytnij(baza + ". § 3a. Ilekroć w § 3 jest mowa…") == baza
    # przypis nowelizacji
    assert _przytnij(baza + ", 2) W brzmieniu ustalonym przez § 1 "
                     "rozporządzenia…") == baza
    # ogon „, x) (uchylona)" kolejnej pozycji
    assert _przytnij(baza + ", d) (uchylona)") == baza
    # brzmienie już czyste zostaje bez zmian
    assert _przytnij(baza) == baza


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_klucz_jednoznaczny_i_kategorie():
    z, _ = generuj(BAZA, WYJSCIE)
    kategorie = [x for x in z.wiersze if x["pole"] == "zakres_kategorie"]
    zakres = [x for x in z.wiersze if x["pole"] == "zakres"]
    assert len(kategorie) == len(zakres) > 0
    for x in z.wiersze:
        klucz = json.loads(x["klucz"])  # klucz to JSON wskazujący wiersz
        assert {"instytucja_id", "rodzaj_obszaru", "obszar"} <= set(klucz)
    for x in zakres:
        assert "[" not in x["po"] and x["po"].strip()


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_urwane_zdania_uzupelnione_z_tj_2026():
    # 377 urwanych zdań uzupełnionych pełnym brzmieniem z t.j. Dz.U. 2026 poz. 492:
    # pole zakres nie zaczyna się już od „oraz", dowód niesie adres i cytat
    z, _ = generuj(BAZA, WYJSCIE)
    zakres = [x for x in z.wiersze if x["pole"] == "zakres"]
    assert zakres
    assert not any(x["po"].lower().startswith("oraz") for x in zakres)
    assert all("2026 poz. 492" in x["dowod"] for x in zakres)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zakres_konczy_sie_na_brzmieniu_sadu_z_url():
    # brzmienie „po" bez nagłówków kolejnych punktów, paragrafów, przypisów ani
    # zakończenia dwukropkiem; dowód niesie adres ELI text.pdf i cytat (zarzut 2)
    z, _ = generuj(BAZA, WYJSCIE)
    zakres = [x for x in z.wiersze if x["pole"] == "zakres"]
    assert len(zakres) == 377
    assert not any(_OBCE_W_PO.search(x["po"]) for x in zakres)
    assert all(_URL in x["dowod"] for x in zakres)
    assert all(("cytat" in x["dowod"]) for x in zakres)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_2608_pustych_opisane_bez_falszywego_zera():
    _, w = generuj(BAZA, WYJSCIE)
    puste = [x for x in w.wiersze if "2608" in x["uwagi"] or "terytorialne" in x["uwagi"]]
    assert puste, "brak opisu 2608 pustych zakresów w wykazie"
    assert any("terytorialne" in x["klucz"] for x in puste)
