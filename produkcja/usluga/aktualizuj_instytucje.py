#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Repozytorium Instytucji — bieg miesięczny aktualizacji (wszystkie trzy grupy).
===============================================================================
Uruchamiany z jednostki systemd danaco-instytucje.service (timer: pierwszy dzień
miesiąca w nocy) albo ręcznie: `python3 aktualizuj_instytucje.py [--grupa ...]`.

Co robi, po kolei:
  1. sądy         — odswiez_sady.sh (zbiory MS z dane.gov.pl, rozporządzenie z bazy prawa,
                    strony sądów wg robots.txt, wpis upsertem),
  2. prokuratury  — aktualizuj_prokuratury.sh (Dz.U. 2026 poz. 351 z bazy prawa, gov.pl),
  3. komornicy    — aktualizuj_komornikow.sh (rejestr Krajowej Rady Komorniczej),
  3a. wydzialy    — odswiez_wydzialy.sh (wydziały sądów z Archiwum Internetu; strony
                    sądów zabraniają robotom wstępu, więc czytamy indeks archiwum),
  4. powiązania   — powiaz_komornikow_z_sadami.py (rewir -> sąd rejonowy z rejestru MS),
  5. kontrola     — liczby po biegu wobec liczb sprzed biegu (spadek > 20% = błąd),
                    rekordy bez zrodlo_url/pobrano (musi być 0),
  6. poczta       — lex_poczta (Informacja po udanym biegu; Uwaga, gdy jedna grupa
                    zawiodła; Awaria, gdy kontrola po biegu wykryła ubytek danych).

Wznawialność: stan biegu w stan-aktualizacji.json. Gdy poprzedni bieg został
przerwany (brak `koniec`) i ma mniej niż 3 dni, grupy zakończone pomyślnie są
pomijane, a bieg jest kontynuowany od pierwszej niezakończonej.
Rejestr biegów: tabela biegi_aktualizacji (rodzaj 'aktualizacja-miesieczna'),
poszczególne grupy dopisują tam własne wiersze.

Zmienne środowiskowe:
  DANACO_INSTYTUCJE_POCZTA   adresat powiadomień (domyślnie dnaharnowicz@danaco-group.pl)
  DANACO_INSTYTUCJE_BEZ_POCZTY=1   nie wysyłaj listów (próby ręczne)
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

KATALOG = Path(__file__).resolve().parent
sys.path.insert(0, str(KATALOG))
from instytucje_db import BazaInstytucji, teraz  # noqa: E402

BAZA = KATALOG / "instytucje.db"
STAN = KATALOG / "stan-aktualizacji.json"
KATALOG_LOGOW = Path("/srv/danaco/konsolidacja-lex/instytucje")
ADRESAT = os.environ.get("DANACO_INSTYTUCJE_POCZTA", "dnaharnowicz@danaco-group.pl")
BEZ_POCZTY = os.environ.get("DANACO_INSTYTUCJE_BEZ_POCZTY", "") == "1"
PROG_SPADKU = 0.20          # ubytek liczby aktywnych jednostek powyżej 20% = Awaria

# grupa -> (polecenie, limit czasu w sekundach)
GRUPY: dict[str, tuple[list[str], int]] = {
    "sady": (["/usr/bin/env", "bash", str(KATALOG / "odswiez_sady.sh")], 5 * 3600),
    "prokuratury": (["/usr/bin/env", "bash", str(KATALOG / "aktualizuj_prokuratury.sh")], 3 * 3600),
    "komornicy": (["/usr/bin/env", "bash", str(KATALOG / "aktualizuj_komornikow.sh")], 30 * 60),
    "wydzialy": (["/usr/bin/env", "bash", str(KATALOG / "odswiez_wydzialy.sh")], 3 * 3600),
    "powiazania": ([sys.executable, str(KATALOG / "powiaz_komornikow_z_sadami.py")], 10 * 60),
}
KOLEJNOSC = ("sady", "prokuratury", "komornicy", "wydzialy", "powiazania")


def dziennik(tekst: str) -> None:
    print(f"{teraz()} {tekst}", flush=True)


def liczby() -> dict:
    c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True)
    c.execute("PRAGMA busy_timeout=30000")
    w = {}
    for rodzaj in ("sad", "prokuratura", "kancelaria_komornicza"):
        w[rodzaj] = c.execute(
            "SELECT COUNT(*) FROM jednostki WHERE rodzaj=? AND aktywna=1", (rodzaj,)).fetchone()[0]
    w["wydzialy"] = c.execute("SELECT COUNT(*) FROM wydzialy WHERE aktywna=1").fetchone()[0]
    w["osoby"] = c.execute("SELECT COUNT(*) FROM osoby_funkcyjne WHERE aktywna=1").fetchone()[0]
    w["obszary"] = c.execute("SELECT COUNT(*) FROM wlasciwosc_miejscowa WHERE aktywna=1").fetchone()[0]
    w["bez_zrodla"] = c.execute(
        "SELECT (SELECT COUNT(*) FROM jednostki WHERE zrodlo_url IS NULL OR pobrano IS NULL)"
        "+(SELECT COUNT(*) FROM wydzialy WHERE zrodlo_url IS NULL OR pobrano IS NULL)"
        "+(SELECT COUNT(*) FROM osoby_funkcyjne WHERE zrodlo_url IS NULL OR pobrano IS NULL)"
        "+(SELECT COUNT(*) FROM wlasciwosc_miejscowa WHERE zrodlo_url IS NULL OR pobrano IS NULL)"
    ).fetchone()[0]
    w["sieroty"] = c.execute(
        "SELECT (SELECT COUNT(*) FROM wydzialy WHERE jednostka_id NOT IN (SELECT id FROM jednostki))"
        "+(SELECT COUNT(*) FROM osoby_funkcyjne WHERE jednostka_id NOT IN (SELECT id FROM jednostki))"
    ).fetchone()[0]
    c.close()
    return w


def wczytaj_stan() -> dict:
    if STAN.exists():
        try:
            return json.loads(STAN.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return {}


def zapisz_stan(stan: dict) -> None:
    tmp = STAN.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(stan, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(STAN)


def uruchom_grupe(nazwa: str, stan: dict) -> bool:
    polecenie, limit = GRUPY[nazwa]
    log = KATALOG_LOGOW / f"aktualizacja-{nazwa}.log"
    wpis = stan["grupy"].setdefault(nazwa, {})
    wpis.update({"start": teraz(), "koniec": None, "kod": None, "blad": None})
    zapisz_stan(stan)
    dziennik(f"grupa {nazwa}: start ({' '.join(polecenie)}), log {log}")
    t0 = time.time()
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"\n===== {teraz()} aktualizuj_instytucje.py: {nazwa}\n")
        f.flush()
        try:
            bieg = subprocess.run(polecenie, stdout=f, stderr=subprocess.STDOUT,
                                  cwd=str(KATALOG), timeout=limit, check=False)
            kod = bieg.returncode
            blad = None if kod == 0 else f"kod wyjścia {kod}"
        except subprocess.TimeoutExpired:
            kod, blad = -1, f"przekroczony limit czasu {limit} s"
    wpis.update({"koniec": teraz(), "kod": kod, "blad": blad,
                 "czas_s": round(time.time() - t0)})
    zapisz_stan(stan)
    dziennik(f"grupa {nazwa}: {'OK' if kod == 0 else 'BŁĄD — ' + str(blad)} "
             f"({wpis['czas_s']} s)")
    return kod == 0


def wyslij_poczte(klasa_nazwa: str, tytul: str, podtytul: str, pozycje: list[str],
                  tekst: str) -> None:
    if BEZ_POCZTY:
        dziennik(f"poczta pominięta (DANACO_INSTYTUCJE_BEZ_POCZTY): {klasa_nazwa}: {tytul} — {podtytul}")
        return
    try:
        sys.path.insert(0, "/srv/danaco/baza-lex/dane")
        import lex_poczta as poczta  # istniejący moduł poczty LEX (styl uzgodniony z Operatorem)
    except Exception as blad:  # noqa: BLE001
        dziennik(f"poczta niedostępna ({blad}) — treść: {tytul} — {podtytul}")
        return
    klasa = {"Informacja": poczta.INFORMACJA, "Uwaga": poczta.UWAGA,
             "Awaria": poczta.AWARIA}[klasa_nazwa]
    wiadomosc = poczta.zbuduj(
        klasa=klasa, tytul=tytul, podtytul=podtytul, adres=ADRESAT,
        sekcje=[{"naglowek": "Repozytorium instytucji — bieg aktualizacji",
                 "pozycje": pozycje,
                 "stopka": "Baza: /srv/danaco/danaco-instytucje/instytucje.db; dzienniki: "
                           "/srv/danaco/konsolidacja-lex/instytucje/aktualizacja-*.log"}],
        tekst_alternatywny=tekst,
        stopka="Powiadomienie wygenerowane automatycznie przez system Danaco LEX "
               "(Repozytorium instytucji).")
    if poczta.wyslij(wiadomosc, ADRESAT):
        dziennik(f"poczta wysłana: {wiadomosc['Subject']}")
    else:
        dziennik("poczta: wysyłka nie powiodła się (szczegóły powyżej)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Bieg aktualizacji Repozytorium Instytucji")
    ap.add_argument("--grupa", action="append", choices=KOLEJNOSC,
                    help="tylko wskazane grupy (domyślnie wszystkie, w kolejności)")
    ap.add_argument("--od-nowa", action="store_true",
                    help="nie wznawiaj przerwanego biegu — zacznij od pierwszej grupy")
    args = ap.parse_args()
    grupy = tuple(args.grupa) if args.grupa else KOLEJNOSC

    KATALOG_LOGOW.mkdir(parents=True, exist_ok=True)
    przed = liczby()
    stan = wczytaj_stan()
    wznowienie = False
    if (not args.od_nowa and stan.get("start") and not stan.get("koniec")
            and datetime.fromisoformat(stan["start"].replace("Z", "+00:00"))
            > datetime.now(timezone.utc) - timedelta(days=3)):
        wznowienie = True
        dziennik(f"wznowienie przerwanego biegu z {stan['start']}")
    else:
        stan = {"start": teraz(), "koniec": None, "grupy": {}, "przed": przed}
        zapisz_stan(stan)

    with BazaInstytucji() as db:
        bieg_id = db.zacznij_bieg("aktualizacja-miesieczna",
                                  ("wznowienie; " if wznowienie else "") + "grupy: " + ",".join(grupy))

    wyniki: dict[str, bool] = {}
    for g in grupy:
        wpis = stan["grupy"].get(g) or {}
        if wznowienie and wpis.get("kod") == 0:
            dziennik(f"grupa {g}: zakończona w poprzednim biegu — pomijam")
            wyniki[g] = True
            continue
        wyniki[g] = uruchom_grupe(g, stan)

    po = liczby()
    stan.update({"koniec": teraz(), "po": po})
    zapisz_stan(stan)

    # kontrola po biegu
    zarzuty: list[str] = []
    for rodzaj in ("sad", "prokuratura", "kancelaria_komornicza"):
        a, b = przed.get(rodzaj, 0), po.get(rodzaj, 0)
        if a and b < a * (1 - PROG_SPADKU):
            zarzuty.append(f"{rodzaj}: aktywnych jednostek {a} → {b} (spadek ponad {int(PROG_SPADKU*100)}%)")
    if po["bez_zrodla"]:
        zarzuty.append(f"rekordy bez źródła lub daty pobrania: {po['bez_zrodla']}")
    if po["sieroty"]:
        zarzuty.append(f"wydziały/osoby bez jednostki: {po['sieroty']}")
    nieudane = [g for g, ok in wyniki.items() if not ok]

    pozycje = [f"sądy: {po['sad']} (było {przed['sad']})",
               f"prokuratury: {po['prokuratura']} (było {przed['prokuratura']})",
               f"kancelarie komornicze: {po['kancelaria_komornicza']} (było {przed['kancelaria_komornicza']})",
               f"wydziały: {po['wydzialy']}, osoby funkcyjne: {po['osoby']}, obszary właściwości: {po['obszary']}"]
    for g in grupy:
        w = stan["grupy"].get(g, {})
        pozycje.append(f"grupa {g}: {'wykonana' if wyniki.get(g) else 'NIEUDANA — ' + str(w.get('blad'))}"
                       f"{' (' + str(w.get('czas_s')) + ' s)' if w.get('czas_s') is not None else ''}")
    pozycje += zarzuty

    if zarzuty:
        klasa, tytul, podtytul = "Awaria", "repozytorium instytucji", "kontrola po biegu wykryła ubytek danych"
        kod = 2
    elif nieudane:
        klasa, tytul, podtytul = "Uwaga", "repozytorium instytucji", "nie wykonano grup: " + ", ".join(nieudane)
        kod = 1
    else:
        klasa, tytul, podtytul = "Informacja", "repozytorium instytucji", "bieg miesięczny zakończony"
        kod = 0

    with BazaInstytucji() as db:
        db.zakoncz_bieg(bieg_id, blad=("; ".join(zarzuty + nieudane) or None),
                        uwagi=json.dumps({"przed": przed, "po": po}, ensure_ascii=False))
    tekst = "\n".join([f"{klasa}: {tytul} — {podtytul}", ""] + pozycje)
    dziennik(tekst.replace("\n", " | "))
    wyslij_poczte(klasa, tytul, podtytul, pozycje, tekst)
    return kod


if __name__ == "__main__":
    sys.exit(main())
