"""Próby warstwy odległościowej silnika: ortodroma, „najbliższy", porządek.

Baza próbna ma własne karty ze współrzędnymi — wprost, nie z geokodowania:
test ma mówić o liczeniu odległości, nie o tym, czy usługa GUGiK-a odpowiada.
Współrzędne są prawdziwe co do miasta, a odległości między nimi sprawdzalne
na mapie, więc wynik da się ocenić bez wiary w kod, który go liczy.
"""

import sqlite3

import pytest

from kod.szukaj import silnik

# id, nazwa, rodzaj, miejscowość, szerokość, długość, dokładność
KARTY_POLOZONE = (
    (1, "Sąd Rejonowy dla Wrocławia-Krzyków", "Sądy rejonowe", "Wrocław",
     51.0983, 17.0361, "punkt adresowy"),
    (2, "Zakład Ubezpieczeń Społecznych Oddział we Wrocławiu", "ZUS", "Wrocław",
     51.0940, 17.0245, "punkt adresowy"),
    (3, "Zakład Ubezpieczeń Społecznych Inspektorat w Oleśnicy", "ZUS", "Oleśnica",
     51.2100, 17.3800, "punkt adresowy"),
    (4, "Zakład Ubezpieczeń Społecznych Oddział w Opolu", "ZUS", "Opole",
     50.6683, 17.9260, "miejscowosc"),
    (5, "Zakład Ubezpieczeń Społecznych Oddział w Gdańsku", "ZUS", "Gdańsk",
     54.3520, 18.6466, "punkt adresowy"),
    (6, "Urząd Gminy Długołęka", "Urzędy gmin", "Długołęka",
     51.1667, 17.2000, "punkt adresowy"),
    (7, "Komenda Miejska Policji we Wrocławiu", "Jednostki Policji", "Wrocław",
     51.1100, 17.0300, "punkt adresowy"),
    (8, "Sąd Okręgowy w Koszalinie", "Sądy okręgowe", "Koszalin",
     None, None, "nieustalona"),
)

RYNEK_WROCLAWSKI = (51.1100, 17.0320)


@pytest.fixture
def baza_polozona(tmp_path):
    from kod.scalanie import scal_bazy
    from kod.szukaj.normalizacja import bez_znakow

    sciezka = tmp_path / "polozona.db"
    polaczenie = sqlite3.connect(sciezka)
    polaczenie.executescript(scal_bazy.SCHEMAT)
    # Kolumna stoi dziś w schemacie scalenia; wcześniej dokładały ją warstwy
    # późniejsze, więc oprawa dokładała ją sama.
    if "teryt_jednostki" not in {w[1] for w in polaczenie.execute(
            "PRAGMA table_info(karty)")}:
        polaczenie.execute("ALTER TABLE karty ADD COLUMN teryt_jednostki TEXT")
    for ident, nazwa, rodzaj, miejscowosc, szerokosc, dlugosc, dokladnosc in KARTY_POLOZONE:
        polaczenie.execute(
            "INSERT INTO karty(id, nazwa, nazwa_norm, rodzaj, grupa, podgrupa, miejscowosc,"
            " miejscowosc_norm, tekst, szerokosc, dlugosc, dokladnosc_polozenia,"
            " teryt_jednostki)"
            " VALUES (?,?,?,?,'','',?,?,'',?,?,?,?)",
            (ident, nazwa, bez_znakow(nazwa), rodzaj, miejscowosc,
             bez_znakow(miejscowosc), szerokosc, dlugosc, dokladnosc,
             "0223032" if ident == 6 else None),
        )
    scal_bazy.zasil_skroty(polaczenie)
    scal_bazy.zasil_metryke(polaczenie, "2026-09-17")
    scal_bazy.zindeksuj(polaczenie)
    polaczenie.commit()
    polaczenie.close()
    return silnik.polacz(sciezka)


class TestOrtodromy:
    def test_ten_sam_punkt_to_zero(self):
        assert silnik.odleglosc_km(51.1, 17.03, 51.1, 17.03) == 0.0

    def test_wroclaw_gdansk_okolo_trzystu_kilometrow(self):
        # Odległość w linii prostej Wrocław–Gdańsk to około 377 km; zgoda co do
        # kilometrów wystarcza, bo niepewność samej współrzędnej jest większa.
        zmierzona = silnik.odleglosc_km(51.1100, 17.0320, 54.3520, 18.6466)
        assert zmierzona == pytest.approx(377.0, abs=3.0)

    def test_stopien_szerokosci_to_okolo_stu_jedenastu_kilometrow(self):
        assert silnik.odleglosc_km(51.0, 17.0, 52.0, 17.0) == pytest.approx(111.2, abs=0.3)

    def test_rachunek_plaski_myliby_sie_na_dlugosci(self):
        """Stopień długości w Polsce to około 70 km, nie 111 — stąd ortodroma."""
        assert silnik.odleglosc_km(51.0, 17.0, 51.0, 18.0) == pytest.approx(70.0, abs=1.0)


class TestNajblizszych:
    def test_oddaje_karty_od_najblizszej(self, baza_polozona):
        wyniki = silnik.najblizsze(baza_polozona, *RYNEK_WROCLAWSKI, ile=5)
        odleglosci = [w["odleglosc_km"] for w in wyniki]
        assert odleglosci == sorted(odleglosci)

    def test_zawezenie_do_rodzaju(self, baza_polozona):
        wyniki = silnik.najblizsze(baza_polozona, *RYNEK_WROCLAWSKI, rodzaj="ZUS", ile=5)
        assert {w["rodzaj"] for w in wyniki} == {"ZUS"}
        assert wyniki[0]["id"] == 2

    def test_siega_dalej_gdy_blisko_nie_ma_nic(self, baza_polozona):
        """Karta w Gdańsku ma zostać znaleziona z Wrocławia, choć to 377 km."""
        wyniki = silnik.najblizsze(baza_polozona, *RYNEK_WROCLAWSKI, rodzaj="ZUS", ile=9)
        assert 5 in [w["id"] for w in wyniki]

    def test_karta_bez_wspolrzednej_nie_wchodzi_do_wyniku(self, baza_polozona):
        wyniki = silnik.najblizsze(baza_polozona, *RYNEK_WROCLAWSKI, ile=50)
        assert 8 not in [w["id"] for w in wyniki]

    def test_kazda_karta_niesie_dokladnosc_wlasnej_wspolrzednej(self, baza_polozona):
        wyniki = silnik.najblizsze(baza_polozona, *RYNEK_WROCLAWSKI, rodzaj="ZUS", ile=9)
        wedle_id = {w["id"]: w for w in wyniki}
        assert wedle_id[4]["dokladnosc_polozenia"] == "miejscowosc"
        assert wedle_id[2]["dokladnosc_polozenia"] == "punkt adresowy"

    def test_odmawia_wspolrzednej_poza_zakresem(self, baza_polozona):
        with pytest.raises(ValueError):
            silnik.najblizsze(baza_polozona, 91.0, 17.0)

    def test_odmawia_wspolrzednej_nieliczbowej(self, baza_polozona):
        with pytest.raises(ValueError):
            silnik.najblizsze(baza_polozona, "gdzieś", "tam")


class TestPorzadkuWyszukiwania:
    def test_bez_polozenia_nie_ma_odleglosci(self, baza_polozona):
        _, wiersze, _ = silnik.szukaj(baza_polozona, "zus")
        assert all("odleglosc_km" not in w for w in wiersze)

    def test_polozenie_doklada_odleglosc_do_kazdego_wiersza(self, baza_polozona):
        _, wiersze, _ = silnik.szukaj(
            baza_polozona, "zus", szerokosc=RYNEK_WROCLAWSKI[0], dlugosc=RYNEK_WROCLAWSKI[1])
        assert all("odleglosc_km" in w for w in wiersze)

    def test_porzadek_po_odleglosci_ustawia_wyniki_od_najblizszego(self, baza_polozona):
        _, wiersze, _ = silnik.szukaj(
            baza_polozona, "zus", szerokosc=RYNEK_WROCLAWSKI[0],
            dlugosc=RYNEK_WROCLAWSKI[1], porzadek="odleglosc")
        assert [w["id"] for w in wiersze][:2] == [2, 3]

    def test_porzadek_po_odleglosci_dziala_takze_bez_zapytania_slownego(self, baza_polozona):
        _, wiersze, _ = silnik.szukaj(
            baza_polozona, "", rodzaj="ZUS", szerokosc=RYNEK_WROCLAWSKI[0],
            dlugosc=RYNEK_WROCLAWSKI[1], porzadek="odleglosc")
        assert [w["id"] for w in wiersze] == [2, 3, 4, 5]

    def test_sama_szerokosc_bez_dlugosci_to_blad(self, baza_polozona):
        with pytest.raises(ValueError):
            silnik.szukaj(baza_polozona, "zus", szerokosc=51.1)

    def test_porzadek_po_odleglosci_bez_polozenia_to_blad(self, baza_polozona):
        with pytest.raises(ValueError):
            silnik.szukaj(baza_polozona, "zus", porzadek="odleglosc")

    def test_nieznany_porzadek_konczy_sie_bledem(self, baza_polozona):
        with pytest.raises(ValueError):
            silnik.szukaj(baza_polozona, "zus", porzadek="alfabetycznie")


class TestPolozeniaGminy:
    def test_teryt_wskazuje_siedzibe_urzedu_gminy(self, baza_polozona):
        odniesienie = silnik.polozenie_gminy(baza_polozona, "0223032")
        assert odniesienie["karta_id"] == 6
        assert odniesienie["szerokosc"] == pytest.approx(51.1667)

    def test_krotszy_kod_gminy_tez_trafia(self, baza_polozona):
        assert silnik.polozenie_gminy(baza_polozona, "022303")["karta_id"] == 6

    def test_gmina_bez_umiejscowionego_urzedu_daje_pustke(self, baza_polozona):
        assert silnik.polozenie_gminy(baza_polozona, "9999999") is None

    def test_kod_o_zlej_dlugosci_konczy_sie_bledem(self, baza_polozona):
        with pytest.raises(ValueError):
            silnik.polozenie_gminy(baza_polozona, "02")
