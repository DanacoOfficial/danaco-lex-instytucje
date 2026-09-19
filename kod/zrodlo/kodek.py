"""Kodek JSON dla wierszy bazy: obsługuje wartości bajtowe (BLOB).

Tabele cienia FTS trzymają dane w kolumnach BLOB, których JSON nie zapisze
wprost. Bajty kodujemy znacznikiem z zawartością w base64, a przy odczycie
odtwarzamy z powrotem — dzięki temu wypis i budowa są odwracalne co do bajtu.
"""

import base64
import json

ZNACZNIK = "__bajty_b64__"


def _domyslnie(wartosc):
    if isinstance(wartosc, (bytes, bytearray, memoryview)):
        return {ZNACZNIK: base64.b64encode(bytes(wartosc)).decode("ascii")}
    raise TypeError("nieobsługiwany typ: %r" % type(wartosc))


def _po_odczycie(slownik):
    if ZNACZNIK in slownik and len(slownik) == 1:
        return base64.b64decode(slownik[ZNACZNIK])
    return slownik


def zapisz(obiekt):
    return json.dumps(obiekt, ensure_ascii=False, default=_domyslnie)


def wczytaj_wiersz(tekst):
    return json.loads(tekst, object_hook=_po_odczycie)


def kanoniczny(obiekt):
    """Postać kanoniczna wiersza do odcisku: klucze posortowane, bajty w base64."""
    return json.dumps(obiekt, ensure_ascii=False, sort_keys=True, default=_domyslnie)
