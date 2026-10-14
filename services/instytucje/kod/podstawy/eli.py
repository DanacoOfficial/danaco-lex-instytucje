"""Odczyt metadanych i treści aktów z API ELI Sejmu.

Adres API nie jest stałą w kodzie: schodzi z argumentu wywołania albo ze
zmiennej `DANACO_ELI_API`. Ten sam powód dotyczy narzędzia wydobywającego
tekst z PDF — Dziennik Ustaw wydaje akty wyłącznie w PDF, a jedynym
narzędziem na serwerze, które umie z niego wyjąć tekst, jest Tika.

Pobrane metadane i teksty lądują w pamięci podręcznej na dysku. Akt ogłoszony
jest niezmienny, więc powtórne uruchomienie nie musi znowu ciągnąć kilku
megabajtów PDF-ów; wymuszenie świeżego odczytu daje `odswiez=True`.
"""

import json
import os
import re
import shutil
import subprocess
import urllib.request

ADRES_DOMYSLNY = "https://api.sejm.gov.pl/eli"
# Programy wspólne serwera po przeprowadzce katalogów (10.2026): Tika i Java
# w /danaco-server/danaco-services/<program>/app; Javy nie ma na domyślnej ścieżce.
TIKA_DOMYSLNA = "/danaco-server/danaco-services/tika/app/tika-app-4.0.0.jar"
JAVA_DOMYSLNA = "/danaco-server/danaco-services/runtimes/java/app/bin/java"
CZAS_OCZEKIWANIA = 120


def adres_api(podany=None):
    """Adres API ELI: argument, potem zmienna środowiskowa, potem wartość znana."""
    return (podany or os.environ.get("DANACO_ELI_API") or ADRES_DOMYSLNY).rstrip("/")


def sciezka_tiki(podana=None):
    return podana or os.environ.get("DANACO_TIKA") or TIKA_DOMYSLNA


def sciezka_javy():
    return os.environ.get("DANACO_JAVA") or shutil.which("java") or JAVA_DOMYSLNA


def _pobierz(adres):
    zadanie = urllib.request.Request(adres, headers={"User-Agent": "danaco-lex-instytucje"})
    with urllib.request.urlopen(zadanie, timeout=CZAS_OCZEKIWANIA) as odpowiedz:
        return odpowiedz.read()


def metadane(eli, katalog_pamieci, api=None, odswiez=False):
    """Metadane aktu wedle identyfikatora ELI w postaci `DU/2026/492`."""
    plik = os.path.join(katalog_pamieci, eli.replace("/", "_") + ".json")
    if os.path.exists(plik) and not odswiez:
        with open(plik, encoding="utf-8") as zrodlo:
            return json.load(zrodlo)
    dane = json.loads(_pobierz("%s/acts/%s" % (adres_api(api), eli)).decode("utf-8"))
    os.makedirs(katalog_pamieci, exist_ok=True)
    with open(plik, "w", encoding="utf-8") as cel:
        json.dump(dane, cel, ensure_ascii=False)
    return dane


def tekst(eli, katalog_pamieci, api=None, tika=None, odswiez=False):
    """Tekst aktu wydobyty z ogłoszonego PDF-u, sprowadzony do jednego wiersza.

    Sklejanie wierszy robimy tu, a nie w parserach: wykaz jednostek w Dzienniku
    Ustaw łamie się przez całą szerokość kolumny, więc nazwa organu potrafi
    przejść przez łamanie razem z dywizem. Dywiz na końcu wiersza usuwamy tylko
    wtedy, gdy po obu stronach stoi mała litera — inaczej „Warszawa-Śródmieście”
    zlepiłoby się w jedno słowo.
    """
    plik = os.path.join(katalog_pamieci, eli.replace("/", "_") + ".txt")
    if os.path.exists(plik) and not odswiez:
        with open(plik, encoding="utf-8") as zrodlo:
            return zrodlo.read()
    os.makedirs(katalog_pamieci, exist_ok=True)
    pdf = os.path.join(katalog_pamieci, eli.replace("/", "_") + ".pdf")
    if not os.path.exists(pdf) or odswiez:
        with open(pdf, "wb") as cel:
            cel.write(_pobierz("%s/acts/%s/text.pdf" % (adres_api(api), eli)))
    surowy = subprocess.run(
        [sciezka_javy(), "-jar", sciezka_tiki(tika), "-t", pdf],
        capture_output=True, check=True,
    ).stdout.decode("utf-8")
    czysty = ujednolic(surowy)
    with open(plik, "w", encoding="utf-8") as cel:
        cel.write(czysty)
    return czysty


MALA = "a-ząćęłńóśźż"
NAGLOWEK_STRONY = re.compile(r"Dziennik Ustaw\s+–\s*\d+\s*–\s*Poz\.\s*\d+")
PRZENIESIENIE = re.compile(r"(?<=[%s])[‑-]\s*\n\s*(?=[%s])" % (MALA, MALA))
DYWIZ_NA_KONCU = re.compile(r"[‑-]\s*\n\s*")


def ujednolic(surowy):
    """Usuwa żywą paginę, skleja wyrazy przeniesione i zbija odstępy.

    Dywiz przed łamaniem bywa jednym i drugim: znakiem przeniesienia wyrazu
    („rejo-nowy") albo częścią nazwy własnej („Warszawa-Śródmieście"). Po małej
    literze z obu stron znika, w pozostałych przypadkach zostaje — a że to
    rozróżnienie jest tylko prawdopodobne, dopasowanie nazw i tak porównuje
    postać pozbawioną znaków niealfanumerycznych.
    """
    bez_pagin = NAGLOWEK_STRONY.sub(" ", surowy)
    sklejony = DYWIZ_NA_KONCU.sub("-", PRZENIESIENIE.sub("", bez_pagin))
    return re.sub(r"\s+", " ", sklejony).strip()
