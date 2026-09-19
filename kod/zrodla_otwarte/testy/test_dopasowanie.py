"""Dopasowanie kart do KPP: po NIP, po REGON, po nazwie i obszarze (pkt 103, 28)."""

from kod.zrodla_otwarte import dopasowanie

REKORDY = [
    {"nazwa": "Urząd Gminy Biała", "nip": "5213199092", "regon": "000111222",
     "gmina": "Biała", "miejscowosc": "Biała"},
    {"nazwa": "Urząd Gminy Czarna", "nip": "8721357162", "regon": "000999888",
     "gmina": "Czarna", "miejscowosc": "Czarna"},
    {"nazwa": "Urząd Gminy Czarna", "nip": "8721111111", "regon": "000777666",
     "gmina": "Czarna Dębicka", "miejscowosc": "Czarna"},
]


def indeksy():
    from kod.zrodla_otwarte import kpp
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
    dopasowania, niedopasowane, licznik, konflikty = dopasowanie.dopasuj(karty, indeks, nazwy)
    assert len(dopasowania) == 2
    assert niedopasowane == [6]
    assert konflikty == []
    assert licznik["nip"] == 1 and licznik["regon"] == 1 and licznik["brak"] == 1


# --- Konflikty dopasowania: cudzy identyfikator i obcy obszar (Z3, Z4) ---

REKORDY_JST = [
    {"kpp_id": "A", "nazwa": "Gmina Leśna", "nip": "6130004850", "regon": "230821434",
     "wojewodztwo": "DOLNOŚLĄSKIE", "powiat": "lubański", "gmina": "Leśna", "miejscowosc": "Leśna"},
    {"kpp_id": "B", "nazwa": "Urząd Miejski w Leśnej", "nip": "6130004850", "regon": "000528586",
     "wojewodztwo": "DOLNOŚLĄSKIE", "powiat": "lubański", "gmina": "Leśna", "miejscowosc": "Leśna"},
    {"kpp_id": "C", "nazwa": "Urząd Gminy Wierzbica", "nip": "7991458033", "regon": "000547419",
     "wojewodztwo": "MAZOWIECKIE", "powiat": "radomski", "gmina": "Wierzbica", "miejscowosc": "Wierzbica"},
]


def test_nip_wspolny_kilku_rekordom_to_konflikt():
    """Zarzut Z3/Z4: NIP gminy i urzędu wspólny — karta urzędu idzie do konfliktu,

    nie dostaje REGON-u jednostki samorządu.
    """
    from kod.zrodla_otwarte import kpp
    indeks = kpp.indeksuj(REKORDY_JST)
    karta = {"id": 5921, "nip": "6130004850", "regon": "000528586",
             "wojewodztwo": "dolnośląskie", "powiat": "lubański"}
    rekord, metoda = dopasowanie.dopasuj_karte(karta, indeks)
    assert rekord is None and metoda.startswith("konflikt")


def test_dopasowanie_po_nip_z_innego_obszaru_to_konflikt():
    """Zarzut Z4: ten sam NIP nosi inna gmina o tej samej nazwie — inny obszar."""
    from kod.zrodla_otwarte import kpp
    indeks = kpp.indeksuj(REKORDY_JST)
    karta = {"id": 6207, "nip": "7991458033", "wojewodztwo": "lubelskie",
             "powiat": "chełmski", "gmina": "Wierzbica"}
    rekord, metoda = dopasowanie.dopasuj_karte(karta, indeks)
    assert rekord is None and "obszar" in metoda


def test_rekord_przypisany_kilku_kartom_to_konflikt():
    """Zarzut Z4: jeden rekord KPP dopasowany do dwóch kart — obie do konfliktu."""
    from kod.zrodla_otwarte import kpp
    rekordy = [{"kpp_id": "X", "nazwa": "Sąd", "nip": "1111111111", "regon": "",
                "wojewodztwo": "mazowieckie", "powiat": "Warszawa", "gmina": "", "miejscowosc": ""}]
    indeks = kpp.indeksuj(rekordy)
    karty = [
        {"id": 1, "nip": "1111111111", "wojewodztwo": "mazowieckie", "powiat": "Warszawa"},
        {"id": 2, "nip": "1111111111", "wojewodztwo": "mazowieckie", "powiat": "Warszawa"},
    ]
    dopasowania, _, _, konflikty = dopasowanie.dopasuj(karty, indeks)
    assert dopasowania == {}
    assert {k["karta_id"] for k in konflikty} == {1, 2}


def test_konflikt_niesie_kppid_i_wiersz():
    """Zarzut R8: każdy konflikt niesie KPPID (przy wspólnym — wszystkie) i numer

    wiersza oryginału, żeby weryfikacja mogła go rozstrzygnąć.
    """
    from kod.zrodla_otwarte import kpp
    rekordy = [dict(r, wiersz_zrodla=i + 2) for i, r in enumerate(REKORDY_JST)]
    indeks = kpp.indeksuj(rekordy)
    karty = [
        {"id": 5921, "nip": "6130004850", "regon": "000528586",
         "nazwa": "Urząd Miejski w Leśnej", "wojewodztwo": "dolnośląskie",
         "powiat": "lubański", "gmina": "", "miejscowosc": ""},
        {"id": 6207, "nip": "7991458033", "nazwa": "Urząd Gminy Wierzbica",
         "wojewodztwo": "lubelskie", "powiat": "chełmski", "gmina": "Wierzbica",
         "miejscowosc": ""},
    ]
    _, _, _, konflikty = dopasowanie.dopasuj(karty, indeks)
    assert konflikty and all("kpp_id" in k for k in konflikty)
    wspolny = [k for k in konflikty if k["karta_id"] == 5921][0]
    assert set(wspolny["kpp_id"]) == {"A", "B"}
    obszar = [k for k in konflikty if k["karta_id"] == 6207][0]
    assert obszar["kpp_id"] == "C" and obszar["wiersz_oryginalu"] == 4
