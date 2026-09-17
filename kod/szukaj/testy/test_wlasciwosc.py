"""Granice poprawności doboru organów właściwych dla miejsca.

Każdy test poniżej pilnuje jednej z nich. Błąd w tym module nie objawia się
pustym wynikiem, tylko wynikiem wiarygodnym i nieprawdziwym: wskazaniem sądu,
który dla tego adresu właściwy nie jest. Dlatego sprawdzamy nie tylko to, co
funkcja zwraca, ale i to, czym opatruje wynik — podstawą i pewnością.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import silnik  # noqa: E402
import wlasciwosc  # noqa: E402

TERYT_BOLESLAWIEC = "0201022"
TERYT_WROCLAW = "0264011"


def polacz(baza_wlasciwa):
    return silnik.polacz(str(baza_wlasciwa))


def nazwy(wykaz):
    return sorted(w["nazwa"] for w in wykaz)


def test_komplet_obejmuje_wszystkie_szczeble(baza_wlasciwa):
    """Jedno zapytanie ma dać organ gminny, powiatowy i wojewódzki naraz."""
    wynik = wlasciwosc.wlasciwe(polacz(baza_wlasciwa), TERYT_BOLESLAWIEC)
    assert wynik["obszar"]["gmina"] == "Bolesławiec"
    assert wynik["obszar"]["powiat"] == "bolesławiecki"
    assert wynik["obszar"]["wojewodztwo"] == "dolnośląskie"
    assert nazwy(wynik["organy"]["Sądy rejonowe"]) == ["Sąd Rejonowy w Bolesławcu"]
    assert nazwy(wynik["organy"]["Starostwa powiatowe"]) == ["Starostwo Powiatowe w Bolesławcu"]
    assert nazwy(wynik["organy"]["Sądy Administracyjne"]) == [
        "Wojewódzki Sąd Administracyjny we Wrocławiu"
    ]


def test_wpis_o_wlasciwosci_daje_pewnosc_wysoka(baza_wlasciwa):
    """Sąd rejonowy stoi na wpisie w `wlasciwosc`, nie na sąsiedztwie siedziby."""
    wynik = wlasciwosc.wlasciwe(polacz(baza_wlasciwa), TERYT_BOLESLAWIEC)
    sad = wynik["organy"]["Sądy rejonowe"][0]
    assert sad["podstawa"] == wlasciwosc.PODSTAWA_WLASCIWOSC
    assert sad["pewnosc"] == wlasciwosc.PEWNOSC_WYSOKA
    assert sad["uwagi"] == []


def test_organ_powiatowy_bez_wpisu_ma_pewnosc_niska(baza_wlasciwa):
    """Nadzór budowlany i urząd pracy idą z kodu siedziby — i mają to napisane."""
    wynik = wlasciwosc.wlasciwe(polacz(baza_wlasciwa), TERYT_BOLESLAWIEC)
    for rodzaj in ("Powiatowe inspektoraty nadzoru budowlanego", "Powiatowe Urzędy Pracy"):
        organ = wynik["organy"][rodzaj][0]
        assert organ["podstawa"] == wlasciwosc.PODSTAWA_TERYT
        assert organ["pewnosc"] == wlasciwosc.PEWNOSC_NISKA
        assert wlasciwosc.UWAGA_POWIAT in organ["uwagi"]


def test_rodzaj_bez_danych_wraca_pustka_z_przyczyna(baza_wlasciwa):
    """Kolegium odwoławcze jest w bazie, ale nie ma obszaru — nie zgadujemy po siedzibie."""
    wynik = wlasciwosc.wlasciwe(polacz(baza_wlasciwa), TERYT_BOLESLAWIEC)
    assert "Samorządowe kolegia odwoławcze" not in wynik["organy"]
    braki = {b["rodzaj"]: b["przyczyna"] for b in wynik["brak_danych"]}
    assert "Samorządowe kolegia odwoławcze" in braki
    assert braki["Samorządowe kolegia odwoławcze"] == wlasciwosc.PRZYCZYNA_BRAKU


def test_miasto_dzielone_miedzy_sady_jest_oznaczone(baza_wlasciwa):
    """Dwa sądy rejonowe na jedną gminę to podział wedle ulic — czytelnik ma to wiedzieć."""
    wynik = wlasciwosc.wlasciwe(polacz(baza_wlasciwa), TERYT_WROCLAW)
    sady = wynik["organy"]["Sądy rejonowe"]
    assert len(sady) == 2
    for sad in sady:
        assert wlasciwosc.UWAGA_PODZIAL in sad["uwagi"]


def test_powiazanie_doklada_organ_bez_wlasciwosci_wprost(baza_wlasciwa):
    """Urząd skarbowy dochodzi też rolą przy karcie gminy, ale wpis o właściwości wygrywa."""
    wynik = wlasciwosc.wlasciwe(polacz(baza_wlasciwa), TERYT_BOLESLAWIEC)
    urzad = wynik["organy"]["Urzędy skarbowe"][0]
    assert urzad["podstawa"] == wlasciwosc.PODSTAWA_WLASCIWOSC


def test_komornik_idzie_za_sadem_rejonowym(baza_wlasciwa):
    """Rewir komornika to obszar sądu, przy którym działa — nie powiat siedziby."""
    wynik = wlasciwosc.wlasciwe(polacz(baza_wlasciwa), TERYT_BOLESLAWIEC)
    komornik = wynik["organy"]["Komornicy sądowi"][0]
    assert komornik["podstawa"] == wlasciwosc.PODSTAWA_POWIAZANIE
    assert wlasciwosc.UWAGA_KOMORNIK in komornik["uwagi"]
    # Wrocławskiego komornika w Bolesławcu być nie może, bo sąd jest inny.
    assert wynik["organy"]["Komornicy sądowi"][0]["miejscowosc"] == "Bolesławiec"


def test_kod_teryt_o_zlej_dlugosci_jest_odrzucany(baza_wlasciwa):
    """Sześć cyfr wskazuje dwie gminy naraz — dopowiedzenie siódmej byłoby zgadnięciem."""
    polaczenie = polacz(baza_wlasciwa)
    for zly in ("020102", "02010222", "", "gmina"):
        with pytest.raises(wlasciwosc.BladWlasciwosci):
            wlasciwosc.wlasciwe(polaczenie, zly)


def test_kod_pocztowy_na_dwie_gminy_nie_rozstrzyga(baza_wlasciwa):
    """Kod rozpięty na kilka gmin kończy się wykazem, nie wyborem jednej z nich."""
    polaczenie = polacz(baza_wlasciwa)
    gminy = wlasciwosc.gminy_wedle_kodu(polaczenie, "59-700")
    assert sorted(g["teryt"] for g in gminy) == ["0201011", "0201022"]
    wynik = wlasciwosc.wlasciwe_dla_zapytania(polaczenie, kod="59-700")
    assert wynik["niejednoznaczne"] is True
    assert wynik["organy"] == {}
    assert len(wynik["gminy"]) == 2


def test_kod_pocztowy_jednej_gminy_daje_komplet(baza_wlasciwa):
    """Gdy kod wskazuje jedną gminę, odpowiedź jest pełna — wraz z użytą gminą."""
    wynik = wlasciwosc.wlasciwe_dla_zapytania(polacz(baza_wlasciwa), kod="50-046")
    assert wynik["niejednoznaczne"] is False
    assert wynik["gminy"][0]["teryt"] == TERYT_WROCLAW
    assert "Sądy rejonowe" in wynik["organy"]


def test_nazwa_gminy_rozstrzyga_albo_wykazuje_kandydatow(baza_wlasciwa):
    """Nazwa gminy prowadzi do kodu, a przy wielu gminach — do ich wykazu."""
    polaczenie = polacz(baza_wlasciwa)
    wynik = wlasciwosc.wlasciwe_dla_zapytania(polaczenie, gmina="boleslawiec")
    assert wynik["gminy"][0]["teryt"] == TERYT_BOLESLAWIEC
    assert "Sądy rejonowe" in wynik["organy"]
    with pytest.raises(wlasciwosc.BladWlasciwosci):
        wlasciwosc.wlasciwe_dla_zapytania(polaczenie, gmina="  ")


def test_brak_wskazania_konczy_sie_odmowa(baza_wlasciwa):
    """Zapytanie bez teryt, gmina i kod nie ma czego rozstrzygać."""
    with pytest.raises(wlasciwosc.BladWlasciwosci):
        wlasciwosc.wlasciwe_dla_zapytania(polacz(baza_wlasciwa))


def test_kod_czesci_gminy_sprowadza_sie_do_gminy(baza_wlasciwa):
    """Miasto i obszar wiejski gminy miejsko-wiejskiej mają kod tej samej gminy."""
    polaczenie = polacz(baza_wlasciwa)
    assert wlasciwosc.sprowadz_do_gminy(polaczenie, "0208064") == "0208063"
    assert wlasciwosc.sprowadz_do_gminy(polaczenie, "0208054") == "0208053"
    assert wlasciwosc.sprowadz_do_gminy(polaczenie, TERYT_BOLESLAWIEC) == TERYT_BOLESLAWIEC


def test_kod_dzielnicy_sprowadza_sie_do_miasta(baza_wlasciwa):
    """Dzielnica miasta na prawach powiatu prowadzi do jedynej gminy tego powiatu."""
    polaczenie = polacz(baza_wlasciwa)
    assert wlasciwosc.sprowadz_do_gminy(polaczenie, "0264018") == TERYT_WROCLAW
    # Powiat o kilku gminach nie daje się sprowadzić jednoznacznie — kod zostaje.
    assert wlasciwosc.sprowadz_do_gminy(polaczenie, "0201018") == "0201018"


def test_kod_nieznany_schodzi_do_sektora_pocztowego(baza_wlasciwa):
    """Kod, pod którym nie siedzi żadna instytucja, rozstrzyga się po sektorze.

    Cztery pierwsze cyfry kodu nie wykraczają poza jedną miejscowość, więc
    gmina znaleziona tą drogą jest prawdziwa — wynik oznaczamy `z_sektora_kodu`,
    żeby było widać, że wskazanie jest pośrednie.
    """
    polaczenie = polacz(baza_wlasciwa)
    gminy = wlasciwosc.gminy_wedle_kodu(polaczenie, "50-049")
    assert [g["teryt"] for g in gminy] == [TERYT_WROCLAW]
    assert gminy[0]["z_sektora_kodu"] is True


def test_kod_spoza_zasobu_nie_zmysla_gminy(baza_wlasciwa):
    """Brak trafienia i po kodzie, i po sektorze kończy się pustym wykazem."""
    assert wlasciwosc.gminy_wedle_kodu(polacz(baza_wlasciwa), "99-999") == []
