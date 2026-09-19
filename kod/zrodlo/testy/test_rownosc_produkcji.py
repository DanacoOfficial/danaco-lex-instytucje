"""Dowód pkt 91: baza zbudowana ze źródła prawdy == produkcja (treściowo).

Wypis produkcji → budowa ze źródła → porównanie treści tabela po tabeli.
Bez kopii produkcji (`produkcja/biezaca/instytucje.db`, K1) test się pomija —
to nie jest zielony wynik, tylko brak materiału.

Poza równością byte-w-byte pozostają wyłącznie świadome zmiany części 4, każda
sprawdzana osobno:
* `przedrostki_nazw` — indeks podpowiedzi odtwarzany bieżącą regułą (pkt 22);
* `metryka` — dochodzi `schemat_wersja` (pkt 36);
* `powiazania`, `rachunki` — zdjęte dokładne dublety (pkt 18);
* `wlasciwosc` / `wlasciwosc_rzeczowa` — rozdział miejscowa/rzeczowa (pkt 13, 14);
* `urzedy`, `jednostki`, `izby_komornicze` — pola kontaktowe wzięte z karty (pkt 90);
* tabele cienia FTS `szukaj_*` — wewnętrzny układ indeksu; porównujemy treść `szukaj`.
"""

import os
import sqlite3
import sys

import pytest

KATALOG_KODU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KATALOG_KODU)

from buduj import zbuduj_baze  # noqa: E402
from odcisk import odcisk_tabeli, odcisk_wierszy  # noqa: E402
from uklad import POLA_UJEDNOLICONE, ZASTANA_KORZENIE  # noqa: E402
from wypis_zrodla import wypisz  # noqa: E402

KORZEN_PROJEKTU = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
KOPIA_PRODUKCJI = os.path.join(KORZEN_PROJEKTU, "produkcja", "biezaca", "instytucje.db")

# Świadome zmiany — sprawdzane osobno, nie przez równość byte-w-byte.
SWIADOME = {
    "przedrostki_nazw", "metryka", "powiazania", "rachunki",
    "wlasciwosc", "wlasciwosc_rzeczowa",
} | set(ZASTANA_KORZENIE)
# Tabele cienia FTS `szukaj` — wewnętrzny układ zależny od kolejności wstawień.
CIENIE_SZUKAJ = {"szukaj_content", "szukaj_data", "szukaj_docsize", "szukaj_idx"}


@pytest.fixture(scope="module")
def bazy(tmp_path_factory):
    if not os.path.exists(KOPIA_PRODUKCJI):
        pytest.skip("brak kopii produkcji (K1) — test pominięty, nie zielony")
    katalog = tmp_path_factory.mktemp("rownosc")
    korzen = str(katalog / "zrodlo-prawdy")
    wypisz(KOPIA_PRODUKCJI, korzen)
    cel = str(katalog / "zbudowana.db")
    zbuduj_baze(korzen, cel, rewizja="r-test")
    return sqlite3.connect(KOPIA_PRODUKCJI), sqlite3.connect(cel)


def _tabele(baza):
    return sorted(
        n for (n,) in baza.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    )


def _odcisk_zapytania(baza, sql, params=()):
    cur = baza.execute(sql, params)
    kolumny = [opis[0] for opis in cur.description]
    return odcisk_wierszy(dict(zip(kolumny, wiersz, strict=True)) for wiersz in cur)


def test_zbior_tabel(bazy):
    p, z = bazy
    # Jedyna różnica zbioru: świadomie dodana wlasciwosc_rzeczowa (pkt 14).
    assert set(_tabele(z)) - set(_tabele(p)) == {"wlasciwosc_rzeczowa"}
    assert set(_tabele(p)) - set(_tabele(z)) == set()


def test_tresc_byte_w_byte_poza_swiadomymi(bazy):
    p, z = bazy
    rozne = []
    for t in _tabele(p):
        if t in SWIADOME or t in CIENIE_SZUKAJ:
            continue
        if odcisk_tabeli(p, t) != odcisk_tabeli(z, t):
            rozne.append(t)
    assert rozne == [], "nieoczekiwane różnice: %s" % rozne


def test_karty_i_dzieci_w_tym_droga_odwolawcza(bazy):
    p, z = bazy
    # Droga odwoławcza (`sciezki_odwolawcze`) mieści się w wierszu instytucji (pkt 89).
    for t in ("karty", "komorki", "osoby", "podstawy_prawne",
              "sciezki_odwolawcze", "karty_katalog", "katalog"):
        assert odcisk_tabeli(p, t) == odcisk_tabeli(z, t), t


def test_indeks_szukaj_odtworzony_zgodnie(bazy):
    p, z = bazy
    # Treść obu indeksów FTS zgodna, mimo że cienie `szukaj_*` mają inny układ (pkt 89).
    assert odcisk_tabeli(p, "szukaj") == odcisk_tabeli(z, "szukaj")
    assert odcisk_tabeli(p, "karty_szukaj") == odcisk_tabeli(z, "karty_szukaj")


def test_dublety_zdjete_i_reszta_zgodna(bazy):
    p, z = bazy
    for tabela, klucz in (
        ("powiazania", "instytucja_id,cel_id,rola,cel_nazwa"),
        ("rachunki", "instytucja_id,rodzaj_rachunku,numer,opis"),
    ):
        dubli = z.execute(
            "SELECT IFNULL(sum(n-1),0) FROM (SELECT count(*) n FROM %s GROUP BY %s HAVING n>1)"
            % (tabela, ",".join("IFNULL(%s,'')" % k for k in klucz.split(",")))
        ).fetchone()[0]
        assert dubli == 0, tabela
        assert _odcisk_zapytania(p, "SELECT DISTINCT %s FROM %s" % (klucz, tabela)) \
            == _odcisk_zapytania(z, "SELECT DISTINCT %s FROM %s" % (klucz, tabela)), tabela


def test_wlasciwosc_rozdzielona_bez_utraty(bazy):
    p, z = bazy
    # Miejscowa równa produkcji z pominięciem rzeczowej.
    assert odcisk_tabeli(z, "wlasciwosc") == _odcisk_zapytania(
        p, "SELECT instytucja_id,obszar,rodzaj_obszaru,teryt,zakres FROM wlasciwosc "
        "WHERE rodzaj_obszaru<>'zakres spraw'"
    )
    # Rzeczowa: opis + ustrukturyzowana lista składają się z powrotem na treść produkcji.
    rzeczowa = []
    for iid, zakres, dane in z.execute(
        "SELECT instytucja_id, zakres, zakres_dane FROM wlasciwosc_rzeczowa"
    ):
        rzeczowa.append({"instytucja_id": iid, "zakres": zakres + ((" " + dane) if dane else "")})
    assert odcisk_wierszy(rzeczowa) == _odcisk_zapytania(
        p, "SELECT instytucja_id, zakres FROM wlasciwosc WHERE rodzaj_obszaru='zakres spraw'"
    )


def test_warstwa_zastana_z_wierszy_z_polami_karty(bazy):
    p, z = bazy
    for tabela in ZASTANA_KORZENIE:
        kolumny = [c[1] for c in p.execute('PRAGMA table_info("%s")' % tabela)]
        overlay = [c for c in kolumny if c in POLA_UJEDNOLICONE]
        pozostale = [c for c in kolumny if c not in POLA_UJEDNOLICONE]
        # Kolumny spoza ujednolicanych — równe co do bajtu produkcji.
        wybor = ", ".join('"%s"' % c for c in pozostale)
        assert _odcisk_zapytania(p, 'SELECT %s FROM "%s"' % (wybor, tabela)) \
            == _odcisk_zapytania(z, 'SELECT %s FROM "%s"' % (wybor, tabela)), tabela
        # Pola kontaktowe wierszy z kartą — wzięte z karty (jedna prawda, 2.2).
        warunek = " OR ".join("IFNULL(u.%s,'')<>IFNULL(k.%s,'')" % (c, c) for c in overlay)
        niezgodne = z.execute(
            'SELECT count(*) FROM "%s" u JOIN karty k ON k.tabela_zastana=? '
            "AND k.id_zastany=u.id WHERE %s" % (tabela, warunek), (tabela,)
        ).fetchone()[0]
        assert niezgodne == 0, tabela


def test_metryka_z_wersja_schematu(bazy):
    p, z = bazy
    prod = dict(p.execute("SELECT klucz, wartosc FROM metryka"))
    zbud = dict(z.execute("SELECT klucz, wartosc FROM metryka"))
    assert zbud.get("schemat_wersja")           # pkt 36
    assert zbud.get("rewizja_zrodla") == "r-test"  # pkt 96
    prod_bez = dict(prod)
    zbud_bez = {k: v for k, v in zbud.items() if k not in ("schemat_wersja", "rewizja_zrodla")}
    prod_bez.pop("schemat_wersja", None)
    assert zbud_bez == prod_bez


def test_urzedy_bez_karty_zachowane(bazy):
    p, z = bazy
    # Wszystkie urzędy z produkcji są w bazie — także 19 bez karty (pkt 90).
    assert z.execute("SELECT count(*) FROM urzedy").fetchone()[0] \
        == p.execute("SELECT count(*) FROM urzedy").fetchone()[0]
