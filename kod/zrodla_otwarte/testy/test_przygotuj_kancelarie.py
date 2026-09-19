"""Scalenie odświeżonych adresów z rejestrów do zestawu kancelarii (pkt 38, zarzut R5).

Sprawdzamy, że gdy jest plik odświeżenia (`--rejestry`), zestaw bierze adres z rejestru
z dowodem wskazującym URL profilu, a wpisy niepobrane biorą adres z bazy z jawnym
oznaczeniem w dowodzie.
"""

import json
import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "zrodla_otwarte"))

import przygotuj_kancelarie as pk  # noqa: E402


def _baza(tmp_path):
    baza = tmp_path / "b.db"
    con = sqlite3.connect(baza)
    con.execute("CREATE TABLE adwokaci (numer_wpisu TEXT, imie TEXT, imie2 TEXT,"
                " nazwisko TEXT, status TEXT, izba TEXT, email TEXT, miejsca_wykonywania TEXT)")
    con.execute("CREATE TABLE radcowie_prawni (nazwisko TEXT, imiona TEXT, numer_wpisu TEXT,"
                " izba TEXT, miejscowosc TEXT, status TEXT)")
    con.execute("INSERT INTO adwokaci VALUES ('WAW/Adw/1','Jan','','Kowalski','Wykonujący zawód',"
                "'Warszawa','', '[{\"forma\": \"Kancelaria\", \"nazwa\": \"Kancelaria Adwokacka\","
                " \"ulica\": \"Stara 1\", \"kod_miejscowosc\": \"00-001 Warszawa\"}]')")
    con.execute("INSERT INTO adwokaci VALUES ('WAW/Adw/2','Anna','','Nowak','Wykonujący zawód',"
                "'Warszawa','', '[{\"forma\": \"Kancelaria\", \"nazwa\": \"Kancelaria Adwokacka\","
                " \"ulica\": \"Boczna 9\", \"kod_miejscowosc\": \"00-002 Warszawa\"}]')")
    con.execute("INSERT INTO radcowie_prawni VALUES ('WIRKOWSKA','PATRYCJA','WR-1',"
                "'OIRP','BIALYSTOK','Wykonuje zawód')")
    con.execute("INSERT INTO radcowie_prawni VALUES ('BEZADRESU','MAREK','WR-2',"
                "'OIRP','WARSZAWA','Wykonuje zawód')")
    con.commit()
    con.close()
    return baza


def _rejestry(tmp_path):
    kat = tmp_path / "rej"
    kat.mkdir()
    with (kat / "adwokaci.jsonl").open("w", encoding="utf-8") as plik:
        plik.write(json.dumps({
            "numer_wpisu": "WAW/Adw/1",
            "miejsca_wykonywania": [{"forma": "Kancelaria", "nazwa": "Kancelaria Adwokacka",
                                     "ulica": "Nowa 5", "kod_miejscowosc": "00-999 Warszawa"}],
            "url": "https://rejestradwokatow.pl/adwokat/kowalski-jan-1"},
            ensure_ascii=False) + "\n")
    with (kat / "radcowie.jsonl").open("w", encoding="utf-8") as plik:
        plik.write(json.dumps({
            "imie_nazwisko": "Patrycja Wirkowska", "ulica": "Wrocławska 53/8",
            "kod_pocztowy": "15-644", "miejscowosc": "bialystok",
            "nazwa_kancelarii": "Kancelaria Radcy Prawnego Patrycja Wirkowska",
            "url": "https://szukajradcy.pl/lawyers/rb_x"}, ensure_ascii=False) + "\n")
    return kat


def _wczytaj(sciezka):
    return [json.loads(w) for w in Path(sciezka).read_text(encoding="utf-8").splitlines() if w]


def test_zestaw_bierze_adres_z_rejestru_gdy_jest(tmp_path):
    baza = _baza(tmp_path)
    rej = _rejestry(tmp_path)
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy), "--rejestry", str(rej)])

    adw = _wczytaj(wy / "kancelarie-adwokackie.jsonl")
    po_numerze = {tuple(w["karta"]["numery_wpisu"]): w for w in adw}
    kowalski = po_numerze[("WAW/Adw/1",)]
    # Adres odświeżony z rejestru (Nowa 5, nie Stara 1), dowód z URL profilu.
    assert kowalski["karta"]["ulica"] == "Nowa 5"
    assert "rejestradwokatow.pl/adwokat/kowalski-jan-1" in kowalski["dowod"]
    assert "odświeżony z rejestru" in kowalski["dowod"]
    # Wpis niepobrany — adres z bazy, jawnie oznaczony w dowodzie.
    nowak = po_numerze[("WAW/Adw/2",)]
    assert nowak["karta"]["ulica"] == "Boczna 9"
    assert "adres z bazy" in nowak["dowod"]


def test_radca_odswiezony_dostaje_adres_a_niepobrany_z_bazy(tmp_path):
    baza = _baza(tmp_path)
    rej = _rejestry(tmp_path)
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy), "--rejestry", str(rej)])

    rad = _wczytaj(wy / "kancelarie-radcowskie.jsonl")
    wirk = [w for w in rad if "Wirkowska" in w["karta"]["nazwa"]]
    assert wirk, "brak karty Wirkowskiej"
    assert wirk[0]["karta"]["ulica"] == "Wrocławska 53/8"
    assert wirk[0]["karta"]["kod_pocztowy"] == "15-644"
    assert "szukajradcy.pl/lawyers/rb_x" in wirk[0]["dowod"]
    bez = [w for w in rad if "Bezadresu" in w["karta"]["nazwa"]]
    assert bez and bez[0]["karta"]["ulica"] == ""
    assert "adres z bazy" in bez[0]["dowod"]


def test_bez_rejestru_dziala_jak_dawniej(tmp_path):
    baza = _baza(tmp_path)
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy)])
    adw = _wczytaj(wy / "kancelarie-adwokackie.jsonl")
    assert adw and all("miejsca" not in w for w in adw)  # zestaw powstaje bez odświeżenia
    kowalski = [w for w in adw if w["karta"]["numery_wpisu"] == ["WAW/Adw/1"]][0]
    assert kowalski["karta"]["ulica"] == "Stara 1"  # adres z bazy, bez zmian
