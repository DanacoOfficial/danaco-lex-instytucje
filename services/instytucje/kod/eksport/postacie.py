"""Karta instytucji w postaciach użytecznych w kancelarii.

Przepisywanie adresu z ekranu do pisma procesowego to miejsce, w którym
powstają błędy — a błąd w oznaczeniu organu bywa kosztowny. Stąd trzy postacie
wyjścia: blok adresowy gotowy do wklejenia, wizytówka do książki adresowej
i wykaz do arkusza.

Każdy wytwór niesie oznaczenie pochodzenia i datę stanu. Kto weźmie plik,
weźmie go razem z informacją, skąd pochodzi i na kiedy jest aktualny.
"""

import csv
import io

ZNAK = "© Danaco Holding Group · Danaco LEX · danaco-lex.pl"

POLA_WYKAZU = (
    "id", "nazwa", "rodzaj", "grupa", "ulica", "kod_pocztowy", "miejscowosc",
    "wojewodztwo", "powiat", "gmina", "telefon", "email", "www", "epuap",
    "edoreczenia", "nip", "regon", "teryt_siedziby", "zrodlo",
)

# Znaki rozpoczynające formułę arkusza. Komórka zaczynająca się od nich bywa
# w Excelu i LibreOffice wykonywana — adres „=cmd|..." albo „@SUM(...)" to
# wektor wstrzyknięcia formułą (CSV injection). Poprzedzamy taką komórkę
# apostrofem, żeby arkusz przyjął ją jako tekst.
ZNAKI_FORMULY = ("=", "+", "-", "@", "\t", "\r")


def _bez_formuly(wartosc):
    tekst = "" if wartosc is None else str(wartosc)
    if tekst[:1] in ZNAKI_FORMULY:
        return "'" + tekst
    return tekst


def blok_adresowy(karta):
    """Adresat pisma procesowego — nazwa urzędowa, adres, kanały doręczeń."""
    wiersze = [karta.get("nazwa") or ""]
    ulica = (karta.get("ulica") or "").strip()
    if ulica:
        wiersze.append(ulica)
    miejsce = " ".join(
        x for x in ((karta.get("kod_pocztowy") or "").strip(),
                    (karta.get("miejscowosc") or "").strip()) if x)
    if miejsce:
        wiersze.append(miejsce)
    for etykieta, pole in (("e-Doręczenia", "edoreczenia"), ("ePUAP", "epuap"),
                           ("e-mail", "email"), ("tel.", "telefon")):
        wartosc = (karta.get(pole) or "").strip()
        if wartosc:
            wiersze.append("%s: %s" % (etykieta, wartosc))
    rachunki = (karta.get("rachunki") or "").strip()
    if rachunki:
        wiersze.append("rachunek: %s" % rachunki.split("\n")[0])
    return "\n".join(wiersze)


def wizytowka(karta, stan_na=""):
    """vCard 4.0 — do wciągnięcia w książkę adresową.

    Instytucja jest organizacją, nie osobą, więc `N` zostaje puste, a nazwa
    idzie w `ORG` i `FN`. Czytniki, które wymagają `N`, przyjmą pustą wartość.
    """
    def uciec(wartosc):
        return (str(wartosc or "").replace("\\", "\\\\").replace(",", "\\,")
                .replace(";", "\\;").replace("\n", "\\n"))

    adres = ";;%s;%s;;%s;Polska" % (
        uciec(karta.get("ulica")), uciec(karta.get("miejscowosc")),
        uciec(karta.get("kod_pocztowy")))
    wiersze = [
        "BEGIN:VCARD", "VERSION:4.0",
        "KIND:org",
        "FN:%s" % uciec(karta.get("nazwa")),
        "ORG:%s" % uciec(karta.get("nazwa")),
        "ADR;TYPE=work:%s" % adres,
    ]
    for pole, znacznik in (("telefon", "TEL;TYPE=work,voice:"),
                           ("email", "EMAIL;TYPE=work:"),
                           ("www", "URL:")):
        wartosc = (karta.get(pole) or "").strip()
        if wartosc:
            wiersze.append(znacznik + uciec(wartosc.split(";")[0].split(",")[0].strip()))
    if karta.get("rodzaj"):
        wiersze.append("CATEGORIES:%s" % uciec(karta["rodzaj"]))
    uwaga = ZNAK + ((" · stan na " + stan_na) if stan_na else "")
    wiersze.append("NOTE:%s" % uciec(uwaga))
    wiersze.append("END:VCARD")
    return "\r\n".join(wiersze) + "\r\n"


def wykaz_csv(karty, kolumny=None, stan_na=""):
    """Wykaz do arkusza, zgodny z RFC 4180.

    Kodowanie UTF-8 ze znacznikiem BOM, bo bez niego arkusze kalkulacyjne
    w systemie Windows psują polskie znaki. Cytowanie wedle RFC 4180 obsługuje
    to, co siedzi w danych: znak końca wiersza w polu, średnik w wykazie
    adresów poczty, przecinek w nazwie — wcześniej rozsypywało to każdy eksport.
    """
    kolumny = tuple(kolumny or POLA_WYKAZU)
    bufor = io.StringIO()
    pisarz = csv.writer(bufor, dialect="excel", lineterminator="\r\n",
                        quoting=csv.QUOTE_MINIMAL)
    # Znak wydawcy w nagłówku, nie w ostatnim wierszu (pkt 50): dołączony do
    # danych mieszał się z rekordami przy sortowaniu arkusza. Wiersz zaczyna się
    # od „#", więc nie udaje rekordu.
    naglowek = ZNAK + ((" · stan na " + stan_na) if stan_na else "")
    pisarz.writerow(["# " + naglowek] + [""] * (len(kolumny) - 1))
    pisarz.writerow(kolumny)
    for karta in karty:
        pisarz.writerow([_bez_formuly(karta.get(k, "")) for k in kolumny])
    return "\ufeff" + bufor.getvalue()
