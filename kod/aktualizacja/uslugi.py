"""Obsługa usług przy podmianie wydania — zatrzymanie, start, potwierdzenie zdrowia.

Wydzielone z ``wejscie_na_produkcje.py``, bo tego samego potrzebuje cofnięcie:
obie drogi zatrzymują usługi, przestawiają wskaźnik i sprawdzają, czy wstały.
Dochodzi wymóg z pkt 7 — przed podmianą upewnić się, że usługi **naprawdę
stanęły**, a nie tylko że polecenie ``stop`` wróciło z zerem.
"""
from __future__ import annotations

import subprocess
import time
import urllib.error
import urllib.request

# Obie usługi czytają ten sam plik bazy. Zatrzymanie samego API zostawiałoby
# wyszukiwarkę z otwartym uchwytem do pliku, który właśnie znika spod niej.
USLUGI = ("danaco-instytucje-api.service", "danaco-instytucje-szukaj.service")

ZDROWIE = {
    "danaco-instytucje-api.service": ("http://127.0.0.1:8772/zdrowie",
                                      "http://10.66.0.2:8772/zdrowie"),
    "danaco-instytucje-szukaj.service": ("http://127.0.0.1:8773/zdrowie",),
}

# API za żetonem odpowiada na `/zdrowie` kodem 401 — dla tej kontroli to dobra
# odpowiedź: proces stoi i obsługuje HTTP. Dopiero brak połączenia, 5xx albo 404
# oznacza usługę niesprawną.
STATUS_ZYWEJ = frozenset(set(range(200, 500)) - {404, 405, 410})

PROB_ZDROWIA = 5
ODSTEP_PROBY_S = 2
PROB_NA_PROCES = 4

# Ile razy sprawdzamy, czy usługa naprawdę zgasła po `stop` (pkt 7).
PROB_STANIECIA = 5
ODSTEP_STANIECIA_S = 1


def usluga(co: str, nazwa: str) -> int:
    return subprocess.run(["sudo", "-n", "systemctl", co, nazwa],
                          capture_output=True, check=False).returncode


def uslugi(co: str) -> dict[str, int]:
    """Zatrzymanie idzie w kolejności podanej, uruchomienie — w odwrotnej."""
    kolejnosc = USLUGI if co == "stop" else tuple(reversed(USLUGI))
    return {n: usluga(co, n) for n in kolejnosc}


def usluga_zywa(nazwa: str | None = None) -> bool:
    nazwy = (nazwa,) if nazwa else USLUGI
    return all(
        subprocess.run(["systemctl", "is-active", "--quiet", n], check=False).returncode == 0
        for n in nazwy)


def czy_zatrzymana(nazwa: str) -> bool:
    """``is-active`` zwraca niezero, gdy usługa nie jest już czynna."""
    return subprocess.run(
        ["systemctl", "is-active", "--quiet", nazwa], check=False).returncode != 0


def stanely(nazwy=USLUGI, prob: int = PROB_STANIECIA,
            odstep: float = ODSTEP_STANIECIA_S) -> list[str]:
    """Które usługi **nie** zgasły mimo ``stop`` — pkt 7.

    Polecenie ``stop`` bywa nieblokujące, a proces trzyma uchwyt do pliku bazy
    jeszcze chwilę po jego powrocie. Podmiana pliku pod żywym czytelnikiem grozi
    uszkodzeniem, więc czekamy na faktyczne zgaśnięcie i zwracamy oporne usługi.
    """
    zostale = list(nazwy)
    for proba in range(prob):
        zostale = [n for n in zostale if not czy_zatrzymana(n)]
        if not zostale:
            return []
        if proba + 1 < prob:
            time.sleep(odstep)
    return zostale


def procesow_wyszukiwarki() -> int:
    wynik = subprocess.run(
        ["pgrep", "-fc", "api_szukaj.py"], capture_output=True, text=True, check=False)
    try:
        return max(1, int((wynik.stdout or "0").strip()))
    except ValueError:
        return 1


def odpytaj_zdrowie() -> dict[str, str]:
    """Trasa ``/zdrowie`` każdej usługi. Żywy proces to jeszcze nie działająca usługa."""
    wynik: dict[str, str] = {}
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


def chore_uslugi(zdrowie: dict[str, str]) -> list[str]:
    return [n for n, s in zdrowie.items() if not s.startswith("ok")]
