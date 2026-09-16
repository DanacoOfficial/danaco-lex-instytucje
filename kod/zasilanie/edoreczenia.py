"""Zasilenie kart adresami do doręczeń elektronicznych (ADE).

Zbiór wejściowy nie zakłada nowych kart — niesie wyłącznie uzupełnienia pola
`edoreczenia` dla kart już istniejących. Stąd odstępstwo od pozostałych
modułów zasilania: nie dopisujemy niczego do `karty` ani `karty_katalog`.

Pole wypełniamy tylko wtedy, gdy jest puste. Adres zastany pochodzi
z wcześniejszego pobrania u samego wydawcy karty i bywa świeższy niż
zestawienie zbiorcze, a nadpisanie go zabrałoby pełnomocnikowi jedyny kanał
kontaktu, gdyby zestawienie niosło wpis wycofany.
"""

import json
import re

WZORZEC_ADE = re.compile(r"^AE:PL-\d{5}-\d{5}-[A-Z]{5}-\d{2}$")
PODSTAWY = ("NIP", "REGON", "nazwa+miejscowość")


def czytaj_rekordy(sciezka_jsonl):
    """Zwraca rekordy o poprawnym adresie i znanej podstawie dopasowania.

    Wiersz wadliwy pomijamy zamiast przerywać wczytywanie — jeden zepsuty
    rekord w zbiorze zewnętrznym nie może zablokować reszty uzupełnień.
    """
    rekordy = []
    with open(sciezka_jsonl, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if not wiersz:
                continue
            try:
                rekord = json.loads(wiersz)
            except json.JSONDecodeError:
                continue
            ade = (rekord.get("edoreczenia") or "").strip()
            karta_id = rekord.get("karta_id")
            if not isinstance(karta_id, int) or not WZORZEC_ADE.match(ade):
                continue
            if rekord.get("podstawa_dopasowania") not in PODSTAWY:
                continue
            rekord["edoreczenia"] = ade
            rekordy.append(rekord)
    return rekordy


def wczytaj(baza, sciezka_jsonl):
    """Uzupełnia puste pole `edoreczenia`; zwraca zestawienie przebiegu.

    Powtórne uruchomienie niczego nie zmienia: po pierwszym przebiegu pole
    nie jest już puste, więc warunek zapytania sam odcina dublety.
    """
    rekordy = czytaj_rekordy(sciezka_jsonl)
    przebieg = {"rekordów": len(rekordy), "uzupełniono": 0,
                "pominięto zajęte": 0, "pominięto brak karty": 0}
    for rekord in rekordy:
        karta = baza.execute(
            "SELECT edoreczenia FROM karty WHERE id = ?",
            (rekord["karta_id"],)).fetchone()
        if karta is None:
            przebieg["pominięto brak karty"] += 1
            continue
        if (karta[0] or "").strip():
            przebieg["pominięto zajęte"] += 1
            continue
        baza.execute(
            "UPDATE karty SET edoreczenia = ? "
            "WHERE id = ? AND (edoreczenia IS NULL OR edoreczenia = '')",
            (rekord["edoreczenia"], rekord["karta_id"]))
        przebieg["uzupełniono"] += 1
    baza.commit()
    return przebieg
