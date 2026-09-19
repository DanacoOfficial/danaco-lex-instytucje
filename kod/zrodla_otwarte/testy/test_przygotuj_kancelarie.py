"""Scalenie odświeżonych danych z rejestrów do zestawu kancelarii (pkt 38, zarzut R5).

Adwokaci: adres z profilu (dopasowanie po numerze wpisu, także wersalikami — R5a).
Radcowie: miejscowość z wykazu zbiorczego rejestrradcow.pl, dopasowanie po numerze
wpisu z kontrolą izby (imiennicy nie mieszają się — R5d); miejscowość to nazwa (R5c).
"""

import json
import re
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
    # Numer w bazie z małą literą „Adw"; profil poda wersalikami „ADW" (zarzut R5a).
    con.execute("INSERT INTO adwokaci VALUES ('KAT/Adw/5','Anna','','Nowak','Wykonujący zawód',"
                "'Katowice','', '[{\"forma\": \"Kancelaria\", \"nazwa\": \"Kancelaria Adwokacka\","
                " \"ulica\": \"Boczna 9\", \"kod_miejscowosc\": \"40-002 Katowice\"}]')")
    # Dwaj imiennicy z różnych izb (zarzut R5d).
    con.execute("INSERT INTO radcowie_prawni VALUES ('DUDA','AGNIESZKA','WA-11395',"
                "'OIRP WARSZAWA','WARSZAWA','Wykonuje zawód')")
    con.execute("INSERT INTO radcowie_prawni VALUES ('DUDA','AGNIESZKA','KT3991',"
                "'OIRP KATOWICE','KATOWICE','Wykonuje zawód')")
    con.execute("INSERT INTO radcowie_prawni VALUES ('BEZADRESU','MAREK','WR-2',"
                "'OIRP WROCŁAW','WROCŁAW','Wykonuje zawód')")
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
            "cytat": "MIEJSCE WYKONYWANIA ZAWODU · Nowa 5 · 00-999 Warszawa",
            "url": "https://rejestradwokatow.pl/adwokat/kowalski-jan-1"},
            ensure_ascii=False) + "\n")
        plik.write(json.dumps({
            "numer_wpisu": "KAT/ADW/5",     # wersaliki — musi dopasować się do KAT/Adw/5
            "miejsca_wykonywania": [{"forma": "Kancelaria", "nazwa": "Kancelaria Adwokacka",
                                     "ulica": "Wesoła 3", "kod_miejscowosc": "40-999 Katowice"}],
            "cytat": "MIEJSCE WYKONYWANIA ZAWODU · Wesoła 3 · 40-999 Katowice",
            "url": "https://rejestradwokatow.pl/adwokat/nowak-anna-5"},
            ensure_ascii=False) + "\n")
    with (kat / "radcowie.jsonl").open("w", encoding="utf-8") as plik:
        for numer, izba, miasto, url in (
                ("WA-11395", "OIRP WARSZAWA", "WARSZAWA", "https://rejestrradcow.pl/Home/Index?page=1"),
                ("KT3991", "OIRP KATOWICE", "KATOWICE", "https://rejestrradcow.pl/Home/Index?page=2")):
            plik.write(json.dumps({
                "rejestr": "radcowie", "nazwisko": "DUDA", "imiona": "AGNIESZKA",
                "numer_wpisu": numer, "izba": izba, "miejscowosc": miasto,
                "stan": "Wykonuje zawód", "url": url,
                "cytat": "DUDA AGNIESZKA %s %s %s Wykonuje zawód" % (numer, izba, miasto),
                "dowod": "wykaz zbiorczy rejestrradcow.pl"}, ensure_ascii=False) + "\n")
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
    assert kowalski["karta"]["ulica"] == "Nowa 5"
    assert "rejestradwokatow.pl/adwokat/kowalski-jan-1" in kowalski["dowod"]
    assert "odświeżony z rejestru" in kowalski["dowod"]


def test_adwokat_numer_wersalikami_dopasowany(tmp_path):
    """R5a: profil z numerem „KAT/ADW/5" dopasowuje się do bazowego „KAT/Adw/5"."""
    baza = _baza(tmp_path)
    rej = _rejestry(tmp_path)
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy), "--rejestry", str(rej)])
    adw = _wczytaj(wy / "kancelarie-adwokackie.jsonl")
    nowak = [w for w in adw if w["karta"]["numery_wpisu"] == ["KAT/Adw/5"]][0]
    assert nowak["karta"]["ulica"] == "Wesoła 3"        # adres odświeżony, nie „Boczna 9"
    assert "odświeżony z rejestru" in nowak["dowod"]


def test_radcy_imiennicy_nie_mieszaja_sie(tmp_path):
    """R5d: dwaj radcowie „Agnieszka Duda" z różnych izb — każdy swój wpis, bez krzyża."""
    baza = _baza(tmp_path)
    rej = _rejestry(tmp_path)
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy), "--rejestry", str(rej)])
    rad = _wczytaj(wy / "kancelarie-radcowskie.jsonl")
    duda = {w["karta"]["numery_wpisu"][0]: w for w in rad
            if w["karta"]["numery_wpisu"] and w["karta"]["numery_wpisu"][0] in ("WA-11395", "KT3991")}
    assert set(duda) == {"WA-11395", "KT3991"}
    for w in duda.values():
        assert "odświeżony z rejestru" in w["dowod"]


def test_radca_wykonujacy_daje_karte_bez_miasta_izby(tmp_path):
    """Regresja Z14: nawet z --rejestry karta radcy nie dostaje miejscowości z wykazu
    (siedziby izby). Kontrola R5c liczona tylko na wartościach niepustych → brak slugów.
    """
    baza = _baza(tmp_path)
    rej = _rejestry(tmp_path)
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy), "--rejestry", str(rej)])
    rad = _wczytaj(wy / "kancelarie-radcowskie.jsonl")
    assert rad
    # Żadna karta radcy nie ma miejscowości (jq select(.karta.miejscowosc!="")|wc -l → 0).
    assert all(w["karta"]["miejscowosc"] == "" for w in rad)
    # R5c: wśród wartości niepustych żaden slug „a-z-”.
    niepuste = [w["karta"]["miejscowosc"] for w in rad if w["karta"]["miejscowosc"]]
    assert not [m for m in niepuste if re.fullmatch(r"[a-z-]+", m)]


def test_numer_niejednoznaczny_wypada_z_indeksu_i_idzie_do_wykazu(tmp_path):
    """R5d: numer w wykazie w dwóch wierszach (ta sama izba, dwie osoby) jest
    niejednoznaczny — nie odświeża karty i trafia do pliku wykazu."""
    baza = tmp_path / "b.db"
    con = sqlite3.connect(baza)
    con.execute("CREATE TABLE adwokaci (numer_wpisu TEXT, imie TEXT, imie2 TEXT,"
                " nazwisko TEXT, status TEXT, izba TEXT, email TEXT, miejsca_wykonywania TEXT)")
    con.execute("CREATE TABLE radcowie_prawni (nazwisko TEXT, imiona TEXT, numer_wpisu TEXT,"
                " izba TEXT, miejscowosc TEXT, status TEXT)")
    con.execute("INSERT INTO radcowie_prawni VALUES ('KACZMAREK','JOLANTA','SŁ-167',"
                "'OIRP WAŁBRZYCH','WAŁBRZYCH','Wykonuje zawód')")
    con.commit()
    con.close()
    kat = tmp_path / "rej"
    kat.mkdir()
    with (kat / "radcowie.jsonl").open("w", encoding="utf-8") as plik:
        for nazwisko, imiona, stan in (("KACZMAREK", "JOLANTA", "Wykonuje zawód"),
                                       ("ROMAN", "ANTONI", "Nie wykonuje zawodu")):
            plik.write(json.dumps({
                "rejestr": "radcowie", "nazwisko": nazwisko, "imiona": imiona,
                "numer_wpisu": "SŁ-167", "izba": "OIRP WAŁBRZYCH",
                "miejscowosc": "WAŁBRZYCH", "stan": stan,
                "url": "https://rejestrradcow.pl/Home/GetDataW"}, ensure_ascii=False) + "\n")
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy), "--rejestry", str(kat)])
    rad = _wczytaj(wy / "kancelarie-radcowskie.jsonl")
    karta = [w for w in rad if "SŁ-167" in w["karta"]["numery_wpisu"]][0]
    assert "odświeżony z rejestru" not in karta["dowod"]
    wykaz = _wczytaj(wy / "radcowie-wykaz.jsonl")
    assert any(w.get("numer_wpisu") == "SŁ-167" for w in wykaz)


def test_stan_rozbiezny_idzie_do_wykazu_bez_potwierdza(tmp_path):
    """R5f, stan: radca „wykonuje" w bazie i „nie wykonuje" w wykazie — dowód bez
    słowa „potwierdza", a wpis w pliku wykazu."""
    baza = tmp_path / "b.db"
    con = sqlite3.connect(baza)
    con.execute("CREATE TABLE adwokaci (numer_wpisu TEXT, imie TEXT, imie2 TEXT,"
                " nazwisko TEXT, status TEXT, izba TEXT, email TEXT, miejsca_wykonywania TEXT)")
    con.execute("CREATE TABLE radcowie_prawni (nazwisko TEXT, imiona TEXT, numer_wpisu TEXT,"
                " izba TEXT, miejscowosc TEXT, status TEXT)")
    con.execute("INSERT INTO radcowie_prawni VALUES ('NOWAK','PIOTR','PZ-6057',"
                "'OIRP POZNAŃ','POZNAŃ','Wykonuje zawód')")
    con.commit()
    con.close()
    kat = tmp_path / "rej"
    kat.mkdir()
    with (kat / "radcowie.jsonl").open("w", encoding="utf-8") as plik:
        plik.write(json.dumps({
            "rejestr": "radcowie", "nazwisko": "NOWAK", "imiona": "PIOTR",
            "numer_wpisu": "PZ-6057", "izba": "OIRP POZNAŃ", "miejscowosc": "POZNAŃ",
            "stan": "Nie wykonuje zawodu",
            "url": "https://rejestrradcow.pl/Home/GetDataW"}, ensure_ascii=False) + "\n")
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy), "--rejestry", str(kat)])
    rad = _wczytaj(wy / "kancelarie-radcowskie.jsonl")
    karta = [w for w in rad if "PZ-6057" in w["karta"]["numery_wpisu"]][0]
    assert "potwierdza" not in karta["dowod"]
    wykaz = _wczytaj(wy / "radcowie-wykaz.jsonl")
    assert any(w.get("numer_wpisu") == "PZ-6057" for w in wykaz)


def test_radca_niepotwierdzony_adres_z_bazy(tmp_path):
    baza = _baza(tmp_path)
    rej = _rejestry(tmp_path)
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy), "--rejestry", str(rej)])
    rad = _wczytaj(wy / "kancelarie-radcowskie.jsonl")
    bez = [w for w in rad if "Bezadresu" in w["karta"]["nazwa"]]
    assert bez and bez[0]["karta"]["ulica"] == ""
    assert "adres z bazy" in bez[0]["dowod"]


def test_bez_rejestru_dziala_jak_dawniej(tmp_path):
    baza = _baza(tmp_path)
    wy = tmp_path / "out"
    pk.main(["--baza", str(baza), "--wyjscie", str(wy)])
    adw = _wczytaj(wy / "kancelarie-adwokackie.jsonl")
    assert adw and all("miejsca" not in w for w in adw)
    kowalski = [w for w in adw if w["karta"]["numery_wpisu"] == ["WAW/Adw/1"]][0]
    assert kowalski["karta"]["ulica"] == "Stara 1"       # adres z bazy, bez zmian
