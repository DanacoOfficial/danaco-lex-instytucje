"""Powiadomienie o biegu aktualizacji — zakres zmian, werdykt testu, decyzja.

List jest jedynym regularnym sygnałem do człowieka, więc ma być czytelny
w trzydzieści sekund: ile czego przybyło, co powiedział test, czy aktualizacja
weszła na produkcję, czy została cofnięta.

Poczta wychodzi modułem `lex_poczta` bazy prawa, żeby oba systemy pisały jednym
głosem (klasa pilności w temacie: Informacja / Uwaga / Awaria). Gdy moduł albo
przenośnik poczty jest niedostępny, treść listu **i tak powstaje** i ląduje
w `produkcja/aktualizacje/poczta-<bieg>.txt` — powiadomienie nie znika dlatego,
że skrzynka nie działa; znika tylko jego wysyłka.

    python3 powiadom.py --bieg 20260915T174028 --dziennik <log> --kod 0
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
DZIENNIK_BIEGOW = KORZEN / "produkcja" / "aktualizacje" / "dziennik.jsonl"
POCZTA_LEX = Path("/danaco/projekty/danaco-core/baza-lex-data/dane")
ADRESAT = os.environ.get("DANACO_INSTYTUCJE_POCZTA", "support@danaco-core.pl")

# Kod wyjścia wejścia na produkcję → klasa pilności listu.
KLASY = {0: "Informacja", 1: "Uwaga", 2: "Awaria"}


def ostatni_wpis(bieg: str) -> dict:
    if not DZIENNIK_BIEGOW.exists():
        return {}
    wpisy = [json.loads(l) for l in DZIENNIK_BIEGOW.open(encoding="utf-8") if l.strip()]
    for w in reversed(wpisy):
        if w.get("bieg") == bieg:
            return w
    return wpisy[-1] if wpisy else {}


# Zakres biegu, ustalony przez Operatora. Stoi w liście na stałe, żeby czytający
# nie musiał zgadywać, czy brak nowych jednostek to wynik biegu, czy jego granica.
ZAKRES = ("zakres biegu: wyłącznie treść pól (adres, telefon, faks, poczta, strona,"
          " ePUAP, e-Doręczenia, obsada stanowisk kierowniczych); kart nie zakłada"
          " i nie kasuje — to robi człowiek, na podstawie raportu zmian")


def pozycje_listu(wpis: dict) -> list[str]:
    poz = [ZAKRES,
           f"werdykt testu: {wpis.get('werdykt', '—')}",
           f"decyzja: {wpis.get('decyzja', '—')}"]
    stempel = wpis.get("stempel") or {}
    if stempel:
        poz.append(f"wersja danych (user_version): {stempel.get('user_version', '—')};"
                   f" tryb dziennika: {stempel.get('journal_mode', '—')};"
                   f" pól zmienionych w biegu: {stempel.get('zmian_pol', 0)}")
    for nazwa, stan in (wpis.get("zdrowie") or {}).items():
        poz.append(f"usługa {nazwa}: {stan}")
    liczby = (wpis.get("liczby") or {})
    for tabela, para in liczby.items():
        k, b = para.get("kandydat"), para.get("biezaca")
        if k is None:
            continue
        roznica = "" if b in (None, k) else f" (było {b})"
        poz.append(f"{tabela}: {k}{roznica}")
    for zarzut in wpis.get("zarzuty", []):
        poz.append(f"zarzut: {zarzut}")
    return poz


def pozycje_swiezosci(bieg: str) -> list[str]:
    """Źródła, dla których wydawca opublikował dane nowsze niż stan bazy."""
    plik = KORZEN / "produkcja" / "aktualizacje" / f"swiezosc-{bieg}.json"
    if not plik.exists():
        return []
    try:
        wynik = json.loads(plik.read_text(encoding="utf-8"))
    except ValueError:
        return [f"świeżość źródeł: nieczytelny wynik {plik.name}"]
    pod = wynik.get("podsumowanie", {})
    poz = [(f"świeżość źródeł: aktualne {pod.get('aktualne', 0)}, nowsze u wydawcy "
            f"{pod.get('nowsze', 0)}, błędy odczytu {pod.get('blad', 0)}")]
    for p in wynik.get("pozycje", []):
        if p.get("status") == "nowsze":
            poz.append(f"nowsze źródło: {p['zrodlo']} — w bazie {p['stan_w_bazie']}, "
                       f"u wydawcy {p['dostepne']}")
    return poz


def tekst_listu(bieg: str, wpis: dict, pozycje: list[str]) -> str:
    return "\n".join([f"Bieg aktualizacji bazy instytucji {bieg}", "", *pozycje])


def wyslij(klasa: str, tytul: str, podtytul: str, pozycje: list[str], tekst: str) -> bool:
    sys.path.insert(0, str(POCZTA_LEX))
    try:
        import lex_poczta as poczta
    except Exception as blad:  # noqa: BLE001
        print(f"poczta niedostępna ({blad}) — treść zapisana obok dziennika")
        return False
    wiadomosc = poczta.zbuduj(
        klasa=getattr(poczta, {"Informacja": "INFORMACJA", "Uwaga": "UWAGA",
                               "Awaria": "AWARIA"}[klasa]),
        tytul=tytul, podtytul=podtytul, adres=ADRESAT,
        sekcje=[{"naglowek": "Baza instytucji — bieg aktualizacji",
                 "pozycje": pozycje,
                 "stopka": f"Projekt: {KORZEN}; dziennik biegów: {DZIENNIK_BIEGOW}"}],
        tekst_alternatywny=tekst,
        stopka="Powiadomienie wygenerowane automatycznie przez Danaco LEX — instytucje.")
    try:
        return bool(poczta.wyslij(wiadomosc, ADRESAT))
    except Exception as blad:  # noqa: BLE001
        print(f"wysyłka nie powiodła się ({blad})")
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bieg", required=True)
    ap.add_argument("--dziennik", default=None)
    ap.add_argument("--kod", type=int, default=0)
    a = ap.parse_args()

    wpis = ostatni_wpis(a.bieg)
    klasa = KLASY.get(a.kod, "Uwaga")
    werdykt = wpis.get("werdykt", "—")
    tytul = "baza instytucji — bieg aktualizacji"
    podtytul = {"zielony": "aktualizacja weszła na produkcję",
                "pusty": "bez zmian — nic nie weszło",
                "czerwony": "aktualizacja odrzucona przez test"}.get(werdykt, werdykt)

    pozycje = pozycje_listu(wpis) + pozycje_swiezosci(a.bieg)
    tekst = tekst_listu(a.bieg, wpis, pozycje)

    # Treść zapisujemy zawsze, niezależnie od tego, czy poczta zadziała.
    kopia = KORZEN / "produkcja" / "aktualizacje" / f"poczta-{a.bieg}.txt"
    kopia.parent.mkdir(parents=True, exist_ok=True)
    kopia.write_text(f"[{klasa}] {tytul} — {podtytul}\n\n{tekst}\n", encoding="utf-8")

    wyslana = wyslij(klasa, tytul, podtytul, pozycje, tekst)
    print(json.dumps({"bieg": a.bieg, "klasa": klasa, "werdykt": werdykt,
                      "wyslana": wyslana, "tresc": str(kopia)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
