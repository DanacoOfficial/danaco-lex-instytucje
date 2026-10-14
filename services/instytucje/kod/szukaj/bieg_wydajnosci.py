"""Pomiar wydajności usługi wyszukiwania 8773 zapisywany do warstwy roboczej.

Wołany przez `kod/szukaj/bieg_wydajnosci.sh` (logika wyniesiona z heredoca,
pkt 25): `python3 -m kod.szukaj.bieg_wydajnosci <adres-usługi> <plik-raportu>`.
Usługa z ustawionym tokenem żąda go także na 127.0.0.1 (pkt 57) — pomiar bierze
go ze zmiennej `DANACO_SZUKAJ_TOKEN`.
"""

import concurrent.futures
import json
import os
import statistics
import sys
import time
import urllib.parse
import urllib.request

NAGLOWKI = ({"X-Danaco-Szukaj-Token": os.environ["DANACO_SZUKAJ_TOKEN"]}
            if os.environ.get("DANACO_SZUKAJ_TOKEN") else {})


def _otworz(adres, timeout):
    return urllib.request.urlopen(urllib.request.Request(adres, headers=NAGLOWKI), timeout=timeout)


def zmierz(usluga, sciezka, parametry, powtorzen=15):
    adres = "%s%s?%s" % (usluga, sciezka, urllib.parse.urlencode(parametry))
    czasy = []
    for _ in range(powtorzen):
        start = time.time()
        with _otworz(adres, 30) as odpowiedz:
            odpowiedz.read()
        czasy.append((time.time() - start) * 1000)
    return statistics.median(czasy), max(czasy)


def pod_tlokiem(usluga, watkow, zadan=300):
    adres = "%s/szukaj?%s" % (usluga, urllib.parse.urlencode({"q": "sąd rejonowy", "limit": 25}))

    def raz(_):
        start = time.time()
        with _otworz(adres, 60) as odpowiedz:
            odpowiedz.read()
        return time.time() - start

    start = time.time()
    with concurrent.futures.ThreadPoolExecutor(watkow) as pula:
        czasy = sorted(pula.map(raz, range(zadan)))
    trwanie = time.time() - start
    return zadan / trwanie, czasy[len(czasy) // 2] * 1000, czasy[int(len(czasy) * 0.95)] * 1000


def id_probnej_karty(usluga):
    """Identyfikator karty z wyniku wyszukiwania — w API jest publiczny i niekolejny (pkt 58)."""
    adres = "%s/szukaj?%s" % (usluga, urllib.parse.urlencode({"q": "sąd najwyższy", "limit": 1}))
    with _otworz(adres, 30) as odpowiedz:
        wyniki = json.loads(odpowiedz.read()).get("wyniki") or []
    return wyniki[0]["id"] if wyniki else ""


def main(argv=None):
    usluga, raport = (argv if argv is not None else sys.argv[1:])[:2]
    proby = [
        ("zapytanie wąskie", "/szukaj", {"q": "sąd rejonowy w Łodzi", "limit": 25}),
        ("zapytanie szerokie", "/szukaj", {"q": "urząd", "limit": 25}),
        ("podpowiedź", "/podpowiedz", {"q": "warsz"}),
        ("właściwość", "/wlasciwe", {"teryt": "1465011"}),
        ("eksport CSV", "/eksport", {"postac": "csv", "q": "izba komornicza", "limit": 50}),
    ]
    id_karty = id_probnej_karty(usluga)
    if id_karty:
        proby.insert(3, ("karta", "/instytucja", {"id": id_karty}))
    wiersze = ["# Wydajność usługi wyszukiwania", "",
               "Pomiar z %s." % time.strftime("%Y-%m-%d %H:%M"), "",
               "| próba | mediana | maksimum |", "|---|---:|---:|"]
    for nazwa, sciezka, parametry in proby:
        mediana, szczyt = zmierz(usluga, sciezka, parametry)
        wiersze.append("| %s | %.1f ms | %.1f ms |" % (nazwa, mediana, szczyt))

    wiersze += ["", "| tłok | przepustowość | mediana | p95 |", "|---|---:|---:|---:|"]
    for watkow in (1, 8, 32):
        przepustowosc, mediana, p95 = pod_tlokiem(usluga, watkow)
        wiersze.append("| %d wątków | %.0f zad./s | %.0f ms | %.0f ms |"
                       % (watkow, przepustowosc, mediana, p95))

    with _otworz("%s/stan" % usluga, 30) as odpowiedz:
        stan = json.loads(odpowiedz.read())
    wiersze += ["", "Zasób w chwili pomiaru: %d kart, %d wpisów indeksu."
                % (stan["karty"], stan["wpisy_indeksu"]), ""]
    with open(raport, "w", encoding="utf-8") as plik:
        plik.write("\n".join(wiersze) + "\n")
    print("\n".join(wiersze[-6:]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
