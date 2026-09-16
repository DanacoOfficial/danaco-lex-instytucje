"""Wspólne wyłuskiwanie pól z bloku tekstu rejestru.

Rejestry wojewódzkie mieszają w jednej komórce nazwę placówki, ulicę, kod
pocztowy, miejscowość i telefon. Rozdzielamy je wzorcami, bo nic innego nie
jest wspólne dla szesnastu formatów. Czego wzorzec nie rozpozna, zostaje puste
— zgadywanie ulicy z nazwy dałoby dane pozornie pełne i fałszywe.
"""

import re

KOD = re.compile(r"\b(\d{2}-\d{3})\b")
TELEFON = re.compile(r"(?:tel\.?|telefon|fax|faks)?\s*(\+?48[\s-]?)?(\(?\d{2,3}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}|\d{3}[\s-]?\d{3}[\s-]?\d{3})")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
WWW = re.compile(r"(?:https?://|www\.)[\w./?=&%-]+")
ULICA = re.compile(r"\b(?:ul\.|ulica|al\.|aleja|Aleja|pl\.|plac|os\.|osiedle)\s*[^\n,;]{2,60}", re.I)
SZUM_NAZWY = re.compile(r"^(?:l\.?p\.?|lp|\d+[.)]?)\s*", re.I)


def oczysc(tekst):
    return " ".join((tekst or "").replace("\xa0", " ").split())


def linie(blok):
    return [oczysc(w) for w in (blok or "").replace("\xa0", " ").splitlines() if oczysc(w)]


def wyjmij_email(blok):
    trafienie = EMAIL.search(blok or "")
    return trafienie.group(0).strip(".,;").lower() if trafienie else ""


def wyjmij_www(blok):
    trafienie = WWW.search(blok or "")
    return trafienie.group(0).strip(".,;") if trafienie else ""


def wyjmij_telefon(blok):
    """Bierzemy pierwszy numer o wiarygodnej długości; krótsze ciągi to numery decyzji."""
    for trafienie in TELEFON.finditer(blok or ""):
        numer = re.sub(r"[^\d+]", "", trafienie.group(0))
        if 9 <= len(numer.lstrip("+").lstrip("48") or "") <= 11 or 9 <= len(numer) <= 12:
            return oczysc(re.sub(r"^[^\d+(]*", "", trafienie.group(0))).strip(" :.-")
    return ""


def wyjmij_adres(blok):
    """Zwraca (ulica, kod_pocztowy, miejscowosc). Miejscowość bierzemy zaraz po kodzie.

    Najpierw szukamy w linii z kodem pocztowym; gdy rejestr trzyma kod i nazwę
    miejscowości w osobnych komórkach, linia z kodem nic nie da i wracamy do
    całego bloku.
    """
    ulica, kod, miejscowosc = _adres(blok, tylko_linia_kodu=True)
    if kod and not miejscowosc:
        ulica_pelna, _, miejscowosc = _adres(blok, tylko_linia_kodu=False)
        ulica = ulica or ulica_pelna
    return ulica, kod, miejscowosc


def _adres(blok, tylko_linia_kodu):
    # Miejscowości szukamy w tej samej linii, w której stoi kod pocztowy:
    # kolejna linia niesie już inne pole i nie jest częścią adresu.
    tekst = oczysc(blok)
    if tylko_linia_kodu:
        for linia in (blok or "").splitlines():
            if KOD.search(linia):
                tekst = oczysc(linia)
                break
    kod = ""
    miejscowosc = ""
    trafienie = KOD.search(tekst)
    if trafienie:
        kod = trafienie.group(1)
        ogon = tekst[trafienie.end():].strip(" ,;.")
        # Miejscowość to człon do pierwszego przecinka, nawiasu albo słowa
        # rozpoczynającego następne pole (tel., e-mail, powiat).
        ogon = re.split(
            r"[,;()]|\btel\b|\be-?mail\b|\bpowiat\b|\bgm\b|@",
            ogon, maxsplit=1, flags=re.I)[0]
        czlony = []
        for slowo in ogon.split():
            # Po nazwie miejscowości bardzo często idzie ulica albo telefon.
            # Kończymy na pierwszym członie, który nie może być częścią nazwy
            # miejscowej: cyfrze, skrócie adresowym albo wyrazie małą literą.
            if re.match(r"^[\d+(]", slowo):
                break
            if re.match(r"^(ul|al|pl|os|o[śs]|tel|fax|faks|e-?mail)\.?$", slowo, re.I):
                break
            if slowo[:1].islower() and slowo.lower() not in ("nad", "pod", "na", "i", "do"):
                break
            czlony.append(slowo)
            if len(czlony) >= 3:
                break
        miejscowosc = " ".join(czlony).strip(" -,.")
    ulica = ""
    trafienie_ulicy = ULICA.search(oczysc(blok))
    if trafienie_ulicy:
        ulica = oczysc(trafienie_ulicy.group(0)).strip(" ,;.")
        tekst = oczysc(blok)
        if kod:
            ulica = ulica.split(kod)[0].strip(" ,;.")
    return ulica, kod, miejscowosc


def wyjmij_nazwe(blok):
    """Nazwa to pierwsza linia bloku bez numeru porządkowego i bez części adresowej."""
    for linia in linie(blok):
        kandydat = SZUM_NAZWY.sub("", linia).strip(" ,;.")
        if KOD.search(kandydat):
            kandydat = kandydat[: KOD.search(kandydat).start()].strip(" ,;.")
        kandydat = ULICA.split(kandydat)[0].strip(" ,;.") if ULICA.search(kandydat) else kandydat
        if len(kandydat) >= 5:
            return oczysc(kandydat)
    return ""
