"""Zamiana ujednoliconych tabel na rekordy zbioru.

Każde źródło ma własny opis w pliku `opisy.json`: od którego wiersza zaczynają
się dane i w której kolumnie leży który człon. Rejestry z PDF mają pozycję
rozpisaną na wiele wierszy fizycznych, więc łączymy je w jeden rekord, dopóki
pierwsza kolumna nie poda nowego numeru porządkowego.

Pole, którego wzorzec nie rozpoznał, zostaje puste: rejestry nie mają wspólnego
układu i uzupełnianie luk domysłem zepsułoby cały zbiór.
"""

import json
import os
import re
import sys

KATALOG = os.path.dirname(os.path.abspath(__file__))
from kod.zasilanie.przetwarzanie.kontrola import sprawdz
from kod.zasilanie.przetwarzanie.wyluskaj import (  # noqa: E402
    oczysc, wyjmij_adres, wyjmij_email, wyjmij_telefon, wyjmij_www,
)

TABELE = os.path.join(KATALOG, "tabele")
# Nazwy rodzajów w zbiorze wynikowym. Wewnątrz przetwarzania rodzaj jest
# kluczem maszynowym, ale do bazy wchodzi nazwą gałęzi katalogu — tak samo
# brzmią gałęzie organów pomocy społecznej, które w katalogu już są.
NAZWY_RODZAJOW = {
    "dom_pomocy_spolecznej": "Domy pomocy społecznej",
    "placowka_opiekunczo_wychowawcza": "Placówki opiekuńczo-wychowawcze",
    "srodowiskowy_dom_samopomocy": "Środowiskowe domy samopomocy",
    "osrodek_adopcyjny": "Ośrodki adopcyjne",
    "osrodek_interwencji_kryzysowej": "Ośrodki interwencji kryzysowej",
}
GRUPA = "Administracja"
NUMER = re.compile(r"^\s*(\d{1,3})[.)]?\s*$")
PODZIAL_KOLUMNY = re.compile(r"\s{2,}")
# Ustawowe typy domów i placówek stoją w sąsiedniej kolumnie rejestru i po
# sklejeniu kolumn wpadają do nazwy. Nazwa kończy się tam, gdzie zaczyna typ.
TYP_PLACOWKI = re.compile(
    r"\b(?:dla os[óo]b|dla dzieci|dla doros[łl]ych|typ |przewlekle|w podesz[łl]ym wieku)",
    re.I,
)
PROWADZACY = re.compile(
    r"\b((?:Powiat|Miasto na prawach powiatu|Miasto i Gmina|Miasto|Gmina|Województwo)"
    r"\s+[A-ZŁŚŻŹĆÓĄĘŃ][\wąćęłńóśźż-]+(?:\s+[A-ZŁŚŻŹĆÓĄĘŃ][\wąćęłńóśźż-]+)?)"
)


def wczytaj_tabele(nazwa):
    with open(os.path.join(TABELE, nazwa + ".json"), encoding="utf-8") as plik:
        return json.load(plik)


def lewa_czesc(blok, wzorzec=None):
    """Zostawia lewy człon każdej linii komórki.

    Rynny potrafią zlepić dwie kolumny w jedną. Treść kolumny właściwej stoi
    wtedy po lewej, sąsiedniej po prawej, a rozdziela je co najmniej
    dwuznakowa przerwa.
    """
    linie = [PODZIAL_KOLUMNY.split(l.strip())[0] for l in blok.splitlines()]
    return "\n".join(l for l in linie if l.strip())


def zgrupuj(wiersze, kolumna_numeru=0, rozdzielacz="numer"):
    """Łączy wiersze fizyczne w rekordy.

    Rejestry składane w PDF ustawiają numer porządkowy w pionie pośrodku
    pozycji, więc numer nie wyznacza początku — początkiem jest wiersz pusty
    między pozycjami. Tryb `numer` zostaje dla źródeł, gdzie numer stoi w
    pierwszym wierszu pozycji.
    """
    rekordy = []
    biezacy = None
    for wiersz in wiersze:
        if wiersz and wiersz[0] == "---strona---":
            continue
        if wiersz and wiersz[0] == "---pusty---":
            if rozdzielacz == "pusty" and biezacy:
                rekordy.append(biezacy)
                biezacy = None
            continue
        if rozdzielacz == "pusty":
            biezacy = (biezacy or []) + [list(wiersz)]
            continue
        pierwsza = (wiersz[kolumna_numeru] if kolumna_numeru < len(wiersz) else "").strip()
        czy_start = bool(NUMER.match(pierwsza)) or bool(
            re.match(r"^\d{1,3}[.)]\s+\S", pierwsza)
        )
        if czy_start:
            if biezacy:
                rekordy.append(biezacy)
            biezacy = [list(wiersz)]
        elif biezacy is not None:
            biezacy.append(list(wiersz))
    if biezacy:
        rekordy.append(biezacy)
    return [sklej(r) for r in rekordy]


def zgrupuj_srodkiem(wiersze, kolumna_numeru=0):
    """Dzieli stronę na pozycje, biorąc numer porządkowy za środek pozycji.

    Skład rejestru ustawia numer w pionie pośrodku wiersza tabeli, a wierszy
    pustych między pozycjami bywa brak. Granicę między sąsiednimi pozycjami
    kładziemy więc w połowie odległości między ich numerami — to jedyne
    założenie, które trzyma się przy scalonych komórkach.
    """
    rekordy = []
    for strona in podziel_strony(wiersze):
        numery = [
            i for i, w in enumerate(strona)
            if kolumna_numeru < len(w) and re.match(r"^\d{1,3}[.)]?(\s|$)", w[kolumna_numeru].strip())
        ]
        if not numery:
            continue
        granice = [0]
        for poprzedni, nastepny in zip(numery, numery[1:], strict=False):
            granice.append((poprzedni + nastepny + 1) // 2)
        granice.append(len(strona))
        for poczatek, koniec in zip(granice, granice[1:], strict=False):
            kawalek = [w for w in strona[poczatek:koniec] if w and w[0] not in MARKERY]
            if kawalek:
                rekordy.append(sklej(kawalek))
    return rekordy


MARKERY = ("---pusty---", "---strona---", "---")


def podziel_strony(wiersze):
    strony = [[]]
    for wiersz in wiersze:
        if wiersz and wiersz[0] == "---strona---":
            strony.append([])
        else:
            strony[-1].append(wiersz)
    return [s for s in strony if s]


def zgrupuj_wzorcem(wiersze, wzorzec, zasieg=6):
    """Pozycja zaczyna się linią z nazwą placówki i obejmuje kilka linii po niej.

    Tak zbudowane są wykazy ogłaszane akapitami, bez tabeli: nazwa, pod nią
    adres, telefon i adres poczty.
    """
    linie = [" ".join(k for k in w if k).strip() for w in wiersze if w and w[0] not in MARKERY]
    rekordy = []
    for numer, linia in enumerate(linie):
        if re.search(wzorzec, linia, re.I):
            rekordy.append(["\n".join(linie[numer:numer + zasieg])])
    return rekordy


def sklej(wiersze):
    """Scala wiersze fizyczne rekordu w jeden wiersz o komórkach wielolinijkowych."""
    szerokosc = max(len(w) for w in wiersze)
    wynik = []
    for numer in range(szerokosc):
        czlony = [w[numer] for w in wiersze if numer < len(w) and w[numer].strip()]
        wynik.append("\n".join(czlony))
    return wynik


def nazwa_z_bloku(blok, wzorzec=None):
    """Nazwa to człon bloku przed pierwszą linią adresową albo numerem telefonu.

    W rejestrach nazwa, ulica i telefon stoją jedno pod drugim w tej samej
    komórce; pierwsza linia adresowa kończy nazwę.
    """
    # Skład rejestru bywa odwrotny: najpierw adres, potem nazwa. Linie
    # adresowe na początku bloku pomijamy, a zbieranie kończymy na pierwszej
    # linii adresowej po nazwie.
    czlony = []
    for linia in blok.splitlines():
        oczyszczona = oczysc(linia)
        if not oczyszczona:
            continue
        czy_adres = re.search(
            r"\d{2}-\d{3}|^ul\.|^al\.|^pl\.|^os\.|tel\.|fax|@", oczyszczona, re.I
        )
        if czy_adres:
            if czlony:
                break
            continue
        czlony.append(oczyszczona)
    if not czlony:
        # Rejestr w jednej linii: nazwa kończy się tam, gdzie zaczyna adres.
        pierwsza = oczysc(blok.splitlines()[0]) if blok.strip() else ""
        czlony = [re.split(r"\d{2}-\d{3}|\bul\.|\bal\.|\bpl\.|\bos\.|tel\.|fax|@",
                           pierwsza, maxsplit=1)[0]]
    nazwa = TYP_PLACOWKI.split(oczysc(" ".join(czlony)))[0].strip(" ,;-")
    if wzorzec:
        trafienie = re.search(wzorzec, nazwa, re.I)
        nazwa = oczysc(trafienie.group(0)) if trafienie else nazwa
    return nazwa


def z_wiersza(wiersz, opis):
    """Buduje rekord z wiersza tabeli wedle opisu kolumn."""
    def komorka(rola, lewa=False):
        numer = opis["kolumny"].get(rola)
        if numer is None or numer >= len(wiersz):
            return ""
        wartosc = wiersz[numer] or ""
        return lewa_czesc(wartosc) if lewa else wartosc

    if opis.get("wzorzec_bloku"):
        # Rynny wypadają na każdej stronie inaczej, więc numer kolumny nie jest
        # stały. Blok z nazwą rozpoznajemy po treści, nie po położeniu.
        blok = ""
        for wartosc in wiersz:
            if re.search(opis["wzorzec_bloku"], wartosc or "", re.I | re.S):
                blok = lewa_czesc(wartosc, opis["wzorzec_bloku"]) if opis.get("lewa") else wartosc
                break
    else:
        blok = komorka("blok", lewa=opis.get("lewa", False))
    if opis.get("nazwa_pierwsza_linia"):
        nazwa = oczysc(blok.splitlines()[0]) if blok.strip() else ""
    else:
        nazwa = oczysc(komorka("nazwa")) or nazwa_z_bloku(blok, opis.get("wzorzec_nazwy"))
    if not nazwa or len(nazwa) < 5:
        return None
    if opis.get("filtr_nazwy") and not re.search(opis["filtr_nazwy"], nazwa, re.I):
        return None
    zrodlo_adresu = "\n".join(filter(None, [blok, komorka("adres")]))
    if opis.get("adres_caly_wiersz"):
        # Część rejestrów scala komórki, przez co numery kolumn przesuwają się
        # z wiersza na wiersz. Adresu szukamy wtedy w całym wierszu.
        zrodlo_adresu = "\n".join(w for w in wiersz if w)
    ulica, kod, miejscowosc = wyjmij_adres(zrodlo_adresu)
    kod = kod or oczysc(komorka("kod"))
    nadrzedna = oczysc(komorka("nadrzedna"))
    if not nadrzedna and opis.get("nadrzedna_z_bloku"):
        trafienie = PROWADZACY.search(komorka("nadrzedna_zrodlo") or blok)
        nadrzedna = oczysc(trafienie.group(1)) if trafienie else ""
    return {
        "nazwa": nazwa,
        "ulica": ulica or oczysc(komorka("ulica")),
        "kod_pocztowy": kod,
        "miejscowosc": miejscowosc or oczysc(komorka("miejscowosc")),
        "powiat": oczysc(komorka("powiat")),
        "telefon": wyjmij_telefon(komorka("telefon") or zrodlo_adresu),
        "email": wyjmij_email("\n".join([komorka("email"), zrodlo_adresu])),
        "www": wyjmij_www("\n".join([komorka("www"), zrodlo_adresu])),
        "jednostka_nadrzedna": nadrzedna,
        "obszar": oczysc(komorka("obszar")),
    }


def przetworz(opis):
    wiersze = wczytaj_tabele(opis["plik"])[opis.get("od", 0):]
    if opis.get("rozdzielacz") == "wzorzec":
        wiersze = zgrupuj_wzorcem(wiersze, opis["wzorzec_bloku"], opis.get("zasieg", 6))
    elif opis.get("rozdzielacz") == "srodek":
        wiersze = zgrupuj_srodkiem(wiersze, opis.get("kolumna_numeru", 0))
    elif opis.get("grupuj"):
        wiersze = zgrupuj(
            wiersze, opis.get("kolumna_numeru", 0), opis.get("rozdzielacz", "numer")
        )
    rekordy = []
    for wiersz in wiersze:
        rekord = z_wiersza(wiersz, opis)
        if rekord:
            rekordy.append(rekord)
    for rekord in rekordy:
        rekord["rodzaj"] = opis["rodzaj"]
        rekord["wojewodztwo"] = opis["wojewodztwo"]
        rekord["zrodlo"] = opis["zrodlo"]
        for pole in ("gmina", "epuap", "edoreczenia", "nip", "regon", "teryt_siedziby"):
            rekord.setdefault(pole, "")
    return rekordy


def main():
    with open(os.path.join(KATALOG, "opisy.json"), encoding="utf-8") as plik:
        opisy = json.load(plik)
    wszystkie = []
    for opis in opisy:
        if not os.path.exists(os.path.join(TABELE, opis["plik"] + ".json")):
            print("brak tabeli:", opis["plik"])
            continue
        rekordy = przetworz(opis)
        czyste = [r for r in (sprawdz(dict(r)) for r in rekordy) if r]
        print("%-45s odczytano %4d, przeszło bramkę %4d" % (
            opis["plik"], len(rekordy), len(czyste)))
        wszystkie.extend(czyste)
    # Ten sam ośrodek bywa w dwóch rejestrach jednego województwa (na przykład
    # ośrodek interwencji kryzysowej i w rejestrze poradnictwa, i w wykazie
    # ośrodków wsparcia). Tożsamość liczymy z rodzaju, nazwy i miejscowości.
    widziane = {}
    for rekord in wszystkie:
        klucz = "%s|%s|%s|%s" % (
            rekord["rodzaj"], rekord["wojewodztwo"],
            oczysc(rekord["nazwa"]).lower(), oczysc(rekord["miejscowosc"]).lower(),
        )
        poprzedni = widziane.get(klucz)
        if poprzedni is None:
            widziane[klucz] = rekord
        else:
            for pole, wartosc in rekord.items():
                if wartosc and not poprzedni.get(pole):
                    poprzedni[pole] = wartosc
    cel = os.path.join(KATALOG, "pomoc_spoleczna.jsonl")
    with open(cel, "w", encoding="utf-8") as plik:
        for rekord in widziane.values():
            rekord["rodzaj"] = NAZWY_RODZAJOW[rekord["rodzaj"]]
            rekord["grupa"] = GRUPA
            plik.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    print("razem", len(wszystkie), "rekordów, po scaleniu powtórzeń", len(widziane))
    print("->", cel)


if __name__ == "__main__":
    main()
