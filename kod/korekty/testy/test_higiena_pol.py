"""Testy higieny pól: poczta, witryna, adres, zwijanie białych znaków."""

from kod.korekty import higiena_pol as k


def test_zwin_scala_biale_znaki_do_jednej_spacji():
    assert k._zwin("ul.  Rynek\n 1") == "ul. Rynek 1"
    assert k._zwin("") == ""


def test_poczta_rozdziela_kilka_adresow_i_scala_zlamany():
    # Dwa adresy rozdzielone spacją (po dwóch małpach) → separator „; ".
    assert k._poczta_uporzadkowana("a@x.pl b@y.pl") == "a@x.pl; b@y.pl"
    # Jedna małpa ze złamaniem wiersza w środku → jeden adres, spacja znika.
    assert k._poczta_uporzadkowana("do@mops.krakow.\npl") == "do@mops.krakow.pl"
    # Kropka na końcu to znak przestankowy, nie część domeny.
    assert k._poczta_uporzadkowana("biuro@gmina.pl.") == "biuro@gmina.pl"


def test_witryna_dostawia_schemat():
    assert k._witryna_ze_schematem("www.gmina.pl") == "https://www.gmina.pl"
    assert k._witryna_ze_schematem("https://gmina.pl") == "https://gmina.pl"
    assert k._witryna_ze_schematem("") == ""


def test_adres_bez_daty_zamienia_date_na_numer():
    assert k._adres_bez_daty("Plac Krasińskich 2.04.2006") == "Plac Krasińskich 2/4/6"
