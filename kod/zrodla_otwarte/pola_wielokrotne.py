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

Zastąpiona wartość trafia do wykazu jako „przed", żeby weryfikacja ją widziała
(pkt 85). Reguła nie wie nic o bazie ani o pobraniu — operuje na wartościach,
więc jest w całości sprawdzalna testem.
"""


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
    znane = {w.strip().lower() for w, _ in wynik}
    for surowa in ze_strony:
        wartosc = (surowa or "").strip()
        if not wartosc:
            continue
        klucz = wartosc.lower()
        if klucz in znane:
            for pozycja in wynik:
                if pozycja[0].strip().lower() == klucz:
                    pozycja[1] = True
                    break
            continue
        kandydat = _wybierz_do_zastapienia(wynik, wartosc, rodzaj)
        if kandydat is None:
            wynik.append([wartosc, True])
            zmiany.append(("", wartosc))
        else:
            zmiany.append((wynik[kandydat][0], wartosc))
            wynik[kandydat] = [wartosc, True]
        znane.add(klucz)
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

    `potwierdzone` — zbiór wartości (małą literą) uznanych za potwierdzone przez
    inne źródło; brak zbioru znaczy „wszystkie obecne niepotwierdzone". Docelowo
    potwierdzenie niesie źródło prawdy (część 4, pkt 87/102).
    """
    potwierdzone = potwierdzone or set()
    obecne = [
        (w, w.strip().lower() in potwierdzone) for w in rozbij(obecny, sep.strip())
    ]
    strona = ze_strony if isinstance(ze_strony, (list, tuple)) else rozbij(ze_strony, sep.strip())
    nowe, zmiany = scal(obecne, strona, rodzaj)
    return sep.join(w for w, _ in nowe), zmiany
