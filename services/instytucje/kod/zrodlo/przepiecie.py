"""Przepięcie wiersza warstwy zastanej między kartami (pkt 10, 90, 96).

Związek karty z wierszem 8772 (`urzedy`, `jednostki`, `izby_komornicze`) ma
w źródle prawdy dwie postaci: pola karty `tabela_zastana`/`id_zastany` i blok
`zastana` w wierszu instytucji, z którego budowa składa płaską tabelę i ujednolica
ją z kartą. Zmiana samych pól karty rozspaja te postaci: blok zostaje przy dawnej
karcie, więc budowa wpisuje dane karty do cudzego wiersza (urząd gminy w innym
powiecie dostaje obcy NIP i telefon). Przepięcie zmienia więc pola i blok razem:

* blok opuszcza kartę, której związek się zmienia;
* karta dostaje blok wiersza, na który teraz wskazuje — odpięty od innej karty
  z tego samego zestawu albo wzięty z `zastana_bez_karty` wraz z dziećmi i osobami;
* blok, którego nikt nie przejął, trafia do `zastana_bez_karty` — nic nie przepada (1.1).

Przepięcie wykonuje się w całości albo wcale: wskazanie wiersza nieistniejącego,
związanego z kartą spoza zestawu albo wskazanego dwa razy odrzuca wszystkie pozycje
przepięcia z powodem, a źródło zostaje nietknięte.
"""

from kod.zrodlo.uklad import (
    ZASTANA_DZIECI, ZASTANA_KLUCZ, ZASTANA_KORZENIE, ZASTANA_OSOBY, ZASTANA_OSOBY_KLUCZ,
    ZASTANA_OSOBY_TABELA,
)

POLA_WIAZANIA = ("tabela_zastana", "id_zastany")


def _tekst(wartosc):
    return "" if wartosc is None else str(wartosc)


def _klucz_bloku(blok):
    return (blok["tabela"], _tekst(blok["wiersz"].get(ZASTANA_KLUCZ)))


def _linie_bloku(blok):
    """Blok spłaszczony do linii `zastana_bez_karty` (korzeń, dzieci, osoby)."""
    linie = [{"tabela": blok["tabela"], "wiersz": blok["wiersz"]}]
    for child, _ in ZASTANA_DZIECI.get(blok["tabela"], ()):
        linie += [{"tabela": child, "wiersz": w} for w in blok.get(child, [])]
    linie += [{"tabela": ZASTANA_OSOBY, "wiersz": w} for w in blok.get(ZASTANA_OSOBY, [])]
    return linie


def _blok_z_linii(linie, tabela, ident):
    """Wyjmuje z `linie` korzeń (tabela, ident) z dziećmi i osobami; zwraca (blok, reszta)."""
    korzen = None
    dzieci: dict[str, list] = {child: [] for child, _ in ZASTANA_DZIECI.get(tabela, ())}
    osoby = []
    klucze_dzieci = dict(ZASTANA_DZIECI.get(tabela, ()))
    reszta = []
    for linia in linie:
        t, w = linia["tabela"], linia["wiersz"]
        if t == tabela and _tekst(w.get(ZASTANA_KLUCZ)) == ident:
            korzen = w
        elif t in klucze_dzieci and _tekst(w.get(klucze_dzieci[t])) == ident:
            dzieci[t].append(w)
        elif (t == ZASTANA_OSOBY and w.get(ZASTANA_OSOBY_TABELA) == tabela
              and _tekst(w.get(ZASTANA_OSOBY_KLUCZ)) == ident):
            osoby.append(w)
        else:
            reszta.append(linia)
    blok = {"tabela": tabela, "wiersz": korzen, **dzieci, ZASTANA_OSOBY: osoby}
    return blok, reszta


def przepnij(zmiany, znajdz_karte, linie_bez_karty):
    """Wykonuje przepięcia z pozycji zestawu o polach `POLA_WIAZANIA` tabeli `karty`.

    ``znajdz_karte(klucz)`` zwraca (obiekt instytucji, ścieżka gałęzi) albo (None, None);
    ``linie_bez_karty`` — lista linii `zastana_bez_karty` (zmieniana w miejscu).
    Zwraca (naniesione, odrzucone, ścieżki dotknięte, czy dotknięto `zastana_bez_karty`).
    """
    wg_karty: dict = {}
    for zmiana in zmiany:
        wg_karty.setdefault(_tekst(zmiana.get("klucz")), []).append(zmiana)

    odrzucone, gotowe = [], {}
    for klucz, pozycje in wg_karty.items():
        obiekt, sciezka = znajdz_karte(klucz)
        if obiekt is None:
            odrzucone += [{**z, "powod": "nie znaleziono wiersza o tym kluczu"} for z in pozycje]
            continue
        karta = obiekt["karta"]
        rozne = [z for z in pozycje if _tekst(karta.get(z["pole"])) != _tekst(z.get("przed"))]
        if rozne:
            odrzucone += [{**z, "powod": "stan inny niz wartosc przed",
                           "stan": karta.get(z["pole"])} for z in pozycje]
            continue
        nowe = {p: _tekst(karta.get(p)) for p in POLA_WIAZANIA}
        nowe.update({z["pole"]: _tekst(z.get("po")) for z in pozycje})
        gotowe[klucz] = (obiekt, sciezka, pozycje, (nowe["tabela_zastana"], nowe["id_zastany"]))

    # Wykonalność całości: każdy wskazany wiersz musi być wolny — w bloku karty
    # z tego zestawu albo w `zastana_bez_karty` — i wskazany dokładnie raz.
    pula = {}
    for obiekt, _, _, _ in gotowe.values():
        if obiekt.get("zastana"):
            pula[_klucz_bloku(obiekt["zastana"])] = obiekt["zastana"]
    wolne = {(linia["tabela"], _tekst(linia["wiersz"].get(ZASTANA_KLUCZ)))
             for linia in linie_bez_karty if linia["tabela"] in ZASTANA_KORZENIE}
    cele = [cel for *_, cel in gotowe.values() if cel[1]]
    bledy = [cel for cel in cele if cel[0] not in ZASTANA_KORZENIE
             or (cel not in pula and cel not in wolne)]
    if bledy or len(cele) != len(set(cele)):
        powod = ("przepięcie warstwy zastanej niewykonalne — wiersz nieistniejący, związany"
                 " z kartą spoza zestawu albo wskazany dwa razy: %s"
                 % ", ".join("%s/%s" % c for c in (bledy or cele)))
        for _, _, pozycje, _ in gotowe.values():
            odrzucone += [{**z, "powod": powod} for z in pozycje]
        return [], odrzucone, set(), False

    naniesione, dotkniete, bez_karty_dotkniete = [], set(), False
    for obiekt, sciezka, pozycje, _ in gotowe.values():
        obiekt.pop("zastana", None)
        for z in pozycje:
            obiekt["karta"][z["pole"]] = z.get("po")
        naniesione += pozycje
        dotkniete.add(sciezka)
    for obiekt, _, _, cel in gotowe.values():
        if not cel[1]:
            continue
        if cel in pula:
            obiekt["zastana"] = pula.pop(cel)
        else:
            blok, reszta = _blok_z_linii(linie_bez_karty, *cel)
            linie_bez_karty[:] = reszta
            obiekt["zastana"] = blok
            bez_karty_dotkniete = True
    for blok in pula.values():
        linie_bez_karty.extend(_linie_bloku(blok))
        bez_karty_dotkniete = True
    return naniesione, odrzucone, dotkniete, bez_karty_dotkniete
