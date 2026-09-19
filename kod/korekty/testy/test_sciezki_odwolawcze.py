"""Testy ścieżek odwoławczych.

Sprawdzają to, czego niepoprawność kosztuje użytkownika termin: czy wskazany
organ jest imienny i właściwy dla obszaru karty, czy każdy wiersz niesie
podstawę prawną i oznaczenie pewności, i czy brak danych terytorialnych kończy
się zapisem „nieustalona", a nie podstawieniem organu na oko.
"""

from kod.korekty import sciezki_odwolawcze as modul


def wiersze(baza, instytucja):
    return baza.execute(
        "SELECT wariant, krok, tryb, organ_id, organ_nazwa, podstawa_prawna, pewnosc"
        " FROM sciezki_odwolawcze WHERE instytucja_id = ? ORDER BY wariant, krok",
        (instytucja,),
    ).fetchall()


def test_kolegium_wskazane_imiennie(baza):
    modul.zastosuj(baza)
    pierwszy = wiersze(baza, 1)[0]
    assert pierwszy[2] == "odwolanie_kpa"
    assert pierwszy[3] == 10
    assert pierwszy[4] == "Samorządowe Kolegium Odwoławcze w Krakowie"


def test_droga_sadowoadministracyjna_domykana(baza):
    modul.zastosuj(baza)
    sciezka = [w for w in wiersze(baza, 1) if w[0] == 1]
    assert [w[2] for w in sciezka] == ["odwolanie_kpa", "skarga_wsa", "skarga_kasacyjna_nsa"]
    assert sciezka[1][4] == "Wojewódzki Sąd Administracyjny w Krakowie"
    assert sciezka[2][4] == "Naczelny Sąd Administracyjny"


def test_urzad_skarbowy_do_izby(baza):
    modul.zastosuj(baza)
    pierwszy = wiersze(baza, 3)[0]
    assert pierwszy[4] == "Izba Administracji Skarbowej w Krakowie"
    assert pierwszy[5] == "art. 13 § 1 pkt 2 lit. a Ordynacji podatkowej"
    assert pierwszy[6] == modul.PEWNOSC_PRZEPIS


def test_nadzor_budowlany_do_inspektora_wojewodzkiego(baza):
    modul.zastosuj(baza)
    pierwszy = wiersze(baza, 4)[0]
    assert pierwszy[4] == "Wojewódzki Inspektorat Nadzoru Budowlanego w Krakowie"
    assert pierwszy[5] == "art. 83 ust. 2 Prawa budowlanego"


def test_stan_cywilny_do_wojewody(baza):
    modul.zastosuj(baza)
    pierwszy = wiersze(baza, 5)[0]
    assert pierwszy[4] == "Małopolski Urząd Wojewódzki w Krakowie"
    assert pierwszy[5] == "art. 11 ust. 2 ustawy — Prawo o aktach stanu cywilnego"


def test_karta_bez_teryt_zostaje_nieustalona(baza):
    modul.zastosuj(baza)
    puste = wiersze(baza, 6)
    assert len(puste) == 1
    assert puste[0][3] is None
    assert puste[0][6] == modul.PEWNOSC_BRAK


def test_sad_rejonowy_ma_wariant_cywilny_i_karny(baza):
    modul.zastosuj(baza)
    sciezka = wiersze(baza, 20)
    assert {w[2] for w in sciezka} == {
        "apelacja_cywilna", "skarga_kasacyjna_sn", "apelacja_karna", "kasacja_sn"
    }
    assert {w[6] for w in sciezka} == {modul.PEWNOSC_ZALEZNA}
    apelacje = [w for w in sciezka if w[1] == 1]
    assert all(w[3] == 21 for w in apelacje)


def test_kazdy_wiersz_ma_podstawe_i_pewnosc(baza):
    modul.zastosuj(baza)
    for tryb, podstawa, pewnosc in baza.execute(
        "SELECT tryb, podstawa_prawna, pewnosc FROM sciezki_odwolawcze"
    ):
        assert pewnosc in modul.PEWNOSCI
        assert podstawa and (podstawa != "—" or pewnosc == modul.PEWNOSC_BRAK)
        assert baza.execute(
            "SELECT 1 FROM terminy_zaskarzenia WHERE tryb = ?", (tryb,)
        ).fetchone()


def test_kazdy_termin_ma_podstawe(baza):
    modul.zastosuj(baza)
    for tryb, podstawa in baza.execute(
        "SELECT tryb, podstawa_prawna FROM terminy_zaskarzenia WHERE tryb <> 'brak'"
    ):
        assert podstawa.startswith("art. "), tryb


def test_ponowne_naniesienie_nie_mnozy_wierszy(baza):
    modul.zastosuj(baza)
    przed = baza.execute("SELECT COUNT(*) FROM sciezki_odwolawcze").fetchone()[0]
    modul.zastosuj(baza)
    assert baza.execute("SELECT COUNT(*) FROM sciezki_odwolawcze").fetchone()[0] == przed


def test_sprawdz_nie_zglasza_zastrzezen(baza):
    modul.zastosuj(baza)
    assert modul.sprawdz(baza) == []
