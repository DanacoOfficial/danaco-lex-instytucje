"""Round-trip na małej bazie syntetycznej: wypis → budowa → równość treści.

Test nie wymaga kopii produkcji. Buduje bazę o pełnym schemacie potoku
(produkcja/usluga/schemat.sql), wpisuje kilka kart z dziećmi i z warstwą zastaną,
wypisuje do źródła prawdy i odbudowuje, po czym sprawdza mechanizmy części 4:
karty i dzieci równe co do treści, warstwa zastana odtworzona z wierszy instytucji
z polami kontaktowymi z karty (pkt 90), droga odwoławcza w wierszu (pkt 89),
właściwość rozdzielona na miejscową i rzeczową (pkt 13, 14), wiersz zastany bez
karty przechowany (pkt 90).
"""

import sqlite3
from kod.scalanie import scal_bazy
from kod.zrodlo.buduj import SCIEZKA_SCHEMATU, _ujednolic, _zbuduj_szukaj, zbuduj_baze
from kod.zrodlo.odcisk import odcisk_tabeli
from kod.zrodlo.wypis_zrodla import wypisz


# Telefon karty i telefon wiersza zastanego celowo różne — budowa ma ujednolicić
# je do wartości karty (pkt 90, WYMAGANIA 2.2).
TELEFON_KARTY = "+48 22 111 22 33"
TELEFON_ZASTANY = "+48 71 999 88 77"


def _syntetyczna_baza(sciezka):
    baza = sqlite3.connect(sciezka)
    with open(SCIEZKA_SCHEMATU, encoding="utf-8") as plik:
        baza.executescript(plik.read())
    # Baza syntetyczna udaje produkcję: `wlasciwosc` mieści jeszcze rzeczową
    # (rozdział robi dopiero potok), więc zdejmujemy z niej CHECK i indeks.
    baza.execute("DROP TABLE wlasciwosc")
    baza.execute(
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, obszar TEXT, "
        "rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT)"
    )
    baza.execute(
        "INSERT INTO katalog VALUES ('sr_1','Sądy i komornicy','','Sądy rejonowe',1,0,'drzewo katalogowe')"
    )
    baza.execute(
        "INSERT INTO katalog VALUES ('pr_2','Prokuratury','','Prokuratury rejonowe',2,0,'drzewo katalogowe')"
    )
    karty = [
        (1, "sr_1", "sad", "Sąd Rejonowy w Testowie", "Testowo", "1112223344", "urzedy", "100001"),
        (2, "sr_1", "sad", "Sąd Rejonowy w Przykładach", "Przykłady", "5556667788", "jednostki", "1"),
        (3, "pr_2", "prokuratura", "Prokuratura Rejonowa w Testowie", "Testowo", "", "", ""),
    ]
    for ident, tree, rodzaj_zastany, nazwa, miejsc, nip, tabela_z, id_z in karty:
        baza.execute(
            "INSERT INTO karty(id,tree,rodzaj_zastany,nazwa,nazwa_glowna,nazwa_norm,"
            "grupa,rodzaj,miejscowosc,miejscowosc_norm,nip,telefon,tabela_zastana,id_zastany)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ident, tree, rodzaj_zastany, nazwa, nazwa,
             scal_bazy.bez_znakow(nazwa), "Sądy i komornicy", "Sądy rejonowe",
             miejsc, scal_bazy.bez_znakow(miejsc), nip, TELEFON_KARTY, tabela_z, id_z),
        )
        baza.execute("INSERT INTO karty_katalog VALUES (?,?,1)", (ident, tree))
    baza.execute(
        "INSERT INTO komorki (id, instytucja_id, numer, nazwa, nazwa_norm, rodzaj_spraw,"
        " rodzaj_spraw_nazwa, ulica, kod_pocztowy, miejscowosc, telefon, faks, email, www,"
        " przewodniczacy, uwagi, jednostka_odwolawcza_id, komorka_odwolawcza_id, zrodla)"
        " VALUES (1,1,'I','I Wydział Cywilny','i wydzial cywilny',"
        "'cywilny','cywilne','','','Testowo','','','','','',NULL,NULL,NULL,'drzewo katalogowe')"
    )
    baza.execute(
        "INSERT INTO osoby (id, instytucja_id, funkcja, funkcja_norm, kieruje, tytul, imie,"
        " nazwisko, od_kiedy, telefon, email, zrodlo_url)"
        " VALUES (1,1,'Prezes','prezes',1,'','Jan','Kowalski','','','','')"
    )
    baza.execute("INSERT INTO wlasciwosc VALUES (1,'Testowo','gmina','1401011','')")
    # Właściwość rzeczowa (zakres spraw) z doklejoną tablicą JSON (pkt 13).
    baza.execute(
        "INSERT INTO wlasciwosc VALUES (2,'','zakres spraw','',?)",
        ('sprawy cywilne i karne ["cywilne", "karne"]',),
    )
    baza.execute("INSERT INTO rachunki VALUES (1,'dochody','12 3456','opłaty')")
    baza.execute("INSERT INTO powiazania VALUES (1,2,'nadrzedna','Sąd Okręgowy')")
    baza.execute(
        "INSERT INTO sciezki_odwolawcze(instytucja_id,wariant,krok,tryb,organ_nazwa,"
        "podstawa_prawna,pewnosc) VALUES (1,1,1,'apelacja','Sąd Okręgowy','art. 367 kpc','pewna')"
    )
    # Warstwa zastana: korzeń związany z kartą (telefon inny niż w karcie) + sierota.
    baza.execute(
        "INSERT INTO urzedy(id,klucz,rodzaj,szczebel,nazwa,ulica,nr_domu,kod_pocztowy,"
        "miejscowosc,wojewodztwo,telefon,email) VALUES "
        "('100001','u1','izba','wojewodzki','Izba w Testowie','Główna','1','00-001',"
        "'Testowo','mazowieckie',?,'stary@testowo.pl')", (TELEFON_ZASTANY,),
    )
    baza.execute(
        "INSERT INTO urzedy(id,klucz,rodzaj,nazwa,miejscowosc,wojewodztwo,telefon) VALUES "
        "('999','u999','izba','Urząd Bez Karty','Testowo','mazowieckie','+48 22 000 00 00')"
    )
    baza.execute(
        "INSERT INTO jednostki(id,klucz,rodzaj,szczebel,nazwa,ulica,nr_domu,kod_pocztowy,"
        "miejscowosc,wojewodztwo,telefon) VALUES "
        "('1','j1','sad','rejonowy','Sąd w Przykładach','Rynek','7','11-111','Przykłady','pomorskie','+48 58 111 11 11')"
    )
    baza.execute(
        "INSERT INTO wydzialy(id,jednostka_id,klucz,numer,nazwa,rodzaj_spraw) VALUES "
        "('w1','1','w1','I','I Wydział','cywilny')"
    )
    baza.execute(
        "INSERT INTO osoby_funkcyjne(id,jednostka_id,tabela,klucz,funkcja,imie,nazwisko) VALUES "
        "('o1','1','jednostki','o1','Prezes','Anna','Nowak')"
    )
    baza.execute(
        "INSERT INTO osoby_funkcyjne(id,jednostka_id,tabela,klucz,funkcja,imie,nazwisko) VALUES "
        "('o2','100001','urzedy','o2','Dyrektor','Piotr','Zieliński')"
    )
    baza.execute("INSERT INTO adwokaci(id,nazwisko,imie,izba) VALUES ('a1','Test','Jan','Warszawa')")
    scal_bazy.zindeksuj(baza)
    _zbuduj_szukaj(baza)
    scal_bazy.zbuduj_przedrostki(baza)
    baza.execute("ANALYZE")
    baza.commit()
    baza.close()


def _zrodlo(tmp_path):
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    odbudowana = str(tmp_path / "odbudowana.db")
    zbuduj_baze(korzen, odbudowana)
    return zrodlowa, odbudowana


def test_karty_i_dzieci_rowne(tmp_path):
    zrodlowa, odbudowana = _zrodlo(tmp_path)
    a = sqlite3.connect(zrodlowa)
    b = sqlite3.connect(odbudowana)
    for t in ("karty", "komorki", "osoby", "rachunki", "powiazania",
              "podstawy_prawne", "sciezki_odwolawcze", "karty_katalog", "katalog"):
        assert odcisk_tabeli(a, t) == odcisk_tabeli(b, t), t


def test_droga_odwolawcza_w_wierszu(tmp_path):
    # Droga odwoławcza leży w wierszu instytucji, nie w osobnej tabeli (pkt 89).
    _, odbudowana = _zrodlo(tmp_path)
    b = sqlite3.connect(odbudowana)
    assert b.execute("SELECT count(*) FROM sciezki_odwolawcze WHERE instytucja_id=1").fetchone()[0] == 1


def test_zastana_z_wierszy_i_ujednolicenie(tmp_path):
    # Warstwa zastana odtworzona z wierszy instytucji; telefon wzięty z karty (pkt 90).
    _, odbudowana = _zrodlo(tmp_path)
    b = sqlite3.connect(odbudowana)
    assert b.execute("SELECT telefon FROM urzedy WHERE id='100001'").fetchone()[0] == TELEFON_KARTY
    assert b.execute("SELECT count(*) FROM wydzialy WHERE jednostka_id='1'").fetchone()[0] == 1
    assert b.execute("SELECT count(*) FROM osoby_funkcyjne").fetchone()[0] == 2


def test_ujednolicenie_nie_oproznia_pola_zastanego():
    # Pusta wartość karty nie zastępuje wartości wiersza zastanego (1.1, pkt 86).
    wiersz = {"id": "1", "telefon": TELEFON_ZASTANY, "epuap": "/sr/skrytka", "email": "a@sr.pl"}
    karta = {"telefon": TELEFON_KARTY, "epuap": "", "email": None}
    wynik = _ujednolic(dict(wiersz), karta, {"id", "telefon", "epuap", "email"})
    assert wynik["telefon"] == TELEFON_KARTY
    assert wynik["epuap"] == "/sr/skrytka" and wynik["email"] == "a@sr.pl"


def test_urzad_bez_karty_zachowany(tmp_path):
    # Wiersz zastany bez karty nie ginie (pkt 90, naprawiać nie usuwać).
    _, odbudowana = _zrodlo(tmp_path)
    b = sqlite3.connect(odbudowana)
    assert b.execute("SELECT count(*) FROM urzedy WHERE id='999'").fetchone()[0] == 1
    assert b.execute("SELECT count(*) FROM urzedy").fetchone()[0] == 2


def test_wlasciwosc_rozdzielona(tmp_path):
    # Miejscowa w `wlasciwosc`, rzeczowa w `wlasciwosc_rzeczowa` z polem `zakres_dane` (pkt 13, 14).
    _, odbudowana = _zrodlo(tmp_path)
    b = sqlite3.connect(odbudowana)
    assert b.execute("SELECT count(*) FROM wlasciwosc WHERE rodzaj_obszaru='zakres spraw'").fetchone()[0] == 0
    wiersz = b.execute("SELECT zakres, zakres_dane FROM wlasciwosc_rzeczowa WHERE instytucja_id=2").fetchone()
    assert wiersz[0] == "sprawy cywilne i karne"
    assert wiersz[1] == '["cywilne", "karne"]'


def test_szukaj_odtworzony_zgodnie(tmp_path):
    zrodlowa, odbudowana = _zrodlo(tmp_path)
    a = sqlite3.connect(zrodlowa)
    b = sqlite3.connect(odbudowana)
    assert odcisk_tabeli(a, "szukaj") == odcisk_tabeli(b, "szukaj")


def test_karta_bez_galezi_glownej_nie_ginie(tmp_path):
    # Karta bez gałęzi głównej (tree spoza katalogu) idzie do `_bez_galezi/`, a
    # katalog dostaje wpis zastępczy — odczyt jej nie pomija (pkt 89, uwaga drobna).
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    baza = sqlite3.connect(zrodlowa)
    baza.execute(
        "INSERT INTO karty(id,tree,nazwa,nazwa_glowna,nazwa_norm,miejscowosc,miejscowosc_norm)"
        " VALUES (4,'sierota','Instytucja Sierota','Instytucja Sierota',"
        "'instytucja sierota','Testowo','testowo')"
    )
    baza.execute("INSERT INTO karty_katalog VALUES (4,'sierota',0)")  # bez gałęzi głównej
    baza.commit()
    baza.close()
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    odbudowana = str(tmp_path / "odbudowana.db")
    zbuduj_baze(korzen, odbudowana)
    b = sqlite3.connect(odbudowana)
    assert b.execute("SELECT count(*) FROM karty WHERE id=4").fetchone()[0] == 1
    # Zestaw na kartę bez gałęzi głównej nanosi się, nie wywraca (pkt 96).
    from kod.zrodlo.zestaw import zastosuj_zestaw  # noqa: PLC0415
    import json  # noqa: PLC0415
    zestaw = str(tmp_path / "z.jsonl")
    with open(zestaw, "w", encoding="utf-8") as plik:
        plik.write(json.dumps({"id_zmiany": "s1", "tabela": "karty", "klucz": 4,
                               "pole": "nip", "przed": "", "po": "5213199092"}) + "\n")
    _, raport = zastosuj_zestaw(korzen, zestaw, "operator", "korekta sieroty")
    assert raport["naniesione"] == 1


def test_karta_w_wielu_galeziach_zapisana_raz(tmp_path):
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    baza = sqlite3.connect(zrodlowa)
    baza.execute("INSERT INTO karty_katalog VALUES (1,'pr_2',0)")  # karta 1 też w pr_2
    baza.commit()
    baza.close()
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    odbudowana = str(tmp_path / "odbudowana.db")
    zbuduj_baze(korzen, odbudowana)
    b = sqlite3.connect(odbudowana)
    a = sqlite3.connect(zrodlowa)
    assert odcisk_tabeli(a, "karty_katalog") == odcisk_tabeli(b, "karty_katalog")
    assert odcisk_tabeli(a, "karty") == odcisk_tabeli(b, "karty")
