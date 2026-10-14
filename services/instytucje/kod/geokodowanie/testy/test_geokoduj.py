"""Próby geokodowania: rozbiór adresu, zgodność ulicy i drabina dokładności."""

import pytest

from kod.geokodowanie import geokoduj


def odpowiedz_adresowa(**pola):
    wynik = {
        "city": "Warszawa", "street": "Szamocka", "number": "3",
        "simc": "0918123", "code": "01-748",
        "jednostka": "{Polska,mazowieckie,Warszawa,Warszawa}",
        "x": "21.0", "y": "52.2",
    }
    wynik.update(pola)
    return {"type": "address", "results": {"1": wynik}}


class TestRozbiorAdresu:
    """Pole `ulica` niesie nazwę, numer i dopiski w jednym napisie."""

    @pytest.mark.parametrize("wejscie,nazwa,numer", [
        ("Szamocka 3", "Szamocka", "3"),
        ("Szamocka 3,5", "Szamocka", "3"),
        ("Rynek 40 lok. 221", "Rynek", "40"),
        ("Trzy Lipy 3 (BUD. C)", "Trzy Lipy", "3"),
        ("Schroegera 82/ pok.204", "Schroegera", "82"),
        ("Ludwika Waryńskiego 32 A", "Ludwika Waryńskiego", "32A"),
        ("Armii Krajowej 11/13", "Armii Krajowej", "11/13"),
        ("Piłsudskiego Józefa, aleja 66", "Piłsudskiego Józefa", "66"),
        ("Wiejska", "Wiejska", ""),
        ("", "", ""),
    ])
    def test_rozklada(self, wejscie, nazwa, numer):
        assert geokoduj.rozloz_adres(wejscie)[:2] == (nazwa, numer)

    def test_numer_glowny_odcina_czesc_po_ukosniku(self):
        assert geokoduj.rozloz_adres("Armii Krajowej 11/13")[2] == "11"


class TestZgodnoscUlicy:
    """Miara podobieństwa usługi jest za słaba — zgodność sprawdzamy sami."""

    def test_nazwa_rejestrowa_dluzsza_od_naszej(self):
        assert geokoduj.ulica_zgodna(
            "Aleja Piłsudskiego", "aleja Marszałka Józefa Piłsudskiego")

    def test_nasza_nazwa_dluzsza_od_rejestrowej(self):
        assert geokoduj.ulica_zgodna("Braci Śniadeckich", "Śniadeckich")

    def test_skrocony_tytul_nie_przeszkadza(self):
        assert geokoduj.ulica_zgodna(
            'Gen. Augusta Emila Fieldorfa "Nila"',
            'generała Augusta Emila Fieldorfa "Nila"')

    def test_odrzuca_podstawienie_innej_ulicy(self):
        # Ten przypadek zdarzył się naprawdę: usługa pod „Aleja Piłsudskiego"
        # w Warszawie wydała „Aleja Bzów" z własną miarą trafności 0,5.
        assert not geokoduj.ulica_zgodna("Aleja Piłsudskiego", "Aleja Bzów")

    def test_odrzuca_czesciowe_pokrycie_czlonow(self):
        assert not geokoduj.ulica_zgodna(
            "Wojska Polskiego", "Polskiego Czerwonego Krzyża")

    def test_krotkie_nazwy_musza_zgadzac_sie_w_calosci(self):
        assert geokoduj.ulica_zgodna("Rynek", "Rynek")
        assert not geokoduj.ulica_zgodna("3 Maja", "Rynek")


class TestWyboruTrafienia:
    KARTA = {
        "ulica": "Szamocka 3", "kod_pocztowy": "01-748", "miejscowosc": "Warszawa",
        "wojewodztwo": "", "powiat": "", "teryt_miejscowosci": "0918123",
    }

    def test_przyjmuje_trafienie_zgodne(self):
        trafienie = geokoduj.wybierz(
            odpowiedz_adresowa(), geokoduj.PUNKT, self.KARTA, "Szamocka")
        assert trafienie["dokladnosc"] == geokoduj.PUNKT
        assert (trafienie["szerokosc"], trafienie["dlugosc"]) == (52.2, 21.0)

    def test_odrzuca_niezgodny_simc(self):
        assert geokoduj.wybierz(
            odpowiedz_adresowa(simc="0223680"), geokoduj.PUNKT, self.KARTA,
            "Szamocka") is None

    def test_odrzuca_niezgodny_numer_domu(self):
        assert geokoduj.wybierz(
            odpowiedz_adresowa(number="7"), geokoduj.PUNKT, self.KARTA,
            "Szamocka") is None

    def test_odrzuca_wspolrzedne_spoza_polski(self):
        assert geokoduj.wybierz(
            odpowiedz_adresowa(x="2.35", y="48.85"), geokoduj.PUNKT, self.KARTA,
            "Szamocka") is None

    def test_odrzuca_poziom_niezgodny_z_rodzajem_odpowiedzi(self):
        assert geokoduj.wybierz(
            odpowiedz_adresowa(), geokoduj.MIEJSCOWOSC, self.KARTA, "Szamocka") is None

    def test_rozstrzyga_spor_o_miejscowosc_siedziba_gminy(self):
        """Miejscowości „Warszawa" jest w Polsce dziesięć; stolica jedna."""
        karta = dict(self.KARTA, teryt_miejscowosci="")
        odpowiedz = {"type": "city", "results": {
            "1": {"city": "Warszawa", "simc": "0223680", "voivodeship": "małopolskie",
                  "county": "olkuski", "commune": "Wolbrom",
                  "x": "19.795", "y": "50.418"},
            "2": {"city": "Warszawa", "simc": "0918123", "voivodeship": "mazowieckie",
                  "county": "Warszawa", "commune": "Warszawa",
                  "x": "21.011", "y": "52.229"},
        }}
        trafienie = geokoduj.wybierz(odpowiedz, geokoduj.MIEJSCOWOSC, karta, "")
        assert trafienie["szerokosc"] == pytest.approx(52.229)

    def test_odmawia_wyboru_przy_rownym_remisie(self):
        """Dwa jednakowo dobre trafienia o kilkadziesiąt kilometrów od siebie."""
        karta = dict(self.KARTA, teryt_miejscowosci="")
        odpowiedz = {"type": "city", "results": {
            "1": {"city": "Warszawa", "simc": "0223680", "voivodeship": "małopolskie",
                  "county": "olkuski", "commune": "Wolbrom",
                  "x": "19.795", "y": "50.418"},
            "2": {"city": "Warszawa", "simc": "0357653", "voivodeship": "podkarpackie",
                  "county": "brzozowski", "commune": "Nozdrzec",
                  "x": "22.137", "y": "49.771"},
        }}
        assert geokoduj.wybierz(odpowiedz, geokoduj.MIEJSCOWOSC, karta, "") is None


class TestDrabiny:
    """Schodzimy poziom po poziomie i nigdy nie zgadujemy poza miejscowość."""

    def test_karta_bez_miejscowosci_nie_dostaje_wspolrzednej(self):
        geokoder = geokoduj.Geokoder(pobierz=lambda adres: pytest.fail(
            "karta bez adresu nie ma po co pytać usługi"))
        wynik = geokoder.umiejscow({"ulica": "", "miejscowosc": "", "kod_pocztowy": ""})
        assert wynik["dokladnosc"] == geokoduj.NIEUSTALONA
        assert wynik["szerokosc"] is None

    def test_schodzi_do_ulicy_gdy_numeru_nie_ma_w_rejestrze(self):
        def pobierz(adres):
            if "19" in adres:
                return {"type": "address", "results": None}
            return {"type": "street", "results": {"1": {
                "city": "Brzeziny", "street": "Łódzka", "simc": "0977025",
                "x": "19.724", "y": "51.802"}}}

        geokoder = geokoduj.Geokoder(pobierz=pobierz)
        wynik = geokoder.umiejscow({
            "ulica": "Łódzka 19", "kod_pocztowy": "95-060", "miejscowosc": "Brzeziny",
            "wojewodztwo": "", "powiat": "", "teryt_miejscowosci": "0977025"})
        assert wynik["dokladnosc"] == geokoduj.ULICA

    def test_adres_nierozpoznany_konczy_sie_pustka(self):
        geokoder = geokoduj.Geokoder(pobierz=lambda adres: {"type": "address", "results": None})
        wynik = geokoder.umiejscow({
            "ulica": "Nieistniejąca 1", "kod_pocztowy": "", "miejscowosc": "Brzeziny",
            "wojewodztwo": "", "powiat": "", "teryt_miejscowosci": ""})
        assert wynik["dokladnosc"] == geokoduj.NIEUSTALONA
        assert wynik["szerokosc"] is None and wynik["dlugosc"] is None

    def test_pyta_usluge_raz_o_ten_sam_adres(self):
        zapytania = []

        def pobierz(adres):
            zapytania.append(adres)
            return odpowiedz_adresowa()

        geokoder = geokoduj.Geokoder(pobierz=pobierz)
        karta = {"ulica": "Szamocka 3", "kod_pocztowy": "01-748",
                 "miejscowosc": "Warszawa", "wojewodztwo": "", "powiat": "",
                 "teryt_miejscowosci": "0918123"}
        geokoder.umiejscow(karta)
        geokoder.umiejscow(dict(karta))
        assert len(zapytania) == 1
