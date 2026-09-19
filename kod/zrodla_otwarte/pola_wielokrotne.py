"""Reguła pól wielokrotnych w biegu (pkt 87, WYMAGANIA-STALE 3.5).

Kilka wartości w jednej komórce (e-maile, telefony, strony, skrytki). Reguła
Operatora z 19.09.2026:

- liczba wartości nigdy nie maleje;
- wartość ze strony instytucji, której jeszcze nie ma, **najpierw zastępuje**
  wartość dotąd przez stronę niepotwierdzoną (najbardziej podobną: ten sam człon
  przed @ albo ta sama domena; w braku podobieństwa — najdłużej niepotwierdzoną),
  a dopiero gdy takiej nie ma — jest dopisywana;
- wartość ze strony zgodna z istniejącą — potwierdza ją (zostaje);
- brak wartości na stronie — nie kasuje niczego.

Tablica rozstrzygająca (mamy → strona → wynik), przy wartościach niepotwierdzonych:

    a, b | a    -> a, b
    a, b | c    -> c, b
    a, b | a, c -> a, c
    a, b | c, d -> c, d
    a    | a, c -> a, c
    a, b | (nic)-> a, b

Reguła nie zależy od kolejności wartości na stronie: najpierw potwierdzamy te,
które w komórce już są (w dowolnej kolejności), a dopiero potem rozstrzygamy, co
zrobić z wartościami genuinie nowymi. Bez tego `[c, a]` usuwało `a` (bo `c` było
pierwsze i podobne), choć `a` na stronie jest — zarzut Z1 rundy 1.

Tożsamość wartości nie jest dosłownym ciągiem znaków, lecz jej postacią bazową:
adres strony rozpoznajemy po samym hoście (`http(s)://`, `www.`, ścieżka nie
zmieniają tożsamości), telefon po cyfrach numeru głównego (dopisek „wew." ani
objaśnienie w nawiasie nie tworzą nowego numeru), e-mail po pełnym adresie małą
literą. Dzięki temu ta sama wartość zapisana inaczej nie jest liczona jako
podmiana (zarzut Z5 rundy 1). Zastąpiona wartość trafia do wykazu jako „przed",
żeby weryfikacja ją widziała (pkt 85).
"""

import re

# Rdzeń numeru kończy się przed numerem wewnętrznym. „/" nie jest tu rozdzielaczem
# (bywa w środku numeru, np. „+43 463 / 50 40 40") — inaczej ten sam numer w innym
# zapisie wychodził jako różny (zarzut Z5).
_WEW = re.compile(r"(?i)\bwew\.?\b")


def _rozbij_email(wartosc):
    if "@" in wartosc:
        czlon, _, domena = wartosc.partition("@")
        return czlon.strip().lower(), domena.strip().lower()
    return wartosc.strip().lower(), ""


def _host_url(wartosc):
    reszta = wartosc.strip().lower()
    for przedrostek in ("https://", "http://"):
        if reszta.startswith(przedrostek):
            reszta = reszta[len(przedrostek):]
            break
    reszta = reszta.split("/", 1)[0]
    return reszta[4:] if reszta.startswith("www.") else reszta


def _rdzen_telefonu(wartosc):
    """Cyfry numeru głównego — bez numeru wewnętrznego (część po „wew.") i bez

    objaśnień. Dwa zapisy tego samego numeru („+48 22 1 wew. 5" i „+48 22 1")
    dają ten sam rdzeń, więc nie są liczone jako dwie różne wartości. Numer
    krajowy 48 (także 0048) i wiodące zero zapisu sprzed 2005 roku nie zmieniają
    tożsamości: „+48 31 880 32 35" i „318803235" to ten sam numer (zarzut R1).
    """
    glowna = _WEW.split(wartosc, 1)[0]
    cyfry = "".join(ch for ch in glowna if ch.isdigit())
    if len(cyfry) == 13 and cyfry.startswith("0048"):
        cyfry = cyfry[4:]
    elif len(cyfry) == 11 and cyfry.startswith("48"):
        cyfry = cyfry[2:]
    elif len(cyfry) == 10 and cyfry.startswith("0"):
        cyfry = cyfry[1:]
    return cyfry


def tozsamosc(rodzaj, wartosc):
    """Postać porównawcza wartości: dwie wartości o tej samej tożsamości to ta

    sama wartość (w innym zapisie), nie dwie różne. Pusty ciąg — brak tożsamości.
    """
    wartosc = (wartosc or "").strip()
    if not wartosc:
        return ""
    if rodzaj == "url":
        return _host_url(wartosc)
    if rodzaj == "telefon":
        return _rdzen_telefonu(wartosc)
    return wartosc.lower()


def _podobienstwo(rodzaj, a, b):
    """Ocena podobieństwa dwóch wartości tego samego pola: im wyżej, tym bardziej.

    2 — mocne podobieństwo (ten sam człon przed @ albo ta sama domena/host),
    0 — brak. Służy tylko do wyboru, którą niepotwierdzoną wartość zastąpić.
    """
    a, b = a.strip(), b.strip()
    if not a or not b:
        return 0
    if rodzaj == "email":
        ca, da = _rozbij_email(a)
        cb, db = _rozbij_email(b)
        if da and da == db:
            return 2
        if ca and ca == cb:
            return 2
        return 0
    if rodzaj == "url":
        ha, hb = _host_url(a), _host_url(b)
        return 2 if ha and ha == hb else 0
    if rodzaj == "telefon":
        # Numery o wspólnej centrali (te same pierwsze cyfry) są bliższe.
        ra, rb = _rdzen_telefonu(a), _rdzen_telefonu(b)
        wspolne = 0
        for x, y in zip(ra, rb, strict=False):
            if x != y:
                break
            wspolne += 1
        return 2 if wspolne >= 6 else 0
    return 0


def rozbij(ciag, sep=";"):
    """Rozkłada komórkę wielowartościową na listę wartości, bez pustych."""
    return [c.strip() for c in (ciag or "").split(sep) if c.strip()]


def scal(obecne, ze_strony, rodzaj="tekst"):
    """Nakłada wartości ze strony na obecne wedle reguły pkt 87.

    `obecne` — lista par (wartość, czy_potwierdzona). `ze_strony` — lista
    wartości z pobrania. Zwraca (nowe, zmiany), gdzie `nowe` to lista par
    (wartość, czy_potwierdzona) o długości nie mniejszej niż `obecne`, a
    `zmiany` to lista (przed, po): przed pusty przy dopisaniu, niepusty przy
    zastąpieniu wartości niepotwierdzonej.
    """
    wynik = [[w, bool(p)] for w, p in obecne]
    zmiany = []
    tozsamosci = {tozsamosc(rodzaj, w): i for i, (w, _) in enumerate(wynik)}

    # Wartości ze strony bez pustych i bez powtórzeń (po tożsamości), z zachowaniem
    # kolejności — żeby genuinie nowe wartości dopisywały się w kolejności strony.
    strona, widziane = [], set()
    for surowa in ze_strony:
        wartosc = (surowa or "").strip()
        toz = tozsamosc(rodzaj, wartosc)
        if not toz or toz in widziane:
            continue
        widziane.add(toz)
        strona.append((toz, wartosc))

    # Przejście 1 — potwierdzenie wartości już obecnych (niezależnie od kolejności).
    nowe = []
    for toz, wartosc in strona:
        if toz in tozsamosci:
            wynik[tozsamosci[toz]][1] = True
        else:
            nowe.append(wartosc)

    # Przejście 2 — wartości genuinie nowe: zastąp najbardziej podobną
    # niepotwierdzoną, a w braku takiej — dopisz.
    for wartosc in nowe:
        kandydat = _wybierz_do_zastapienia(wynik, wartosc, rodzaj)
        if kandydat is None:
            wynik.append([wartosc, True])
            zmiany.append(("", wartosc))
        else:
            zmiany.append((wynik[kandydat][0], wartosc))
            wynik[kandydat] = [wartosc, True]
    return [(w, p) for w, p in wynik], zmiany


def _wybierz_do_zastapienia(wynik, wartosc, rodzaj):
    """Indeks wartości niepotwierdzonej do zastąpienia albo None (dopisać).

    Najpierw najbardziej podobna; przy remisie i braku podobieństwa —
    najwcześniejsza (najdłużej niepotwierdzona).
    """
    najlepszy = None
    najlepsza_ocena = 0
    for indeks, (istniejaca, potwierdzona) in enumerate(wynik):
        if potwierdzona:
            continue
        ocena = _podobienstwo(rodzaj, istniejaca, wartosc)
        if najlepszy is None or ocena > najlepsza_ocena:
            najlepszy = indeks
            najlepsza_ocena = ocena
    return najlepszy


def scal_ciagi(obecny, ze_strony, rodzaj="tekst", potwierdzone=None, sep="; "):
    """Wygoda dla warstwy bazy: wejście i wyjście jako komórki tekstowe.

    `potwierdzone` — zbiór tożsamości (wg `tozsamosc`) wartości uznanych za
    potwierdzone przez inne źródło; brak zbioru znaczy „wszystkie obecne
    niepotwierdzone". Potwierdzenie niesie źródło prawdy (część 4, pkt 87/102),
    a bieg czyta je ze stanu „przed" (zarzut Z2 rundy 1).
    """
    potwierdzone = potwierdzone or set()
    obecne = [
        (w, tozsamosc(rodzaj, w) in potwierdzone)
        for w in rozbij(obecny, sep.strip())
    ]
    strona = ze_strony if isinstance(ze_strony, (list, tuple)) \
        else rozbij(ze_strony, sep.strip())
    nowe, zmiany = scal(obecne, strona, rodzaj)
    return sep.join(w for w, _ in nowe), zmiany
