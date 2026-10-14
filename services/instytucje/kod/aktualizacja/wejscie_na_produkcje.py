"""Zbudowanie kandydata w przedsionku — bez dotykania produkcji i bez zaglądania do wydań.

Układ wydań wzorem Vercela (plan pkt 104). Bieg z zegara buduje **nienaruszalne
wydanie wprost w ``przedsionek/``** i nadaje mu werdykt pomarańczowy (pkt 83).
To jedyne miejsce, do którego bieg pisze: ``wydania/`` jest składem baz już
zastąpionych na produkcji i bieg tam nie zagląda. Produkcji nie rusza: podmienia
ją wyłącznie ręczne zatwierdzenie
(``zatwierdz_bieg.sh``, pkt 84) albo cofnięcie (``cofnij.sh``, pkt 30). Dzięki
temu przeróbka ``bieg_kwartalny.sh`` nie otworzy drogi na produkcję — kod podmiany
odmawia pracy bez ręcznego zatwierdzającego.

Werdykt bramki „zielony” (brak wady) automat sprowadza do **pomarańczowego**:
kandydat czeka na człowieka. Werdykt „czerwony” zostaje w przedsionku jako wydanie
odrzucone (manifest i dziennik na zawsze, pkt 33) — nikt na niego nie czeka.
„Bez zmian” nie tworzy wydania.

Kody wyjścia (pkt 1): 0 dla „pomarańczowy” i „bez zmian”, 2 dla „czerwony”
i awarii — żeby systemd nie meldował awarii co kwartał, a nieudany bieg nie
meldował sukcesu.

    python3 -m kod.aktualizacja.wejscie_na_produkcje --kandydat kandydat/instytucje.db --bieg 20260927
    python3 -m kod.aktualizacja.wejscie_na_produkcje --kandydat … --na-sucho
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

from kod.aktualizacja import bramka
from kod.aktualizacja import przelaczanie
from kod.aktualizacja import wydania

from kod import ustawienia as ust

# Wykaz świadomych zmian w dzienniku wydania — czyta go ponowna bramka zatwierdzenia.
NAZWA_SWIADOMYCH = "swiadome-zmiany.json"


def teraz() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def wlacznik_stop() -> Path | None:
    """Plik STOP wstrzymujący bieg (pkt 6) — sprawdzany też tutaj, nie tylko w powłoce."""
    for kandydat in (ust.KORZEN / "STOP", ust.KORZEN / "produkcja" / "STOP"):
        if kandydat.exists():
            return kandydat
    return None


def dopisz_dziennik(wpis: dict) -> None:
    ust.DZIENNIK_BIEGOW.parent.mkdir(parents=True, exist_ok=True)
    with ust.DZIENNIK_BIEGOW.open("a", encoding="utf-8") as f:
        f.write(json.dumps(wpis, ensure_ascii=False) + "\n")


def baza_produkcyjna() -> Path | None:
    """Baza serwowana dziś — z katalogu produkcji albo ze starego układu.

    Układ wydań: ``produkcja/baza/instytucje.db``. Stary układ (przed migracją):
    baza leży w ``produkcja/biezaca/instytucje.db`` — bramka ma porównać kandydata
    z NIĄ, a nie z samym sobą (zarzut 8). ``None`` dopiero, gdy nie ma żadnej.
    """
    if ust.PRODUKCJA.exists():
        baza = ust.baza_produkcji()
        if baza.exists():
            return baza
        stara = ust.PRODUKCJA / "biezaca" / ust.NAZWA_BAZY
        if stara.exists():
            return stara
    return None


def _nazwa_produkcji() -> str | None:
    """Numer wydania leżącego na produkcji — nie nazwa katalogu (pkt 84).

    ``przy_produkcji`` w manifeście kandydata ma trzymać numer wydania (np.
    ``2026-09-18-01``), żeby zatwierdzenie mogło sprawdzić, czy produkcja nie
    zmieniła się od zbudowania kandydata. Sama nazwa katalogu („produkcja”)
    nigdy nie zgodziłaby się z numerem wydania i blokowałaby zatwierdzenie.
    """
    prod = wydania.wydanie_produkcyjne()
    return wydania.nazwa_wydania(prod) if prod else None


def policz_zmiany_pol(sciezka: str | None) -> int:
    if not sciezka or not Path(sciezka).exists():
        return 0
    with Path(sciezka).open(encoding="utf-8") as plik:
        return sum(1 for wiersz in plik if wiersz.strip())


def pominiete_karty(sciezka: str | None) -> int | None:
    """Liczba kart pominiętych w biegu (bez dopasowania do źródła) z podsumowania części 3 (pkt 8)."""
    if not sciezka or not Path(sciezka).exists():
        return None
    try:
        return int(json.loads(Path(sciezka).read_text(encoding="utf-8"))["pominietych_kart"])
    except (ValueError, KeyError, TypeError):
        return None


def ostempluj(baza: Path, bieg: str, zmian_pol: int, pominietych: int | None = None) -> dict:
    """Nadaje kandydatowi ``user_version`` i ``stan_na`` (pkt 17) oraz wiersz biegu.

    Numerem wersji jest data biegu (``YYYYMMDD``); ``stan_na`` w tabeli ``metryka``
    niesie tę samą datę w postaci czytelnej — obie wartości ustawiamy razem, żeby
    nigdy nie rozjechały się między sobą. ``VACUUM INTO`` przy budowie wydania
    zachowuje ``user_version`` i wiersz ``metryka``, więc stempel przechodzi
    do nienaruszalnej bazy wydania.
    """
    cyfry = "".join(c for c in bieg if c.isdigit())[:8] or time.strftime("%Y%m%d")
    wersja = int(cyfry)
    stan_na = f"{cyfry[:4]}-{cyfry[4:6]}-{cyfry[6:8]}"
    pol = sqlite3.connect(baza)
    pol.execute(f"pragma user_version = {wersja}")
    pol.execute("INSERT INTO metryka(klucz, wartosc) VALUES('stan_na', ?)"
                " ON CONFLICT(klucz) DO UPDATE SET wartosc = excluded.wartosc", (stan_na,))
    uwagi = "bieg kwartalny — wyłącznie treść pól; kart nie zakładano i nie kasowano"
    if pominietych is not None:
        # Karty bez dopasowania do źródła bieg pomija — liczba musi być widoczna (pkt 8).
        uwagi += f"; pominiętych kart (bez dopasowania do źródła): {pominietych}"
    pol.execute(
        "INSERT INTO biegi_aktualizacji (id, rodzaj, start, koniec, nowe, zmienione,"
        " usuniete, blad, uwagi) VALUES (?,?,?,?,?,?,?,?,?)",
        (bieg, "odswiezenie-pol", teraz(), teraz(), "0", str(zmian_pol), "0", "", uwagi))
    pol.commit()
    pol.close()
    return {"user_version": wersja, "stan_na": stan_na, "zmian_pol": zmian_pol,
            "pominietych_kart": pominietych}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kandydat", required=True, help="baza kandydująca (np. z kandydat/)")
    ap.add_argument("--bieg", default=None, help="numer biegu; bez niego — czas uruchomienia")
    ap.add_argument("--zmiany-pol", default=None,
                    help="dziennik jsonl biegu — wiersz na zmienione pole")
    ap.add_argument("--zmiana-skladu", action="store_true",
                    help="świadome wydanie zmieniające skład kart — przekazywane bramce")
    ap.add_argument("--powod-skladu", default="",
                    help="uzasadnienie zgody na zmianę składu; wymagane przy --zmiana-skladu")
    ap.add_argument("--na-sucho", action="store_true",
                    help="uruchom samą bramkę — nie buduj wydania i nie stawiaj go w przedsionku")
    ap.add_argument("--tryb", default="bieg", choices=("bieg", "wydanie"),
                    help="tryb bramki wedle K4")
    ap.add_argument("--kod-zrodlo", default=None, help="katalog kodu do migawki wydania")
    ap.add_argument("--podglad", default=None,
                    help="katalog podglądu do migawki wydania; bez niego — położenie domyślne"
                         " zbuduj_wydanie (kod/podglad/statyczne), nigdy wydanie bez podglądu (pkt 104)")
    ap.add_argument("--zestaw", default=None,
                    help="zestaw-zmian.jsonl biegu — trafia do dziennika wydania (do zatwierdzenia)")
    ap.add_argument("--podsumowanie", default=None,
                    help="podsumowanie biegu części 3 — liczba pominiętych kart (pkt 8)")
    ap.add_argument("--swiadome-zmiany", default=None,
                    help="wykaz świadomych zmian wydania (JSON, tylko --tryb wydanie) — "
                         "przekazywany bramce i zapisywany w dzienniku wydania")
    a = ap.parse_args()

    if a.zmiana_skladu and not a.powod_skladu.strip():
        print("--zmiana-skladu wymaga powodu: --powod-skladu \"…\"", file=sys.stderr)
        return 2

    stop = wlacznik_stop()
    if stop:
        wpis = {"bieg": a.bieg, "czas": teraz(), "decyzja": f"wstrzymane — wyłącznik {stop}"}
        dopisz_dziennik(wpis)
        print(f"wyłącznik {stop} — bieg wstrzymany")
        return 0

    bieg = a.bieg or time.strftime("%Y%m%dT%H%M%S")
    kandydat = Path(a.kandydat)
    if not kandydat.exists():
        print(f"nie ma pliku {kandydat}", file=sys.stderr)
        return 2

    odniesienie = baza_produkcyjna()
    pierwsze_wydanie = odniesienie is None

    wynik_json = ust.DZIENNIKI / f"bramka-{bieg}.json"
    wynik_json.parent.mkdir(parents=True, exist_ok=True)
    werdykt, wynik = bramka.uruchom(
        kandydat, odniesienie or kandydat, tryb=a.tryb, wynik=wynik_json,
        zmiana_skladu=a.zmiana_skladu, powod_skladu=a.powod_skladu,
        zestaw=Path(a.zestaw) if a.zestaw else None,
        swiadome_zmiany=Path(a.swiadome_zmiany) if a.swiadome_zmiany else None)

    wpis = {"bieg": bieg, "kandydat": str(kandydat), "werdykt": werdykt,
            "zarzuty": wynik.get("zarzuty", []), "uwagi": wynik.get("uwagi", []),
            "liczby": wynik.get("liczby", {}), "czas": teraz(),
            "zmiana_skladu": {"zgoda": bool(a.zmiana_skladu), "powod": a.powod_skladu}}
    print(f"bramka: {werdykt}"
          + (f" — {'; '.join(wynik.get('zarzuty', []))}" if wynik.get("zarzuty") else ""))

    if a.na_sucho:
        wpis["decyzja"] = "na-sucho — wydania nie budowano"
        dopisz_dziennik(wpis)
        return 0 if werdykt != "czerwony" else 1

    if werdykt == "czerwony":
        # Wydanie odrzucone — manifest i dziennik zostają na zawsze (pkt 33).
        # Odrzucony kandydat zostaje w przedsionku — nigdy nie był na produkcji,
        # więc do ``wydania/`` nie ma wstępu (manifest i dziennik na zawsze, pkt 33).
        odrzucone = wydania.zbuduj_wydanie(
            kandydat, werdykt="czerwony", bieg=bieg,
            kod_zrodlo=Path(a.kod_zrodlo) if a.kod_zrodlo else None,
            wpisy_dziennika=_wpisy_dziennika(a, wynik_json),
            dodatki_manifestu={"zarzuty": wynik.get("zarzuty", [])})
        wydania.sprzataj_przedsionek()
        wpis["decyzja"] = f"odrzucone w przedsionku → {odrzucone.name}"
        wpis["wydanie"] = odrzucone.name
        dopisz_dziennik(wpis)
        return 2

    if werdykt == bramka.BEZ_ZMIAN and not pierwsze_wydanie:
        wpis["decyzja"] = "bez zmian — kandydat nie różni się od produkcji"
        dopisz_dziennik(wpis)
        return 0

    # Werdykt bramki „zielony” (albo pierwsze wydanie) — automat stawia kandydata
    # w przedsionku z werdyktem pomarańczowym. Zielony nadaje wyłącznie człowiek.
    stempel = ostempluj(kandydat, bieg, policz_zmiany_pol(a.zmiany_pol),
                        pominiete_karty(a.podsumowanie))
    # Bez ``--podglad`` zostaje położenie domyślne ``zbuduj_wydanie`` — wartownik
    # ``_BRAK``, nie ``None`` (``None`` znaczyłoby „wydanie bez podglądu”, pkt 104).
    podglad = Path(a.podglad) if a.podglad else wydania.DOMYSLNE
    kandydat_wydanie = wydania.zbuduj_wydanie(
        kandydat, werdykt="pomaranczowy", bieg=bieg,
        kod_zrodlo=Path(a.kod_zrodlo) if a.kod_zrodlo else None,
        podglad_zrodlo=podglad,
        wpisy_dziennika=_wpisy_dziennika(a, wynik_json),
        # Zgoda na zmianę składu zapisana w manifeście kandydata (zarzut 5c): ponowna
        # bramka przy zatwierdzeniu musi dostać tę samą zgodę, inaczej zgłosiłaby
        # zmianę składu jako zarzut i wydanie ręczne (wdroz_wytwor.sh --zatwierdzam)
        # nie mogłoby się udać (pkt 84).
        dodatki_manifestu={"stan_na": stempel["stan_na"], "zmian_pol": stempel["zmian_pol"],
                           "przy_produkcji": _nazwa_produkcji(),
                           "zmiana_skladu": {"zgoda": bool(a.zmiana_skladu),
                                             "powod": a.powod_skladu},
                           "swiadome_zmiany": (NAZWA_SWIADOMYCH if a.swiadome_zmiany
                                               else None),
                           "swiadome": wynik.get("swiadome", [])})
    stan_przedsionka = przelaczanie.postaw_przedsionek(kandydat_wydanie)
    wydania.sprzataj_przedsionek()
    wydania.sprzataj_robocze()

    wpis.update({"decyzja": f"pomarańczowy — czeka w przedsionku → {kandydat_wydanie.name}",
                 "werdykt": "pomaranczowy", "wydanie": kandydat_wydanie.name,
                 "stempel": stempel, "przedsionek": stan_przedsionka})
    dopisz_dziennik(wpis)
    print(f"pomarańczowy — kandydat {kandydat_wydanie.name} czeka w przedsionku; "
          f"wersja danych {stempel['user_version']}, stan na {stempel['stan_na']}, "
          f"pól zmienionych {stempel['zmian_pol']}. "
          f"Ręczne wydanie: kod/aktualizacja/zatwierdz_bieg.sh {bieg} --zatwierdzajacy <ty>")
    return 0


def _wpisy_dziennika(a, wynik_json: Path) -> dict[str, Path]:
    """Materiał do dziennika wydania: wynik bramki, wykaz podmian, zestaw zmian (pkt 85, 96).

    Zestaw zmian trafia do dziennika wydania, żeby zatwierdzenie miało z czego
    zapisać podmiany w źródle prawdy — bez sięgania do warstwy roboczej biegu,
    która może być już posprzątana (pkt 2.1, 3.7).
    """
    wpisy = {"bramka.json": wynik_json}
    if a.zmiany_pol and Path(a.zmiany_pol).exists():
        wpisy["zmiany-pol.jsonl"] = Path(a.zmiany_pol)
    if a.zestaw and Path(a.zestaw).exists():
        wpisy["zestaw-zmian.jsonl"] = Path(a.zestaw)
    if getattr(a, "swiadome_zmiany", None) and Path(a.swiadome_zmiany).exists():
        wpisy[NAZWA_SWIADOMYCH] = Path(a.swiadome_zmiany)
    return wpisy


if __name__ == "__main__":
    sys.exit(main())
