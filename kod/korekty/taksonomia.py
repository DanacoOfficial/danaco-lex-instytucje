"""Rozdzielenie worka „Instytucje spoza drzewa katalogowego" na grupy właściwe.

Drzewo katalogowe powstało z wykazu, który obejmował wycinek instytucji.
Wszystko, czego w nim nie było — a więc połowa zasobu, 13 695 kart w 46
rodzajach — trafiało do jednej gałęzi zbiorczej. Dla odbiorcy wygląda to jak
taksonomia niedokończona: notariusz, komisariat Policji, ośrodek pomocy
społecznej i muzeum stoją w jednym worku, bo łączy je wyłącznie to, że nie
było ich w pierwotnym wykazie.

Przypisanie idzie po rodzaju, wprost i jawnie. Nie jest wyliczane ze słów
w nazwie: „Inspektorat Weterynarii" i „Inspektorat Transportu Drogowego"
dzielą słowo, a należą do dwóch różnych dziedzin. Wykaz poniżej jest
rozstrzygnięciem redakcyjnym i tak ma być czytany.

Rodzaj spoza wykazu zostaje tam, gdzie był — lepiej, żeby czekał widoczny
w gałęzi zbiorczej, niż żeby trafił do grupy dobranej zgadywaniem.

Przypisanie rodzaj → grupa mieszka w rejestrze rodzajów (`kod/rodzaje`), żeby
zmiana szła w jednym miejscu. Tu zostaje sam bieg korekty.
"""

import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rodzaje"))
from rejestr import GRUPA as PRZYPISANIE  # noqa: E402
from rejestr import WOREK  # noqa: E402


def zastosuj(baza):
    liczby = {"przeniesionych": 0, "galezi": 0, "zostalo_w_worku": 0}
    galezie = set()
    for rodzaj, grupa in PRZYPISANIE.items():
        zmienione = baza.execute(
            "UPDATE karty SET grupa = ? WHERE rodzaj = ? AND grupa = ?",
            (grupa, rodzaj, WOREK),
        ).rowcount
        if zmienione:
            liczby["przeniesionych"] += zmienione
            galezie.add(rodzaj)
        baza.execute(
            "UPDATE katalog SET grupa = ? WHERE rodzaj = ? AND grupa = ?",
            (grupa, rodzaj, WOREK),
        )
    liczby["galezi"] = len(galezie)
    liczby["zostalo_w_worku"] = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE grupa = ?", (WOREK,)).fetchone()[0]
    return liczby


def sprawdz(baza):
    uwagi = []
    zostalo = baza.execute(
        "SELECT rodzaj, COUNT(*) FROM karty WHERE grupa = ?"
        " GROUP BY rodzaj ORDER BY COUNT(*) DESC", (WOREK,)).fetchall()
    for rodzaj, ile in zostalo:
        uwagi.append("rodzaj bez przypisanej grupy: %s (%d kart)" % (rodzaj, ile))
    rozjazd = baza.execute(
        "SELECT COUNT(*) FROM katalog k JOIN karty c ON c.tree = k.tree"
        " WHERE k.grupa <> c.grupa").fetchone()[0]
    if rozjazd:
        uwagi.append("karty w innej grupie niż ich gałąź katalogu: %d" % rozjazd)
    return uwagi
