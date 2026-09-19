"""Obszar właściwości samorządowych kolegiów odwoławczych.

Kolegium jest organem drugiej instancji dla rozstrzygnięć wójta, burmistrza,
prezydenta i starosty — czyli pierwszym, do którego obywatel trafia, gdy chce
się odwołać. W bazie stało 49 kart kolegiów i **ani jednego wpisu o obszarze
właściwości**, przez co zapytanie o komplet organów dla miejsca nie zwracało
kolegium dla żadnej gminy w kraju.

Wiedza o tym, które kolegium obsługuje który powiat, jest już w bazie: moduł
ścieżek odwoławczych odczytał ją z rozporządzenia Prezesa Rady Ministrów
o obszarach właściwości kolegiów i zapisał w `sciezki_odwolawcze` — każdemu
organowi gminnemu i powiatowemu wskazał kolegium z nazwy. Tutaj odwracamy to
przypisanie: z kart, które wskazują dane kolegium, zbieramy powiaty i zapisujemy
je jako obszar właściwości kolegium.

Nic nie jest zgadywane. Powiat trafia do obszaru wtedy i tylko wtedy, gdy
wskazała go karta stojąca w tym powiecie, a ścieżka odwoławcza tej karty stoi
na przepisie — nie na domyśle.
"""

import sqlite3

RODZAJ_OBSZARU = "powiat"
ZRODLO = "rozporządzenie o obszarach właściwości kolegiów, odczyt przez ścieżki odwoławcze"


def zastosuj(baza):
    liczby = {"kolegiow": 0, "obszarow": 0}
    try:
        wiersze = baza.execute(
            "SELECT s.organ_id, substr(k.teryt_siedziby, 1, 4) AS powiat,"
            "       MAX(k.powiat) AS nazwa_powiatu, MAX(k.wojewodztwo) AS wojewodztwo"
            "  FROM sciezki_odwolawcze s"
            "  JOIN karty k ON k.id = s.instytucja_id"
            " WHERE s.organ_id IS NOT NULL"
            "   AND s.organ_nazwa LIKE '%Kolegium Odwoławcze%'"
            "   AND s.pewnosc <> 'nieustalona'"
            "   AND LENGTH(IFNULL(k.teryt_siedziby, '')) >= 4"
            " GROUP BY s.organ_id, powiat"
        ).fetchall()
    except sqlite3.OperationalError:
        # Bez tablicy ścieżek nie ma z czego odtworzyć obszarów — moduł milknie,
        # zamiast wywracać łańcuch korekt.
        return {"pominiety": 1, "powod": "brak tablicy ścieżek odwoławczych"}

    kolegia = set()
    for organ_id, powiat, nazwa_powiatu, wojewodztwo in wiersze:
        opis = " ".join(x for x in (nazwa_powiatu, wojewodztwo) if x) or powiat
        juz = baza.execute(
            "SELECT 1 FROM wlasciwosc WHERE instytucja_id = ? AND teryt = ?",
            (organ_id, powiat)).fetchone()
        if juz:
            continue
        baza.execute(
            "INSERT INTO wlasciwosc(instytucja_id, obszar, rodzaj_obszaru, teryt, zakres)"
            " VALUES (?,?,?,?,?)",
            (organ_id, opis, RODZAJ_OBSZARU, powiat,
             "odwołania od rozstrzygnięć organów gminy i powiatu"),
        )
        kolegia.add(organ_id)
        liczby["obszarow"] += 1
    liczby["kolegiow"] = len(kolegia)
    return liczby


def sprawdz(baza):
    uwagi = []
    bez = baza.execute(
        "SELECT COUNT(*) FROM karty k WHERE k.rodzaj LIKE '%kolegia odwoławcze%'"
        " AND NOT EXISTS (SELECT 1 FROM wlasciwosc w WHERE w.instytucja_id = k.id)"
    ).fetchone()[0]
    if bez:
        uwagi.append("kolegia odwoławcze bez obszaru właściwości: %d" % bez)
    return uwagi
