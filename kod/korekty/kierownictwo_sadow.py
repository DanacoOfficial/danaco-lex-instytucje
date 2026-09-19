"""Korekta kierownictwa sądów — wymiana wpisów z wadliwego odczytu na odczyt poprawiony.

Pierwszy odczyt stron sądów brał nazwiska ze stopki redakcyjnej biuletynu — z pól
„Wytworzył" i „Opublikował" — więc przypisywał osobom publicznym cudze nazwiska,
a bywało, że ucinał nazwisko na granicy okna znaków. Korekta usuwa cały ślad tamtego
odczytu z tabeli `osoby` i wstawia w to miejsce odczyt poprawiony, wczytany
z `robocza/zrodla/2026-09-17-kierownictwo/`.

Usuwane są wyłącznie wpisy trzech funkcji kierowniczych sądu, przypisane kartom sądów
i opatrzone adresem strony sądu — czyli dokładnie to, co tamten odczyt wstawił.
Kierownictwo pochodzące z innych źródeł zostaje nietknięte.
"""

import importlib.util
import json
import os

KATALOG_ODCZYTU = "robocza/zrodla/2026-09-17-kierownictwo"
FUNKCJE = ("Prezes Sądu", "Wiceprezes Sądu", "Dyrektor Sądu")
FUNKCJA_KIERUJE = "Prezes Sądu"
KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WYRAZY_POSPOLITE = {
    "dane", "sad", "sadu", "sady", "wydzial", "biuro", "kontakt", "informacje", "adres",
    "telefon", "sekretariat", "oddzial", "referat", "godziny", "strona", "portal",
    "okregowego", "rejonowego", "apelacyjnego", "sprawy", "pomoc", "prawna", "menu",
    "prezes", "wiceprezes", "dyrektor", "kierownik", "przewodniczacy", "rzecznik",
    "sedzia", "zastepca", "struktura", "organizacyjna", "kierownictwo", "organy",
}


def _wczytaj_wykaz_pospolitych():
    """Bierze wykaz wyrazów pospolitych z modułu odczytu, by nie prowadzić dwóch wykazów."""
    sciezka = os.path.join(KORZEN, "kod", "pobieranie", "pobierz_prezesow.py")
    try:
        opis = importlib.util.spec_from_file_location("pobierz_prezesow", sciezka)
        if opis is None or opis.loader is None:
            return WYRAZY_POSPOLITE
        modul = importlib.util.module_from_spec(opis)
        opis.loader.exec_module(modul)
        return set(modul.NIE_NAZWISKO)
    except (OSError, AttributeError, ImportError):
        return WYRAZY_POSPOLITE


def _uprosc(wyraz):
    return wyraz.lower().translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))


def _znormalizuj_funkcje(funkcja):
    return _uprosc(funkcja).strip()


def wczytaj_odczyt(katalog=None):
    """Wczytuje poprawiony odczyt kierownictwa z plików JSONL, karta po karcie.

    Zwraca zapis w całości — poza wykazem osób potrzebna jest nazwa sądu, bo po niej
    rozpoznaje się karty opisujące ten sam sąd dwa razy.
    """
    katalog = katalog or os.path.join(KORZEN, KATALOG_ODCZYTU)
    wynik: dict = {}
    if not os.path.isdir(katalog):
        return wynik
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.endswith(".jsonl"):
            continue
        with open(os.path.join(katalog, nazwa), encoding="utf-8") as plik:
            for wiersz_surowy in plik:
                wiersz = wiersz_surowy.strip()
                if not wiersz:
                    continue
                zapis = json.loads(wiersz)
                wynik[zapis["karta_id"]] = zapis
    return wynik


def _karty_sadow(baza):
    """Identyfikatory kart sądów wraz z nazwami — nazwa rozróżnia sądy, karta nie zawsze."""
    return {
        wiersz[0]: wiersz[1]
        for wiersz in baza.execute(
            """
            SELECT id, nazwa FROM karty
             WHERE rodzaj_zastany = 'sad'
                OR tree IN ('wsr_1','wso_2','wsa_3','sn_4','sadyadmin_5','nsa_6')
            """
        )
    }


def _slad_wadliwego_odczytu(baza, karty):
    """Identyfikatory wpisów pochodzących z odczytu stron sądów — tylko te podlegają wymianie."""
    znaki = ",".join("?" * len(FUNKCJE))
    wiersze = baza.execute(
        "SELECT id, instytucja_id FROM osoby"
        " WHERE funkcja IN (%s) AND zrodlo_url LIKE 'http%%'" % znaki,
        FUNKCJE,
    ).fetchall()
    return [wiersz[0] for wiersz in wiersze if wiersz[1] in karty]


def _stanowisko(osoba):
    return (osoba["funkcja"], _uprosc(osoba.get("imie") or ""), _uprosc(osoba.get("nazwisko") or ""))


def _powtorzone_stanowiska(odczyt, karty):
    """Stanowiska, w których ta sama osoba wychodzi w więcej niż jednym sądzie.

    Sądy rozróżniane są nazwą, nie identyfikatorem karty — ten sam sąd bywa w bazie
    opisany dwiema kartami i nie jest to powtórzenie stanowiska.
    """
    gdzie: dict = {}
    for karta_id, zapis in odczyt.items():
        if karta_id not in karty:
            continue
        for osoba in zapis.get("osoby") or []:
            gdzie.setdefault(_stanowisko(osoba), set()).add(_uprosc(zapis.get("nazwa") or ""))
    return {klucz for klucz, sady in gdzie.items() if len(sady) > 1}


def zastosuj(baza):
    """Nanosi korektę na otwartą bazę. Zwraca słownik liczb do dziennika."""
    odczyt = wczytaj_odczyt()
    if not odczyt:
        raise FileNotFoundError("brak poprawionego odczytu w %s" % KATALOG_ODCZYTU)

    karty = _karty_sadow(baza)
    do_usuniecia = _slad_wadliwego_odczytu(baza, karty)
    baza.executemany("DELETE FROM osoby WHERE id = ?", [(i,) for i in do_usuniecia])

    # Część sądów rejonowych wystawia stronę kierownictwa sądu nadrzędnego pod własnym
    # adresem. Jedna osoba nie pełni tej samej funkcji w dwóch sądach, więc taki odczyt
    # jest niepewny w każdym z nich i nie trafia do bazy.
    watpliwe = _powtorzone_stanowiska(odczyt, karty)

    wstawione = 0
    wedlug_funkcji = dict.fromkeys(FUNKCJE, 0)
    sady_z_kierownictwem = 0
    odrzucone = 0
    for karta_id, zapis in sorted(odczyt.items()):
        if karta_id not in karty:
            continue
        przyjete = []
        for osoba in zapis.get("osoby") or []:
            if osoba["funkcja"] not in FUNKCJE or not osoba.get("zrodlo_url"):
                odrzucone += 1
                continue
            if not osoba.get("imie") or len(osoba.get("nazwisko") or "") < 3:
                odrzucone += 1
                continue
            if _stanowisko(osoba) in watpliwe:
                odrzucone += 1
                continue
            przyjete.append(osoba)
        if not przyjete:
            continue
        sady_z_kierownictwem += 1
        baza.executemany(
            "INSERT INTO osoby (instytucja_id, funkcja, funkcja_norm, kieruje,"
            " imie, nazwisko, zrodlo_url) VALUES (?,?,?,?,?,?,?)",
            [
                (
                    karta_id,
                    osoba["funkcja"],
                    _znormalizuj_funkcje(osoba["funkcja"]),
                    1 if osoba["funkcja"] == FUNKCJA_KIERUJE else 0,
                    osoba["imie"],
                    osoba["nazwisko"],
                    osoba["zrodlo_url"],
                )
                for osoba in przyjete
            ],
        )
        wstawione += len(przyjete)
        for osoba in przyjete:
            wedlug_funkcji[osoba["funkcja"]] += 1

    liczby = {
        "usuniete": len(do_usuniecia),
        "wstawione": wstawione,
        "sady_przejrzane": len(odczyt),
        "sady_z_kierownictwem": sady_z_kierownictwem,
        "odczyty_odrzucone": odrzucone,
    }
    for funkcja, ile in wedlug_funkcji.items():
        liczby["wstawione_" + _znormalizuj_funkcje(funkcja).replace(" ", "_")] = ile
    return liczby


def sprawdz(baza):
    """Zwraca wykaz zastrzeżeń pozostałych po korekcie; pusty znaczy czysto."""
    pospolite = _wczytaj_wykaz_pospolitych()
    karty = _karty_sadow(baza)
    znaki = ",".join("?" * len(FUNKCJE))
    wiersze = baza.execute(
        "SELECT id, instytucja_id, funkcja, imie, nazwisko, zrodlo_url FROM osoby"
        " WHERE funkcja IN (%s)" % znaki,
        FUNKCJE,
    ).fetchall()
    wiersze = [w for w in wiersze if w[1] in karty]

    zastrzezenia = []
    obsadzone: dict = {}
    for ident, instytucja, funkcja, imie, nazwisko_zrodlo, zrodlo in wiersze:
        nazwisko = nazwisko_zrodlo or ""
        if len(nazwisko.split("-")[0]) < 3 or len(nazwisko) < 3:
            zastrzezenia.append(
                "osoba %d (karta %d): nazwisko krótsze niż trzy znaki — %r" % (ident, instytucja, nazwisko)
            )
        elif _uprosc(nazwisko.split("-")[0]) in pospolite or _uprosc(nazwisko) in pospolite:
            zastrzezenia.append(
                "osoba %d (karta %d): w miejscu nazwiska wyraz pospolity — %r" % (ident, instytucja, nazwisko)
            )
        if not zrodlo:
            zastrzezenia.append(
                "osoba %d (karta %d): wpis bez adresu strony źródłowej" % (ident, instytucja)
            )
        klucz = (instytucja, _uprosc(imie or ""), _uprosc(nazwisko))
        obsadzone.setdefault(klucz, set()).add(funkcja)

    for (instytucja, imie, nazwisko), funkcje in sorted(obsadzone.items()):
        if len(funkcje) > 1:
            zastrzezenia.append(
                "karta %d: ta sama osoba (%s %s) na dwóch stanowiskach kierowniczych — %s"
                % (instytucja, imie, nazwisko, ", ".join(sorted(funkcje)))
            )

    gdzie: dict = {}
    for _, instytucja, funkcja, imie, nazwisko, _ in wiersze:
        klucz = (funkcja, _uprosc(imie or ""), _uprosc(nazwisko or ""))
        gdzie.setdefault(klucz, set()).add(_uprosc(karty.get(instytucja) or ""))
    for (funkcja, imie, nazwisko), sady in sorted(gdzie.items()):
        if len(sady) > 1:
            zastrzezenia.append(
                "%s: ta sama osoba (%s %s) w %d sądach — %s"
                % (funkcja, imie, nazwisko, len(sady), "; ".join(sorted(sady)))
            )
    return zastrzezenia
