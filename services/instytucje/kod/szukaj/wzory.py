# -*- coding: utf-8 -*-
"""Wzory pól filtrów zaawansowanych — dokładnie format zapisu w bazie.

Zasada Operatora (19.09.2026): pole filtru zaawansowanego wymusza wpis w tym
samym formacie, w jakim wartość leży w bazie. Wyszukiwarka niczego nie
przekształca ani nie zgaduje: wpis niezgodny ze wzorem kończy się komunikatem
o wzorze albo o błędnej cyfrze kontrolnej, a nie odpowiedzią „brak pozycji".
Dzięki temu użytkownik od razu wie, że pomylił się w zapisie, a nie że takiej
instytucji nie ma.

Moduł nie łączy się z bazą: sprawdza wyłącznie kształt i cyfrę kontrolną.
Samo dopasowanie do wierszy prowadzi silnik.
"""

import re

# Pola, po których wolno szukać jawnym filtrem. `nazwa` jest domyślna i chodzi
# osobną drogą (dobór słowny po nazwie); pozostałe to filtry wartości.
POLA = ("nazwa", "nip", "regon", "telefon", "email", "teryt", "imie_nazwisko")


class BladWzoru(ValueError):
    """Wpis niezgodny ze wzorem pola — inny komunikat niż „brak pozycji"."""


WZOR_NIP = re.compile(r"^\d{10}$")
WZOR_REGON = re.compile(r"^(\d{9}|\d{14})$")
WZOR_TERYT = re.compile(r"^\d{7}$")
# Telefon w formacie zapisu bazy: „+48 " i dziewięć cyfr pogrupowanych wedle
# planu numeracji. Numer komórkowy oraz niegeograficzny (infolinia 80/70) idzie
# w układzie 3-3-3 („+48 660 558 097"); numer geograficzny (stacjonarny) —
# 2-3-2-2 z dwucyfrowym numerem kierunkowym („+48 22 270 70 69"). Sam kształt
# odstępów nie wystarcza: „+48 66 055 80 97" ma poprawny układ stacjonarny, ale
# 66 to zakres komórkowy, więc numer jest błędny (pkt 39).
WZOR_TELEFON_STACJONARNY = re.compile(r"^\+48 \d{2} \d{3} \d{2} \d{2}$")
WZOR_TELEFON_KOMORKOWY = re.compile(r"^\+48 \d{3} \d{3} \d{3}$")
# Zakresy dwucyfrowe numeru krajowego, które w planie numeracji nie są
# geograficzne: komórki oraz numery niegeograficzne (70, 80). Wszystkie
# zapisywane w układzie 3-3-3. Pozostałe zakresy są geograficzne (2-3-2-2).
PREFIKSY_3_3_3 = frozenset({
    "45", "50", "51", "53", "57", "60", "66", "69",
    "72", "73", "78", "79", "88", "70", "80",
})
WZOR_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

OPIS_WZORU = {
    "nip": "NIP to 10 cyfr bez odstępów, np. 5213199092",
    "regon": "REGON to 9 albo 14 cyfr z zerami na początku",
    "teryt": "TERYT to 7 cyfr z zerem na początku, np. 0201011",
    "telefon": ("telefon w formacie zapisu bazy: komórkowy i niegeograficzny"
                " w układzie +48 DDD DDD DDD (np. +48 660 558 097), geograficzny"
                " w układzie +48 DD DDD DD DD z numerem kierunkowym"
                " (np. +48 22 270 70 69)"),
    "email": "adres poczty z @ i domeną, np. urzad@example.pl",
    "imie_nazwisko": "imię i nazwisko albo samo nazwisko, np. Kowalski",
}


def telefon_poprawny(wpis):
    """Czy numer zgadza się z planem numeracji: układ pasuje do zakresu numeru.

    Zwraca `True` tylko, gdy grupowanie odstępów odpowiada klasie numeru wedle
    dwóch pierwszych cyfr — komórka i numer niegeograficzny w 3-3-3, geograficzny
    w 2-3-2-2. Dzięki temu poprawny kształt odstępów przy złym zakresie (66 jako
    stacjonarny) jest odrzucany jak błędny zapis.
    """
    cyfry = wpis[4:].replace(" ", "")
    if len(cyfry) != 9 or not cyfry.isdigit():
        return False
    if cyfry[:2] in PREFIKSY_3_3_3:
        return WZOR_TELEFON_KOMORKOWY.match(wpis) is not None
    return WZOR_TELEFON_STACJONARNY.match(wpis) is not None


def _cyfry(wartosc):
    return [int(z) for z in wartosc]


def nip_poprawny(nip):
    """Cyfra kontrolna NIP: suma ważona pierwszych 9 cyfr modulo 11.

    Wagi 6,5,7,2,3,4,5,6,7; reszta 10 oznacza numer nieprawidłowy — takiego
    NIP-u nikt nie nadaje, więc odrzucamy go jak zły zapis, nie jak brak wyniku.
    """
    cyfry = _cyfry(nip)
    wagi = (6, 5, 7, 2, 3, 4, 5, 6, 7)
    kontrolna = sum(w * c for w, c in zip(wagi, cyfry[:9], strict=False)) % 11
    return kontrolna != 10 and kontrolna == cyfry[9]


def regon_poprawny(regon):
    """Cyfra kontrolna REGON: 9-cyfrowy i 14-cyfrowy liczone osobno.

    Reszta 10 daje cyfrę kontrolną 0 — to poprawny wynik, nie błąd.
    """
    cyfry = _cyfry(regon)
    if len(cyfry) == 9:
        wagi_9 = (8, 9, 2, 3, 4, 5, 6, 7)
        kontrolna = sum(w * c for w, c in zip(wagi_9, cyfry[:8], strict=False)) % 11 % 10
        return kontrolna == cyfry[8]
    wagi = (2, 4, 8, 5, 0, 9, 7, 3, 6, 1, 2, 4, 8)
    kontrolna = sum(w * c for w, c in zip(wagi, cyfry[:13], strict=False)) % 11 % 10
    return kontrolna == cyfry[13]


def sprawdz(pole, wartosc):
    """Zwraca wpis w postaci zapisu bazy albo zgłasza `BladWzoru`.

    Dla `nazwa` i `imie_nazwisko` nie ma wzoru sztywnego — zwracamy wpis
    przycięty z odstępów. Dla pól identyfikacyjnych wpis musi pasować do wzoru
    i przejść cyfrę kontrolną tam, gdzie taka istnieje.
    """
    wpis = (wartosc or "").strip()
    if pole not in POLA:
        raise BladWzoru("nieznane pole filtru: %s" % pole)
    if pole in ("nazwa", "imie_nazwisko"):
        return wpis
    if pole == "nip":
        if not WZOR_NIP.match(wpis):
            raise BladWzoru(OPIS_WZORU["nip"])
        if not nip_poprawny(wpis):
            raise BladWzoru("błędna cyfra kontrolna NIP")
        return wpis
    if pole == "regon":
        if not WZOR_REGON.match(wpis):
            raise BladWzoru(OPIS_WZORU["regon"])
        if not regon_poprawny(wpis):
            raise BladWzoru("błędna cyfra kontrolna REGON")
        return wpis
    if pole == "teryt":
        if not WZOR_TERYT.match(wpis):
            raise BladWzoru(OPIS_WZORU["teryt"])
        return wpis
    if pole == "telefon":
        if not (WZOR_TELEFON_STACJONARNY.match(wpis) or WZOR_TELEFON_KOMORKOWY.match(wpis)):
            raise BladWzoru(OPIS_WZORU["telefon"])
        if not telefon_poprawny(wpis):
            raise BladWzoru(OPIS_WZORU["telefon"])
        return wpis
    if pole == "email":
        if not WZOR_EMAIL.match(wpis):
            raise BladWzoru(OPIS_WZORU["email"])
        # Bez przekształcania wpisu (WYMAGANIA 5.3): zwracamy adres tak, jak go
        # podano. Zestawienie z bazą prowadzi silnik bez rozróżniania wielkości
        # liter, więc format zapisu w bazie (małe litery) nie wymusza na
        # użytkowniku ręcznego zmniejszania — a sam wpis nie jest zmieniany.
        return wpis
    raise BladWzoru("nieznane pole filtru: %s" % pole)
