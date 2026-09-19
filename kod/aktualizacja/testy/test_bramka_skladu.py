"""Bramka składu kart — warunek, który Operator nazwał twardym.

Zgoda `--zmiana-skladu` znosi próg spadku 2 %, bo wydanie korekt scalających
dublety musi zmniejszyć liczby. Nie znosi sufitu bezwzględnego: przy ubytku
ponad 10 % mówimy o urwanym potoku, nie o korekcie.

Audyt z 17.09.2026 wykazał, że flaga stała na sztywno w `wdroz_wytwor.sh`,
więc próg nie obowiązywał na żadnym wdrożeniu. Ostatni test w tym pliku pilnuje,
żeby nie wróciła.
"""

import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "aktualizacja"))

import bramka_bazy  # noqa: E402


def _baza(sciezka, kart):
    b = sqlite3.connect(sciezka)
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT)")
    b.executemany("INSERT INTO karty VALUES (?, ?)",
                  [(i, "karta %d" % i) for i in range(1, kart + 1)])
    b.commit()
    return b


def test_spadek_plytki_ze_zgoda_zostaje_uwaga(tmp_path):
    biezaca, kandydat = _baza(tmp_path / "b.db", 1000), _baza(tmp_path / "k.db", 950)
    plytkie, glebokie = bramka_bazy.rozdziel_spadki(
        ["karty: 1000 → 950 (spadek ponad 2 %)"], kandydat, biezaca)
    assert plytkie and not glebokie


def test_spadek_gleboki_zostaje_zarzutem_mimo_zgody(tmp_path):
    """Zgoda opisuje scalenie dubletów, nie utratę jednej trzeciej zasobu."""
    biezaca, kandydat = _baza(tmp_path / "b.db", 27460), _baza(tmp_path / "k.db", 19001)
    plytkie, glebokie = bramka_bazy.rozdziel_spadki(
        ["karty: 27460 → 19001 (spadek ponad 2 %)"], kandydat, biezaca)
    assert not plytkie
    assert glebokie and "nie znosi" in glebokie[0]


def test_bez_bazy_odniesienia_nie_rozstrzygamy(tmp_path):
    """Pierwszy bieg nie ma z czym porównać — wszystko zostaje, jak było."""
    kandydat = _baza(tmp_path / "k.db", 10)
    plytkie, glebokie = bramka_bazy.rozdziel_spadki(["karty: ? → 10"], kandydat, None)
    assert plytkie and not glebokie


def test_skrypt_wdrozenia_nie_ma_zgody_na_sztywno():
    """Regresja: zgoda wpisana w skrypt wyłączała wartę przy każdym wdrożeniu."""
    tresc = (KORZEN / "kod" / "aktualizacja" / "wdroz_wytwor.sh").read_text(encoding="utf-8")
    for wiersz in tresc.splitlines():
        obciety = wiersz.strip()
        # Komentarz, gałąź rozbioru argumentów i budowa tablicy zgody są
        # miejscami, w których nazwa flagi wystąpić musi.
        if (obciety.startswith("#") or obciety.startswith("--zmiana-skladu)")
                or "ZGODA=(" in obciety or obciety.startswith("echo")):
            continue
        assert "--zmiana-skladu" not in obciety, \
            "zgoda nie może stać na sztywno w wywołaniu: %s" % obciety

    # Wywołania bramki muszą podawać zgodę przez tablicę, nie wprost.
    assert tresc.count('"${ZGODA[@]}"') == 2, \
        "oba wywołania wejścia na produkcję mają przekazywać zgodę przez tablicę"


def test_zerwany_odsylacz_jest_zarzutem(tmp_path):
    """Odbiór z 18.09.2026: baza z krokami do nieistniejącej karty szła zielona.

    Bramka pilnowała jednej relacji z dwunastu — tej, w której raz znaleziono
    sierotę. Naprawiono wtedy przypadek, nie klasę.
    """
    b = sqlite3.connect(tmp_path / "o.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT,"
        " jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY,"
        " instytucja_id INTEGER, organ_id INTEGER);"
        "CREATE TABLE przedrostki_nazw (przedrostek TEXT, instytucja_id INTEGER,"
        " ranga INTEGER);"
        "CREATE TABLE powiazania (instytucja_id INTEGER, cel_id INTEGER);")
    b.execute("INSERT INTO karty VALUES (1, 'Sąd Rejonowy', NULL)")
    b.execute("INSERT INTO sciezki_odwolawcze VALUES (1, 1, 99999999)")
    b.execute("INSERT INTO przedrostki_nazw VALUES ('sad', 88888888, 1)")
    b.execute("INSERT INTO powiazania VALUES (1, 77777777)")
    b.commit()

    zarzuty = bramka_bazy.zarzuty_odsylaczy(b)
    wskazane = " ".join(zarzuty)
    assert "sciezki_odwolawcze.organ_id" in wskazane
    assert "przedrostki_nazw.instytucja_id" in wskazane
    assert "powiazania.cel_id" in wskazane


def test_pusta_kolumna_wskazania_nie_jest_zerwaniem(tmp_path):
    """Brak wskazania znaczy „bez organu", a nie „organ, którego nie ma"."""
    b = sqlite3.connect(tmp_path / "p.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT,"
        " jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY,"
        " instytucja_id INTEGER, organ_id INTEGER);")
    b.execute("INSERT INTO karty VALUES (1, 'Sąd', NULL)")
    b.execute("INSERT INTO sciezki_odwolawcze VALUES (1, 1, NULL)")
    b.commit()
    assert bramka_bazy.zarzuty_odsylaczy(b) == []
