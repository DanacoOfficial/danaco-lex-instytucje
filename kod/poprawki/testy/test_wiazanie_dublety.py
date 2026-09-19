"""Testy pkt 10 (przepięcie gmin) i pkt 18 (duplikaty, warianty, klucz)."""

import os

import pytest

from kod.poprawki import gen_dublety
from kod.poprawki import gen_wiazanie

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_pary10_maja_22_karty():
    pary = gen_wiazanie._pary(WYJSCIE)
    assert len(pary) == 22
    for r in pary:
        assert len(r["teryt"]) == 7 and r["teryt"].isdigit()


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pkt10_przepina_i_nadaje_teryt():
    z, _ = gen_wiazanie.generuj(BAZA, WYJSCIE)
    pola = {x["pole"] for x in z.wiersze}
    assert {"teryt_siedziby", "id_zastany"} <= pola, \
        "pkt 10 musi przepinać karty (id_zastany) i poprawiać teryt"
    for x in z.wiersze:
        assert x["po"].strip()
        assert "TERC" in x["dowod"]


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pkt18_dedup_do_tmp_nie_do_dane_roboczych(tmp_path):
    _, _, dedup = gen_dublety.generuj(BAZA)
    sciezka = gen_dublety.zapisz_dedup(dedup, str(tmp_path))
    assert str(tmp_path) in sciezka
    assert os.path.exists(sciezka)
    # nie pisze do katalogu danych roboczych
    assert not sciezka.startswith(WYJSCIE)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pkt18_rozroznia_po_kpp_id_nie_scala():
    z, _, _ = gen_dublety.generuj(BAZA)
    kpp = [x for x in z.wiersze if "kpp_id" in x["uwagi"]]
    assert kpp, "różne instytucje muszą być rozróżnione po kpp_id, nie scalone"
    for x in kpp:
        assert x["po"].startswith(x["przed"] + "|")


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pkt18_scala_warianty_bez_utraty_tresci():
    _, _, dedup = gen_dublety.generuj(BAZA)
    warianty = [d for d in dedup if "warianty" in d]
    assert any(d["tabela"] == "komorki" for d in warianty)
    assert any(d["tabela"] == "wlasciwosc" for d in warianty)
    for d in warianty:
        assert d["zachowac"] in d["warianty"]


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pkt18_klucze_niepuste():
    z, _, _ = gen_dublety.generuj(BAZA)
    for x in z.wiersze:
        assert x["pole"] == "klucz" and x["po"].strip()
