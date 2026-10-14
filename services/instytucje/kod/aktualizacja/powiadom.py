"""Powiadomienie o biegu aktualizacji — zakres zmian, werdykt, materiał do weryfikacji.

List jest jedynym regularnym sygnałem do człowieka, więc ma być czytelny
w trzydzieści sekund. Przy werdykcie pomarańczowym (kandydat czeka w przedsionku)
niesie materiał do weryfikacji (pkt 85): wykaz podmian (karta, pole, przed, po,
źródło), liczby bramki, zastrzeżenia i gotowe polecenie wydania.

Poczta wychodzi modułem `lex_poczta` bazy prawa (klasa pilności w temacie).
Gdy moduł albo przenośnik jest niedostępny, treść listu **i tak powstaje**
i ląduje w `dzienniki/poczta-<bieg>.txt`.

    python3 -m kod.aktualizacja.powiadom --bieg 20260927 --dziennik <log> --kod 0
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import smtplib
import sys
from pathlib import Path


from kod.aktualizacja import wydania

from kod import ustawienia as ust

POCZTA_LEX = Path("/danaco-server/danaco-projects/danaco-core/materials/lex-database-engine-legacy")
ADRESAT = os.environ.get("DANACO_INSTYTUCJE_POCZTA", "support@danaco-core.pl")
# Zapasowa droga wysyłki: lokalny serwer poczty (danaco-mail, 127.0.0.1:25). Po
# przeprowadzce katalogów (10.2026) na serwerze nie ma msmtp, a `lex_poczta` wskazuje
# konfigurację pod nieistniejącym /srv/danaco — sama nie dostarczy listu.
SMTP_ZAPASOWY = os.environ.get("DANACO_INSTYTUCJE_SMTP", "127.0.0.1:25")
SMTP_EHLO = "danaco-server.danaco-group.pl"

# Kod wyjścia → klasa pilności listu. Pomarańczowy (kod 0) to „Uwaga” — czeka
# na człowieka; dopiero zielony po wydaniu jest „Informacją”.
KLASY = {0: "Uwaga", 1: "Uwaga", 2: "Awaria"}

# Ile podmian wypisać wprost w liście; pełny wykaz jest w dzienniku wydania.
PODMIAN_W_LISCIE = 40

# Zakres biegu wedle WYMAGANIA-STALE 3.3: dane kontaktowe, adresowe i identyfikacyjne
# (w tym NIP i REGON) instytucji I wydziałów oraz WSZYSTKIE osoby funkcyjne — nie tylko
# obsada kierownicza. Nie nazwy, nie struktura, nie warstwy prawne.
ZAKRES = ("zakres biegu: dane kontaktowe, adresowe i identyfikacyjne (w tym NIP i REGON)"
          " instytucji i wydziałów oraz wszystkie osoby funkcyjne; nie nazwy, nie struktura,"
          " nie warstwy prawne. Instytucji ani wydziałów bieg nie zakłada i nie kasuje —"
          " nowe albo niezauważone trafiają do wykazu, do decyzji człowieka")


def ostatni_wpis(bieg: str) -> dict:
    if not ust.DZIENNIK_BIEGOW.exists():
        return {}
    wpisy = [json.loads(l) for l in ust.DZIENNIK_BIEGOW.open(encoding="utf-8") if l.strip()]
    for w in reversed(wpisy):
        if w.get("bieg") == bieg:
            return w
    return wpisy[-1] if wpisy else {}


def wykaz_podmian(wpis: dict) -> list[str]:
    """Podmiany do weryfikacji z dziennika wydania (pkt 85): karta, pole, przed, po, źródło."""
    nazwa = wpis.get("wydanie")
    if not nazwa:
        return []
    # Wydanie może leżeć w przedsionku (kandydat), na produkcji albo w wydaniach —
    # dziennik jest w jego katalogu, gdziekolwiek ten akurat jest.
    katalog = wydania.znajdz_wydanie(nazwa)
    if katalog is None:
        return []
    plik = katalog / ust.PODKAT_DZIENNIK / "zmiany-pol.jsonl"
    if not plik.exists():
        return []
    poz = []
    with plik.open(encoding="utf-8") as f:
        for i, wiersz in enumerate(f):
            if not wiersz.strip():
                continue
            if i >= PODMIAN_W_LISCIE:
                poz.append(f"… dalsze podmiany w {plik}")
                break
            try:
                z = json.loads(wiersz)
            except ValueError:
                continue
            poz.append(f"{z.get('klucz', z.get('karta', '?'))} · {z.get('pole', '?')}: "
                       f"„{z.get('przed', '')}” → „{z.get('po', '')}”"
                       + (f" [{z.get('zrodlo_domena', z.get('zrodlo', ''))}]"
                          if z.get('zrodlo_domena') or z.get('zrodlo') else ""))
    return poz


def pozycje_listu(wpis: dict, bieg: str) -> list[str]:
    werdykt = wpis.get("werdykt", "—")
    poz = [ZAKRES, f"werdykt: {werdykt}", f"decyzja: {wpis.get('decyzja', '—')}"]
    stempel = wpis.get("stempel") or {}
    if stempel:
        poz.append(f"wersja danych: {stempel.get('user_version', '—')};"
                   f" stan na: {stempel.get('stan_na', '—')};"
                   f" pól zmienionych: {stempel.get('zmian_pol', 0)}")
    liczby = wpis.get("liczby") or {}
    for tabela, para in liczby.items():
        if isinstance(para, dict):
            k, b = para.get("kandydat"), para.get("biezaca")
            if k is None:
                continue
            roznica = "" if b in (None, k) else f" (było {b})"
            poz.append(f"{tabela}: {k}{roznica}")
    for zarzut in wpis.get("zarzuty", []):
        poz.append(f"zastrzeżenie bramki: {zarzut}")
    # Uwagi bramki (pkt 85) — zastrzeżenia do weryfikacji, nawet gdy werdykt pomarańczowy.
    for uwaga in wpis.get("uwagi", []):
        poz.append(f"zastrzeżenie bramki: {uwaga}")
    if werdykt == "pomaranczowy":
        poz += wykaz_podmian(wpis)
        # Wydanie na produkcję to ręczna decyzja człowieka — polecenie WYMAGA
        # ``--zatwierdzajacy`` (bez niego kończy się kodem 2), więc podajemy je
        # w gotowej postaci z miejscem na podpis Operatora (pkt 84, zarzut 5a).
        poz.append("gotowe polecenie wydania: "
                   f"kod/aktualizacja/zatwierdz_bieg.sh {bieg} --zatwierdzajacy <ty>")
    return poz


def tekst_listu(bieg: str, pozycje: list[str]) -> str:
    return "\n".join([f"Bieg aktualizacji bazy instytucji {bieg}", "", *pozycje])


def _lex_poczta():
    """Moduł poczty `lex_poczta` spoza projektu, wczytany z pliku bez wstawki do `sys.path`."""
    opis = importlib.util.spec_from_file_location("lex_poczta", POCZTA_LEX / "lex_poczta.py")
    if opis is None or opis.loader is None:
        raise ImportError(f"brak modułu poczty w {POCZTA_LEX}")
    modul = importlib.util.module_from_spec(opis)
    opis.loader.exec_module(modul)
    return modul


def wyslij(klasa: str, tytul: str, podtytul: str, pozycje: list[str], tekst: str) -> bool:
    # Tryb na sucho: nie sięgamy po `lex_poczta`, który wysyła listy przez
    # `sudo -n msmtp`. Testy części 2 ustawiają tę zmienną (K2 pkt 3: żadnego sudo,
    # msmtp ani systemctl w testach) — treść listu i tak powstaje i ląduje obok
    # dziennika (kopię zapisuje wołający), więc pomijamy wyłącznie samą wysyłkę.
    if os.environ.get("DANACO_INSTYTUCJE_POCZTA_NA_SUCHO"):
        return False
    try:
        poczta = _lex_poczta()
    except Exception as blad:  # noqa: BLE001
        print(f"poczta niedostępna ({blad}) — treść zapisana obok dziennika")
        return False
    wiadomosc = poczta.zbuduj(
        klasa=getattr(poczta, {"Informacja": "INFORMACJA", "Uwaga": "UWAGA",
                               "Awaria": "AWARIA"}[klasa]),
        tytul=tytul, podtytul=podtytul, adres=ADRESAT,
        sekcje=[{"naglowek": "Baza instytucji — bieg aktualizacji",
                 "pozycje": pozycje,
                 "stopka": f"Projekt: {ust.KORZEN}; dziennik biegów: {ust.DZIENNIK_BIEGOW}"}],
        tekst_alternatywny=tekst,
        stopka="Powiadomienie wygenerowane automatycznie przez Danaco LEX — instytucje.")
    try:
        if poczta.wyslij(wiadomosc, ADRESAT):
            return True
    except Exception as blad:  # noqa: BLE001
        print(f"wysyłka przez lex_poczta nie powiodła się ({blad})")
    return _wyslij_smtp(wiadomosc)


def _wyslij_smtp(wiadomosc) -> bool:
    """Wysyłka listu przez lokalny serwer poczty (SMTP_ZAPASOWY); pusty adres wyłącza."""
    if not SMTP_ZAPASOWY:
        return False
    host, dwukropek, port = SMTP_ZAPASOWY.rpartition(":")
    if not dwukropek:  # sam host, bez portu („localhost”) — port domyślny 25
        host, port = SMTP_ZAPASOWY, "25"
    try:
        with smtplib.SMTP(host, int(port or 25), timeout=60) as smtp:
            smtp.ehlo(SMTP_EHLO)
            smtp.send_message(wiadomosc, to_addrs=[ADRESAT])
        return True
    except (OSError, smtplib.SMTPException, ValueError) as blad:
        print(f"wysyłka przez {SMTP_ZAPASOWY} nie powiodła się ({blad})")
        return False


def powiadom_o_cofnieciu(stan: dict) -> str:
    """List o cofnięciu produkcji (pkt 30) — kopia zawsze w ``dzienniki/``, wysyłka gdy się da.

    Cofnięcie to zdarzenie, o którym Operator musi wiedzieć od razu; list powstaje
    także wtedy, gdy poczta jest niedostępna. Zwraca ścieżkę kopii.
    """
    udane = bool(stan.get("udane"))
    klasa = "Uwaga" if udane else "Awaria"
    tytul = "baza instytucji — cofnięcie produkcji"
    podtytul = (f"produkcja cofnięta na {stan.get('wydanie')}" if udane
                else "cofnięcie nie powiodło się")
    pozycje = [
        f"decyzja: {stan.get('decyzja', '—')}",
        f"wydanie docelowe: {stan.get('wydanie', '—')}",
        f"poprzednie: {stan.get('poprzednie', '—')}",
        f"zatwierdził: {stan.get('zatwierdzajacy', '—')}",
        f"powód: {stan.get('powod', '—')}",
    ]
    tekst = tekst_listu("cofnięcie", pozycje)
    kopia = ust.DZIENNIKI / f"poczta-cofniecie-{stan.get('czas', '').replace(':', '')}.txt"
    kopia.parent.mkdir(parents=True, exist_ok=True)
    kopia.write_text(f"[{klasa}] {tytul} — {podtytul}\n\n{tekst}\n", encoding="utf-8")
    wyslij(klasa, tytul, podtytul, pozycje, tekst)
    return str(kopia)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bieg", required=True)
    ap.add_argument("--dziennik", default=None)
    ap.add_argument("--kod", type=int, default=0)
    a = ap.parse_args()

    wpis = ostatni_wpis(a.bieg)
    klasa = KLASY.get(a.kod, "Uwaga")
    werdykt = wpis.get("werdykt", "—")
    if werdykt == "zielony":
        klasa = "Informacja"
    tytul = "baza instytucji — bieg aktualizacji"
    podtytul = {"zielony": "wydanie weszło na produkcję",
                "pomaranczowy": "kandydat czeka w przedsionku — do weryfikacji",
                "bez zmian": "bez zmian — nic nie weszło",
                "zastapiony": "kandydat zastąpiony nowszym biegiem",
                "czerwony": "kandydat odrzucony przez bramkę"}.get(werdykt, werdykt)

    pozycje = pozycje_listu(wpis, a.bieg)
    tekst = tekst_listu(a.bieg, pozycje)

    kopia = ust.DZIENNIKI / f"poczta-{a.bieg}.txt"
    kopia.parent.mkdir(parents=True, exist_ok=True)
    kopia.write_text(f"[{klasa}] {tytul} — {podtytul}\n\n{tekst}\n", encoding="utf-8")

    wyslana = wyslij(klasa, tytul, podtytul, pozycje, tekst)
    print(json.dumps({"bieg": a.bieg, "klasa": klasa, "werdykt": werdykt,
                      "wyslana": wyslana, "tresc": str(kopia)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
