"""Karta kancelarii i grupowanie kancelarii wieloosobowych (pkt 38)."""

import json

import kancelarie

SPOLKA = json.dumps([{"forma": "Spółka", "nazwa": "Kowalski i Wspólnicy sp.k.",
                      "ulica": "Rynek 1", "kod_miejscowosc": "31-042 Kraków",
                      "telefony": ["12 111 11 11"]}], ensure_ascii=False)
SOLO = json.dumps([{"forma": "Kancelaria", "nazwa": "Kancelaria Adwokacka",
                    "ulica": "Lipowa 3", "kod_miejscowosc": "00-001 Warszawa",
                    "telefony": ["600100200"]}], ensure_ascii=False)


def test_kod_i_miejscowosc():
    assert kancelarie.kod_i_miejscowosc("00-867 Warszawa") == ("00-867", "Warszawa")
    assert kancelarie.kod_i_miejscowosc("Kraków") == ("", "Kraków")


def test_spolka_grupuje_dwoch_adwokatow():
    wiersze = [
        {"imie": "Jan", "nazwisko": "Kowalski", "izba": "Kraków",
         "status": "Wykonujący zawód", "numer_wpisu": "KR/Adw/1",
         "miejsca_wykonywania": SPOLKA, "email": "jan@kw.pl"},
        {"imie": "Ewa", "nazwisko": "Nowak", "izba": "Kraków",
         "status": "Wykonujący zawód", "numer_wpisu": "KR/Adw/2",
         "miejsca_wykonywania": SPOLKA, "email": "ewa@kw.pl"},
    ]
    kancelarie_lista = kancelarie.grupuj_adwokatow(wiersze)
    assert len(kancelarie_lista) == 1
    karta = kancelarie.karta_adwokacka(kancelarie_lista[0])
    assert len(karta["czlonkowie"]) == 2
    assert karta["nazwa"] == "Kowalski i Wspólnicy sp.k."
    assert karta["kod_pocztowy"] == "31-042" and karta["miejscowosc"] == "Kraków"
    assert karta["rodzaj"] == "Adwokacka spółka lub zespół"


def test_kancelaria_solo_ma_nazwe_z_imienia():
    wiersze = [{"imie": "Anna", "nazwisko": "Wiśniewska", "izba": "Warszawa",
                "status": "Wykonujący zawód", "numer_wpisu": "WAW/Adw/9",
                "miejsca_wykonywania": SOLO, "email": "a@w.pl"}]
    karta = kancelarie.karta_adwokacka(kancelarie.grupuj_adwokatow(wiersze)[0])
    assert karta["nazwa"] == "Kancelaria adwokacka Anna Wiśniewska"
    assert karta["rodzaj"] == "Kancelaria adwokacka"


def test_niewykonujacy_adwokat_pomijany():
    wiersze = [{"imie": "X", "nazwisko": "Y", "status": "Skreślony",
                "miejsca_wykonywania": SOLO}]
    assert kancelarie.grupuj_adwokatow(wiersze) == []


def test_radca_wykonujacy_daje_karte():
    karta = kancelarie.karta_radcowska(
        {"nazwisko": "ABBATELLI", "imiona": "WIOLETTA", "numer_wpisu": "WR-4293",
         "izba": "OIRP WROCŁAW", "miejscowosc": "WROCŁAW", "status": "Wykonuje zawód"})
    assert karta["nazwa"] == "Kancelaria radcy prawnego Wioletta Abbatelli"
    assert karta["miejscowosc"] == "Wrocław"
    assert karta["ulica"] == "" and karta["kod_pocztowy"] == ""


def test_radca_niewykonujacy_pomijany():
    assert kancelarie.karta_radcowska(
        {"nazwisko": "X", "imiona": "Y", "status": "Nie wykonuje zawodu"}) is None


def test_zestaw_ma_akcje_dopisania_i_dowod():
    wiersze = [{"imie": "Jan", "nazwisko": "Kowalski", "izba": "Kraków",
                "status": "Wykonujący zawód", "numer_wpisu": "KR/Adw/1",
                "miejsca_wykonywania": SPOLKA, "email": "j@kw.pl"}]
    zestaw = list(kancelarie.zestaw_adwokacki(wiersze))
    assert zestaw and zestaw[0]["akcja"] == "dopisz_karte"
    assert zestaw[0]["zrodlo_domena"] == "rejestradwokatow.pl"
    assert "KR/Adw/1" in zestaw[0]["dowod"]
