"""Wczytanie Katalogu Podmiotów Publicznych z małego pliku CSV o układzie GUS."""

import kpp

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
