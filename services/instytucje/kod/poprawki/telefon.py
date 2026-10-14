"""Ujednolicenie zapisu telefonów (plan pkt 101).

Format kanoniczny (WYMAGANIA-STALE.md 7): `+48 22 270 70 69` dla numeru stacjonarnego
(dwucyfrowy kierunkowy + 7 cyfr w układzie 3-2-2) oraz `+48 660 558 097` dla
komórkowego (9 cyfr w układzie 3-3-3). Kilka numerów w jednym polu rozdziela
`; ` (jeden separator zamiast przecinka i średnika).

Reguła Operatora: naprawiać, nie usuwać. **Żadna treść z pola nie ginie.** Dopisek
przy numerze (wewnętrzny „wew. 12", słowny „(komornik)", „(sekretariat)",
„Telefoniczna Informacja Pacjenta") jest przenoszony do osobnego pola dopisku,
z zachowaniem powiązania z numerem. Numer, którego nie da się doprowadzić do
postaci kanonicznej maszynowo (zła liczba cyfr, treść nieczytelna), nie jest
kasowany ani zgadywany — całe pole trafia do wykazu do weryfikacji.
"""

import re

# Kierunkowe stacjonarne (strefy numeracyjne AB planu numeracji krajowej).
# 47 — strefa ogólnokrajowa Policji (numery jednostek Policji, sądów, urzędów),
# 26 — strefa resortu obrony narodowej; oba występują w danych.
KIERUNKOWE_STACJONARNE = frozenset({
    "12", "13", "14", "15", "16", "17", "18",
    "22", "23", "24", "25", "26", "29",
    "32", "33", "34",
    "41", "42", "43", "44", "46", "47", "48",
    "52", "54", "55", "56", "58", "59",
    "61", "62", "63", "65", "67", "68",
    "71", "74", "75", "76", "77",
    "81", "82", "83", "84", "85", "86", "87", "89",
    "91", "94", "95",
})

# Postaci już kanoniczne — nie przeliczamy grupowania (chroni numery stref, których
# nie ma w tabeli kierunkowych, przed błędnym uznaniem za komórkowe).
_STAC_RE = re.compile(r"^\+48 \d{2} \d{3} \d{2} \d{2}$")
_KOM_RE = re.compile(r"^\+48 \d{3} \d{3} \d{3}$")

# Dopisek wewnętrzny do przeniesienia do osobnego pola.
_WEWNETRZNY = re.compile(
    r"\b(wew\.?|wewn\.?|w\.|int\.?)\s*[:\-]?\s*(\d{1,4})", re.I)


def _tylko_cyfry(s):
    return re.sub(r"\D", "", s)


def kanoniczny(numer):
    """Zwraca numer w postaci kanonicznej albo None, gdy się nie da."""
    s = (numer or "").strip()
    # Skrót „już kanoniczne" dla postaci stacjonarnej wolno zastosować tylko, gdy
    # dwucyfrowa strefa jest w tabeli kierunkowych — inaczej komórkowy zapisany
    # w układzie 3-2-2 (np. „+48 53 605 53 11") zostałby błędnie uznany za gotowy.
    if _STAC_RE.match(s) and s[4:6] in KIERUNKOWE_STACJONARNE:
        return s
    if _KOM_RE.match(s):
        return s
    cyfry = _tylko_cyfry(numer)
    if cyfry.startswith("0048"):
        cyfry = cyfry[4:]
    elif cyfry.startswith("48") and len(cyfry) == 11:
        cyfry = cyfry[2:]
    if len(cyfry) != 9:
        return None
    kier2 = cyfry[:2]
    if kier2 in KIERUNKOWE_STACJONARNE:
        return f"+48 {kier2} {cyfry[2:5]} {cyfry[5:7]} {cyfry[7:9]}"
    if cyfry[0] in "01":
        return None
    return f"+48 {cyfry[:3]} {cyfry[3:6]} {cyfry[6:9]}"


def _slowa(tekst):
    """Zostawia wyłącznie treść słowną (litery), odrzuca cyfry i interpunkcję."""
    t = re.sub(r"[0-9()+/\-.:;,]", " ", tekst)
    return " ".join(t.split()).strip()


def rozbierz(pole):
    """Rozbija pole telefon na (numery, dopiski, bledne).

    * numery — postaci kanoniczne, bez powtórzeń, w kolejności
    * dopiski — dopiski przy numerze w postaci „<numer> (<opis>)"; dla dopisku bez
      numeru sam opis. Zachowują całą treść słowną pola (nic nie ginie).
    * bledne — części z cyframi, których nie dało się znormalizować (do wykazu)
    """
    if pole is None:
        return [], [], []
    numery, dopiski, bledne = [], [], []
    for czesc_surowy in re.split(r"[;,/]| oraz | i ", pole):
        czesc = czesc_surowy.strip()
        if not czesc:
            continue
        wew = ""
        m = _WEWNETRZNY.search(czesc)
        rdzen = czesc
        if m:
            wew = f"wew. {m.group(2)}"
            rdzen = _WEWNETRZNY.sub(" ", czesc)
        opis = _slowa(rdzen)
        kan = kanoniczny(rdzen)
        if kan is not None:
            if kan not in numery:
                numery.append(kan)
            bity = [b for b in (opis, wew) if b]
            if bity:
                dopiski.append(f"{kan} ({'; '.join(bity)})")
        else:
            if _tylko_cyfry(rdzen):
                bledne.append(czesc)  # numer nieczytelny → całe pole do wykazu
            elif opis or wew:
                dopiski.append("; ".join(b for b in (opis, wew) if b))
    return numery, dopiski, bledne


def znormalizowane_pole(pole):
    """Zwraca (wartosc_pola, dopisek) albo (None, dopisek) gdy jest część błędna.

    Gdy którakolwiek część ma nieczytelny numer, całe pole idzie do wykazu (None)
    — nie chcemy wpisać części numerów i po cichu zgubić resztę.
    """
    numery, dopiski, bledne = rozbierz(pole)
    dopisek = "; ".join(dict.fromkeys(dopiski)) if dopiski else ""
    if bledne or not numery:
        return None, dopisek
    return "; ".join(numery), dopisek


def litery(tekst):
    """Zbiór liter (bez wielkości, bez spacji) — do kontroli, że nic nie zginęło."""
    return {c for c in (tekst or "").lower() if c.isalpha()}
