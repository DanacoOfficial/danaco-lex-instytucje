"""Wyszukiwarka po zasadach z 19.09.2026: okno po nazwie, filtry jawne, terminy.

Baza budowana wprost tutaj (bez pełnego scalenia), bo próby dotyczą doboru po
nazwie, filtrów zaawansowanych i wystawiania terminów — nie indeksu słownego.
"""

import os
import sqlite3
import sys

import pytest

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))

from kod.szukaj import silnik

# id, nazwa, rodzaj, miejscowosc, nip, regon, teryt_siedziby, telefon, wojewodztwo
KARTY = (
    (1, "Sąd Rejonowy we Wrocławiu", "Sądy rejonowe", "Wrocław",
     "8971766588", "931903431", "0264011", "+48 71 748 96 00", "dolnośląskie"),
    (2, "Urząd Skarbowy Wrocław-Krzyki", "Urzędy skarbowe", "Wrocław",
     "8992627751", "931934503", "0264011", "+48 71 336 60 00; +48 71 336 60 01", "dolnośląskie"),
    # Karta z miejscowością Wrocław, ale bez „Wrocław" w nazwie — okno po nazwie
    # nie ma jej znaleźć na „wrocław" (miejsce wskazuje filtr obszaru, pkt 43).
    (3, "Zakład Ubezpieczeń Społecznych Oddział", "ZUS", "Wrocław",
     "5252217612", "000017756", "0264011", "+48 71 100 00 00", "dolnośląskie"),
    # Kancelaria z nazwiskiem w nazwie — okno po nazwie znajdzie ją na „Kowalski".
    (4, "Komornik Sądowy Jan Kowalski Kancelaria Komornicza w Legnicy",
     "Komornicy sądowi", "Legnica", "6912233441", "022233448", "0262011",
     "+48 76 000 00 00", "dolnośląskie"),
    (5, "Sąd Rejonowy w Legnicy", "Sądy rejonowe", "Legnica",
     "6911112221", "011112220", "0262011", "+48 76 111 11 11", "dolnośląskie"),
    (6, "Sąd Rejonowy w Poznaniu", "Sądy rejonowe", "Poznań",
     "7811112222", "300011224", "3064011", "+48 61 111 11 11", "wielkopolskie"),
)


def _baza(tmp_path, ze_sciezka=False):
    from kod.scalanie import scal_bazy
    from kod.szukaj.normalizacja import bez_znakow

    sciezka = tmp_path / "c6.db"
    b = sqlite3.connect(sciezka)
    b.executescript(scal_bazy.SCHEMAT)
    for ident, nazwa, rodzaj, miejsc, nip, regon, teryt, telefon, woj in KARTY:
        b.execute(
            "INSERT INTO karty(id, nazwa, nazwa_norm, nazwa_skrocona, rodzaj, grupa,"
            " podgrupa, miejscowosc, miejscowosc_norm, wojewodztwo, nip, regon,"
            " teryt_siedziby, telefon, tekst)"
            " VALUES (?,?,?,'',?,'','',?,?,?,?,?,?,?,'')",
            (ident, nazwa, bez_znakow(nazwa), rodzaj, miejsc, bez_znakow(miejsc),
             woj, nip, regon, teryt, telefon))
    # Osoba funkcyjna o nazwisku Kowalski w sądzie (id 5) — filtr nazwiska ma
    # znaleźć instytucję, w której pracuje, obok kancelarii z nazwiskiem w nazwie.
    b.execute("INSERT INTO osoby(instytucja_id, funkcja, funkcja_norm, kieruje, imie,"
              " nazwisko) VALUES (5,'Prezes','prezes',1,'Anna','Kowalska')")
    b.execute("INSERT INTO osoby(instytucja_id, funkcja, funkcja_norm, kieruje, imie,"
              " nazwisko) VALUES (1,'Prezes','prezes',1,'Piotr','Kowalski')")
    if ze_sciezka:
        b.execute("CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY,"
                  " instytucja_id INTEGER, wariant INTEGER, krok INTEGER, warunek TEXT,"
                  " tryb TEXT, organ_id INTEGER, organ_nazwa TEXT, podstawa_prawna TEXT,"
                  " pewnosc TEXT, uwaga TEXT)")
        b.execute("CREATE TABLE terminy_zaskarzenia (tryb TEXT, nazwa TEXT, termin TEXT,"
                  " liczony_od TEXT, podstawa_prawna TEXT, uwaga TEXT)")
        b.execute("INSERT INTO sciezki_odwolawcze VALUES (1,5,1,1,'','apelacja_cywilna',"
                  "6,'Sąd Okręgowy','art. 367 k.p.c.','z przepisu','')")
        b.execute("INSERT INTO sciezki_odwolawcze VALUES (2,5,1,2,'','kasacja_sn',"
                  "7,'Sąd Najwyższy','art. 398 k.p.c.','z przepisu','')")
        b.execute("INSERT INTO terminy_zaskarzenia VALUES ('apelacja_cywilna',"
                  "'apelacja w sprawie cywilnej','2 tygodnie','od doręczenia wyroku',"
                  "'art. 369 § 1 k.p.c.','')")
    b.commit()
    b.close()
    return silnik.polacz(str(sciezka))


def nazwy(wiersze):
    return [w["nazwa"] for w in wiersze]


def test_okno_szuka_wylacznie_po_nazwie(tmp_path):
    baza = _baza(tmp_path)
    ile, wiersze, _ = silnik.szukaj(baza, "wroclaw")
    znalezione = set(nazwy(wiersze))
    assert "Sąd Rejonowy we Wrocławiu" in znalezione
    assert "Urząd Skarbowy Wrocław-Krzyki" in znalezione
    # ZUS ma miejscowość Wrocław, ale nie w nazwie — okno go nie zwraca.
    assert "Zakład Ubezpieczeń Społecznych Oddział" not in znalezione


def test_forma_potoczna_daje_brak_pozycji(tmp_path):
    baza = _baza(tmp_path)
    raport = {}
    ile, wiersze, _ = silnik.szukaj(baza, "skarbowka", raport=raport)
    assert ile == 0
    assert "skarbowka" in raport.get("niepasujace", [])


def test_slowo_niepasujace_jest_wskazane(tmp_path):
    baza = _baza(tmp_path)
    raport = {}
    ile, _, _ = silnik.szukaj(baza, "sad xyzqwerty", raport=raport)
    assert ile == 0
    assert raport.get("niepasujace") == ["xyzqwerty"]


def test_skrot_oficjalny_dziala_mimo_zasady_nazwy(tmp_path):
    baza = _baza(tmp_path)
    _, wiersze, _ = silnik.szukaj(baza, "SR Wrocław")
    assert "Sąd Rejonowy we Wrocławiu" in nazwy(wiersze)


def test_filtr_nip(tmp_path):
    baza = _baza(tmp_path)
    ile, wiersze, _ = silnik.szukaj(baza, "8971766588", pole="nip")
    assert nazwy(wiersze) == ["Sąd Rejonowy we Wrocławiu"]


def test_filtr_regon_i_teryt(tmp_path):
    baza = _baza(tmp_path)
    _, wiersze, _ = silnik.szukaj(baza, "931903431", pole="regon")
    assert nazwy(wiersze) == ["Sąd Rejonowy we Wrocławiu"]
    ile, wiersze, _ = silnik.szukaj(baza, "0262011", pole="teryt")
    assert set(nazwy(wiersze)) == {"Sąd Rejonowy w Legnicy",
                                   "Komornik Sądowy Jan Kowalski Kancelaria Komornicza w Legnicy"}


def test_filtr_telefon_trafia_w_ktorykolwiek_numer(tmp_path):
    baza = _baza(tmp_path)
    _, wiersze, _ = silnik.szukaj(baza, "+48 71 336 60 01", pole="telefon")
    assert nazwy(wiersze) == ["Urząd Skarbowy Wrocław-Krzyki"]


def test_filtr_email_nie_przeksztalca_wpisu_a_szuka_bez_wielkosci(tmp_path):
    """Zarzut 4: e-mail nie jest przekształcany, a dobór jest nieczuły na wielkość.

    `wzory.sprawdz` zwraca adres tak, jak go podano; silnik zestawia go z bazą po
    małych literach, więc wpis wielkimi literami trafia w adres zapisany małymi.
    """
    from kod.szukaj import wzory
    assert wzory.sprawdz("email", "SEKRETARIAT@Wroclaw.SR.GOV.PL") \
        == "SEKRETARIAT@Wroclaw.SR.GOV.PL"
    from kod.scalanie import scal_bazy
    from kod.szukaj.normalizacja import bez_znakow
    sciezka = tmp_path / "mail.db"
    b = sqlite3.connect(sciezka)
    b.executescript(scal_bazy.SCHEMAT)
    b.execute(
        "INSERT INTO karty(id, nazwa, nazwa_norm, rodzaj, grupa, podgrupa,"
        " miejscowosc, miejscowosc_norm, email, tekst)"
        " VALUES (1,?,?,'Sądy rejonowe','','','Wrocław',?,?,'')",
        ("Sąd Rejonowy we Wrocławiu", bez_znakow("Sąd Rejonowy we Wrocławiu"),
         bez_znakow("Wrocław"), "sekretariat@wroclaw.sr.gov.pl"))
    b.commit()
    b.close()
    baza = silnik.polacz(str(sciezka))
    _, wiersze, _ = silnik.szukaj(baza, "SEKRETARIAT@Wroclaw.SR.GOV.PL", pole="email")
    assert nazwy(wiersze) == ["Sąd Rejonowy we Wrocławiu"]


def test_filtr_nazwisko_laczy_osobe_i_kancelarie(tmp_path):
    baza = _baza(tmp_path)
    _, wiersze, _ = silnik.szukaj(baza, "Kowalski", pole="imie_nazwisko")
    znalezione = set(nazwy(wiersze))
    assert "Komornik Sądowy Jan Kowalski Kancelaria Komornicza w Legnicy" in znalezione
    assert "Sąd Rejonowy we Wrocławiu" in znalezione  # Piotr Kowalski, prezes


def test_zla_cyfra_kontrolna_konczy_sie_bledem_nie_pustka(tmp_path):
    baza = _baza(tmp_path)
    with pytest.raises(ValueError):
        silnik.szukaj(baza, "8971766500", pole="nip")


def test_podpowiedz_obszaru_przy_nazwie_w_wielu_miastach(tmp_path):
    baza = _baza(tmp_path)
    raport = {}
    silnik.szukaj(baza, "sad rejonowy", limit=1, raport=raport)
    obszary = {p["miejscowosc"] for p in raport.get("podpowiedz_obszar", [])}
    assert {"Wrocław", "Legnica", "Poznań"} <= obszary


def _baza_wlasciwa_woj(tmp_path):
    from kod.scalanie import scal_bazy
    from kod.szukaj.normalizacja import bez_znakow
    sciezka = tmp_path / "w.db"
    b = sqlite3.connect(sciezka)
    b.executescript(scal_bazy.SCHEMAT)
    # Organ przypisany z wpisu o właściwości, ale z siedzibą w innym województwie
    # niż wskazany obszar — pewność musi zejść z „wysoka" (pkt 41).
    for ident, nazwa, rodzaj, woj, teryt in (
        (201, "Urząd Skarbowy Właściwy", "Urzędy skarbowe", "mazowieckie", "0201011"),
        (202, "Sąd Rejonowy w Bolesławcu", "Sądy rejonowe", "dolnośląskie", "0201011"),
    ):
        b.execute(
            "INSERT INTO karty(id, nazwa, nazwa_norm, rodzaj, grupa, podgrupa,"
            " miejscowosc, miejscowosc_norm, wojewodztwo, teryt_siedziby, tekst)"
            " VALUES (?,?,?,?,'','','','',?,?,'')",
            (ident, nazwa, bez_znakow(nazwa), rodzaj, woj, teryt))
    b.executemany("INSERT INTO wlasciwosc VALUES (?,?,?,?,'')", (
        (201, "Bolesławiec", "gmina", "0201022"),
        (202, "Bolesławiec", "gmina", "0201022"),
        (202, "dolnośląskie", "województwo", "02"),
    ))
    b.commit()
    b.close()
    return silnik.polacz(str(sciezka))


def test_pewnosc_schodzi_przy_niezgodnym_wojewodztwie(tmp_path):
    from kod.szukaj import wlasciwosc
    baza = _baza_wlasciwa_woj(tmp_path)
    wynik = wlasciwosc.wlasciwe(baza, "0201022")
    us = wynik["organy"]["Urzędy skarbowe"][0]
    assert us["pewnosc"] == "średnia", "pewność wysoka mimo innego województwa organu"
    assert any("innym województwie" in u for u in us["uwagi"])
    sr = wynik["organy"]["Sądy rejonowe"][0]
    assert sr["pewnosc"] == "wysoka", "zgodne województwo — pewność zostaje wysoka"


def test_termin_wystawiony_przy_kroku(tmp_path):
    baza = _baza(tmp_path, ze_sciezka=True)
    warianty = silnik.sciezka_odwolawcza(baza, 5)
    kroki = warianty[0]["kroki"]
    assert kroki[0]["termin_zaskarzenia"]["termin"] == "2 tygodnie"
    # Tryb bez wiersza w terminach — luka widoczna, nie zmyślona (część 5 uzupełni).
    assert kroki[1]["termin_zaskarzenia"] is None
