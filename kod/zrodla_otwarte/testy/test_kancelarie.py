"""Karta kancelarii i grupowanie kancelarii wieloosobowych (pkt 38)."""

import json

from kod.zrodla_otwarte import kancelarie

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


def test_spolka_laczy_adwokatow_z_roznych_izb():
    """Zarzut Z14: izba nie jest w kluczu — spółka spod jednego adresu łączy

    członków z różnych izb, zamiast rozcinać ją po izbie na osobne karty.
    """
    wiersze = [
        {"imie": "Jan", "nazwisko": "Kowalski", "izba": "Kraków",
         "status": "Wykonujący zawód", "numer_wpisu": "KR/1",
         "miejsca_wykonywania": SPOLKA, "email": "j@kw.pl"},
        {"imie": "Piotr", "nazwisko": "Zieliński", "izba": "Katowice",
         "status": "Wykonujący zawód", "numer_wpisu": "KT/1",
         "miejsca_wykonywania": SPOLKA, "email": "p@kw.pl"},
    ]
    lista = kancelarie.grupuj_adwokatow(wiersze)
    assert len(lista) == 1
    karta = kancelarie.karta_adwokacka(lista[0])
    assert len(karta["czlonkowie"]) == 2
    assert set(karta["izby"]) == {"Kraków", "Katowice"}


def test_radca_wykonujacy_daje_karte_bez_miasta_izby():
    """Zarzut Z14: miejscowość radcy nie jest siedzibą izby — pola adresowe puste."""
    lista = kancelarie.grupuj_radcow([
        {"nazwisko": "ABBATELLI", "imiona": "WIOLETTA", "numer_wpisu": "WR-4293",
         "izba": "OIRP WROCŁAW", "miejscowosc": "WROCŁAW", "status": "Wykonuje zawód"}])
    assert len(lista) == 1
    karta = kancelarie.karta_radcowska(lista[0])
    assert karta["nazwa"] == "Kancelaria radcy prawnego Wioletta Abbatelli"
    assert karta["miejscowosc"] == "" and karta["ulica"] == "" and karta["kod_pocztowy"] == ""


def test_radca_niewykonujacy_pomijany():
    assert kancelarie.grupuj_radcow(
        [{"nazwisko": "X", "imiona": "Y", "status": "Nie wykonuje zawodu"}]) == []


def test_spolka_radcow_grupuje_po_adresie():
    """Zarzut Z14: gdy adres jest znany, radcowie pod jednym adresem to jedna spółka."""
    wiersze = [
        {"nazwisko": "A", "imiona": "Jan", "izba": "OIRP WARSZAWA", "status": "Wykonuje zawód",
         "numer_wpisu": "WA-1", "forma": "Spółka", "nazwa_kancelarii": "A i B sp.p.",
         "ulica": "Rynek 1", "kod_miejscowosc": "00-001 Warszawa"},
        {"nazwisko": "B", "imiona": "Ewa", "izba": "OIRP WARSZAWA", "status": "Wykonuje zawód",
         "numer_wpisu": "WA-2", "forma": "Spółka", "nazwa_kancelarii": "A i B sp.p.",
         "ulica": "Rynek 1", "kod_miejscowosc": "00-001 Warszawa"},
    ]
    lista = kancelarie.grupuj_radcow(wiersze)
    assert len(lista) == 1
    karta = kancelarie.karta_radcowska(lista[0])
    assert karta["rodzaj"] == "Radcowska spółka lub zespół"
    assert karta["miejscowosc"] == "Warszawa"


def test_zestaw_ma_format_k4():
    """Zarzut Z14: wiersz dopisania niesie id_zmiany, klucz, ustalono (K4)."""
    wiersze = [{"imie": "Jan", "nazwisko": "Kowalski", "izba": "Kraków",
                "status": "Wykonujący zawód", "numer_wpisu": "KR/Adw/1",
                "miejsca_wykonywania": SPOLKA, "email": "j@kw.pl"}]
    zestaw = list(kancelarie.zestaw_adwokacki(wiersze))
    assert zestaw and zestaw[0]["akcja"] == "dopisz_karte"
    assert zestaw[0]["zrodlo_domena"] == "rejestradwokatow.pl"
    assert "KR/Adw/1" in zestaw[0]["dowod"]
    for pole in ("id_zmiany", "klucz", "ustalono", "tabela", "po"):
        assert zestaw[0][pole]


# --- Format pól i jednoznaczność id_zmiany (zarzut R5) ---

def test_filia_ma_nazwe_z_osoby_nie_etykiete():
    """Filia to placówka tej samej praktyki — karta nosi imię i nazwisko, nie

    „Filia Kancelarii Adwokackiej" (niewyszukiwalne, zlewa różnych adwokatów).
    """
    miejsca = json.dumps([
        {"forma": "Kancelaria", "nazwa": "Kancelaria Adwokacka",
         "ulica": "Lipowa 3", "kod_miejscowosc": "00-001 Warszawa", "telefony": []},
        {"forma": "Kancelaria", "nazwa": "Filia Kancelarii Adwokackiej",
         "ulica": "Polna 7", "kod_miejscowosc": "20-001 Lublin", "telefony": []},
    ], ensure_ascii=False)
    wiersze = [{"imie": "Anna", "nazwisko": "Wiśniewska", "izba": "Warszawa",
                "status": "Wykonujący zawód", "numer_wpisu": "WAW/Adw/9",
                "miejsca_wykonywania": miejsca, "email": "a@w.pl"}]
    zestaw = list(kancelarie.zestaw_adwokacki(wiersze))
    assert len(zestaw) == 2
    nazwy = {w["karta"]["nazwa"] for w in zestaw}
    assert nazwy == {"Kancelaria adwokacka Anna Wiśniewska"}
    assert not any("Filia" in w["karta"]["nazwa"] for w in zestaw)
    # id_zmiany dwóch placówek różne — zestaw zatwierdzalny pozycjami (pkt 97).
    assert len({w["id_zmiany"] for w in zestaw}) == 2


def test_id_zmiany_jest_jednoznaczne_dla_wielu_kart():
    """Zarzut R5: `id_zmiany` nie powtarza się między kartami zestawu."""
    def wiersz(nr, ulica):
        return {"imie": "Jan", "nazwisko": "Kowalski", "izba": "Warszawa",
                "status": "Wykonujący zawód", "numer_wpisu": nr,
                "miejsca_wykonywania": json.dumps(
                    [{"forma": "Kancelaria", "nazwa": "Kancelaria Adwokacka",
                      "ulica": ulica, "kod_miejscowosc": "00-001 Warszawa",
                      "telefony": []}], ensure_ascii=False)}
    wiersze = [wiersz("WAW/1", "Lipowa 3"), wiersz("WAW/2", "Polna 7"),
               wiersz("WAW/3", "Lipowa 3")]
    zestaw = list(kancelarie.zestaw_adwokacki(wiersze))
    identy = [w["id_zmiany"] for w in zestaw]
    assert len(identy) == len(set(identy))


def test_telefon_karty_w_formacie_k4():
    """Zarzut R5: telefon karty sprowadzony do K4; adres e-mail w polu odpada."""
    miejsca = json.dumps([{"forma": "Kancelaria", "nazwa": "Kancelaria Adwokacka",
                           "ulica": "ul. Lipowa 3", "kod_miejscowosc": "00-001 Warszawa",
                           "telefony": ["600356933", "biuro@x.pl", "0048 12 111 22 33"]}],
                         ensure_ascii=False)
    karta = kancelarie.karta_adwokacka(kancelarie.grupuj_adwokatow([
        {"imie": "Jan", "nazwisko": "Kowalski", "izba": "Warszawa",
         "status": "Wykonujący zawód", "numer_wpisu": "WAW/1",
         "miejsca_wykonywania": miejsca}])[0])
    assert karta["telefon"] == "+48 600 356 933; +48 12 111 22 33"
    assert karta["ulica"] == "Lipowa 3"  # przedrostek „ul." zdjęty
