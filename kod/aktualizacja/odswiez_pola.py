"""Kwartalne odświeżenie pól kontaktowych i kierownictwa — bez dodawania i usuwania kart.

Bieg zmienia wyłącznie treść pól wskazanych przez Operatora: adres, telefon, faks,
pocztę elektroniczną, stronę, skrytkę ePUAP, adres do e-Doręczeń oraz osoby
kierujące jednostką. Nie zakłada nowych kart, nie kasuje istniejących i nie rusza
żadnego innego pola — zakładanie i wykreślanie jednostek zostaje w ręku człowieka.

Dopasowanie karty do rekordu źródłowego idzie po tożsamości pobrania
(`kind` + `zrodlo_id`), nie po nazwie — nazwa bywa zmieniana przez wydawcę
i dopasowanie po niej podstawiałoby dane pod niewłaściwą jednostkę.
"""

import argparse
import contextlib
import glob
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scalanie"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "szukaj"))
from normalizacja import bez_znakow  # noqa: E402
from scal_bazy import klucz_nazwy, rozbierz_skrzynki, wersja_regul, zindeksuj  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "korekty"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "zasilanie"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "zrodla_otwarte"))
from pola_tekstowe import kanoniczny_telefon  # noqa: E402
from higiena_pol import _telefon_z_objasnieniem as telefon_z_objasnieniem  # noqa: E402
from wspolne import ulica_bez_przedrostka  # noqa: E402
from pola_wielokrotne import scal_ciagi  # noqa: E402

POLA_ODSWIEZANE = (
    "ulica",
    "kod_pocztowy",
    "miejscowosc",
    "telefon",
    "faks",
    "email",
    "www",
    "epuap",
    "edoreczenia",
)
FUNKCJE_KIERUJACE = ("Prezes Sądu", "Wiceprezes Sądu", "Dyrektor Sądu")
POLA_WIELOKROTNE = ("email", "www", "epuap", "edoreczenia")
# Rodzaj podobieństwa przy wyborze wartości do zastąpienia (pkt 87): e-mail po
# członie przed @ albo domenie, strona po hoście, reszta bez podobieństwa.
RODZAJ_WIELOKROTNEGO = {"email": "email", "www": "url", "epuap": "tekst", "edoreczenia": "tekst"}


def zlacz_wartosci(stara, nowa, rodzaj="tekst"):
    """Nakłada wartości wielokrotne wedle reguły pkt 87 (WYMAGANIA-STALE 3.5).

    Liczba wartości nigdy nie maleje; nowa wartość ze strony najpierw zastępuje
    wartość niepotwierdzoną (najbardziej podobną), a dopiero gdy takiej nie ma —
    jest dopisywana. Reguła mieszka w `kod/zrodla_otwarte/pola_wielokrotne.py`
    i jest wspólna z biegiem wobec źródła prawdy (`przygotuj_podmiany.py`).
    """
    scalona, _ = scal_ciagi(stara, nowa, rodzaj=rodzaj)
    return scalona


def zbierz(rekord, pole):
    wartosc = rekord.get(pole) or ""
    if isinstance(wartosc, list):
        return "; ".join(str(x) for x in wartosc)
    return str(wartosc)


def nowe_pola(rekord):
    """Wyciąga z karty źródłowej pola objęte odświeżeniem, w zapisie bazy.

    Zapis jest częścią poprawki, nie ozdobą. Źródło podaje telefon jako
    „(22) 270-70-69", a baza trzyma „+48 22 270 70 69"; ulicę jako
    „ul. Rzeszowska 142", a baza bez przedrostka. Bez sprowadzenia do zapisu
    bazy bieg kwartalny cofałby korekty przy każdym uruchomieniu — pierwsza
    próba na kopii produkcji dała 16 593 takich zmian, prawie wyłącznie
    pogarszających.
    """
    skrytki, doreczenia = rozbierz_skrzynki(
        zbierz(rekord, "epuap"), " | ".join(rekord.get("uwagi") or [])
    )
    pola = {
        "ulica": ulica_bez_przedrostka(rekord.get("ulica", "")),
        "kod_pocztowy": rekord.get("kod_pocztowy", ""),
        "miejscowosc": rekord.get("miejscowosc", ""),
        "telefon": rekord.get("telefon", ""),
        "faks": rekord.get("faks", ""),
        "email": zbierz(rekord, "email"),
        "www": zbierz(rekord, "www"),
        "epuap": skrytki,
        "edoreczenia": doreczenia,
    }
    for pole in ("telefon", "faks"):
        wartosc = (pola[pole] or "").strip()
        if not wartosc:
            continue
        # Dwa podejścia, w kolejności pewności: numer pojedynczy albo lista,
        # potem numer z objaśnieniem („(76) 746-71-31 do 32, 664-179-868").
        # Gdy oba zawiodą, zostawiamy pole puste — a pole puste znaczy dla
        # biegu „nie ruszaj". Wpisanie surowego zapisu ze źródła cofałoby
        # korektę zapisu przy każdym kwartale.
        pola[pole] = (
            kanoniczny_telefon(wartosc)
            or telefon_z_objasnieniem(wartosc, kanoniczny_telefon)
            or ""
        )
    for pole, wartosc in pola.items():
        if isinstance(wartosc, str):
            pola[pole] = " ".join(wartosc.split())
    return pola


def odswiez_karty(baza, katalog_zrodel, dziennik):
    """Nanosi nowe wartości pól na karty dopasowane po tożsamości pobrania."""
    wedle_zrodla = {
        (w[1], w[2]): w[0]
        for w in baza.execute("SELECT id, kind, zrodlo_id FROM karty WHERE zrodlo_id IS NOT NULL")
    }
    zmienionych = 0
    pominietych = 0
    for plik in sorted(glob.glob(os.path.join(katalog_zrodel, "*.jsonl"))):
        with open(plik, encoding="utf-8") as strumien:
            wiersze = strumien.readlines()
        for wiersz in wiersze:
            rekord = json.loads(wiersz)
            cel = wedle_zrodla.get((rekord.get("kind", ""), rekord.get("zrodlo_id")))
            if cel is None:
                pominietych += 1
                continue
            stare = dict(
                zip(
                    POLA_ODSWIEZANE,
                    baza.execute(
                        "SELECT %s FROM karty WHERE id = ?" % ", ".join(POLA_ODSWIEZANE), (cel,)
                    ).fetchone(),
                    strict=True,
                )
            )
            nowe = nowe_pola(rekord)
            zmiany = {}
            for pole in POLA_ODSWIEZANE:
                if not nowe[pole]:
                    continue
                przed = stare[pole] or ""
                po = (
                    zlacz_wartosci(przed, nowe[pole], RODZAJ_WIELOKROTNEGO[pole])
                    if pole in POLA_WIELOKROTNE else nowe[pole]
                )
                if po != przed:
                    zmiany[pole] = (przed, po)
            if not zmiany:
                continue
            baza.execute(
                "UPDATE karty SET %s WHERE id = ?" % ", ".join("%s = ?" % p for p in zmiany),
                [*(zmiany[p][1] for p in zmiany), cel],
            )
            if "miejscowosc" in zmiany:
                baza.execute(
                    "UPDATE karty SET miejscowosc_norm = ? WHERE id = ?",
                    (bez_znakow(zmiany["miejscowosc"][1]), cel),
                )
            zmienionych += 1
            for pole, (przed, po) in zmiany.items():
                dziennik.append(
                    {"karta_id": cel, "pole": pole, "przed": przed, "po": po, "zrodlo": "drzewo katalogowe"}
                )
    return zmienionych, pominietych


def odswiez_kierownictwo(baza, katalog_zrodel, dziennik):
    """Nanosi obsadę stanowisk kierowniczych; nie rusza pozostałych osób."""
    if not katalog_zrodel or not os.path.isdir(katalog_zrodel):
        return 0, 0
    wedle_klucza = {}
    for wiersz in baza.execute(
        "SELECT id, nazwa FROM karty WHERE rodzaj_zastany = 'sad' OR tree IN ('wsr_1','wso_2','wsa_3','sn_4','nsa_6','sadyadmin_5')"
    ):
        wedle_klucza.setdefault(klucz_nazwy(wiersz[1]), wiersz[0])
    zmienionych = 0
    dolozonych = 0
    numer = baza.execute("SELECT COALESCE(MAX(id),0) FROM osoby").fetchone()[0]
    for plik in sorted(glob.glob(os.path.join(katalog_zrodel, "*.jsonl"))):
        with open(plik, encoding="utf-8") as strumien:
            wiersze = strumien.readlines()
        for wiersz in wiersze:
            rekord = json.loads(wiersz)
            cel = wedle_klucza.get(klucz_nazwy(rekord["nazwa"]))
            if cel is None:
                continue
            for osoba in rekord.get("osoby") or []:
                if osoba["funkcja"] not in FUNKCJE_KIERUJACE:
                    continue
                istniejaca = baza.execute(
                    "SELECT id, imie, nazwisko FROM osoby WHERE instytucja_id = ? AND funkcja = ?",
                    (cel, osoba["funkcja"]),
                ).fetchone()
                if istniejaca is None:
                    numer += 1
                    dolozonych += 1
                    baza.execute(
                        "INSERT INTO osoby VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            numer,
                            cel,
                            osoba["funkcja"],
                            bez_znakow(osoba["funkcja"]),
                            1 if osoba["funkcja"] == "Prezes Sądu" else 0,
                            "",
                            osoba["imie"],
                            osoba["nazwisko"],
                            "",
                            "",
                            "",
                            osoba.get("zrodlo_url", ""),
                        ),
                    )
                    dziennik.append(
                        {
                            "karta_id": cel,
                            "pole": osoba["funkcja"],
                            "przed": "",
                            "po": "%s %s" % (osoba["imie"], osoba["nazwisko"]),
                            "zrodlo": "strony sądów",
                        }
                    )
                elif (istniejaca[1], istniejaca[2]) != (osoba["imie"], osoba["nazwisko"]):
                    baza.execute(
                        "UPDATE osoby SET imie = ?, nazwisko = ?, zrodlo_url = ? WHERE id = ?",
                        (osoba["imie"], osoba["nazwisko"], osoba.get("zrodlo_url", ""), istniejaca[0]),
                    )
                    zmienionych += 1
                    dziennik.append(
                        {
                            "karta_id": cel,
                            "pole": osoba["funkcja"],
                            "przed": "%s %s" % (istniejaca[1], istniejaca[2]),
                            "po": "%s %s" % (osoba["imie"], osoba["nazwisko"]),
                            "zrodlo": "strony sądów",
                        }
                    )
    return zmienionych, dolozonych


def _oznacz_potwierdzenie(baza, dziennik):
    """Zapisuje dzień potwierdzenia przy kartach dotkniętych biegiem."""
    with contextlib.suppress(sqlite3.DatabaseError):
        baza.execute("ALTER TABLE karty ADD COLUMN potwierdzono TEXT NOT NULL DEFAULT ''")
    dzien = time.strftime("%Y-%m-%d")
    dotkniete = {wpis["karta_id"] for wpis in dziennik if wpis.get("karta_id")}
    for poczatek in range(0, len(dotkniete := sorted(dotkniete)), 500):
        partia = dotkniete[poczatek:poczatek + 500]
        baza.execute(
            "UPDATE karty SET potwierdzono = ? WHERE id IN (%s)"
            % ",".join("?" * len(partia)), (dzien, *partia))
    return len(dotkniete)


def _sklad(baza):
    """Znamię składu bazy: liczba kart, komórek i przynależności katalogowych.

    Tabeli przynależności nie ma w bazach starszego pokolenia, a bieg kwartalny
    musi działać i na nich — brak tabeli liczy się jako zero, nie jako awaria.
    """
    znamie = []
    for tabela in ("karty", "komorki", "karty_katalog"):
        try:
            znamie.append(baza.execute("SELECT COUNT(*) FROM %s" % tabela).fetchone()[0])
        except sqlite3.DatabaseError:
            znamie.append(0)
    return tuple(znamie)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baza", required=True, help="baza kandydująca — kopia produkcyjnej")
    parser.add_argument("--zrodla", required=True, help="katalog pobrania drzewa katalogowego")
    parser.add_argument("--kierownictwo", default="")
    parser.add_argument("--dziennik", required=True, help="plik jsonl ze zmianami pól")
    parser.add_argument(
        "--bez-indeksu", action="store_true", help="nie przebudowuj indeksu po zmianie pól"
    )
    argumenty = parser.parse_args()

    baza = sqlite3.connect(argumenty.baza)
    # Wymaganie Operatora, od którego nie ma odstępstwa: bieg kwartalny zmienia
    # treść pól, a nigdy składu kart. Liczymy stan przed i po, żeby złamanie tej
    # zasady zatrzymało bieg tutaj, a nie dopiero na bramce wejścia.
    sklad_przed = _sklad(baza)
    dziennik = []
    kart, pominietych = odswiez_karty(baza, argumenty.zrodla, dziennik)
    obsady, nowych_osob = odswiez_kierownictwo(baza, argumenty.kierownictwo, dziennik)

    wpisy_indeksu = 0
    if dziennik and not argumenty.bez_indeksu:
        # Indeks niesie odpis pól karty, więc po ich zmianie trzeba go złożyć na nowo.
        baza.execute("DELETE FROM slowa")
        baza.execute("DELETE FROM slowa_pelne")
        # `karty_szukaj` jest indeksem FTS5 bez własnej treści (content=''), więc
        # zwykłe DELETE go nie czyści — czyści go polecenie 'delete-all'.
        baza.execute("INSERT INTO karty_szukaj(karty_szukaj) VALUES ('delete-all')")
        wpisy_indeksu = zindeksuj(baza)
    # Karta dotknięta biegiem dostaje dzisiejszą datę potwierdzenia. Karty
    # nietknięte zachowują swoją — po kilku kwartałach widać, które stoją
    # niesprawdzone najdłużej, czego globalne `stan_na` nie pokazuje.
    _oznacz_potwierdzenie(baza, dziennik)
    sklad_po = _sklad(baza)
    if sklad_po != sklad_przed:
        baza.rollback()
        baza.close()
        raise SystemExit(
            "bieg zmienił skład bazy, a zmieniać go nie ma prawa: %s → %s"
            % (sklad_przed, sklad_po))

    if dziennik:
        # Znamię reguł indeksowania i data stanu idą razem z przebudową indeksu.
        # Baza odświeżona nowymi regułami, a ostemplowana starym znamieniem,
        # wstawałaby na produkcji i po cichu wyszukiwała gorzej.
        with contextlib.suppress(sqlite3.DatabaseError):
            baza.execute(
                "INSERT OR REPLACE INTO metryka VALUES ('indeks_wersja', ?)",
                (wersja_regul(),))
            baza.execute(
                "INSERT OR REPLACE INTO metryka VALUES ('stan_na', ?)",
                (time.strftime("%Y-%m-%d"),))
    baza.commit()
    baza.close()

    with open(argumenty.dziennik, "w", encoding="utf-8") as plik:
        for wpis in dziennik:
            plik.write(json.dumps(wpis, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {
                "kart_ze_zmianą_pola": kart,
                "zmian_pól": len(dziennik),
                "zmian_obsady": obsady,
                "dołożonych_stanowisk": nowych_osob,
                "rekordów_źródła_bez_karty_w_bazie": pominietych,
                "wpisów_indeksu": wpisy_indeksu,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
