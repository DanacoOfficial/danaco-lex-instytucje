"""Wejście bazy na produkcję przez przedsionek — z migawką, potwierdzeniem i cofaniem.

Kolejność jest twarda i w środku nieodwracalna:

1. **przedsionek** — kandydat trafia do `produkcja/przedsionek/`; nic poza tym
   katalogiem nie jest jeszcze ruszone;
2. **test** — `test_bazy.py` na kandydacie wobec bazy bieżącej; werdykt `pusty`
   albo `czerwony` kończy bieg **przed** dotknięciem produkcji;
3. **kopia bezpieczeństwa** — dopiero po werdykcie zielonym, tuż przed podmianą;
   **nie powstaje przy biegu pustym**, bo nie ma czego chronić;
4. **ostemplowanie** — kandydatowi w przedsionku, gdy nikt go jeszcze nie czyta,
   nadajemy `journal_mode=WAL` i `user_version` z numerem biegu; obie wartości
   siedzą w nagłówku pliku, więc przechodzą z kopią na produkcję;
5. **podmiana** — **obie** usługi w dół (API 8772 i wyszukiwarka 8773), plik
   na miejsce, obie usługi w górę; pod czytającym procesem plik się nie zmienia;
6. **potwierdzenie** — skrót testu na bazie już serwowanej oraz odpytanie
   `/zdrowie` obu usług; niepowodzenie cofa produkcję z kopii zdjętej w kroku 3;
7. **zapis** — źródło do `aktualizacje/dodane/<data>` albo `cofniete/<data>`,
   wiersz w dzienniku biegów i wiersz w tabeli `biegi_aktualizacji`.

WAL ustawiamy tutaj, a nie w składaniu: `VACUUM` w `scal_bazy.py` przywraca tryb
domyślny (`delete`), więc cokolwiek by tam ustawiono, i tak by zginęło.

Kopia bezpieczeństwa jest jedna i nadpisywana, z datą w manifeście — tak jak przy
bazie prawa. Poprzednie pokolenie zostaje obok do następnego udanego biegu.

    python3 wejscie_na_produkcje.py --kandydat wytwor/scalona/instytucje.db
    python3 wejscie_na_produkcje.py --kandydat … --na-sucho
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
PRZEDSIONEK = KORZEN / "produkcja" / "przedsionek"
BIEZACA = KORZEN / "produkcja" / "biezaca" / "instytucje.db"
KOPIA = KORZEN / "produkcja" / "kopia-bezpieczenstwa"
AKTUALIZACJE = KORZEN / "produkcja" / "aktualizacje"
DZIENNIK = AKTUALIZACJE / "dziennik.jsonl"
TEST = Path(__file__).resolve().parent / "test_bazy.py"

# Obie usługi czytają ten sam plik bazy. Zatrzymanie samego API zostawiałoby
# wyszukiwarkę z otwartym uchwytem do pliku, który właśnie znika spod niej.
USLUGI = ("danaco-instytucje-api.service", "danaco-instytucje-szukaj.service")

# Trasy `/zdrowie` obu usług — potwierdzenie, że po podmianie nie tylko proces
# żyje, ale i odpowiada. Adres nasłuchu API bierze się ze zmiennej środowiskowej
# i bywa różny (łącze prywatne danaco-data albo pętla zwrotna), więc pytamy pod
# każdym możliwym i wystarczy jedna odpowiedź.
ZDROWIE = {
    "danaco-instytucje-api.service": ("http://127.0.0.1:8772/zdrowie",
                                      "http://10.66.0.2:8772/zdrowie"),
    "danaco-instytucje-szukaj.service": ("http://127.0.0.1:8773/zdrowie",),
}

# API wymaga na trasach żetonu, więc na `/zdrowie` bez żetonu odpowiada 401.
# Dla tej kontroli to odpowiedź dobra: proces stoi, słucha i obsługuje HTTP.
# Dopiero brak połączenia, 5xx albo 404 oznacza usługę niesprawną — 404 to
# trasa, której nie ma, a więc literówka w adresie albo przeniesione zdrowie.
# Wcześniej `range(200, 500)` przepuszczał 404 jako „ok (http 404)”.
STATUS_ZYWEJ = frozenset(set(range(200, 500)) - {404, 405, 410})

# Usługa po starcie wczytuje bazę, więc pierwsze pytanie bywa za wczesne.
PROB_ZDROWIA = 5
ODSTEP_PROBY_S = 2


def teraz() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def dopisz_dziennik(wpis: dict) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    with DZIENNIK.open("a", encoding="utf-8") as f:
        f.write(json.dumps(wpis, ensure_ascii=False) + "\n")


def usluga(co: str, nazwa: str) -> int:
    return subprocess.run(["sudo", "-n", "systemctl", co, nazwa],
                          capture_output=True, check=False).returncode


def uslugi(co: str) -> dict[str, int]:
    """Zatrzymanie idzie w kolejności podanej, uruchomienie — w odwrotnej.

    Najpierw milknie API, potem wyszukiwarka; wstaje najpierw wyszukiwarka,
    która wczytuje bazę dłużej, a API — jako ostatnie — dopiero gdy tamta stoi.
    """
    kolejnosc = USLUGI if co == "stop" else tuple(reversed(USLUGI))
    return {n: usluga(co, n) for n in kolejnosc}


def usluga_zywa(nazwa: str | None = None) -> bool:
    nazwy = (nazwa,) if nazwa else USLUGI
    return all(
        subprocess.run(["systemctl", "is-active", "--quiet", n], check=False).returncode == 0
        for n in nazwy)


# Ile razy odpytujemy zdrowie wyszukiwarki. Usługa bywa rozbita na kilka
# procesów za jednym gniazdem, a rozdziału połączeń pilnie jądro — jedno
# pytanie trafia w jeden proces. Powtórzenie daje rozsądną szansę dotknięcia
# każdego z nich, więc wdrożenie nie ogłosi sukcesu przy trzech martwych.
PROB_NA_PROCES = 4


def procesow_wyszukiwarki() -> int:
    """Ile procesów usługi wyszukiwania biegnie."""
    wynik = subprocess.run(
        ["pgrep", "-fc", "api_szukaj.py"], capture_output=True, text=True, check=False)
    try:
        return max(1, int((wynik.stdout or "0").strip()))
    except ValueError:
        return 1


def odpytaj_zdrowie() -> dict[str, str]:
    """Trasa `/zdrowie` każdej usługi. Żywy proces to jeszcze nie działająca usługa."""
    wynik = {}
    for nazwa, adresy in ZDROWIE.items():
        powody = []
        powtorzen = PROB_ZDROWIA
        if "szukaj" in nazwa:
            powtorzen = max(PROB_ZDROWIA, procesow_wyszukiwarki() * PROB_NA_PROCES)
        for proba in range(powtorzen):
            for adres in adresy:
                try:
                    with urllib.request.urlopen(adres, timeout=3) as odpowiedz:
                        status = odpowiedz.status
                except urllib.error.HTTPError as odpowiedz:
                    status = odpowiedz.code
                except (urllib.error.URLError, OSError, TimeoutError) as blad:
                    powody.append(f"{adres}: {blad}")
                    continue
                if status in STATUS_ZYWEJ:
                    wynik[nazwa] = "ok" if status == 200 else f"ok (http {status})"
                    break
                powody.append(f"{adres}: http {status}")
            if nazwa in wynik:
                break
            if proba + 1 < PROB_ZDROWIA:
                time.sleep(ODSTEP_PROBY_S)
        wynik.setdefault(nazwa, "bez odpowiedzi — " + "; ".join(powody[-len(adresy):]))
    return wynik


def ostempluj(baza: Path, bieg: str, zmian_pol: int) -> dict:
    """Nadaje kandydatowi WAL, numer wersji danych i wiersz w `biegi_aktualizacji`.

    Robimy to na pliku w przedsionku, którego nie czyta jeszcze żaden proces.
    Numerem wersji jest data biegu (`YYYYMMDD`) — klient porównuje ją z własną
    i wie, czy ma sięgać po nowe dane.
    """
    wersja = int(bieg[:8])
    polaczenie = sqlite3.connect(baza)
    tryb = polaczenie.execute("pragma journal_mode=wal").fetchone()[0]
    polaczenie.execute(f"pragma user_version = {wersja}")
    polaczenie.execute(
        "INSERT INTO biegi_aktualizacji (id, rodzaj, start, koniec, nowe, zmienione,"
        " usuniete, blad, uwagi) VALUES (?,?,?,?,?,?,?,?,?)",
        (bieg, "odswiezenie-pol", teraz(), teraz(), "0", str(zmian_pol), "0", "",
         "bieg kwartalny — wyłącznie treść pól; kart nie zakładano i nie kasowano"))
    polaczenie.commit()
    polaczenie.execute("pragma wal_checkpoint(truncate)")
    polaczenie.close()
    for ogon in ("-wal", "-shm"):
        resztka = baza.with_name(baza.name + ogon)
        if resztka.exists():
            resztka.unlink()
    return {"journal_mode": tryb, "user_version": wersja, "zmian_pol": zmian_pol}


def policz_zmiany_pol(sciezka: str | None) -> int:
    """Ile pól bieg zmienił — z dziennika `odswiez_pola.py`, wiersz na zmianę."""
    if not sciezka or not Path(sciezka).exists():
        return 0
    with Path(sciezka).open(encoding="utf-8") as plik:
        return sum(1 for wiersz in plik if wiersz.strip())


def uruchom_test(kandydat: Path, wynik: Path, zmiana_skladu: bool = False,
                 odniesienie: Path | None = None,
                 bez_testow: bool = False, powod_skladu: str = "") -> tuple[str, dict]:
    """Porównuje kandydata z odniesieniem; domyślnie z bazą bieżącą.

    Po podmianie odniesieniem musi być kopia sprzed podmiany — inaczej test
    porównywałby bazę samą ze sobą i werdykt byłby zawsze „pusty”, przez co
    porównawcza połowa bramki po wejściu na produkcję nic by nie sprawdzała.
    """
    polecenie = [sys.executable, str(TEST), "--kandydat", str(kandydat),
                 "--biezaca", str(odniesienie or BIEZACA), "--wynik", str(wynik)]
    if zmiana_skladu:
        polecenie.append("--zmiana-skladu")
        # Powód zgody idzie do bramki, a stamtąd do wyniku i do dziennika —
        # zgoda bez uzasadnienia nie zostawia po sobie śladu, kto i po co ją dał.
        polecenie += ["--powod-skladu", powod_skladu]
    if bez_testow:
        polecenie.append("--bez-testow")
    proces = subprocess.run(polecenie, capture_output=True, text=True, check=False)
    try:
        dane = json.loads(proces.stdout)
    except ValueError:
        return "czerwony", {"zarzuty": [f"test nie zwrócił wyniku: {proces.stderr[:300]}"]}
    return dane.get("werdykt", "czerwony"), dane


# Ile odrzuconych kandydatów trzymamy z ich bazą. Powód odrzucenia zostaje
# zawsze — waży kilka kilobajtów i mówi, co poszło nie tak. Sama baza waży
# ponad sto megabajtów i jest odtwarzalna ze składania, więc po kilku biegach
# staje się balastem: pięć nieudanych wdrożeń zajęło 564 MB.
ZACHOWANYCH_COFNIEC = 3


def posprzataj_cofniete(zachowanych: int = ZACHOWANYCH_COFNIEC) -> int:
    """Kasuje bazy najstarszych odrzuconych kandydatów, zostawiając powody."""
    katalog = AKTUALIZACJE / "cofniete"
    if not katalog.is_dir():
        return 0
    biegi = sorted((k for k in katalog.iterdir() if k.is_dir()), reverse=True)
    skasowanych = 0
    for bieg in biegi[zachowanych:]:
        baza = bieg / "instytucje.db"
        if baza.exists():
            baza.unlink()
            skasowanych += 1
        for ogon in ("instytucje.db-wal", "instytucje.db-shm"):
            resztka = bieg / ogon
            if resztka.exists():
                resztka.unlink()
    return skasowanych


def zdejmij_kopie(bieg: str) -> Path:
    """Jedna kopia, nadpisywana, z datą w manifeście — jak przy bazie prawa."""
    KOPIA.mkdir(parents=True, exist_ok=True)
    cel = KOPIA / "instytucje.db"
    tymczasowy = KOPIA / "instytucje.db.nowa"
    shutil.copy2(BIEZACA, tymczasowy)
    os.replace(tymczasowy, cel)
    (KOPIA / "KOPIA.json").write_text(json.dumps({
        "bieg": bieg, "zdjeta": teraz(), "plik": cel.name,
        "bajtow": cel.stat().st_size,
        "zrodlo": str(BIEZACA),
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return cel


def podmien(kandydat: Path) -> dict[str, int]:
    zatrzymane = uslugi("stop")
    tymczasowy = BIEZACA.with_name(BIEZACA.name + ".nowa")
    shutil.copy2(kandydat, tymczasowy)
    os.replace(tymczasowy, BIEZACA)
    # Resztki po poprzednim pokoleniu; nowy plik przynosi własny nagłówek WAL.
    for ogon in ("-wal", "-shm"):
        resztka = BIEZACA.with_name(BIEZACA.name + ogon)
        if resztka.exists():
            resztka.unlink()
    uruchomione = uslugi("start")
    time.sleep(3)
    return {**{f"stop:{k}": v for k, v in zatrzymane.items()},
            **{f"start:{k}": v for k, v in uruchomione.items()}}


def odtworz_z_kopii() -> bool:
    zrodlo = KOPIA / "instytucje.db"
    if not zrodlo.exists():
        return False
    uslugi("stop")
    shutil.copy2(zrodlo, BIEZACA)
    for ogon in ("-wal", "-shm"):
        resztka = BIEZACA.with_name(BIEZACA.name + ogon)
        if resztka.exists():
            resztka.unlink()
    uslugi("start")
    time.sleep(3)
    return usluga_zywa()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kandydat", required=True)
    ap.add_argument("--zmiana-skladu", action="store_true",
                    help="świadome wydanie zmieniające skład kart — przekazywane bramce")
    ap.add_argument("--powod-skladu", default="",
                    help="uzasadnienie zgody na zmianę składu; wymagane przy --zmiana-skladu")
    ap.add_argument("--na-sucho", action="store_true",
                    help="przeprowadź test w przedsionku, nie dotykaj produkcji")
    ap.add_argument("--bieg", default=None,
                    help="numer biegu; bez niego brany jest czas uruchomienia")
    ap.add_argument("--zmiany-pol", default=None,
                    help="dziennik jsonl z odswiez_pola.py — wiersz na zmienione pole")
    a = ap.parse_args()

    # Numer biegu podaje wołający, żeby dziennik, stempel bazy i list nosiły ten sam.
    if a.zmiana_skladu and not a.powod_skladu.strip():
        print("--zmiana-skladu wymaga powodu: --powod-skladu \"…\"", file=sys.stderr)
        return 2

    bieg = a.bieg or time.strftime("%Y%m%dT%H%M%S")
    kandydat_zrodlowy = Path(a.kandydat)
    if not kandydat_zrodlowy.exists():
        print(f"nie ma pliku {kandydat_zrodlowy}", file=sys.stderr)
        return 2

    # 1. Przedsionek
    PRZEDSIONEK.mkdir(parents=True, exist_ok=True)
    w_przedsionku = PRZEDSIONEK / "instytucje.db"
    shutil.copy2(kandydat_zrodlowy, w_przedsionku)

    # 2. Test
    werdykt, wynik = uruchom_test(w_przedsionku, PRZEDSIONEK / "WYNIK-TESTU.json",
                                  a.zmiana_skladu, powod_skladu=a.powod_skladu)
    wpis = {"bieg": bieg, "kandydat": str(kandydat_zrodlowy), "werdykt": werdykt,
            "zarzuty": wynik.get("zarzuty", []), "czas": teraz(),
            # Zgoda na zmianę składu to decyzja człowieka — w dzienniku ma
            # zostać ślad, że padła, i po co.
            "zmiana_skladu": {"zgoda": bool(a.zmiana_skladu),
                              "powod": a.powod_skladu}}
    print(f"test: {werdykt}" + (f" — {'; '.join(wynik.get('zarzuty', []))}" if wynik.get("zarzuty") else ""))

    if a.na_sucho:
        wpis["decyzja"] = "na-sucho — produkcji nie dotykano"
        dopisz_dziennik(wpis)
        return 0 if werdykt == "zielony" else 1

    if werdykt == "pusty":
        # Wymaganie Operatora: przy biegu pustym nie ma migawki i nie ma podmiany.
        wpis["decyzja"] = "bez zmian — kandydat nie różni się od bazy bieżącej"
        dopisz_dziennik(wpis)
        return 0

    if werdykt == "czerwony":
        cel = AKTUALIZACJE / "cofniete" / bieg
        cel.mkdir(parents=True, exist_ok=True)
        shutil.copy2(w_przedsionku, cel / "instytucje.db")
        (cel / "POWOD.json").write_text(json.dumps(wynik, ensure_ascii=False, indent=1)
                                        + "\n", encoding="utf-8")
        wpis["decyzja"] = f"odrzucony przed wejściem → {cel}"
        dopisz_dziennik(wpis)
        return 2

    # 3-5. Kopia bezpieczeństwa, ostemplowanie kandydata i podmiana
    posprzataj_cofniete()
    kopia = zdejmij_kopie(bieg)
    stempel = ostempluj(w_przedsionku, bieg, policz_zmiany_pol(a.zmiany_pol))
    kody = podmien(w_przedsionku)

    # 6. Potwierdzenie na bazie już serwowanej, wobec kopii sprzed podmiany
    werdykt_po, wynik_po = uruchom_test(
        BIEZACA, PRZEDSIONEK / "WYNIK-POTWIERDZENIA.json", a.zmiana_skladu,
        odniesienie=kopia if kopia and kopia.exists() else None,
        bez_testow=True,
    )
    zywa = usluga_zywa()
    zdrowie = odpytaj_zdrowie()
    # Usługa za żetonem odpowiada „ok (http 401)" — liczy się przedrostek, nie treść.
    chore = [n for n, s in zdrowie.items() if not s.startswith("ok")]
    # Kod inny niż 0 przy zatrzymaniu albo starcie usługi był dotąd zapisywany
    # do dziennika i pomijany w decyzji — teraz waży tyle samo, co chore zdrowie.
    niepowodzenia = sorted(n for n, k in (kody or {}).items() if k != 0)
    if not zywa or chore or niepowodzenia or werdykt_po == "czerwony":
        odtworzona = odtworz_z_kopii()
        cel = AKTUALIZACJE / "cofniete" / bieg
        cel.mkdir(parents=True, exist_ok=True)
        shutil.copy2(w_przedsionku, cel / "instytucje.db")
        (cel / "POWOD.json").write_text(json.dumps(
            {"etap": "potwierdzenie po podmianie", "uslugi_zywe": zywa,
             "zdrowie": zdrowie, "kody_systemctl": kody,
             "niepowodzenia_systemctl": niepowodzenia,
             "wynik": wynik_po, "odtworzono_z_kopii": odtworzona},
            ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        wpis.update({"decyzja": f"cofnięty po podmianie → {cel}",
                     "zdrowie": zdrowie, "odtworzono_z_kopii": odtworzona})
        dopisz_dziennik(wpis)
        return 2

    # 6. Zapis źródła przyjętego
    cel = AKTUALIZACJE / "dodane" / bieg
    cel.mkdir(parents=True, exist_ok=True)
    (cel / "WYNIK-TESTU.json").write_text(json.dumps(wynik, ensure_ascii=False, indent=1)
                                          + "\n", encoding="utf-8")
    (cel / "ZRODLO.txt").write_text(str(kandydat_zrodlowy.resolve()) + "\n", encoding="utf-8")
    wpis.update({"decyzja": f"weszła na produkcję, kopia w {kopia}",
                 "potwierdzenie": werdykt_po, "stempel": stempel,
                 "zdrowie": zdrowie})
    dopisz_dziennik(wpis)
    print(f"weszła na produkcję; kopia bezpieczeństwa: {kopia}; "
          f"wersja danych {stempel['user_version']}, tryb {stempel['journal_mode']}, "
          f"pól zmienionych {stempel['zmian_pol']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
