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

Moduł nie dotyka wartości: zakłada indeksy i pustą kolumnę. Wypełnia ją bieg
kwartalny przy każdym potwierdzeniu pola.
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

    if "potwierdzono" not in _kolumny(baza, "karty"):
        # Definicja jak w schemacie scalenia: pusty ciąg zamiast NULL-a, żeby
        # odczyt nie musiał rozstrzygać, czy brak daty znaczy „nie sprawdzano",
        # czy „kolumny jeszcze nie było".
        baza.execute("ALTER TABLE karty ADD COLUMN potwierdzono TEXT NOT NULL DEFAULT ''")
        liczby["kolumna_potwierdzono"] = 1
    baza.execute("ANALYZE")
    return liczby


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
