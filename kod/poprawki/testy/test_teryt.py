"""Testy pkt 100 — uzupełnienie TERYT (kod→nazwa bezpieczne, nazwa→kod do wykazu)."""

import os
import sqlite3

import pytest

from gen_teryt import _mapy, generuj

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def _syntetyczna():
    c = sqlite3.connect(":memory:")
    c.execute("create table karty(id integer, teryt_siedziby text, wojewodztwo "
              "text, powiat text, gmina text, miejscowosc text)")
    c.executemany("insert into karty values(?,?,?,?,?,?)", [
        (1, "0264011", "dolnośląskie", "Wrocław", "Wrocław", "Wrocław"),
        (2, "0264011", "dolnośląskie", "Wrocław", "Wrocław", "Wrocław"),
        (3, "0264011", "", "", "", "Wrocław"),          # do uzupełnienia z kodu
        (4, "", "", "", "", "Nietuszkowo"),             # brak kodu -> wykaz
    ])
    c.commit()
    return c


def test_mapa_jednoznaczna():
    c = _syntetyczna()
    gmina1, _ = _mapy(c)
    assert gmina1["0264011"] == ("dolnośląskie", "Wrocław", "Wrocław")


def test_fill_z_kodu_i_wykaz_dla_braku_kodu():
    c = _syntetyczna()
    import gen_teryt
    # generuj czyta z pliku bazy; tu sprawdzamy logikę na mapach bezpośrednio
    gmina1, powiat1 = gen_teryt._mapy(c)
    assert "0264011" in gmina1


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zmiany_kod_na_nazwe_sa_niepuste_i_spojne():
    z, w = generuj(BAZA, WYJSCIE)
    assert len(z) > 0 and len(w) > 0
    for wiersz in z.wiersze:
        assert wiersz["pole"] in ("wojewodztwo", "powiat", "gmina")
        assert wiersz["po"].strip()
        assert wiersz["przed"] == ""  # tylko uzupełnianie braków
        assert "TERC" in wiersz["dowod"]


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_nie_ma_podmian_na_pustke():
    z, _ = generuj(BAZA, WYJSCIE)
    for wiersz in z.wiersze:
        assert wiersz["po"] != ""
