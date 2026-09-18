"""Powierzchnia dla asystenta: manifest, słownik, otwarcia, pusty wynik.

Manifest opisuje trasy usługi. Trasa dołożona bez wpisu w manifeście jest dla
asystenta niewidoczna, a wpis bez trasy — obietnicą bez pokrycia; dlatego
pierwszy test porównuje jedno z drugim.
"""

import re
import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "szukaj"))

import asystent  # noqa: E402


def test_manifest_zgadza_sie_z_trasami_uslugi():
    tresc = (KORZEN / "produkcja" / "usluga" / "api_szukaj.py").read_text(encoding="utf-8")
    trasy_uslugi = set(re.findall(r'^\s*"(/[a-z]+)":', tresc, re.M))
    trasy_manifestu = {n["trasa"].split()[-1] for n in asystent.MANIFEST["narzedzia"]}
    # `/stan` i `/zdrowie` służą maszynie, nie asystentowi — manifestu nie dotyczą.
    pominiete = {"/stan", "/zdrowie"}
    assert trasy_manifestu <= trasy_uslugi, \
        "manifest obiecuje trasę, której usługa nie ma: %s" % (
            trasy_manifestu - trasy_uslugi)
    assert (trasy_uslugi - pominiete) <= trasy_manifestu, \
        "usługa ma trasę, o której manifest milczy: %s" % (
            trasy_uslugi - pominiete - trasy_manifestu)


def test_kazde_narzedzie_ma_opis_i_zwraca():
    for narzedzie in asystent.MANIFEST["narzedzia"]:
        assert narzedzie["opis"].strip()
        assert narzedzie["zwraca"].strip()
        assert narzedzie["nazwa"] == narzedzie["nazwa"].lower()


def test_otwarcia_wskazuja_istniejace_narzedzia():
    """Propozycja na start ma wołać narzędzie, które w manifeście jest."""
    nazwy = {n["nazwa"] for n in asystent.MANIFEST["narzedzia"]}
    otwarcia = asystent.otwarcia()
    assert otwarcia["powitanie"].strip()
    assert otwarcia["propozycje"]
    for propozycja in otwarcia["propozycje"]:
        assert propozycja["narzedzie"] in nazwy
        assert propozycja["tekst"].strip()


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "a.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " grupa TEXT, podgrupa TEXT DEFAULT '', tree TEXT DEFAULT '',"
        " wojewodztwo TEXT DEFAULT '', powiat TEXT DEFAULT '', miejscowosc TEXT);"
        "CREATE TABLE katalog (tree TEXT, grupa TEXT, rodzaj TEXT, liczba INTEGER);"
        "CREATE TABLE opisy_rodzajow (rodzaj TEXT PRIMARY KEY, sprawy TEXT,"
        " potocznie TEXT);")
    b.execute("INSERT INTO karty (id, nazwa, rodzaj, grupa, miejscowosc)"
              " VALUES (1,'Urząd Gminy Ruja','Urzędy gmin','Administracja','Ruja')")
    b.execute("INSERT INTO karty (id, nazwa, rodzaj, grupa, miejscowosc)"
              " VALUES (2,'Urząd Skarbowy w Legnicy','Urzędy skarbowe',"
              "'Krajowa administracja skarbowa','Legnica')")
    b.execute("INSERT INTO katalog VALUES ('g','Administracja','Urzędy gmin',1)")
    b.executemany("INSERT INTO opisy_rodzajow VALUES (?,?,?)",
                  [("Urzędy gmin", "dowód osobisty, meldunek", "gmina | wójt"),
                   ("Urzędy skarbowe", "PIT, zaświadczenie", "skarbówka")])
    b.commit()
    return b


def test_slownik_szuka_po_sprawie_i_po_nazwie_potocznej(tmp_path):
    baza = _baza(tmp_path)
    assert [r["rodzaj"] for r in asystent.slownik(baza, "dowód")] == ["Urzędy gmin"]
    assert [r["rodzaj"] for r in asystent.slownik(baza, "skarbówka")] == ["Urzędy skarbowe"]
    assert len(asystent.slownik(baza)) == 2


def test_pusty_wynik_nazywa_nieistniejacy_rodzaj(tmp_path):
    wyjasnienie = asystent.wyjasnij_puste(_baza(tmp_path), {"rodzaj": "Urzędy kosmiczne"})
    assert "nie występuje w katalogu" in wyjasnienie["przyczyna"]
    assert wyjasnienie["podpowiedzi"][0]["narzedzie"] == "slownik_rodzajow"


def test_pusty_wynik_rozpoznaje_zdanie_zamiast_slow(tmp_path):
    """Asystent, który wkleił pytanie w `q`, ma dostać wskazówkę, nie ciszę."""
    wyjasnienie = asystent.wyjasnij_puste(
        _baza(tmp_path), {"q": "gdzie wyrobię dowód osobisty w Poznaniu"})
    assert "zdaniem" in wyjasnienie["przyczyna"]
    assert wyjasnienie["podpowiedzi"][0]["narzedzie"] == "slownik_rodzajow"


def test_pusty_wynik_rozroznia_rodzaj_od_miejsca(tmp_path):
    wyjasnienie = asystent.wyjasnij_puste(
        _baza(tmp_path), {"rodzaj": "Urzędy gmin", "miejscowosc": "Legnica"})
    assert "osobno, ale nie razem" in wyjasnienie["przyczyna"]
    assert wyjasnienie["podpowiedzi"][0]["narzedzie"] == "najblizsze_instytucje"


def test_baza_bez_slownika_nie_wywraca_trasy(tmp_path):
    """Starsza baza nie ma tablicy opisów — słownik ma być pusty, nie wyjątkowy."""
    assert asystent.slownik(sqlite3.connect(tmp_path / "puste.db")) == []


def test_parametry_manifestu_zgadzaja_sie_z_biala_lista_uslugi():
    """Manifest obiecujący parametr, którego usługa nie zna, jest pułapką.

    Odbiór z 18.09.2026: manifest pomijał `tree`, `podgrupa` i `porzadek`,
    a klucze zbiorcze („szer, dl") podawał jako nazwy parametrów. Asystent
    wołałby trasę parametrem, na który dostanie 400.
    """
    import re
    tresc = (KORZEN / "produkcja" / "usluga" / "api_szukaj.py").read_text(encoding="utf-8")
    biala = {}
    for trasa, wykaz in re.findall(r'"(/[a-z]+)":\s*(\{[^}]*\})', tresc):
        biala[trasa] = set(re.findall(r'"([a-z_]+)"', wykaz))
    biala["/szukaj"] |= {"q", "limit", "offset", "szer", "dl", "porzadek",
                         "tree", "grupa", "podgrupa", "rodzaj", "wojewodztwo",
                         "powiat", "miejscowosc"}
    for narzedzie in asystent.MANIFEST["narzedzia"]:
        trasa = narzedzie["trasa"].split()[-1]
        znane = biala.get(trasa)
        if znane is None:
            continue
        obce = set(narzedzie["parametry"]) - znane
        assert not obce, "%s obiecuje parametry spoza białej listy: %s" % (
            narzedzie["nazwa"], sorted(obce))


def test_manifest_podaje_sufity_i_kody_bledow():
    """Asystent bez sufitów nie wie, kiedy przestać stronicować."""
    manifest = asystent.MANIFEST
    assert set(manifest["sufity"]) >= {"q", "limit", "offset"}
    assert set(manifest["bledy"]) >= {"400", "404"}
    assert "offset += limit" in manifest["stronicowanie"]


def test_wyjasnienie_pustki_obejmuje_kazdy_filtr(tmp_path):
    """Nieprawdziwa diagnoza jest gorsza od braku diagnozy."""
    baza = _baza(tmp_path)
    for pole in ("wojewodztwo", "powiat", "podgrupa", "tree"):
        wyjasnienie = asystent.wyjasnij_puste(baza, {pole: "nie ma takiego"})
        assert pole in wyjasnienie["przyczyna"], pole
