"""Przybory wspólne modułów zasilających.

Każdy zbiór dokładany do bazy przechodzi tę samą drogę: sprawdzenie, czy karty
już nie ma, dopisanie jej wraz z przynależnością katalogową, związanie
z jednostką nadrzędną po nazwie. Gdyby każdy moduł robił to po swojemu,
rozjechałyby się reguły tożsamości — a to właśnie na nich stoi brak dubletów.
"""

import json


def wczytaj_jsonl(sciezka):
    """Czyta zbiór wiersz po wierszu, pomijając wiersze puste."""
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if wiersz:
                yield json.loads(wiersz)


def identyfikator(nip, regon):
    """Para identyfikatorów w postaci porównywalnej.

    REGON jednostki lokalnej ma czternaście cyfr i zaczyna się od
    dziewięciocyfrowego REGON-u podmiotu macierzystego, więc porównujemy
    pierwsze dziewięć.
    """
    nip = "".join(c for c in (nip or "") if c.isdigit())
    regon = "".join(c for c in (regon or "") if c.isdigit())[:9]
    return nip, regon


def juz_jest(baza, rekord, bez_znakow):
    """Czy karta o tej tożsamości jest już w bazie — zwraca jej numer albo None.

    Najpierw identyfikatory, bo są rozstrzygające. Dopiero potem nazwa wraz
    z miejscowością: w tej bazie dwie różne jednostki potrafią mieć zbliżoną
    nazwę pod jednym adresem, więc sama nazwa nie wystarcza do orzeczenia
    tożsamości — ale wystarcza do orzeczenia, że czegoś już nie dokładamy.
    """
    nip, _ = identyfikator(rekord.get("nip"), rekord.get("regon"))
    regon_pelny = "".join(c for c in (rekord.get("regon") or "") if c.isdigit())
    if nip:
        wiersz = baza.execute(
            "SELECT id FROM karty WHERE REPLACE(REPLACE(nip,'-',''),' ','') = ?", (nip,)
        ).fetchone()
        if wiersz:
            return wiersz[0]
    if regon_pelny:
        # REGON porównujemy w pełnym brzmieniu, nie po dziewięciu cyfrach.
        # Czternastocyfrowy REGON jednostki lokalnej zaczyna się od REGON-u
        # podmiotu macierzystego, więc porównanie po przedrostku uznawało
        # wszystkie szesnaście okręgowych izb architektów za izbę krajową
        # i nie dopisywało żadnej. Jednostka lokalna jest osobną kartą.
        wiersz = baza.execute(
            "SELECT id FROM karty WHERE REPLACE(regon,' ','') = ?", (regon_pelny,)
        ).fetchone()
        if wiersz:
            return wiersz[0]
    nazwa_norm = bez_znakow(rekord.get("nazwa") or "")
    miejscowosc_norm = bez_znakow(rekord.get("miejscowosc") or "")
    wiersz = baza.execute(
        "SELECT id FROM karty WHERE nazwa_norm = ? AND IFNULL(miejscowosc_norm,'') = ?",
        (nazwa_norm, miejscowosc_norm),
    ).fetchone()
    return wiersz[0] if wiersz else None


# Zbiory z rejestrów przychodzą w zapisie źródła, a baza ma jeden zapis własny:
# ulica bez przedrostka „ul." (22 412 z 22 423 kart), telefon w postaci
# międzynarodowej (21 898 kart). Gdyby nowe karty weszły w zapisie źródłowym,
# wykaz wyglądałby jak sklejony z dwóch baz — i tak samo zachowywałby się przy
# wyszukiwaniu po ulicy.
PRZEDROSTKI_ULICY = ("ul.", "ul ", "al.", "al ", "pl.", "os.", "ulica ")

# Podwojony przedrostek: skrót rodzaju drogi tuż przed jego rozwinięciem
# („pl. Plac Wolności", „al. Aleja Jana Pawła", „al. Aleje Jerozolimskie", „ul. Ulica").
# Skrót jest zbędny — rozwinięcie zostaje, żeby zapis zgadzał się z bazą (zarzut R2).
# „Aleje" (liczba mnoga, „al. Aleje Jerozolimskie") to osobny przypadek od „Aleja".
import re as _re  # noqa: E402

_PODWOJONY_PRZEDROSTEK = _re.compile(
    r"(?i)^(?:ul|al|pl|os)\.\s+(?=(?:ulica|aleja|aleje|plac|osiedle)\b)")


def ulica_bez_przedrostka(wartosc):
    tekst = (wartosc or "").strip()
    tekst = _PODWOJONY_PRZEDROSTEK.sub("", tekst).strip()
    # Przedrostek „ul." bywa w źródle podwojony („ul. ul. Kolejowa"), więc zdejmujemy
    # go tyle razy, ile stoi. „al." i „pl." zostają: to część nazwy własnej („Aleja
    # Solidarności", „Plac Krasińskich"), a nie oznaczenie rodzaju drogi jak „ul.".
    zmieniono = True
    while zmieniono:
        zmieniono = False
        for przedrostek in PRZEDROSTKI_ULICY:
            if przedrostek.startswith("ul") and tekst.lower().startswith(przedrostek):
                tekst = tekst[len(przedrostek):].strip()
                zmieniono = True
                break
    return tekst


def uporzadkuj(rekord, kanoniczny_telefon=None):
    """Sprowadza rekord ze zbioru zewnętrznego do zapisu przyjętego w bazie."""
    rekord = dict(rekord)
    rekord["ulica"] = ulica_bez_przedrostka(rekord.get("ulica"))
    if kanoniczny_telefon:
        for pole in ("telefon", "faks"):
            wartosc = (rekord.get(pole) or "").strip()
            if wartosc:
                rekord[pole] = kanoniczny_telefon(wartosc) or wartosc
    for pole, wartosc in list(rekord.items()):
        if isinstance(wartosc, str):
            rekord[pole] = " ".join(wartosc.split())
    return rekord


def zapewnij_galaz(baza, tree, grupa, podgrupa, rodzaj):
    """Dokłada gałąź katalogu, jeżeli jeszcze jej nie ma."""
    baza.execute(
        "INSERT OR IGNORE INTO katalog(tree, grupa, podgrupa, rodzaj, liczba)"
        " VALUES (?,?,?,?,0)", (tree, grupa, podgrupa or "", rodzaj),
    )


def przelicz_liczniki(baza):
    baza.execute(
        "UPDATE katalog SET liczba ="
        " (SELECT COUNT(*) FROM karty_katalog WHERE karty_katalog.tree = katalog.tree)"
    )


# ————— Dopisanie karty: jedna droga dla wszystkich modułów zasilających —————
#
# Karta wpisana do samej tabeli `karty` nie istnieje dla odbiorcy: nie ma jej
# w drzewie katalogowym, liczniki jej nie widzą, a wyszukiwarka jej nie znajdzie,
# bo czyta `slowa` i `slowa_pelne`, nie samą tabelę kart. Każdy moduł, który
# robił to po swojemu, gubił któryś z tych kroków — stąd jedna funkcja.

POLA_KARTY = (
    "tree", "nazwa", "nazwa_glowna", "rodzaj", "grupa", "podgrupa", "ulica",
    "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat", "gmina", "telefon",
    "faks", "email", "www", "epuap", "edoreczenia", "nip", "regon",
    "teryt_siedziby", "teryt_jednostki", "rachunki", "uwagi", "zrodla", "tekst",
)


def dopisz_karte(baza, rekord, tree, bez_znakow, dodatkowe_galezie=()):
    """Dopisuje kartę wraz z przynależnością katalogową; zwraca jej numer.

    Gdy karta o tej tożsamości już jest, nie powstaje druga — zwracany jest
    numer istniejącej, a brakujące przynależności katalogowe zostają dopisane.
    """
    istniejaca = juz_jest(baza, rekord, bez_znakow)
    if istniejaca is not None:
        _przypisz_galezie(baza, istniejaca, tree, dodatkowe_galezie, glowna=False)
        return istniejaca, False

    wartosci = {pole: (rekord.get(pole) or "") for pole in POLA_KARTY}
    wartosci["tree"] = tree
    wartosci["nazwa_norm"] = bez_znakow(rekord.get("nazwa") or "")
    wartosci["miejscowosc_norm"] = bez_znakow(rekord.get("miejscowosc") or "")
    kolumny = [k for k in wartosci if k in _kolumny_kart(baza)]
    baza.execute(
        "INSERT INTO karty (%s) VALUES (%s)"
        % (", ".join(kolumny), ", ".join("?" * len(kolumny))),
        [wartosci[k] for k in kolumny],
    )
    numer = baza.execute("SELECT last_insert_rowid()").fetchone()[0]
    _przypisz_galezie(baza, numer, tree, dodatkowe_galezie, glowna=True)
    return numer, True


# Połączenie SQLite nie przyjmuje własnych pól, więc wykaz kolumn trzymamy
# obok, w słowniku kluczowanym samym połączeniem.
_KOLUMNY_KART = {}


def _kolumny_kart(baza):
    klucz_polaczenia = id(baza)
    if klucz_polaczenia not in _KOLUMNY_KART:
        _KOLUMNY_KART[klucz_polaczenia] = {
            w[1] for w in baza.execute("PRAGMA table_info(karty)")}
    return _KOLUMNY_KART[klucz_polaczenia]


def _przypisz_galezie(baza, numer, tree, dodatkowe, glowna):
    if tree:
        baza.execute(
            "INSERT OR IGNORE INTO karty_katalog(karta_id, tree, glowna) VALUES (?,?,?)",
            (numer, tree, 1 if glowna else 0),
        )
    for galaz in dodatkowe or ():
        baza.execute(
            "INSERT OR IGNORE INTO karty_katalog(karta_id, tree, glowna) VALUES (?,?,0)",
            (numer, galaz),
        )


def zaindeksuj(baza):
    """Przebudowuje indeks słowny i pełnotekstowy nad całą bazą.

    Wołane raz, po wczytaniu wszystkich zbiorów — indeks buduje się w trzy
    sekundy, więc przeliczenie całości jest tańsze i pewniejsze niż dopisywanie
    wpisów po jednej karcie.
    """
    import os
    import sys

    sys.path.insert(0, os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scalanie"))
    sys.path.insert(0, os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))
    import scal_bazy

    baza.execute("DELETE FROM slowa")
    baza.execute("DELETE FROM slowa_pelne")
    baza.execute("INSERT INTO karty_szukaj(karty_szukaj) VALUES ('delete-all')")
    return scal_bazy.zindeksuj(baza)
