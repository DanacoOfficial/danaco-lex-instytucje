"""Wczytanie Katalogu Podmiotów Publicznych z małego pliku CSV o układzie GUS."""

from kod.zrodla_otwarte import kpp

NAGLOWEK = ("KPPID;Nazwa podmiotu;Status;Kategoria podmiotu;Typ podmiotu;"
            "Podtyp podmiotu;REGON;NIP;KRS;Kod PKD;Dodatkowe kody PKD;Forma prawna;"
            "Forma własności;Forma finansowania;Data rozpoczęcia działalności;"
            "Data zakończenia działalności;Kraj siedziby;Województwo siedziby;"
            "Powiat siedziby;Gmina siedziby;Miasto siedziby;Kod pocztowy siedziby;"
            "Poczta siedziby;Skrytka pocztowa siedziby;Ulica siedziby;"
            "Numer budynku siedziby;Numer lokalu siedziby;Dodatkowe informacje dot. siedziby;"
            "Kraj do koresp.;Województwo do koresp.;Powiat do koresp.;Gmina do koresp.;"
            "Miasto do koresp.;Kod pocztowy do koresp.;Poczta do koresp.;"
            "Skrytka pocztowa do koresp.;Ulica do koresp.;Numer budynku do koresp.;"
            "Numer lokalu do koresp.;Dodatkowe informacje dot. adresu koresp.;"
            "Zagraniczny kod pocztowy;Zagraniczna nazwa ulicy;Zagraniczny numer budynku;"
            "Zagraniczny numer lokalu;Adres;Strona www;Fax;Telefon;"
            "Adresy elektroniczne (ESP);Adres do e-doręczeń (ADE)")


def _wiersz(kppid, nazwa, status, regon, nip, woj, pow, gmi, miasto, kod, ulica,
            budynek, www="", faks="", telefon="", esp="", ade=""):
    puste = [""] * 50
    puste[0] = kppid
    puste[1] = nazwa
    puste[2] = status
    puste[6] = regon
    puste[7] = nip
    puste[17] = woj
    puste[18] = pow
    puste[19] = gmi
    puste[20] = miasto
    puste[21] = kod
    puste[24] = ulica
    puste[25] = budynek
    puste[45] = www
    puste[46] = faks
    puste[47] = telefon
    puste[48] = esp
    puste[49] = ade
    return ";".join(puste)


def plik_kpp(tmp_path):
    tresc = "\n".join([
        NAGLOWEK,
        _wiersz("KPP1", "Urząd Gminy Biała", "ACTIVE", "000111222", "5213199092",
                "LUBELSKIE", "bialski", "Biała", "Biała", "21-500", "ul. Rynek", "1",
                www="https://bg.example", telefon="(22) 270-70-69",
                esp="/ugbiala/SkrytkaESP", ade="AE:PL-11111-22222-ABCDE-11"),
        _wiersz("KPP2", "Sąd Rejonowy w Nowem", "INACTIVE", "000333444", "1130005367",
                "MAZOWIECKIE", "warszawski", "Nowe", "Nowe", "00-001", "Aleje", "3"),
    ])
    plik = tmp_path / "export_gov.csv"
    plik.write_text(tresc, encoding="utf-8")
    return plik


def test_wczytuje_tylko_aktywne_domyslnie(tmp_path):
    rekordy = list(kpp.wczytaj(plik_kpp(tmp_path)))
    assert len(rekordy) == 1
    assert rekordy[0]["nazwa"] == "Urząd Gminy Biała"


def test_wszystkie_gdy_wylaczymy_filtr(tmp_path):
    rekordy = list(kpp.wczytaj(plik_kpp(tmp_path), tylko_aktywne=False))
    assert len(rekordy) == 2


def test_pola_sa_sprowadzone_do_zapisu_bazy(tmp_path):
    rekord = next(iter(kpp.wczytaj(plik_kpp(tmp_path))))
    assert rekord["nip"] == "5213199092"
    assert rekord["regon"] == "000111222"
    assert rekord["ulica"] == "Rynek 1"  # bez przedrostka „ul.", z numerem
    assert rekord["telefon"] == "+48 22 270 70 69"  # kanoniczny zapis
    assert rekord["epuap"] == "/ugbiala/SkrytkaESP"
    assert rekord["edoreczenia"].startswith("AE:PL-")


def test_indeks_po_nip_i_regon(tmp_path):
    indeks = kpp.indeksuj(kpp.wczytaj(plik_kpp(tmp_path), tylko_aktywne=False))
    assert "5213199092" in indeks["nip"]
    assert "000333444" in indeks["regon"]


# --- Telefony spoza formatu K4 nie są przepuszczane surowo (zarzut R1) ---

def _rekord_z_telefonem(tmp_path, telefon="", faks="", ulica="ul. Rynek",
                        budynek="1", miasto="Biała"):
    tresc = "\n".join([NAGLOWEK,
        _wiersz("KPP1", "Urząd Gminy Biała", "ACTIVE", "000111222", "5213199092",
                "LUBELSKIE", "bialski", "Biała", miasto, "21-500", ulica, budynek,
                telefon=telefon, faks=faks)])
    plik = tmp_path / "export_gov.csv"
    plik.write_text(tresc, encoding="utf-8")
    return next(iter(kpp.wczytaj(plik)))


def test_telefon_wykladniczy_z_arkusza_nie_przechodzi(tmp_path):
    rekord = _rekord_z_telefonem(tmp_path, telefon="8, 30833E+11")
    assert rekord["telefon"] == ""
    assert {"pole": "telefon", "wartosc": "8, 30833E+11"} in rekord["pola_odrzucone"]


def test_telefon_o_zlej_dlugosci_nie_przechodzi(tmp_path):
    rekord = _rekord_z_telefonem(tmp_path, telefon="5888008378")
    assert rekord["telefon"] == ""
    assert {"pole": "telefon", "wartosc": "5888008378"} in rekord["pola_odrzucone"]


def test_telefon_kanoniczny_bez_odrzucenia(tmp_path):
    rekord = _rekord_z_telefonem(tmp_path, telefon="(22) 270-70-69")
    assert rekord["telefon"] == "+48 22 270 70 69"
    assert rekord["pola_odrzucone"] == []


# --- Ulica sprowadzona do formatu bazy (zarzut R2) ---

def test_ulica_podwojony_przedrostek_zdjety(tmp_path):
    rekord = _rekord_z_telefonem(tmp_path, ulica="pl. Plac Wolności", budynek="6")
    assert rekord["ulica"] == "Plac Wolności 6"


def test_ulica_podwojony_przedrostek_aleje_zdjety(tmp_path):
    """„al. Aleje Jerozolimskie" — skrót przed liczbą mnogą „Aleje" (zarzut R2)."""
    rekord = _rekord_z_telefonem(tmp_path, ulica="al. Aleje Jerozolimskie", budynek="202")
    assert rekord["ulica"] == "Aleje Jerozolimskie 202"


def test_numer_zepsuty_do_daty_idzie_do_wykazu(tmp_path):
    """Numer „6/12" zniekształcony przez arkusz do „6.gru" — nie do odtworzenia,

    więc adres do wykazu, nie do podmiany (zarzut R2, „naprawiać nie usuwać").
    """
    rekord = _rekord_z_telefonem(tmp_path, ulica="ul. Nowy Świat", budynek="6.gru")
    assert rekord["ulica"] == ""
    assert {"pole": "ulica", "wartosc": "Nowy Świat 6.gru"} in rekord["pola_odrzucone"]


def test_numer_zepsuty_do_pelnej_daty_idzie_do_wykazu(tmp_path):
    """„1/3/5" zniekształcone do „1.03.2005" — też do wykazu (zarzut R2)."""
    rekord = _rekord_z_telefonem(tmp_path, ulica="pl. Solidarności", budynek="1.03.2005")
    assert rekord["ulica"] == ""
    assert {"pole": "ulica", "wartosc": "pl. Solidarności 1.03.2005"} in rekord["pola_odrzucone"]


def test_numer_z_ukosnikiem_nie_jest_myslony_z_data(tmp_path):
    """Zwykły numer „6/12" (bez zniekształcenia) przechodzi normalnie (zarzut R2)."""
    rekord = _rekord_z_telefonem(tmp_path, ulica="ul. Nowy Świat", budynek="6", )
    assert rekord["ulica"] == "Nowy Świat 6"


def test_adres_bez_ulicy_skladany_z_miejscowoscia(tmp_path):
    rekord = _rekord_z_telefonem(tmp_path, ulica="", budynek="56", miasto="Domaniów")
    assert rekord["ulica"] == "Domaniów 56"


def test_numer_bez_cyfry_nie_jest_adresem(tmp_path):
    rekord = _rekord_z_telefonem(tmp_path, ulica="", budynek="-", miasto="Domaniów")
    assert rekord["ulica"] == ""


def test_telefon_z_numerem_wewnetrznym_ze_zrodla_do_wykazu(tmp_path):
    """Numer ze źródła z dopiskiem „wew." nie jest ścisłym formatem K4 — do wykazu."""
    rekord = _rekord_z_telefonem(tmp_path, telefon="85 743 26 28 wew. 42")
    assert rekord["telefon"] == ""
    assert rekord["pola_odrzucone"] == [{"pole": "telefon",
                                         "wartosc": "85 743 26 28 wew. 42"}]
