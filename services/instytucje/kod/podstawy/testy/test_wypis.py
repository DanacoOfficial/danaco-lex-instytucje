"""Wypis organów z treści aktu — na składzie takim, jaki wychodzi z PDF-u."""

from kod.podstawy import eli
from kod.podstawy import wypis
from kod.podstawy.testy.przybory_podstaw import AKT_PROKURATURY, AKT_SADY, AKT_SKARBOWE


def test_pagina_i_przeniesienie_nie_psuja_nazwy():
    tekst = eli.ujednolic(AKT_SADY)
    assert "Dziennik Ustaw" not in tekst.split("DZIENNIK USTAW")[1]
    assert "Sąd Rejonowy Warszawa-Śródmieście w Warszawie" in tekst


def test_dywiz_po_malej_literze_znika_jako_przeniesienie():
    assert eli.ujednolic("rejo-\nnowy") == "rejonowy"


def test_sady_wedle_paragrafow():
    wynik = wypis.sady_powszechne(eli.ujednolic(AKT_SADY))
    assert wynik["Sąd Apelacyjny w Białymstoku"] == "§ 1"
    assert wynik["Sąd Okręgowy w Białymstoku"] == "§ 2"
    assert wynik["Sąd Rejonowy w Białymstoku"] == "§ 3"
    # Odnośnik „2)" doklejony do litery „b)" nie może gubić pozycji wykazu.
    assert wynik["Sąd Rejonowy Warszawa-Śródmieście w Warszawie"] == "§ 3"


def test_data_wejscia_w_zycie_z_przepisu_koncowego():
    assert wypis.wejscie_w_zycie(eli.ujednolic(AKT_SADY)) == "2019-01-01"


def test_przytoczony_przepis_nowelizacji_nie_jest_data_aktu():
    tekst = eli.ujednolic(
        "„§ 2. Rozporządzenie wchodzi w życie z dniem 1 sierpnia 2025 r.”; "
        "§ 4. Rozporządzenie wchodzi w życie z dniem 1 stycznia 2019 r."
    )
    assert wypis.wejscie_w_zycie(tekst) == "2019-01-01"


def test_prokuratury_w_mianowniku():
    wynik = wypis.prokuratury(eli.ujednolic(AKT_PROKURATURY))
    assert wynik["Prokuratura Regionalna we Wrocławiu"] == "§ 2"
    assert wynik["Prokuratura Okręgowa we Wrocławiu"] == "§ 3"
    # Nazwa własna zawiera „dla", na którym kończy się opis pozycji wykazu.
    assert wynik["Prokuratura Rejonowa dla Wrocławia-Fabryczna we Wrocławiu"] == "§ 4"


def test_urzedy_skarbowe_z_numerem_pozycji():
    wynik = wypis.urzedy_skarbowe(eli.ujednolic(AKT_SKARBOWE))
    assert wynik["Urząd Skarbowy w Końskich"] == "załącznik nr 2 lp. 301"
    assert wynik["Drugi Urząd Skarbowy w Kielcach"] == "załącznik nr 2 lp. 300"


def test_zmiana_pozycji_wykazu():
    tekst = eli.ujednolic(
        "§ 1. W rozporządzeniu (Dz. U. z 2022 r. poz. 361) w załączniku nr 2 w części "
        "dotyczącej województwa warmińsko-mazurskiego lp. 319 otrzymuje brzmienie: "
        "319 Naczelnik Urzędu Skarbowego w Nowym Mieście Lubawskim powiat nowomiejski"
    )
    assert wypis.zmiana_urzedu_skarbowego(tekst) == {
        "Urząd Skarbowy w Nowym Mieście Lubawskim": "§ 1 (załącznik nr 2 lp. 319)"
    }
