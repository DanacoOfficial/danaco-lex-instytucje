"""Miernik trafności wyszukiwarki instytucji.

Uruchamia zapytania kontrolne z `zapytania_kontrolne.jsonl` na wskazanej bazie
i liczy trzy miary: odwrotność rangi (MRR), trafienie w pierwszej piątce (P@5)
oraz czystość czołówki — brak kart wskazanych jako fałszywe trafienia.

Zapytanie opisuje jeden z trzech oczekiwań:
    `oczekiwane`  wykaz identyfikatorów kart uznawanych za odpowiedź trafną;
    `zakazane`    karty, których nie wolno pokazać w pierwszej piątce;
    `maks_liczba` sufit liczby trafień dla zapytań, które mają milczeć.

Kod wyjścia 1 przy spadku poniżej progu przekazanego w `--prog-mrr`
albo `--prog-p5`, kod 2 przy błędzie uruchomienia.

Użycie:
    python3 -m kod.szukaj.kontrola_trafnosci --baza produkcja/biezaca/instytucje.db
    python3 -m kod.szukaj.kontrola_trafnosci --baza … --zapisz odniesienie.json
    python3 -m kod.szukaj.kontrola_trafnosci --baza … --odniesienie odniesienie.json
"""

import argparse
import json
import os
import sys
import time
from kod.szukaj import silnik

KATALOG = os.path.dirname(os.path.abspath(__file__))

GLEBOKOSC = 20
CZOLOWKA = 5


def wczytaj(sciezka):
    zapytania = []
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz_surowy in plik:
            wiersz = wiersz_surowy.strip()
            if wiersz:
                zapytania.append(json.loads(wiersz))
    return zapytania


def oceny_zapytania(baza, wpis):
    """Zwraca miary jednego zapytania wraz z czołówką wyników.

    Wpis może wskazać jawny filtr (`pole`: nip, regon, teryt, telefon,
    imie_nazwisko) albo kontrolę podpowiedzi (`kontrola`: "podpowiedz") — miernik
    obejmuje dziś nie tylko okno po nazwie, lecz i te tory (pkt 48).
    """
    poczatek = time.perf_counter()
    if wpis.get("kontrola") == "podpowiedz":
        podpowiedzi = silnik.podpowiedzi(baza, wpis["zapytanie"], limit=GLEBOKOSC)
        czas_ms = (time.perf_counter() - poczatek) * 1000
        identyfikatory = [p["id"] for p in podpowiedzi]
        ile = len(podpowiedzi)
        czolo = [p["nazwa"] for p in podpowiedzi[:3]]
    else:
        ile, wiersze, _ = silnik.szukaj(
            baza, wpis["zapytanie"], pole=wpis.get("pole", "nazwa"),
            limit=GLEBOKOSC, **(wpis.get("filtry") or {}))
        czas_ms = (time.perf_counter() - poczatek) * 1000
        identyfikatory = [w["id"] for w in wiersze]
        czolo = [w["nazwa"] for w in wiersze[:3]]

    oczekiwane = set(wpis.get("oczekiwane") or [])
    zakazane = set(wpis.get("zakazane") or [])
    sufit = wpis.get("maks_liczba")

    ranga = 0
    if oczekiwane:
        for miejsce, ident in enumerate(identyfikatory, 1):
            if ident in oczekiwane:
                ranga = miejsce
                break

    wynik = {
        "zapytanie": wpis["zapytanie"],
        "rodzina": wpis.get("rodzina", ""),
        "liczba": ile,
        "czas_ms": round(czas_ms, 1),
        "ranga": ranga,
        "czolo": czolo,
    }
    if oczekiwane:
        wynik["rr"] = (1.0 / ranga) if ranga else 0.0
        wynik["p5"] = 1 if 0 < ranga <= CZOLOWKA else 0
    if zakazane:
        wynik["czystosc"] = 0 if zakazane & set(identyfikatory[:CZOLOWKA]) else 1
    if sufit is not None:
        wynik["cisza"] = 1 if ile <= sufit else 0
    return wynik


def zbierz(wyniki):
    def srednia(klucz):
        wartosci = [w[klucz] for w in wyniki if klucz in w]
        return (sum(wartosci) / len(wartosci)) if wartosci else None

    czasy = sorted(w["czas_ms"] for w in wyniki)
    return {
        "zapytan": len(wyniki),
        "mrr": srednia("rr"),
        "p5": srednia("p5"),
        "czystosc": srednia("czystosc"),
        "cisza": srednia("cisza"),
        "czas_mediana_ms": czasy[len(czasy) // 2] if czasy else None,
        "czas_max_ms": czasy[-1] if czasy else None,
    }


def wypisz(podsumowanie, wyniki, szczegoly):
    def procent(wartosc):
        return "  —  " if wartosc is None else "%5.1f%%" % (wartosc * 100)

    print("zapytań: %d" % podsumowanie["zapytan"])
    print("MRR:               %s" % procent(podsumowanie["mrr"]))
    print("trafienie w piątce: %s" % procent(podsumowanie["p5"]))
    print("czystość czołówki:  %s" % procent(podsumowanie["czystosc"]))
    print("milczenie na szumie:%s" % procent(podsumowanie["cisza"]))
    print("czas mediana/max:   %.1f / %.1f ms"
          % (podsumowanie["czas_mediana_ms"] or 0, podsumowanie["czas_max_ms"] or 0))

    rodziny: dict = {}
    for wynik in wyniki:
        rodziny.setdefault(wynik["rodzina"], []).append(wynik)
    print("\nwedle rodziny zapytań:")
    for rodzina in sorted(rodziny):
        czesc = zbierz(rodziny[rodzina])
        print("  %-22s n=%-3d MRR %s  P@5 %s"
              % (rodzina, czesc["zapytan"], procent(czesc["mrr"]), procent(czesc["p5"])))

    if szczegoly:
        print("\nzapytania nietrafione:")
        for wynik in wyniki:
            zle = (
                (wynik.get("rr") == 0.0)
                or (wynik.get("czystosc") == 0)
                or (wynik.get("cisza") == 0)
            )
            if zle:
                print("  %-42s liczba=%-6d czoło: %s"
                      % (wynik["zapytanie"], wynik["liczba"], " | ".join(wynik["czolo"])[:110]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baza", required=True)
    parser.add_argument("--zapytania", default=os.path.join(KATALOG, "zapytania_kontrolne.jsonl"))
    parser.add_argument("--prog-mrr", type=float, default=0.0)
    parser.add_argument("--prog-p5", type=float, default=0.0)
    parser.add_argument("--zapisz", default="")
    parser.add_argument("--odniesienie", default="")
    parser.add_argument(
        "--luz", type=float, default=0.01,
        help="dopuszczalny spadek wobec odniesienia; domyślnie jeden punkt procentowy")
    parser.add_argument("--szczegoly", action="store_true")
    argumenty = parser.parse_args()

    if not os.path.exists(argumenty.baza):
        print("brak bazy: %s" % argumenty.baza, file=sys.stderr)
        return 2
    baza = silnik.polacz(argumenty.baza)
    wyniki = [oceny_zapytania(baza, wpis) for wpis in wczytaj(argumenty.zapytania)]
    podsumowanie = zbierz(wyniki)
    wypisz(podsumowanie, wyniki, argumenty.szczegoly)

    if argumenty.zapisz:
        with open(argumenty.zapisz, "w", encoding="utf-8") as plik:
            json.dump({"podsumowanie": podsumowanie, "wyniki": wyniki}, plik,
                      ensure_ascii=False, indent=1)

    spadek = False
    if argumenty.odniesienie:
        with open(argumenty.odniesienie, encoding="utf-8") as plik:
            stare = json.load(plik)["podsumowanie"]
        print("\nwobec odniesienia:")
        for miara in ("mrr", "p5", "czystosc", "cisza"):
            nowa, dawna = podsumowanie.get(miara), stare.get(miara)
            if nowa is None or dawna is None:
                continue
            print("  %-10s %.3f → %.3f (%+.3f)" % (miara, dawna, nowa, nowa - dawna))
            # Luz na jedno zapytanie kontrolne: zbiór ma kilkadziesiąt pozycji,
            # więc pojedyncze przesunięcie w rankingu to ułamek punktu i nie
            # jest regresją. Dopiero spadek ponad luz znaczy, że coś się zepsuło.
            if nowa < dawna - argumenty.luz:
                print("    spadek ponad dopuszczalny luz %.3f" % argumenty.luz,
                      file=sys.stderr)
                spadek = True

    if podsumowanie["mrr"] is not None and podsumowanie["mrr"] < argumenty.prog_mrr:
        print("\nMRR poniżej progu %.3f" % argumenty.prog_mrr, file=sys.stderr)
        spadek = True
    if podsumowanie["p5"] is not None and podsumowanie["p5"] < argumenty.prog_p5:
        print("\nP@5 poniżej progu %.3f" % argumenty.prog_p5, file=sys.stderr)
        spadek = True
    return 1 if spadek else 0


if __name__ == "__main__":
    raise SystemExit(main())
