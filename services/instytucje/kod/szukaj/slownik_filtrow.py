"""Wartość filtru spoza słownika (pkt 39).

Filtr z wartością, której nie ma przy żadnej karcie (np. rodzaj „Urzędy Skarbowe”
zamiast „Urzędy skarbowe”), daje komunikat „nieznany rodzaj” z podpowiedzią
poprawnej nazwy, a nie cichą pustkę. Dotyczy każdej trasy z filtrem.
"""

import difflib

from kod.szukaj.normalizacja import bez_znakow

# Pola filtrów o zamkniętym słowniku — wartości kolumn tabeli `karty`.
POLA_SLOWNIKOWE = ("rodzaj", "grupa", "podgrupa", "wojewodztwo", "powiat")
NAZWY_POL = {"rodzaj": "rodzaj", "grupa": "grupa", "podgrupa": "podgrupa",
             "wojewodztwo": "województwo", "powiat": "powiat"}


def _klucz(tekst):
    return bez_znakow(str(tekst)).lower().strip()


def _podpowiedz(wartosc, slownik):
    """Najbliższe poprawne nazwy: najpierw zgodne co do liter, potem podobne."""
    klucz = _klucz(wartosc)
    zgodne = [s for s in slownik if _klucz(s) == klucz]
    if zgodne:
        return zgodne[:3]
    wedle_klucza: dict[str, str] = {}
    for s in slownik:
        wedle_klucza.setdefault(_klucz(s), s)
    bliskie = difflib.get_close_matches(klucz, list(wedle_klucza), n=3, cutoff=0.7)
    return [wedle_klucza[b] for b in bliskie]


def nieznane_wartosci(baza, filtry):
    """Lista wpisów {pole, wartosc, podpowiedz} dla wartości spoza słownika."""
    wynik = []
    for pole in POLA_SLOWNIKOWE:
        wartosci = filtry.get(pole)
        if isinstance(wartosci, str):
            wartosci = [wartosci]
        for surowa in wartosci or ():
            wartosc = (surowa or "").strip()
            if not wartosc:
                continue
            if baza.execute("SELECT 1 FROM karty WHERE %s = ? LIMIT 1" % pole,
                            (wartosc,)).fetchone() is not None:
                continue
            slownik = [r[0] for r in baza.execute(
                "SELECT DISTINCT %s FROM karty WHERE %s IS NOT NULL AND %s <> ''"
                % (pole, pole, pole))]
            wynik.append({"pole": pole, "wartosc": wartosc,
                          "podpowiedz": _podpowiedz(wartosc, slownik)})
    return wynik


def komunikat(nieznane):
    """Komunikat dla użytkownika — jedno zdanie na każdą wartość spoza słownika."""
    zdania = []
    for wpis in nieznane:
        zdanie = "Nieznany %s »%s«" % (NAZWY_POL[wpis["pole"]], wpis["wartosc"])
        if wpis["podpowiedz"]:
            zdanie += " — poprawna nazwa: %s" % ", ".join(
                "»%s«" % p for p in wpis["podpowiedz"])
        else:
            zdanie += " — wartości słownika podaje drzewo katalogowe (/katalog)"
        zdania.append(zdanie + ".")
    return " ".join(zdania)
