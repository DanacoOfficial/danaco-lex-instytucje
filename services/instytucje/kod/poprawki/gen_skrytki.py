"""Generator zestawu zmian dla pkt 87 — skrytki ePUAP i adresy e-Doręczeń.

Reguła pól wielokrotnych w biegu kwartalnym nie pozwala usunąć wartości
(`kod/zrodla_otwarte/pola_wielokrotne.py`), a dla skrytek nie ma pojęcia
podobieństwa — wartość ze źródła zawsze dopisuje się obok. Skutek w bazie
zastanej: w jednej komórce stoi skrytka właściwa i skrytka cudzego podmiotu,
a cudza bywa pierwsza. Reguła wiąże bieg, nie etap budowy (Operator), więc
porządkowanie odbywa się tu, zestawem zmian przez przedsionek.

Źródło: Katalog Podmiotów Publicznych (dane.gov.pl, zbiór 3520, CC0) — kolumny
„Adresy elektroniczne (ESP)" i „Adres do e-doręczeń (ADE)". Dopasowanie kart
wyłącznie po NIP albo REGON, z pominięciem identyfikatorów wieloznacznych
(`kpp.indeksuj`) — dopasowanie po nazwie podstawiłoby dane imienniczki.

Rozstrzygnięcia:

* karta ma skrytkę obecną w rejestrze i obok wartość spoza niego — zostaje sama
  wartość potwierdzona rejestrem, w zapisie karty (nazwa skrytki z podmiotowej
  strony bywa dokładniejsza niż w rejestrze);
* pole puste, rejestr ma wartość — uzupełnienie;
* żadna nasza skrytka nie występuje w rejestrze — do wykazu, nie do zestawu:
  rejestr bywa niepełny, a usunięcie działającej skrytki byłoby zgadywaniem.

Pochodzenie wartości zapisuje wyłącznie wiersz zestawu (`zrodlo_domena`,
`dowod`); do pola pozycji wchodzi sam adres, bez dopisków (Operator).

Uruchomienie:
    python3 -m kod.poprawki.gen_skrytki <baza> <plik_kpp> <katalog_wyjscia>
"""

import hashlib
import sqlite3
import sys

from kod.poprawki.zestaw import Wykaz, Zestaw
from kod.zrodla_otwarte import kpp

POZYCJA = 87
ZRODLO = "dane.gov.pl"


def _suma(sciezka):
    skrot = hashlib.sha256()
    with open(sciezka, "rb") as plik:
        for kawalek in iter(lambda: plik.read(1 << 20), b""):
            skrot.update(kawalek)
    return skrot.hexdigest()


def wartosci(pole):
    """Wartości komórki wielokrotnej — rozdzielane średnikiem, bez pustych."""
    return [w.strip() for w in (pole or "").split(";") if w.strip()]


def skrzynka(adres):
    """Identyfikator skrzynki: człon po pierwszym ukośniku, bez nazwy skrytki.

    `/umrudasl/pisma` i `/umrudasl/SkrytkaESP` to ta sama skrzynka zapisana
    z inną nazwą skrytki — nie dwie różne wartości.
    """
    return adres.strip().strip("/").split("/")[0].lower()


def _indeks(plik_kpp):
    return kpp.indeksuj(kpp.wczytaj(plik_kpp))


def _rekord(idx, nip, regon):
    """Rekord KPP dla karty — REGON przed NIP (rozróżnia urząd od gminy)."""
    regon = (regon or "").strip()
    nip = (nip or "").strip()
    if regon and regon not in idx["regon_wiele"] and regon in idx["regon"]:
        return idx["regon"][regon]
    if nip and nip not in idx["nip_wiele"] and nip in idx["nip"]:
        return idx["nip"][nip]
    return None


def zbuduj(baza, plik_kpp, pola=("epuap", "edoreczenia")):
    """Zwraca (zestaw, wykaz, liczby) dla bazy i pobrania KPP.

    ``pola`` zawęża bieg do wybranych pól — zestaw naniesiony wcześniej nie
    jest liczony po raz drugi.
    """
    idx = _indeks(plik_kpp)
    suma = _suma(plik_kpp)
    zestaw = Zestaw(POZYCJA)
    wykaz = Wykaz(POZYCJA)
    liczby = {"dopasowane": 0, "obca_usunieta": 0, "uzupelnione": 0,
              "ade_uzupelnione": 0, "ade_poprawione": 0, "do_wykazu": 0}

    polaczenie = sqlite3.connect(baza)
    polaczenie.row_factory = sqlite3.Row
    pytanie = "SELECT id, nazwa, nip, regon, epuap, edoreczenia FROM karty"
    for karta in polaczenie.execute(pytanie):
        rekord = _rekord(idx, karta["nip"], karta["regon"])
        if rekord is None:
            continue
        liczby["dopasowane"] += 1
        dowod = (f"KPP {rekord['kpp_id']}, wiersz {rekord['wiersz_zrodla']} "
                 f"pobrania sha256 {suma[:16]}: ESP {rekord['epuap'] or '—'}, "
                 f"ADE {rekord['edoreczenia'] or '—'}")

        nasze = wartosci(karta["epuap"])
        rejestr = {skrzynka(w) for w in wartosci(rekord["epuap"])}
        if rejestr and "epuap" in pola:
            potwierdzone = [w for w in nasze if skrzynka(w) in rejestr]
            if potwierdzone and len(potwierdzone) < len(nasze):
                zestaw.dodaj("karty", karta["id"], "epuap", karta["epuap"],
                             "; ".join(potwierdzone), ZRODLO, dowod,
                             uwagi="zdjęte wartości spoza rejestru")
                liczby["obca_usunieta"] += 1
            elif not nasze:
                zestaw.dodaj("karty", karta["id"], "epuap", "",
                             rekord["epuap"], ZRODLO, dowod)
                liczby["uzupelnione"] += 1
            elif not potwierdzone:
                wykaz.dodaj("karty", karta["id"], "epuap", karta["epuap"],
                            f"skrytka w rejestrze: {rekord['epuap']}",
                            uwagi="żadna nasza skrytka nie występuje w rejestrze "
                                  "— rozstrzygnąć na stronie podmiotowej")
                liczby["do_wykazu"] += 1

        nasz_ade = (karta["edoreczenia"] or "").strip()
        if rekord["edoreczenia"] and "edoreczenia" in pola:
            if not nasz_ade:
                zestaw.dodaj("karty", karta["id"], "edoreczenia", "",
                             rekord["edoreczenia"], ZRODLO, dowod)
                liczby["ade_uzupelnione"] += 1
            elif nasz_ade.upper() != rekord["edoreczenia"].upper():
                # Adres do e-Doręczeń ma moc prawną, a bazę adresów prowadzi
                # minister — wartość spoza niej nie działa, więc rejestr
                # rozstrzyga wobec wartości bez udokumentowanego źródła.
                zestaw.dodaj("karty", karta["id"], "edoreczenia", nasz_ade,
                             rekord["edoreczenia"], ZRODLO, dowod,
                             uwagi="adres niezgodny z bazą adresów elektronicznych")
                liczby["ade_poprawione"] += 1

    polaczenie.close()
    return zestaw, wykaz, liczby


def main(argumenty):
    if len(argumenty) not in (3, 4):
        raise SystemExit(
            "użycie: gen_skrytki <baza> <plik_kpp> <katalog_wyjscia> [pole,pole]")
    baza, plik_kpp, wyjscie = argumenty[:3]
    pola = tuple(argumenty[3].split(",")) if len(argumenty) == 4 else ("epuap", "edoreczenia")
    zestaw, wykaz, liczby = zbuduj(baza, plik_kpp, pola)
    sciezka_zestawu = zestaw.zapisz(wyjscie)
    sciezka_wykazu = wykaz.zapisz(wyjscie)
    for nazwa, wartosc in liczby.items():
        print(f"{nazwa}: {wartosc}")
    print(f"zestaw: {sciezka_zestawu} ({len(zestaw.wiersze)} zmian)")
    print(f"wykaz:  {sciezka_wykazu} ({len(wykaz)} pozycji)")


if __name__ == "__main__":
    main(sys.argv[1:])
