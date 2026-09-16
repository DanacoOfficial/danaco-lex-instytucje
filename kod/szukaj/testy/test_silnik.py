"""Przypadki brzegowe silnika, które już raz zawiodły na produkcji.

Każdy test poniżej opisuje błąd, który wystąpił i został naprawiony. Bez testu
taki błąd wraca przy pierwszej zmianie doboru — trzy audyty z rzędu zgłaszały,
że silnik nie ma żadnej kontroli poza „czy zapytanie coś zwraca".
"""

import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import silnik  # noqa: E402


def polacz(baza):
    return silnik.polacz(str(baza))


def nazwy(wyniki):
    return [w["nazwa"] for w in wyniki]


def test_zapytanie_bez_czlonu_nie_wydaje_calego_wykazu(baza):
    """`q=.` schodziło do przeglądania i oddawało cały zasób stronicowaniem."""
    polaczenie = polacz(baza)
    for zapytanie in (".", "a", "-", "a b"):
        ile, wiersze, _ = silnik.szukaj(polaczenie, zapytanie)
        assert ile == 0, "zapytanie %r wydało %d kart" % (zapytanie, ile)
        assert wiersze == []


def test_przegladanie_po_samym_filtrze_dziala(baza):
    """Odmowa dotyczy pustego zapytania, nie przeglądania wykazu po filtrze."""
    polaczenie = polacz(baza)
    ile, wiersze, _ = silnik.szukaj(polaczenie, "", miejscowosc="Wrocław")
    assert ile == 4
    assert all("Wrocław" in w["miejscowosc"] for w in wiersze)


def test_skrot_nie_siega_po_inny_rejestr(baza):
    """„KRS" oddawał Krajowy Rejestr Karny: człony rozwinięcia padały w trzech
    różnych miejscach jednej długiej nazwy."""
    polaczenie = polacz(baza)
    _, wiersze, _ = silnik.szukaj(polaczenie, "KRS")
    assert "Krajowy Rejestr Karny" not in nazwy(wiersze)


def test_skrot_trafia_tam_gdzie_powinien(baza):
    """Odrzucenie fałszywych trafień nie ma zabijać skrótów prawdziwych."""
    polaczenie = polacz(baza)
    _, wiersze, _ = silnik.szukaj(polaczenie, "SN")
    assert "Sąd Najwyższy" in nazwy(wiersze)


def test_polskie_znaki_i_ich_brak_daja_to_samo(baza):
    """Tokenizator FTS nie składa „ł" do „l" — treść musi wchodzić zwinięta."""
    polaczenie = polacz(baza)
    z_ogonkami = silnik.szukaj(polaczenie, "Sąd Rejonowy w Białogardzie")
    bez_ogonkow = silnik.szukaj(polaczenie, "sad rejonowy bialogard")
    assert nazwy(z_ogonkami[1])[:1] == nazwy(bez_ogonkow[1])[:1] == [
        "Sąd Rejonowy w Białogardzie"]


def test_fraza_w_cudzyslowie_szuka_doslownie(baza):
    polaczenie = polacz(baza)
    ile, wiersze, _ = silnik.szukaj(polaczenie, '"sad okregowy"')
    assert ile == 1
    assert nazwy(wiersze) == ["Sąd Okręgowy we Wrocławiu"]


def test_filtr_galezi_widzi_przynaleznosc_dodatkowa(baza):
    """Izba komornicza stoi w dwóch gałęziach, choć karta jest jedna."""
    polaczenie = polacz(baza)
    for galaz in ("ik_8", "ik_88"):
        ile, wiersze, _ = silnik.szukaj(polaczenie, "", tree=galaz)
        assert ile == 1, "gałąź %s ma %d kart" % (galaz, ile)
        assert nazwy(wiersze) == ["Izba Komornicza we Wrocławiu"]


def test_filtr_galezi_dziala_takze_z_zapytaniem(baza):
    polaczenie = polacz(baza)
    ile, wiersze, _ = silnik.szukaj(polaczenie, "izba komornicza", tree="ik_88")
    assert ile == 1
    assert nazwy(wiersze) == ["Izba Komornicza we Wrocławiu"]


def test_nieznany_filtr_konczy_sie_bledem(baza):
    """Parametr nie ma prawa ginąć po cichu — tak zginęło kiedyś `wojewodztwo`."""
    polaczenie = polacz(baza)
    try:
        silnik.szukaj(polaczenie, "sad", wymyslony="x")
    except ValueError:
        return
    raise AssertionError("nieznany filtr przeszedł bez sprzeciwu")


def test_zgodnosc_indeksu_wykrywa_inne_reguly(baza):
    """Indeks zbudowany innymi regułami ma zatrzymać usługę, a nie po cichu
    pogarszać wyniki."""
    import sqlite3

    polaczenie = polacz(baza)
    assert silnik.sprawdz_zgodnosc_indeksu(polaczenie) == ""
    # Silnik otwiera bazę do odczytu, więc znamię podmieniamy osobnym
    # połączeniem zapisującym — tak, jak zrobiłaby to przebudowa indeksu.
    zapis = sqlite3.connect(str(baza))
    zapis.execute("INSERT OR REPLACE INTO metryka VALUES ('indeks_wersja', 'inna')")
    zapis.commit()
    zapis.close()
    assert "przebuduj indeks" in silnik.sprawdz_zgodnosc_indeksu(polacz(baza))


def test_karta_niesie_znak_wydawcy(baza):
    polaczenie = polacz(baza)
    karta = silnik.karta(polaczenie, 7)
    assert karta["nazwa"] == "Sąd Najwyższy"
    assert karta["prawa"] == "© Danaco Holding Group"
    assert karta["witryna"] == "danaco-lex.pl"


def test_znak_wydawcy_nie_wchodzi_do_indeksu(baza):
    """Nota wydawcy w treści kart zwracałaby całą bazę na zapytanie o wydawcę —
    tak zaśmiecił sobie indeks poprzedni wydawca."""
    polaczenie = polacz(baza)
    for zapytanie in ("danaco", "copyright", "holding"):
        ile, _, _ = silnik.szukaj(polaczenie, zapytanie)
        assert ile == 0, "zapytanie %r zwróciło %d kart" % (zapytanie, ile)
