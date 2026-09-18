"""Obszar własny: samorząd, administracja zespolona i ci, którym się nie należy.

Rozróżnienie podstawy jest tu całą treścią modułu. Komenda powiatowa Policji
działa na obszarze powiatu, ale nie jest jednostką samorządu — opisanie jej
właściwości jako zadania własnego samorządu jest nieprawdą, a to baza prawa.
Komisariat obejmuje część powiatu i obszaru nie dostaje wcale.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import wlasciwosc_wlasnego_obszaru as ww  # noqa: E402


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "w.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " gmina TEXT DEFAULT '', powiat TEXT DEFAULT '',"
        " teryt_jednostki TEXT DEFAULT '', teryt_siedziby TEXT DEFAULT '');"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, obszar TEXT,"
        " rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT);")
    b.executemany(
        "INSERT INTO karty (id, nazwa, rodzaj, gmina, powiat, teryt_siedziby)"
        " VALUES (?,?,?,?,?,?)",
        [(1, "Gminny Ośrodek Pomocy Społecznej w Ruji", "Ośrodki pomocy społecznej",
          "Ruja", "legnicki", "0210052"),
         (2, "Powiatowy Urząd Pracy w Legnicy", "Powiatowe Urzędy Pracy",
          "", "legnicki", "0210011"),
         (3, "Komenda Powiatowa Policji w Legnicy",
          "Jednostki Policji — komendy powiatowe i komisariaty", "", "legnicki",
          "0210011"),
         (4, "Komisariat Policji w Chojnowie",
          "Jednostki Policji — komendy powiatowe i komisariaty", "", "legnicki",
          "0210034"),
         (5, "Powiatowy Zespół do Spraw Orzekania o Niepełnosprawności w Legnicy",
          "Powiatowe zespoły do spraw orzekania o stopniu niepełnosprawności",
          "", "legnicki", "0210011"),
         (6, "Komenda Wojewódzka Policji we Wrocławiu",
          "Jednostki Policji — komendy powiatowe i komisariaty", "", "wrocławski",
          "0264011")])
    b.commit()
    return b


def _zakres(baza, ident):
    wiersz = baza.execute(
        "SELECT zakres, rodzaj_obszaru, obszar FROM wlasciwosc WHERE instytucja_id = ?",
        (ident,)).fetchone()
    return wiersz


def test_jednostka_samorzadu_dostaje_zadanie_wlasne(tmp_path):
    b = _baza(tmp_path)
    ww.zastosuj(b)
    assert _zakres(b, 1) == (ww.ZAKRES_SAMORZAD, "gmina", "Ruja")
    assert _zakres(b, 2) == (ww.ZAKRES_SAMORZAD, "powiat", "legnicki")


def test_administracja_zespolona_nie_jest_zadaniem_wlasnym(tmp_path):
    """Komenda powiatowa Policji działa w powiecie, ale nie jest samorządem."""
    b = _baza(tmp_path)
    ww.zastosuj(b)
    zakres, rodzaj_obszaru, obszar = _zakres(b, 3)
    assert zakres == ww.ZAKRES_ZESPOLONA
    assert (rodzaj_obszaru, obszar) == ("powiat", "legnicki")


def test_zadanie_zlecone_ma_wlasny_zakres(tmp_path):
    b = _baza(tmp_path)
    ww.zastosuj(b)
    assert _zakres(b, 5)[0] == ww.ZAKRES_ZLECONE


def test_komisariat_i_komenda_wojewodzka_nie_dostaja_obszaru(tmp_path):
    """Komisariat obejmuje część powiatu — cały powiat byłby nieprawdą."""
    b = _baza(tmp_path)
    ww.zastosuj(b)
    assert _zakres(b, 4) is None
    assert _zakres(b, 6) is None


def test_bledne_wpisy_pierwszej_wersji_sa_zdejmowane(tmp_path):
    b = _baza(tmp_path)
    b.executemany(
        "INSERT INTO wlasciwosc VALUES (?,?,?,?,?)",
        [(3, "legnicki", "powiat", "0210", ww.ZAKRES_SAMORZAD),
         (4, "legnicki", "powiat", "0210", ww.ZAKRES_SAMORZAD)])
    b.commit()
    liczby = ww.zastosuj(b)
    assert liczby["zdjete_bledne"] == 2
    assert _zakres(b, 3)[0] == ww.ZAKRES_ZESPOLONA
    assert _zakres(b, 4) is None
    assert ww.sprawdz(b) == []


def test_bieg_powtorzony_nic_nie_zmienia(tmp_path):
    b = _baza(tmp_path)
    ww.zastosuj(b)
    przed = b.execute("SELECT COUNT(*) FROM wlasciwosc").fetchone()[0]
    ww.zastosuj(b)
    assert b.execute("SELECT COUNT(*) FROM wlasciwosc").fetchone()[0] == przed


def test_filia_i_laboratorium_nie_dostaja_obszaru(tmp_path):
    """Filia urzędu pracy obejmuje część powiatu, ZHW nie jest organem powiatu."""
    b = _baza(tmp_path)
    b.executemany(
        "INSERT INTO karty (id, nazwa, rodzaj, powiat, teryt_siedziby)"
        " VALUES (?,?,?,?,?)",
        [(7, "Powiatowy Urząd Pracy w Wołominie Filia w Radzyminie",
          "Powiatowe Urzędy Pracy", "wołomiński", "1438011"),
         (8, "Zakład Higieny Weterynaryjnej w Toruniu Oddział Terenowy",
          "Inspektoraty weterynarii", "toruński", "0415011")])
    b.commit()
    ww.zastosuj(b)
    assert _zakres(b, 7) is None
    assert _zakres(b, 8) is None


def test_kontrola_widzi_to_samo_co_regula_wstawiania(tmp_path):
    """Wstawianie szukało członu w nazwie, kontrola tylko na jej początku —
    dlatego kontrola mówiła „brak uwag" o wpisie, którego reguła by nie dała."""
    b = _baza(tmp_path)
    b.execute("INSERT INTO karty (id, nazwa, rodzaj, powiat, teryt_siedziby)"
              " VALUES (9, 'Powiatowy Urząd Pracy w Słupsku Filia w Ustce',"
              " 'Powiatowe Urzędy Pracy', 'słupski', '2211011')")
    b.execute("INSERT INTO wlasciwosc VALUES (9, 'słupski', 'powiat', '2211', ?)",
              (ww.ZAKRES_SAMORZAD,))
    b.commit()
    assert ww.sprawdz(b), "kontrola ma widzieć wpis nadany jednostce zamiejscowej"
    ww.zastosuj(b)
    assert _zakres(b, 9) is None
    assert ww.sprawdz(b) == []


def test_usc_ma_zakres_zadania_zleconego(tmp_path):
    """Rejestracja stanu cywilnego to zadanie zlecone, nie własne gminy."""
    b = _baza(tmp_path)
    b.execute("INSERT INTO karty (id, nazwa, rodzaj, gmina, teryt_siedziby)"
              " VALUES (10, 'Urząd Stanu Cywilnego w Ruji', 'Urzędy stanu cywilnego',"
              " 'Ruja', '0210052')")
    b.commit()
    ww.zastosuj(b)
    assert _zakres(b, 10)[0] == ww.ZAKRES_ZLECONE
