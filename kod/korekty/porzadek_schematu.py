"""Porządek schematu: indeksy pod trasy i kolumna świeżości karty.

Dwie rzeczy, które audyt z 17.09.2026 wykazał jako niedomknięte:

* **Właściwość miejscowa bez indeksu.** Tablica `wlasciwosc` (26 610 wierszy)
  miała jeden indeks — po `instytucja_id`. Trasa `/wlasciwe` szuka po `teryt`
  i po nazwie obszaru, więc każde pytanie o organ właściwy dla adresu szło
  pełnym skanem. Drugi, cięższy skan szedł po `karty`: tor powiatowy porównuje
  człon kodu TERYT liczony wyrażeniem `substr(...)`, którego indeks kolumnowy
  nie obsługuje. Po dołożeniu indeksu na wyrażeniu trasa schodzi z 21 ms
  na 7,5 ms.
* **Kolumna `potwierdzono` istniała w kodzie, nie w bazie.** Schemat scalenia
  ją deklaruje, bieg kwartalny dokłada, silnik czyta — a w bazie serwowanej
  jej nie było, więc świeżość przy karcie po cichu schodziła do daty całej
  bazy. Zakładamy ją tutaj, żeby deklaracja i zasób mówiły to samo.

Kolumnę wypełniamy wstecz z daty pobrania rekordu warstwy zastanej, z którego
karta powstała — sama kolumna niczego nie załatwia, bo pusta znaczy dla silnika
to samo, co jej brak. Karty bez takiego rodowodu (5 150, głównie warstwa
katalogowa) czekają na pierwszy bieg kwartalny, który je dotknie.
"""

INDEKSY = (
    ("i_wlasc_teryt", "wlasciwosc(teryt)"),
    ("i_wlasc_obszar", "wlasciwosc(obszar)"),
    # Tor powiatowy trasy `/wlasciwe` porównuje czteroznakowy człon kodu TERYT
    # liczony wyrażeniem, więc żaden indeks kolumnowy go nie obsłuży. Indeks
    # na wyrażeniu obsługuje: zapytanie schodzi ze skanu 27 460 kart do
    # przeszukania pokrywającego, a cała trasa z 21 ms na 7,5 ms.
    ("i_karty_teryt_powiat",
     "karty(substr(COALESCE(NULLIF(teryt_jednostki,''),teryt_siedziby),1,4), rodzaj)"),
)


def _kolumny(baza, tabela):
    return {w[1] for w in baza.execute("PRAGMA table_info(%s)" % tabela)}


def zastosuj(baza):
    liczby = {"indeksow_dolozonych": 0, "kolumna_potwierdzono": 0}
    for nazwa, cel in INDEKSY:
        istnial = baza.execute(
            "SELECT 1 FROM sqlite_master WHERE type='index' AND name=?", (nazwa,)
        ).fetchone()
        baza.execute("CREATE INDEX IF NOT EXISTS %s ON %s" % (nazwa, cel))
        if not istnial:
            liczby["indeksow_dolozonych"] += 1

    zalozona = "potwierdzono" not in _kolumny(baza, "karty")
    if zalozona:
        # Definicja jak w schemacie scalenia: pusty ciąg zamiast NULL-a, żeby
        # odczyt nie musiał rozstrzygać, czy brak daty znaczy „nie sprawdzano",
        # czy „kolumny jeszcze nie było".
        baza.execute("ALTER TABLE karty ADD COLUMN potwierdzono TEXT NOT NULL DEFAULT ''")
        liczby["kolumna_potwierdzono"] = 1

    # Data potwierdzenia wstecz, z warstwy zastanej. Sama kolumna nic nie daje:
    # dopóki jest pusta, karta podaje datę całej bazy — czyli dokładnie to,
    # z czego miała wyprowadzić. Wypełniamy z daty pobrania rekordu, z którego
    # karta powstała; karty bez takiego rodowodu czekają na bieg kwartalny.
    liczby["potwierdzenia_wsteczne"] = 0
    for tabela in ("jednostki", "urzedy"):
        if tabela not in _tabele(baza):
            continue
        liczby["potwierdzenia_wsteczne"] += baza.execute(
            "UPDATE karty SET potwierdzono = ("
            "  SELECT substr(z.pobrano, 1, 10) FROM %s AS z"
            "   WHERE z.id = karty.id_zastany AND IFNULL(z.pobrano, '') <> '')"
            " WHERE IFNULL(potwierdzono, '') = '' AND tabela_zastana = ?"
            "   AND id_zastany IS NOT NULL"
            "   AND EXISTS (SELECT 1 FROM %s AS z WHERE z.id = karty.id_zastany"
            "                 AND IFNULL(z.pobrano, '') <> '')" % (tabela, tabela),
            (tabela,)).rowcount
    baza.execute("ANALYZE")
    return liczby


def _tabele(baza):
    return {w[0] for w in baza.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}


def sprawdz(baza):
    uwagi = []
    for nazwa, _ in INDEKSY:
        if not baza.execute(
            "SELECT 1 FROM sqlite_master WHERE type='index' AND name=?", (nazwa,)
        ).fetchone():
            uwagi.append("brak indeksu %s — trasa właściwości idzie skanem" % nazwa)
    if "potwierdzono" not in _kolumny(baza, "karty"):
        uwagi.append("karty bez kolumny potwierdzono — świeżość karty nie działa")
        return uwagi
    # Sama kolumna niczego nie załatwia: karta z pustą datą podaje datę całej
    # bazy, czyli to, z czego ta poprawka miała wyprowadzić.
    puste = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE IFNULL(potwierdzono, '') = ''").fetchone()[0]
    if puste:
        uwagi.append("karty bez własnej daty potwierdzenia: %d — podają datę całej bazy"
                     % puste)
    return uwagi
