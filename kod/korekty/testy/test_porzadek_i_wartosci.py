"""Porządek schematu, ujednolicenie wartości i wiązanie jednostek lokalnych.

Trzy moduły domykające łańcuch korekt. Wspólny wymóg: mają być powtarzalne
i mają mówić prawdę w kontroli — moduł, który naprawia usterkę, ale jej nie
umie wykryć, zamyka się na własnym przekonaniu.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import jednostki_lokalne as jl  # noqa: E402
import porzadek_schematu as ps  # noqa: E402
import ujednolicenie_wartosci as uw  # noqa: E402


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "k.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " regon TEXT DEFAULT '', www TEXT DEFAULT '', tabela_zastana TEXT DEFAULT '',"
        " id_zastany INTEGER, teryt_jednostki TEXT DEFAULT '',"
        " teryt_siedziby TEXT DEFAULT '');"
        "CREATE TABLE karty_katalog (karta_id INTEGER, tree TEXT, glowna INTEGER);"
        "CREATE TABLE katalog (tree TEXT, grupa TEXT, rodzaj TEXT, liczba INTEGER);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, obszar TEXT, teryt TEXT);"
        "CREATE TABLE powiazania (instytucja_id INTEGER, cel_id INTEGER, rola TEXT,"
        " cel_nazwa TEXT);"
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
        " pewnosc TEXT);"
        "CREATE TABLE urzedy (id INTEGER PRIMARY KEY, pobrano TEXT);")
    b.executemany("INSERT INTO karty (id, nazwa, rodzaj, regon, www, tabela_zastana,"
                  " id_zastany) VALUES (?,?,?,?,?,?,?)",
                  [(1, "MOPS w Pile", "Ośrodki pomocy społecznej", "004611315",
                    "www.https://mops.pl", "urzedy", 71),
                   (2, "MOPS w Pile", "Ośrodki pomocy społecznej", "00461131500050",
                    "", "", None)])
    b.execute("INSERT INTO urzedy VALUES (71, '2026-09-14T19:21:08Z')")
    b.execute("INSERT INTO karty_katalog VALUES (1, 'g', 1)")
    b.execute("INSERT INTO karty_katalog VALUES (999, 'g', 1)")
    b.execute("INSERT INTO katalog VALUES ('g', 'Pomoc', 'Ośrodki pomocy społecznej', 2)")
    b.executemany("INSERT INTO sciezki_odwolawcze VALUES (?,?,?)",
                  [(1, 1, "zależna od rodzaju sprawy"), (2, 1, "z przepisu")])
    b.commit()
    return b


def test_ujednolicenie_zdejmuje_trzy_usterki_naraz(tmp_path):
    b = _baza(tmp_path)
    liczby = uw.zastosuj(b)
    assert liczby == {"pewnosc_ujednolicona": 1, "witryna_bez_dubla": 1,
                      "sieroty_katalogu": 1}
    assert b.execute("SELECT www FROM karty WHERE id = 1").fetchone() == ("https://mops.pl",)
    assert uw.sprawdz(b) == []


def test_ujednolicenie_widzi_wartosc_spoza_slownika(tmp_path):
    """Kontrola pilnująca samych znanych błędów przepuszcza czwartą wartość."""
    b = _baza(tmp_path)
    uw.zastosuj(b)
    b.execute("UPDATE sciezki_odwolawcze SET pewnosc = 'chyba tak' WHERE id = 2")
    assert any("spoza słownika" in u for u in uw.sprawdz(b))


def test_potwierdzenie_wstecz_z_daty_pobrania(tmp_path):
    b = _baza(tmp_path)
    liczby = ps.zastosuj(b)
    assert liczby["kolumna_potwierdzono"] == 1
    assert liczby["potwierdzenia_wsteczne"] == 1
    assert b.execute("SELECT potwierdzono FROM karty WHERE id = 1").fetchone() == ("2026-09-14",)
    # Karta bez rodowodu zostaje pusta — i kontrola ma to powiedzieć.
    assert any("bez własnej daty" in u for u in ps.sprawdz(b))


def test_porzadek_schematu_powtarzalny(tmp_path):
    b = _baza(tmp_path)
    ps.zastosuj(b)
    assert ps.zastosuj(b) == {"indeksow_dolozonych": 0, "kolumna_potwierdzono": 0,
                              "potwierdzenia_wsteczne": 0}


def test_jednostka_lokalna_wiazana_z_macierza_a_nie_zwijana(tmp_path):
    """Oddział ma własny adres — zwinięcie zabrałoby prawdziwe miejsce."""
    b = _baza(tmp_path)
    liczby = jl.zastosuj(b)
    assert liczby == {"powiazan_lokalnych": 2, "kart_lokalnych": 1}
    assert b.execute("SELECT COUNT(*) FROM karty").fetchone()[0] == 2
    role = {r[0] for r in b.execute("SELECT rola FROM powiazania")}
    assert role == {jl.ROLA_LOKALNA, jl.ROLA_MACIERZ}
    assert jl.zastosuj(b)["powiazan_lokalnych"] == 0
