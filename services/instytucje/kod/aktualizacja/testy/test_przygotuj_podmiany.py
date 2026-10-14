"""Bieg liczący podmiany wobec źródła prawdy (kontrakt K4, pkt 95, 87, 97, 8).

Sprawdzamy rdzeń bez sieci: gotowy plik KPP i baza-pomost jako źródło stanu „przed".
Zestaw zmian ma format K4, respektuje regułę pól wielokrotnych i listę odrzuconych.
"""

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from kod import zrodlo as kod_zrodlo
from kod.aktualizacja import przygotuj_podmiany as pp
from kod.zrodla_otwarte.pola_wielokrotne import scal_ciagi
import shutil

KORZEN = Path(__file__).resolve().parents[3]
PROGRAM = [sys.executable, "-m", "kod.aktualizacja.przygotuj_podmiany"]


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


def _wiersz_kpp(kppid, nazwa, regon, nip, ulica, budynek, www="", telefon="", esp=""):
    p = [""] * 50
    p[0], p[1], p[2], p[6], p[7] = kppid, nazwa, "ACTIVE", regon, nip
    p[17], p[18], p[19], p[20], p[21] = "LUBELSKIE", "bialski", "Biała", "Biała", "21-500"
    p[24], p[25] = ulica, budynek
    p[45], p[47], p[48] = www, telefon, esp
    return ";".join(p)


def _baza_pomost(sciezka):
    polaczenie = sqlite3.connect(sciezka)
    polaczenie.execute(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, nazwa_norm TEXT,"
        " grupa TEXT, podgrupa TEXT, rodzaj TEXT,"
        " nip TEXT, regon TEXT, teryt_siedziby TEXT, wojewodztwo TEXT, powiat TEXT,"
        " gmina TEXT, miejscowosc TEXT, kod_pocztowy TEXT, ulica TEXT, telefon TEXT,"
        " faks TEXT, email TEXT, www TEXT, epuap TEXT, edoreczenia TEXT,"
        " potwierdzono TEXT NOT NULL DEFAULT '')")
    polaczenie.execute(
        "INSERT INTO karty (id, nazwa, grupa, rodzaj, nip, regon, wojewodztwo, powiat,"
        " gmina, miejscowosc, telefon, ulica, www, epuap)"
        " VALUES (1,'Urząd Gminy Biała','Administracja','Urzędy gmin','5213199092',"
        "'000111222','lubelskie','bialski','Biała','Biała','94 111 11 11','Rynek 1',"
        "'https://stara.example','/ug/StaraSkrytka')")
    polaczenie.commit()
    polaczenie.close()


def _zrodlo_z_bazy(baza, katalog_danych):
    """Najmniejsze źródło prawdy (K4) z bazy-pomostu: jedna gałąź, karty z dziećmi.

    Po scaleniu części 4 bieg czyta stan wyłącznie ze źródła prawdy (`kod.zrodlo`),
    więc próby stawiają je z tych samych wierszy, które niesie baza-pomost.
    """
    zrodlo = Path(katalog_danych) / "zrodlo-prawdy"
    galaz = zrodlo / "proba"
    galaz.mkdir(parents=True, exist_ok=True)
    polaczenie = sqlite3.connect(baza)
    polaczenie.row_factory = sqlite3.Row
    tabele = {w[0] for w in polaczenie.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    dzieci: dict[tuple[str, int], list[dict]] = {}
    for tabela in ("komorki", "osoby"):
        if tabela in tabele:
            for w in polaczenie.execute("SELECT * FROM %s ORDER BY id" % tabela):
                dzieci.setdefault((tabela, w["instytucja_id"]), []).append(dict(w))
    with (galaz / "instytucje.jsonl").open("w", encoding="utf-8") as plik:
        for w in polaczenie.execute("SELECT * FROM karty ORDER BY id"):
            obiekt = {"karta": dict(w),
                      "komorki": dzieci.get(("komorki", w["id"]), []),
                      "osoby": dzieci.get(("osoby", w["id"]), [])}
            plik.write(json.dumps(obiekt, ensure_ascii=False) + "\n")
    polaczenie.close()
    (zrodlo / "katalog.json").write_text(
        json.dumps({"galezie": [{"sciezka": "proba", "tree": "proba"}]}), encoding="utf-8")
    return zrodlo


def _otoczenie_proby(tmp_path, srodowisko=None):
    """Otoczenie próby z położeniami w `tmp_path` — nigdy odziedziczonymi z bramki.

    `setdefault` na kopii `os.environ` zostawiał `DANACO_INSTYTUCJE_DANE` z otoczenia;
    pod bramką, która wskazuje nim prawdziwe repozytorium danych, próba nadpisywała
    `dane/zrodlo-prawdy/katalog.json` (19.09.2026). Zmienne położeń równe
    odziedziczonym odpadają; zostają tylko ustawione jawnie przez wołającego.
    """
    zrodlo = dict(os.environ if srodowisko is None else srodowisko)
    wynik = {k: v for k, v in zrodlo.items()
             if not (k.startswith("DANACO_INSTYTUCJE_") and os.environ.get(k) == v)}
    wynik.setdefault("DANACO_INSTYTUCJE_DANE", str(tmp_path / "dane"))
    wynik.setdefault("DANACO_INSTYTUCJE_KANDYDAT", str(tmp_path / "rob"))
    return wynik


def _program(tmp_path, argumenty, baza=None, srodowisko=None):
    """Bieg jako moduł pakietu (pkt 66) ze źródłem prawdy postawionym z bazy-pomostu."""
    srodowisko = _otoczenie_proby(tmp_path, srodowisko)
    if baza is not None:
        _zrodlo_z_bazy(baza, srodowisko["DANACO_INSTYTUCJE_DANE"])
    return subprocess.run([*PROGRAM, *argumenty], capture_output=True, text=True,
                          check=False, cwd=KORZEN, env=srodowisko)


def _uruchom(tmp_path, extra=None):
    plik_kpp = tmp_path / "export_gov.csv"
    plik_kpp.write_text("\n".join([
        NAGLOWEK,
        _wiersz_kpp("KPP1", "Urząd Gminy Biała", "000111222", "5213199092",
                    "ul. Nowa", "5", www="https://nowa.example",
                    telefon="(22) 270-70-69", esp="/ug/NowaSkrytka"),
    ]), encoding="utf-8")
    baza = tmp_path / "zrodlo.db"
    _baza_pomost(baza)
    wyjscie = tmp_path / "wyj"
    argumenty = ["--bieg", "TEST1", "--wyjscie", str(wyjscie), "--kpp", str(plik_kpp),
                 "--baza", str(baza), "--bez-pobierania"]
    if extra:
        argumenty += extra
    proces = _program(tmp_path, argumenty, baza=baza)
    assert proces.returncode == 0, proces.stderr
    return wyjscie, json.loads(proces.stdout)


def _zestaw(wyjscie):
    plik = wyjscie / "zestaw-zmian-TEST1.jsonl"
    return [json.loads(w) for w in plik.read_text(encoding="utf-8").splitlines() if w.strip()]


def test_zestaw_ma_format_kontraktu(tmp_path):
    wyjscie, _ = _uruchom(tmp_path)
    wiersze = _zestaw(wyjscie)
    assert wiersze
    pola = {"id_zmiany", "tabela", "klucz", "pole", "przed", "po",
            "zrodlo_domena", "dowod", "ustalono", "autor", "uwagi"}
    for wiersz in wiersze:
        assert pola <= set(wiersz)
        assert wiersz["zrodlo_domena"] == "dane.gov.pl"


def test_pole_pojedyncze_zastapione(tmp_path):
    wyjscie, _ = _uruchom(tmp_path)
    ulica = [w for w in _zestaw(wyjscie) if w["pole"] == "ulica"]
    assert ulica and ulica[0]["przed"] == "Rynek 1" and ulica[0]["po"] == "Nowa 5"


def test_telefon_w_zapisie_kanonicznym(tmp_path):
    wyjscie, _ = _uruchom(tmp_path)
    telefon = [w for w in _zestaw(wyjscie) if w["pole"] == "telefon"]
    assert telefon and telefon[0]["po"] == "+48 22 270 70 69"


def test_pole_wielokrotne_laczone_wedle_pkt87(tmp_path):
    wyjscie, _ = _uruchom(tmp_path)
    www = [w for w in _zestaw(wyjscie) if w["pole"] == "www"]
    # Stara wartość niepotwierdzona zastąpiona nową, liczba wartości nie rośnie.
    assert www and www[0]["po"] == "https://nowa.example"


def test_odrzucona_podmiana_jest_pomijana(tmp_path):
    lista = tmp_path / "odrzucone.jsonl"
    lista.write_text(json.dumps(
        {"tabela": "karty", "klucz": "1", "pole": "ulica", "po": "Nowa 5"},
        ensure_ascii=False) + "\n", encoding="utf-8")
    wyjscie, podsumowanie = _uruchom(tmp_path, ["--odrzucone", str(lista)])
    ulica = [w for w in _zestaw(wyjscie) if w["pole"] == "ulica"]
    assert ulica == []
    assert podsumowanie["podmian_pominietych_odrzuconych"] >= 1


def test_podsumowanie_liczy_pominiete_bez_dopasowania(tmp_path):
    wyjscie, podsumowanie = _uruchom(tmp_path)
    assert "kart_pominietych_bez_dopasowania" in podsumowanie
    assert podsumowanie["kart_dopasowanych"] == 1
    assert (wyjscie / "podsumowanie-TEST1.json").exists()


def test_telefon_nie_gubi_numeru():
    """Podmiana na jeden numer ze źródła nie może skasować drugiego (pkt 87)."""
    przed = {"id": 1, "telefon": "+48 22 111 11 11, +48 800 000 000"}
    kpp = {"telefon": "+48 22 222 22 22"}
    wiersze = pp.podmiany_karty(przed, kpp, "B", "d")
    tel = [w for w in wiersze if w["pole"] == "telefon"][0]
    assert "+48 800 000 000" in tel["po"]
    assert "+48 22 222 22 22" in tel["po"]


def test_regon_niepoprawny_nie_jest_proponowany():
    przed = {"id": 1, "regon": ""}
    assert pp.podmiany_karty(przed, {"regon": "12345"}, "B", "d") == []
    wiersze = pp.podmiany_karty(przed, {"regon": "123456789"}, "B", "d")
    assert wiersze and wiersze[0]["pole"] == "regon"


def test_wojewodztwo_tylko_wielkosc_liter_bez_podmiany():
    przed = {"id": 1, "wojewodztwo": "mazowieckie"}
    assert pp.podmiany_karty(przed, {"wojewodztwo": "MAZOWIECKIE"}, "B", "d") == []


def test_podmiany_komorki_nie_rusza_nazwy():
    przed = {"id": 77, "instytucja_id": 5, "numer": "I", "nazwa": "I Wydział Cywilny",
             "telefon": "22 000 00 00", "email": ""}
    ze_strony = {"nazwa": "Inna nazwa", "telefon": "22 999 99 99",
                 "email": "wydzial@sad.gov.pl"}
    wiersze = pp.podmiany_komorki(przed, ze_strony, "B", "d", "sad.gov.pl")
    pola = {w["pole"] for w in wiersze}
    assert "nazwa" not in pola
    assert "telefon" in pola and "email" in pola
    # Klucz to jednoznaczny id komórki (zarzut Z11), nie para instytucja/numer.
    assert all(w["klucz"] == "77" for w in wiersze)
    assert all(w["zrodlo_domena"] == "sad.gov.pl" for w in wiersze)


def test_podmiany_osoby_zmienia_obsade():
    przed = {"id": 12, "instytucja_id": 5, "funkcja": "Przewodniczący Wydziału",
             "imie": "Jan", "nazwisko": "Kowalski", "telefon": ""}
    ze_strony = {"imie": "Ewa", "nazwisko": "Nowak", "telefon": "22 1"}
    wiersze = pp.podmiany_osoby(przed, ze_strony, "B", "d", "sad.gov.pl")
    pola = {w["pole"]: w for w in wiersze}
    assert pola["imie"]["po"] == "Ewa" and pola["nazwisko"]["po"] == "Nowak"
    assert pola["telefon"]["po"] == "22 1"
    assert all(w["klucz"] == "12" for w in wiersze)


def test_podmiany_osoby_ta_sama_obsada_bez_zmian():
    przed = {"id": 12, "instytucja_id": 5, "funkcja": "Prezes", "imie": "Jan",
             "nazwisko": "Kowalski"}
    ze_strony = {"imie": "Jan", "nazwisko": "Kowalski"}
    assert pp.podmiany_osoby(przed, ze_strony, "B", "d", "sad.gov.pl") == []


def test_dwaj_wiceprezesi_bez_zmian_zero_podmian(tmp_path, monkeypatch):
    """Zarzut Z11: dwóch wiceprezesów bez zmian na stronie → 0 podmian.

    Klucz po `id` osoby, nie po (instytucja_id, funkcja), więc dwie osoby o tej
    samej funkcji się nie zlewają.
    """
    baza = tmp_path / "z.db"
    p = sqlite3.connect(baza)
    p.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY)")
    p.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
              " numer TEXT, nazwa TEXT, telefon TEXT, faks TEXT, email TEXT, www TEXT,"
              " przewodniczacy TEXT, ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT)")
    p.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
              " funkcja TEXT, imie TEXT, nazwisko TEXT, telefon TEXT, email TEXT)")
    p.execute("INSERT INTO osoby VALUES (1,5,'Wiceprezes Sądu','Jan','Kowalski','','')")
    p.execute("INSERT INTO osoby VALUES (2,5,'Wiceprezes Sądu','Anna','Nowak','','')")
    p.execute("INSERT INTO karty (id) VALUES (5)")
    p.commit(); p.close()
    zrodlo = _zrodlo_z_bazy(baza, tmp_path / "dane")
    monkeypatch.setattr(kod_zrodlo, "korzen", lambda: str(zrodlo))
    zrodlo_osob = [
        {"id": 1, "funkcja": "Wiceprezes Sądu", "imie": "Jan", "nazwisko": "Kowalski"},
        {"id": 2, "funkcja": "Wiceprezes Sądu", "imie": "Anna", "nazwisko": "Nowak"},
    ]
    wiersze, _ = pp.policz_komorki_osoby(str(baza), [], zrodlo_osob, "B", set())
    assert wiersze == []


def test_komorki_z_pustym_numerem_sie_nie_zlewaja(tmp_path, monkeypatch):
    """Zarzut Z11: komórki z pustym numerem nie mogą trafiać pod jeden klucz."""
    baza = tmp_path / "z.db"
    p = sqlite3.connect(baza)
    p.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY)")
    p.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
              " numer TEXT, nazwa TEXT, telefon TEXT, faks TEXT, email TEXT, www TEXT,"
              " przewodniczacy TEXT, ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT)")
    p.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
              " funkcja TEXT, imie TEXT, nazwisko TEXT, telefon TEXT, email TEXT)")
    p.execute("INSERT INTO komorki (id,instytucja_id,numer,telefon) VALUES (10,5,'','11 111')")
    p.execute("INSERT INTO komorki (id,instytucja_id,numer,telefon) VALUES (11,5,'','22 222')")
    p.execute("INSERT INTO karty (id) VALUES (5)")
    p.commit(); p.close()
    zrodlo = _zrodlo_z_bazy(baza, tmp_path / "dane")
    monkeypatch.setattr(kod_zrodlo, "korzen", lambda: str(zrodlo))
    zrodlo_kom = [{"id": 10, "telefon": "11 999 99 99"}]
    wiersze, _ = pp.policz_komorki_osoby(str(baza), zrodlo_kom, [], "B", set())
    # Podmiana dotyczy wyłącznie komórki 10 — 11 nie została z nią zlana.
    assert {w["klucz"] for w in wiersze} == {"10"}


def test_wejscie_wciaga_komorki_i_osoby(tmp_path):
    """Wejście K4 z opcjonalnym źródłem stron: podmiany wydziałów i osób trafiają

    do tego samego zestawu, z domeną instytucji (nie dane.gov.pl).
    """
    baza = tmp_path / "z.db"
    polaczenie = sqlite3.connect(baza)
    polaczenie.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT,"
                       " nazwa_norm TEXT, grupa TEXT, podgrupa TEXT, rodzaj TEXT,"
                       " nip TEXT, regon TEXT, teryt_siedziby TEXT,"
                       " wojewodztwo TEXT, powiat TEXT, gmina TEXT, miejscowosc TEXT,"
                       " kod_pocztowy TEXT, ulica TEXT, telefon TEXT, faks TEXT,"
                       " email TEXT, www TEXT, epuap TEXT, edoreczenia TEXT,"
                       " potwierdzono TEXT NOT NULL DEFAULT '')")
    polaczenie.execute("INSERT INTO karty (id, nazwa) VALUES (5,'Sąd Rejonowy X')")
    polaczenie.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY,"
                       " instytucja_id INTEGER, numer TEXT,"
                       " nazwa TEXT, telefon TEXT, faks TEXT, email TEXT, www TEXT,"
                       " przewodniczacy TEXT, ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT)")
    polaczenie.execute("INSERT INTO komorki (id, instytucja_id, numer, nazwa, telefon)"
                       " VALUES (33,5,'I','I Wydział Cywilny','22 000 00 00')")
    polaczenie.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
                       " funkcja TEXT, imie TEXT, nazwisko TEXT, telefon TEXT, email TEXT)")
    polaczenie.execute("INSERT INTO osoby (id, instytucja_id, funkcja, imie, nazwisko)"
                       " VALUES (44,5,'Przewodniczący Wydziału','Jan','Kowalski')")
    polaczenie.commit()
    polaczenie.close()

    kom = tmp_path / "kom.jsonl"
    kom.write_text(json.dumps({"id": 33, "instytucja_id": 5, "numer": "I",
                               "telefon": "22 999 99 99", "zrodlo_domena": "sr.gov.pl",
                               "dowod": "https://sr.gov.pl/wydzialy"}, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    os_ = tmp_path / "os.jsonl"
    os_.write_text(json.dumps({"id": 44, "instytucja_id": 5, "funkcja": "Przewodniczący Wydziału",
                               "imie": "Ewa", "nazwisko": "Nowak", "zrodlo_domena": "sr.gov.pl"},
                              ensure_ascii=False) + "\n", encoding="utf-8")
    plik_kpp = tmp_path / "export_gov.csv"
    plik_kpp.write_text(NAGLOWEK + "\n", encoding="utf-8")
    wyjscie = tmp_path / "w"
    proces = _program(
        tmp_path,
        ["--bieg", "TEST1", "--wyjscie", str(wyjscie),
         "--kpp", str(plik_kpp), "--baza", str(baza), "--bez-pobierania",
         "--komorki-zrodlo", str(kom), "--osoby-zrodlo", str(os_)],
        baza=baza)
    assert proces.returncode == 0, proces.stderr
    wiersze = _zestaw(wyjscie)
    tabele = {w["tabela"] for w in wiersze}
    assert "komorki" in tabele and "osoby" in tabele
    assert all(w["zrodlo_domena"] == "sr.gov.pl" for w in wiersze)


# --- Format wartości sprowadzony do zapisu bazy przed porównaniem (zarzut Z5) ---

def test_ulica_sam_numer_nie_zastepuje_adresu():
    """Ulica ze źródła złożona z samego numeru nie pogarsza pełnego adresu."""
    przed = {"id": 1, "ulica": "Czerwony Bór 2"}
    assert pp.podmiany_karty(przed, {"ulica": "2"}, "B", "d") == []


def test_telefon_z_numerem_wewnetrznym_nie_gubi_go():
    przed = {"id": 1, "telefon": "+48 63 240 11 11 wew. 154"}
    wiersze = pp.podmiany_karty(przed, {"telefon": "+48 63 240 11 11"}, "B", "d")
    assert [w for w in wiersze if w["pole"] == "telefon"] == []


def test_telefon_z_objasnieniem_nie_jest_podmieniany():
    przed = {"id": 1, "telefon": "+48 22 330 03 30 (z komórkowych); +48 801 055 055"}
    wiersze = pp.podmiany_karty(przed, {"telefon": "+48 22 330 03 30"}, "B", "d")
    assert [w for w in wiersze if w["pole"] == "telefon"] == []


def test_www_ten_sam_host_bez_podmiany():
    przed = {"id": 1, "www": "https://www.abw.gov.pl/"}
    wiersze = pp.podmiany_karty(przed, {"www": "www.abw.gov.pl/pl/"}, "B", "d")
    assert [w for w in wiersze if w["pole"] == "www"] == []


def test_www_dopisany_ma_schemat():
    przed = {"id": 1, "www": ""}
    wiersze = pp.podmiany_karty(przed, {"www": "gmina.example.pl"}, "B", "d")
    www = [w for w in wiersze if w["pole"] == "www"][0]
    assert www["po"].startswith("https://")


# --- Potwierdzenie czytane ze stanu „przed" (zarzut Z2) ---

def test_data_potwierdzono_nie_chroni_wartosci():
    """Sama data rodowodu karty (`potwierdzono`) nie jest potwierdzeniem przez

    stronę — nieaktualny host jest zastępowany, nie dopisywany (zarzut R3).
    """
    przed = {"id": 1, "www": "https://stara.example.pl", "potwierdzono": "2026-09-14"}
    wiersze = pp.podmiany_karty(przed, {"www": "https://nowa.example.pl"}, "B", "d")
    www = [w for w in wiersze if w["pole"] == "www"][0]
    assert www["po"] == "https://nowa.example.pl"
    assert ";" not in www["po"]


def test_niepotwierdzona_wartosc_www_jest_zastepowana():
    """Bez potwierdzenia najdłużej niepotwierdzona wartość jest zastępowana."""
    przed = {"id": 1, "www": "https://stara.example.pl"}
    wiersze = pp.podmiany_karty(przed, {"www": "https://nowa.example.pl"}, "B", "d")
    www = [w for w in wiersze if w["pole"] == "www"][0]
    assert www["po"] == "https://nowa.example.pl"


def test_potwierdzone_jawne_z_pola_przed():
    """Format K4: karta niesie `potwierdzone` = {pole: [wartości]} (część 4)."""
    przed = {"id": 1, "www": "https://a.example.pl",
             "potwierdzone": {"www": ["https://a.example.pl"]}}
    wiersze = pp.podmiany_karty(przed, {"www": "https://b.example.pl"}, "B", "d")
    www = [w for w in wiersze if w["pole"] == "www"][0]
    assert "a.example.pl" in www["po"] and "b.example.pl" in www["po"]


def test_potwierdzone_z_datami_wybiera_najdawniej(tmp_path):
    """Reguła Operatora 19.09.2026 (zarzut R3): wartość ze źródła zastępuje jedną
    z dotychczasowych — potwierdzoną najdawniej — a liczba wartości nie maleje.

    Karta ma dwa adresy www, oba potwierdzone, z datami w odwrotnej kolejności
    niż pozycje (pierwszy potwierdzony najświeżej, drugi najdawniej). Źródło (KPP)
    wnosi nowy adres bez podobieństwa — zastąpiony zostaje potwierdzony najdawniej
    (b.pl, 2019), a nie pierwszy w komórce ani trzeci dopisany.
    """
    przed = {"id": 1, "www": "https://a.pl; https://b.pl",
             "potwierdzone": {"www": {"https://a.pl": "2025-01-01",
                                      "https://b.pl": "2019-01-01"}}}
    wiersze = pp.podmiany_karty(
        przed, {"www": "https://nowa-strona.gov.pl"}, "B", "d")
    www = [w for w in wiersze if w["pole"] == "www"]
    assert www and www[0]["po"] == "https://a.pl; https://nowa-strona.gov.pl"

    # To samo wprost przez scal_ciagi, z datami w odwrotnej kolejności niż pozycje.
    nowy, zmiany = scal_ciagi(
        "https://a.pl; https://b.pl", ["https://nowa-strona.gov.pl"], rodzaj="url",
        potwierdzone={"a.pl": "2025-01-01", "b.pl": "2019-01-01"})
    assert nowy == "https://a.pl; https://nowa-strona.gov.pl"
    assert zmiany == [("https://b.pl", "https://nowa-strona.gov.pl")]


def test_potwierdzone_pola_czyta_daty():
    """`_potwierdzone_pola` przyjmuje słownik wartość → data i listę pozycji."""
    przed_dict = {"potwierdzone": {"www": {"https://a.pl": "2025-01-01"}}}
    wynik = pp._potwierdzone_pola(przed_dict, "www")
    assert wynik == {"a.pl": "2025-01-01"}
    przed_lista = {"potwierdzone": {"www": [{"wartosc": "https://a.pl",
                                             "data": "2024-06-01"}]}}
    assert pp._potwierdzone_pola(przed_lista, "www") == {"a.pl": "2024-06-01"}
    przed_stara = {"potwierdzone": {"www": ["https://a.pl"]}}
    assert pp._potwierdzone_pola(przed_stara, "www") == {"a.pl": None}


def test_dowod_niesie_kppid_i_wiersz(tmp_path):
    przed = {"id": 1, "www": ""}
    rekord = {"www": "https://x.pl", "kpp_id": "KPPP1", "wiersz_zrodla": 42}
    wiersze = pp.podmiany_karty(przed, rekord, "B", "Katalog Podmiotów Publicznych")
    assert "KPPID KPPP1" in wiersze[0]["dowod"]
    assert "wiersz oryginału 42" in wiersze[0]["dowod"]


# --- Źródło prawdy (kod.zrodlo), bez cichego przełączenia na bazę (zarzut Z7) ---

def test_wejscie_ze_zrodlem_prawdy_konczy_sie_kodem_0(tmp_path):
    """Bieg czyta karty przez `kod.zrodlo.wczytaj` ze źródła prawdy i daje kod 0."""
    zrodlo = tmp_path / "dane" / "zrodlo-prawdy"
    (zrodlo / "proba").mkdir(parents=True)
    (zrodlo / "katalog.json").write_text(
        json.dumps({"galezie": [{"sciezka": "proba", "tree": "proba"}]}), encoding="utf-8")
    (zrodlo / "proba" / "instytucje.jsonl").write_text(json.dumps(
        {"karta": {"id": 1, "nazwa": "X", "www": "https://stara.example"}}) + "\n",
        encoding="utf-8")
    plik_kpp = tmp_path / "export_gov.csv"
    plik_kpp.write_text(NAGLOWEK + "\n", encoding="utf-8")
    proces = _program(tmp_path, ["--bieg", "T", "--wyjscie", str(tmp_path / "w"),
                                 "--kpp", str(plik_kpp), "--bez-pobierania"])
    assert proces.returncode == 0, proces.stderr
    assert '"kart_w_zrodle": 1' in proces.stdout


def test_blad_zrodla_nie_przelacza_po_cichu_na_baze(tmp_path):
    """Niesprawne źródło prawdy (brak `katalog.json`) przerywa bieg, choć jest
    baza-pomost — bieg nie przełącza się po cichu na bazę (Z7)."""
    (tmp_path / "dane" / "zrodlo-prawdy").mkdir(parents=True)
    plik_kpp = tmp_path / "export_gov.csv"
    plik_kpp.write_text(NAGLOWEK + "\n", encoding="utf-8")
    baza = tmp_path / "zrodlo.db"
    _baza_pomost(baza)
    proces = _program(tmp_path, ["--bieg", "T", "--wyjscie", str(tmp_path / "w"),
                                 "--kpp", str(plik_kpp), "--baza", str(baza),
                                 "--bez-pobierania"])
    assert proces.returncode != 0
    assert "katalog.json" in proces.stderr


# --- Ulica: porównanie bez względu na wielkość liter i przedrostek (zarzut R2) ---

def test_ulica_rozna_tylko_wielkoscia_liter_bez_podmiany():
    przed = {"id": 1, "ulica": "Warszawska 38A"}
    wiersze = pp.podmiany_karty(przed, {"ulica": "Warszawska 38a"}, "B", "d")
    assert [w for w in wiersze if w["pole"] == "ulica"] == []


def test_ulica_rozna_tylko_przedrostkiem_bez_podmiany():
    przed = {"id": 1, "ulica": "Plac Wolności 6"}
    wiersze = pp.podmiany_karty(przed, {"ulica": "pl. Plac Wolności 6"}, "B", "d")
    assert [w for w in wiersze if w["pole"] == "ulica"] == []


def test_ulica_pelne_slowo_wobec_skrotu_bez_podmiany():
    """„Plac Niepodległości 1" wobec „pl. Niepodległości 1" — jeden adres (R2)."""
    przed = {"id": 1, "ulica": "Plac Niepodległości 1"}
    wiersze = pp.podmiany_karty(przed, {"ulica": "pl. Niepodległości 1"}, "B", "d")
    assert [w for w in wiersze if w["pole"] == "ulica"] == []


def test_ulica_zapis_przecinkowy_bez_podmiany():
    """„Wolności, plac 12A" wobec „Plac Wolności 12A" — jeden adres (R2)."""
    przed = {"id": 1, "ulica": "Wolności, plac 12A"}
    wiersze = pp.podmiany_karty(przed, {"ulica": "Plac Wolności 12A"}, "B", "d")
    assert [w for w in wiersze if w["pole"] == "ulica"] == []


def test_ulica_diakrytyki_sa_prawdziwa_zmiana():
    """Poprawka pisowni ze źródła — dodanie polskich znaków — to prawdziwa
    podmiana, nie pozorna (regresja R2): „Plac Wolnosci 1" → „Plac Wolności 1",
    „Głowna 67" → „Główna 67". Zdejmowanie diakrytyków gasiło te poprawki."""
    przed = {"id": 1, "ulica": "Plac Wolnosci 1"}
    wiersze = pp.podmiany_karty(przed, {"ulica": "Plac Wolności 1"}, "B", "d")
    ulica = [w for w in wiersze if w["pole"] == "ulica"]
    assert ulica and ulica[0]["po"] == "Plac Wolności 1"

    przed = {"id": 2, "ulica": "Głowna 67"}
    wiersze = pp.podmiany_karty(przed, {"ulica": "Główna 67"}, "B", "d")
    ulica = [w for w in wiersze if w["pole"] == "ulica"]
    assert ulica and ulica[0]["po"] == "Główna 67"


def test_ulica_rozny_numer_wciaz_podmiana():
    """Ta sama ulica, inny numer — to prawdziwa podmiana (kontrola R2)."""
    przed = {"id": 1, "ulica": "Plac Wolności 6"}
    wiersze = pp.podmiany_karty(przed, {"ulica": "pl. Wolności 8"}, "B", "d")
    assert [w for w in wiersze if w["pole"] == "ulica"] != []


# --- Źródło prawdy: błąd wnętrza modułu nie przełącza po cichu na bazę (R7) ---

def test_blad_wewnetrzny_zrodla_bez_pythonpath_przerywa_bieg(tmp_path):
    """`kod/zrodlo` z uszkodzonym importem wewnętrznym: bez PYTHONPATH bieg

    zawodzi (kod ≠ 0), zamiast po cichu czytać bazę (zarzut R7). Moduł leży
    w skopiowanym drzewie `kod/`, uruchamianym jako pakiet z katalogu kopii.
    """
    kod_kopia = tmp_path / "kod"
    shutil.copytree(KORZEN / "kod", kod_kopia,
                    ignore=shutil.ignore_patterns("__pycache__"))
    zrodlo = kod_kopia / "zrodlo"
    zrodlo.mkdir(exist_ok=True)
    (zrodlo / "__init__.py").write_text(
        "import nieistniejacy_modul_wewnetrzny\n", encoding="utf-8")
    plik_kpp = tmp_path / "export_gov.csv"
    plik_kpp.write_text(NAGLOWEK + "\n", encoding="utf-8")
    baza = tmp_path / "zrodlo.db"
    _baza_pomost(baza)
    srodowisko = {k: v for k, v in _otoczenie_proby(tmp_path).items() if k != "PYTHONPATH"}
    proces = subprocess.run(
        [*PROGRAM, "--bieg", "T", "--wyjscie", str(tmp_path / "w"), "--kpp", str(plik_kpp),
         "--baza", str(baza), "--bez-pobierania"],
        capture_output=True, text=True, check=False, env=srodowisko, cwd=tmp_path)
    assert proces.returncode != 0
    assert "nieistniejacy_modul_wewnetrzny" in proces.stderr


# --- Lista odrzuconych z położenia domyślnego, bez --odrzucone (zarzut R9) ---

def test_odrzucona_z_polozenia_domyslnego_bez_flagi(tmp_path):
    """Bieg bez `--odrzucone` czyta listę z położenia domyślnego (zarzut R9).

    Położenie wskazane zmienną `DANACO_INSTYTUCJE_ODRZUCONE` — lista tymczasowa,
    izolowana od katalogu pracy; KATALOG_KANDYDATA także izolowane zmienną środowiskową.
    """
    plik_kpp = tmp_path / "export_gov.csv"
    plik_kpp.write_text("\n".join([
        NAGLOWEK,
        _wiersz_kpp("KPP1", "Urząd Gminy Biała", "000111222", "5213199092",
                    "ul. Nowa", "5"),
    ]), encoding="utf-8")
    baza = tmp_path / "zrodlo.db"
    _baza_pomost(baza)
    odrzucone = tmp_path / "odrzucone.jsonl"
    odrzucone.write_text(json.dumps(
        {"tabela": "karty", "klucz": "1", "pole": "ulica", "po": "Nowa 5"},
        ensure_ascii=False) + "\n", encoding="utf-8")
    wyjscie = tmp_path / "wyj"
    srodowisko = dict(os.environ,
                      DANACO_INSTYTUCJE_ODRZUCONE=str(odrzucone),
                      DANACO_INSTYTUCJE_KANDYDAT=str(tmp_path / "rob"),
                      DANACO_INSTYTUCJE_DANE=str(tmp_path / "dane"))
    proces = _program(
        tmp_path,
        ["--bieg", "TEST1", "--wyjscie", str(wyjscie),
         "--kpp", str(plik_kpp), "--baza", str(baza), "--bez-pobierania"],
        baza=baza, srodowisko=srodowisko)
    assert proces.returncode == 0, proces.stderr
    podsumowanie = json.loads(proces.stdout)
    ulica = [w for w in _zestaw(wyjscie) if w["pole"] == "ulica"]
    assert ulica == []
    assert podsumowanie["podmian_pominietych_odrzuconych"] >= 1
    assert podsumowanie["lista_odrzucen"] == str(odrzucone)


def test_proba_nie_dziedziczy_polozenia_danych(tmp_path, monkeypatch):
    """Pod bramką (`DANACO_INSTYTUCJE_DANE` w otoczeniu) próba pisze wyłącznie w tmp_path."""
    prawdziwe = tmp_path / "prawdziwe-dane"
    monkeypatch.setenv("DANACO_INSTYTUCJE_DANE", str(prawdziwe))
    monkeypatch.setenv("DANACO_INSTYTUCJE_KANDYDAT", str(tmp_path / "prawdziwe-robocze"))
    otoczenie = _otoczenie_proby(tmp_path / "proba")
    assert otoczenie["DANACO_INSTYTUCJE_DANE"] == str(tmp_path / "proba" / "dane")
    assert otoczenie["DANACO_INSTYTUCJE_KANDYDAT"] == str(tmp_path / "proba" / "rob")
    baza = tmp_path / "zrodlo.db"
    _baza_pomost(baza)
    _zrodlo_z_bazy(baza, otoczenie["DANACO_INSTYTUCJE_DANE"])
    assert not prawdziwe.exists()

