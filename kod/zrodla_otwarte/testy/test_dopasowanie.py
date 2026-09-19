"""Dopasowanie kart do KPP: po NIP, po REGON, po nazwie i obszarze (pkt 103, 28)."""

import dopasowanie

REKORDY = [
    {"nazwa": "Urząd Gminy Biała", "nip": "5213199092", "regon": "000111222",
     "gmina": "Biała", "miejscowosc": "Biała"},
    {"nazwa": "Urząd Gminy Czarna", "nip": "8721357162", "regon": "000999888",
     "gmina": "Czarna", "miejscowosc": "Czarna"},
    {"nazwa": "Urząd Gminy Czarna", "nip": "8721111111", "regon": "000777666",
     "gmina": "Czarna Dębicka", "miejscowosc": "Czarna"},
]


def indeksy():
    import kpp
    return kpp.indeksuj(REKORDY), dopasowanie.indeks_po_nazwie(REKORDY)


def test_dopasowanie_po_nip():
    indeks, nazwy = indeksy()
    rekord, metoda = dopasowanie.dopasuj_karte(
        {"id": 1, "nip": "5213199092"}, indeks, nazwy)
    assert metoda == "nip" and rekord["nazwa"] == "Urząd Gminy Biała"


def test_dopasowanie_po_regon_gdy_brak_nip():
    indeks, nazwy = indeksy()
    rekord, metoda = dopasowanie.dopasuj_karte(
        {"id": 2, "nip": "", "regon": "000999888"}, indeks, nazwy)
    assert metoda == "regon" and rekord["nip"] == "8721357162"


def test_dopasowanie_po_nazwie_unikatowej():
    indeks, nazwy = indeksy()
    rekord, metoda = dopasowanie.dopasuj_karte(
        {"id": 3, "nazwa": "Urząd Gminy Biała"}, indeks, nazwy)
    assert metoda == "nazwa"


def test_nazwa_niejednoznaczna_rozstrzygana_gmina():
    indeks, nazwy = indeksy()
    rekord, metoda = dopasowanie.dopasuj_karte(
        {"id": 4, "nazwa": "Urząd Gminy Czarna", "gmina": "Czarna Dębicka"},
        indeks, nazwy)
    assert metoda == "nazwa+gmina" and rekord["nip"] == "8721111111"


def test_nazwa_niejednoznaczna_bez_obszaru_nie_zgaduje():
    indeks, nazwy = indeksy()
    rekord, metoda = dopasowanie.dopasuj_karte(
        {"id": 5, "nazwa": "Urząd Gminy Czarna"}, indeks, nazwy)
    assert rekord is None and metoda == "brak"


def test_dopasuj_wiele_liczy_metody():
    indeks, nazwy = indeksy()
    karty = [
        {"id": 1, "nip": "5213199092"},
        {"id": 2, "nip": "", "regon": "000999888"},
        {"id": 6, "nazwa": "Nieznana Instytucja"},
    ]
    dopasowania, niedopasowane, licznik = dopasowanie.dopasuj(karty, indeks, nazwy)
    assert len(dopasowania) == 2
    assert niedopasowane == [6]
    assert licznik["nip"] == 1 and licznik["regon"] == 1 and licznik["brak"] == 1
