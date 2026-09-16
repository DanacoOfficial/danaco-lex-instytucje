"""Bramka jakości rekordu.

Rejestry wydane w PDF mają kolumny rozsunięte światłem, a nie znacznikami, więc
przy odczycie treść sąsiedniej kolumny potrafi wejść do nazwy albo do
miejscowości. Rekordu zanieczyszczonego nie da się naprawić zgadywaniem —
odrzucamy go. Zbiór mniejszy, ale wiarygodny, jest wart więcej niż pełny
i zmyślony.
"""

import re

WZORCE_RODZAJU = {
    "dom_pomocy_spolecznej": r"dom(u|y)?\s+pomocy\s+spo[łl]ecznej|dom\s+radosnej",
    "placowka_opiekunczo_wychowawcza":
        r"plac[óo]wk|dom\s+dziecka|dom\s+dla\s+dzieci|pogotowie\s+opieku[ńn]cze"
        r"|dom\s+m[łl]odzie[żz]|rodzinny\s+dom",
    "srodowiskowy_dom_samopomocy": r"[śs]rodowiskow\w*\s+dom\w*\s+samopomocy|[śs]ds\b",
    "osrodek_adopcyjny": r"o[śs]rodek\s+adopcyjn",
    "osrodek_interwencji_kryzysowej": r"interwencji\s+kryzysowej",
}
SZUM_NAZWY = re.compile(
    r"\d{2}-\d{3}|\btel\b|\bfax\b|\bfaks\b|@|\bdecyzja\b|\bzezwolenie\b|\bw rejestrze\b"
    r"|\bnieokre[śs]lony\b|\bl\.p\.|\bnr\s+dps\b",
    re.I,
)
SZUM_MIEJSCOWOSCI = re.compile(
    r"\b(?:przewlekle|psychicznie|somatycznie|niepe[łl]nosprawn\w*|telefon|tel|nieokre[śs]lony"
    r"|socjalizacyjn\w*|interwencyjn\w*|rodzinn\w*|dla|osób|osob|wieku|intelektualnie"
    r"|chorych|dzieci|m[łl]odzie[żz]y|prowadz\w*|powiat|gmina|miasto|nie|dotyczy)\b",
    re.I,
)
SZUM_ULICY = re.compile(r"\btel\b|@|\d{2}-\d{3}|\bfax\b", re.I)


def dopuszczalna_miejscowosc(miejscowosc):
    """Miejscowość to od jednego do trzech członów, każdy zaczynający się wielką literą."""
    if not miejscowosc:
        return False
    czlony = miejscowosc.split()
    if not 1 <= len(czlony) <= 2 and "nad" not in miejscowosc.lower():
        return False
    if SZUM_MIEJSCOWOSCI.search(miejscowosc):
        return False
    return all(c[0].isupper() or c.lower() in ("nad", "pod", "na", "i", "do") for c in czlony)


# Oznaczenia kolumn rejestru (publiczna/niepubliczna, gmina) stoją tuż za
# miejscowością i przy odczycie doklejają się do niej.
OGON_MIEJSCOWOSCI = re.compile(r"\s+(?:NP|P|G|GM|M|N|TAK|NIE)$")
# Numer telefonu bez poprzedzającego „tel." wpada na koniec nazwy.
OGON_TELEFONU = re.compile(r"\s*\(?\d{2,3}\)?[\s-]?\d{2,3}[\s-]?\d{2}[\s-]?\d{2}\s*$")


def sprawdz(rekord):
    """Zwraca poprawiony rekord albo None, gdy odczyt jest zanieczyszczony."""
    miejscowosc = rekord.get("miejscowosc") or ""
    while OGON_MIEJSCOWOSCI.search(miejscowosc):
        miejscowosc = OGON_MIEJSCOWOSCI.sub("", miejscowosc)
    rekord["miejscowosc"] = miejscowosc
    rekord["nazwa"] = OGON_TELEFONU.sub("", rekord.get("nazwa") or "").strip(" ,;-")
    nazwa = rekord.get("nazwa") or ""
    wzorzec = WZORCE_RODZAJU.get(rekord.get("rodzaj", ""))
    if not wzorzec or not re.search(wzorzec, nazwa, re.I):
        return None
    if len(nazwa) > 110 or SZUM_NAZWY.search(nazwa):
        return None
    if not dopuszczalna_miejscowosc(rekord.get("miejscowosc", "")):
        return None
    if SZUM_ULICY.search(rekord.get("ulica") or "") or len(rekord.get("ulica") or "") > 60:
        rekord["ulica"] = ""
    nadrzedna = rekord.get("jednostka_nadrzedna") or ""
    if len(nadrzedna) > 90 or SZUM_NAZWY.search(nadrzedna):
        rekord["jednostka_nadrzedna"] = ""
    if (rekord.get("obszar") or "") and len(rekord["obszar"]) > 200:
        rekord["obszar"] = rekord["obszar"][:200]
    return rekord
