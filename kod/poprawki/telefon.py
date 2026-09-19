"""Ujednolicenie zapisu telefonów (plan pkt 101).

Format kanoniczny (KONTRAKTY.md K4): `+48 22 270 70 69` dla numeru stacjonarnego
(dwucyfrowy kierunkowy + 7 cyfr w układzie 3-2-2) oraz `+48 660 558 097` dla
komórkowego (9 cyfr w układzie 3-3-3). Kilka numerów w jednym polu rozdziela
`; ` (jeden separator zamiast przecinka i średnika).

Reguła Operatora: naprawiać, nie usuwać. Numer, którego nie da się doprowadzić
do postaci kanonicznej maszynowo (zła liczba cyfr, treść nieczytelna), nie jest
kasowany ani zgadywany — trafia do wykazu do weryfikacji z opisem, czego szukano.

Numery kierunkowe stacjonarne w Polsce są dwucyfrowe (11, 12, …, 95). Numer
komórkowy zaczyna się od cyfry 4–8 (plan numeracji: zakresy 45–48, 50–53, 57,
60, 66, 69, 72, 73, 78, 79, 88). Rozróżnienie stacjonarny/komórkowy po
kierunkowym: jeśli pierwsze dwie cyfry tworzą znany kierunkowy stacjonarny,
numer jest stacjonarny; w przeciwnym razie traktowany jest jako komórkowy.
"""

import re

# Kierunkowe stacjonarne (strefy numeracyjne AB planu numeracji krajowej).
KIERUNKOWE_STACJONARNE = frozenset({
    "12", "13", "14", "15", "16", "17", "18",
    "22", "23", "24", "25", "29",
    "32", "33", "34",
    "41", "42", "43", "44", "46", "48",
    "52", "54", "55", "56", "58", "59",
    "61", "62", "63", "65", "67", "68",
    "71", "74", "75", "76", "77",
    "81", "82", "83", "84", "85", "86", "87", "89",
    "91", "94", "95",
})

# Dopisek do przeniesienia do osobnego pola: wewnętrzny, opis w treści.
_WEWNETRZNY = re.compile(
    r"\b(wew\.?|wewn\.?|w\.|int\.?)\s*[:\-]?\s*(\d{1,4})", re.I)


def _tylko_cyfry(s):
    return re.sub(r"\D", "", s)


def kanoniczny(numer):
    """Zwraca numer w postaci kanonicznej albo None, gdy się nie da.

    Odrzuca (None): puste, o liczbie cyfr innej niż 9 (po zdjęciu 48/0048),
    numer stacjonarny o nieznanym kierunkowym.
    """
    cyfry = _tylko_cyfry(numer)
    # Zdejmij prefiks kraju w różnych zapisach.
    if cyfry.startswith("0048"):
        cyfry = cyfry[4:]
    elif cyfry.startswith("48") and len(cyfry) == 11:
        cyfry = cyfry[2:]
    if len(cyfry) != 9:
        return None
    kier2 = cyfry[:2]
    if kier2 in KIERUNKOWE_STACJONARNE:
        return f"+48 {kier2} {cyfry[2:5]} {cyfry[5:7]} {cyfry[7:9]}"
    # Numer komórkowy nie zaczyna się od 0 ani 1.
    if cyfry[0] in "01":
        return None
    return f"+48 {cyfry[:3]} {cyfry[3:6]} {cyfry[6:9]}"


def rozbierz(pole):
    """Rozbija wartość pola telefon na (numery_kanoniczne, dopiski, surowe_bledne).

    * numery_kanoniczne — lista postaci kanonicznych, bez powtórzeń, w kolejności
    * dopiski — lista wewnętrznych/opisów wyjętych z treści (do osobnego pola)
    * surowe_bledne — części, których nie dało się znormalizować (do wykazu)
    """
    if pole is None:
        return [], [], []
    numery, dopiski, bledne = [], [], []
    for czesc in re.split(r"[;,/]| oraz | i ", pole):
        czesc = czesc.strip()
        if not czesc:
            continue
        m = _WEWNETRZNY.search(czesc)
        if m:
            dopiski.append(f"wew. {m.group(2)}")
            czesc = _WEWNETRZNY.sub("", czesc).strip()
        if not _tylko_cyfry(czesc):
            if czesc:
                bledne.append(czesc)
            continue
        kan = kanoniczny(czesc)
        if kan is None:
            bledne.append(czesc)
        elif kan not in numery:
            numery.append(kan)
    return numery, dopiski, bledne


def znormalizowane_pole(pole):
    """Zwraca (wartosc_pola, dopisek) albo (None, dopisek) gdy jest część błędna.

    Gdy którakolwiek część jest błędna, całe pole idzie do wykazu (None) —
    nie chcemy wpisać części numerów i po cichu zgubić resztę.
    """
    numery, dopiski, bledne = rozbierz(pole)
    dopisek = "; ".join(dict.fromkeys(dopiski)) if dopiski else ""
    if bledne or not numery:
        return None, dopisek
    return "; ".join(numery), dopisek
