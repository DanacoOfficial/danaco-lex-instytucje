"""Formaty kanoniczne pól źródła prawdy i warta pilnująca ich (pkt 101).

Jeden format zapisu dla każdego pola — warunek wymuszonego wzoru wpisu w
wyszukiwarce (pkt 39). Wzory kanoniczne (K4):

* telefon — `+48 22 270 70 69` (stacjonarny) albo `+48 660 558 097` (komórkowy),
  numer wewnętrzny jako ` wew. <n>`, kilka wartości rozdzielonych `; `;
* NIP — 10 cyfr; REGON — 9 albo 14 cyfr; TERYT — 7 cyfr (z zerem na początku).

Warta w bramce (część 1) woła `warta_formatow(baza)` i zgłasza pola niezgodne
z wzorem — bez ich kasowania (naprawia część 5 ze źródeł, pkt 101).
"""

import re

ROZDZIELNIK = "; "

_STACJONARNY = r"\+48 \d{2} \d{3} \d{2} \d{2}"
_KOMORKOWY = r"\+48 \d{3} \d{3} \d{3}"
_WEWNETRZNY = r"(?: wew\. \d+)?"
RE_TELEFON = re.compile(r"^(?:%s|%s)%s$" % (_STACJONARNY, _KOMORKOWY, _WEWNETRZNY))
RE_NIP = re.compile(r"^\d{10}$")
RE_REGON = re.compile(r"^\d{9}$|^\d{14}$")
RE_TERYT = re.compile(r"^\d{7}$")
# E-mail — pole filtru wyszukiwarki (pkt 39). Jedna forma: część lokalna i domena
# ze znaków ASCII dozwolonych w adresie, domena z kropką i końcówką ≥ 2 liter;
# kilka adresów rozdziela `; `. Adresy z polską literą, obciętą końcówką albo
# przedrostkiem „mailto:" są niekanoniczne (dane do poprawy w części 5, nie kasować).
RE_EMAIL = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def _wartosci(pole):
    """Rozbija pole wielowartościowe po kanonicznym rozdzielniku."""
    tekst = (pole or "").strip()
    if not tekst:
        return []
    return [w.strip() for w in tekst.split(";") if w.strip()]


def czy_kanoniczny_telefon(pole):
    """Czy pole telefonu (jedna lub kilka wartości) jest w postaci kanonicznej."""
    wartosci = _wartosci(pole)
    return bool(wartosci) and all(RE_TELEFON.match(w) for w in wartosci)


def czy_kanoniczny_nip(pole):
    return bool(pole) and bool(RE_NIP.match(pole.strip()))


def czy_kanoniczny_regon(pole):
    return bool(pole) and bool(RE_REGON.match(pole.strip()))


def czy_kanoniczny_teryt(pole):
    return bool(pole) and bool(RE_TERYT.match(pole.strip()))


def czy_kanoniczny_email(pole):
    """Czy pole e-mail (jedna lub kilka wartości po `; `) jest w postaci kanonicznej."""
    wartosci = _wartosci(pole)
    return bool(wartosci) and all(RE_EMAIL.match(w) for w in wartosci)


def kanoniczny_telefon(wartosc):
    """Sprowadza telefon do postaci kanonicznej z rozdzielnikiem `; ` (pkt 101).

    Rozbiór numerów bierzemy z modułu korekt (jedno miejsce prawdy o kształcie
    numeru), a rozdzielnik ujednolicamy do średnika — wzór wyszukiwarki i zapis
    w bazie muszą mówić tym samym.
    """
    from kod.korekty.pola_tekstowe import kanoniczny_telefon as _kanoniczny  # noqa: PLC0415
    wynik = _kanoniczny(wartosc)
    if not wynik:
        return ""
    return ROZDZIELNIK.join(czlon.strip() for czlon in wynik.split(",") if czlon.strip())


# Pola o formacie kanonicznym i sprawdzian każdego z nich (pkt 101). Warta bada
# je we wszystkich tabelach źródła, w których dana kolumna występuje — także w
# rejestrach zawodów (adwokaci, notariusze_izby, notariusze_kin, komornicy_dodatkowe,
# zus_placowki). Nazwy w liczbie mnogiej (`telefony`, `emaile`) niesie warstwa rejestrów.
SPRAWDZIANY_POL = {
    "telefon": czy_kanoniczny_telefon,
    "telefony": czy_kanoniczny_telefon,
    "faks": czy_kanoniczny_telefon,
    "email": czy_kanoniczny_email,
    "emaile": czy_kanoniczny_email,
    "nip": czy_kanoniczny_nip,
    "regon": czy_kanoniczny_regon,
}
# Kolumny TERYT sprawdzane tam, gdzie zapis jest 7-cyfrowym kodem (nie skrótem obszaru).
SPRAWDZIANY_TERYT = {
    "teryt_siedziby": czy_kanoniczny_teryt,
    "teryt_jednostki": czy_kanoniczny_teryt,
}


def _kolumny(baza, tabela):
    return {w[1] for w in baza.execute("PRAGMA table_info('%s')" % tabela)}


def _identyfikator(kolumny):
    """Kolumna identyfikatora wiersza do przykładów (dla tabel bez `id` — brak)."""
    return "id" if "id" in kolumny else None


def _sprawdzian_kolumny(nazwa):
    """Dobiera sprawdzian formatu do kolumny po jej nazwie albo zwraca `None`.

    Pola surowego zapisu ze źródła (`*_zrodlowy`) i dopiski numeru (`*_dopisek`, pkt 101)
    nie są numerami — warta ich nie bada. Warianty rejestrów (`telefon_jawny`, `telefon_centrum_obslugi`,
    `faks_z_komentarza_html`) rozpoznajemy po przedrostku nazwy.
    """
    if nazwa.endswith(("_zrodlowy", "_dopisek")):
        return None
    if nazwa in SPRAWDZIANY_POL:
        return SPRAWDZIANY_POL[nazwa]
    if nazwa.startswith(("telefon", "faks")):
        return czy_kanoniczny_telefon
    if nazwa.startswith("email"):
        return czy_kanoniczny_email
    return None


def sprawdziany_tabeli(baza, tabela):
    """Kolumny tabeli o formacie kanonicznym i sprawdzian każdej z nich (pkt 101)."""
    kolumny = _kolumny(baza, tabela)
    sprawdziany = {}
    for kol in kolumny:
        sprawdzian = _sprawdzian_kolumny(kol)
        if sprawdzian is not None:
            sprawdziany[kol] = sprawdzian
    if tabela == "karty":
        sprawdziany.update({k: v for k, v in SPRAWDZIANY_TERYT.items() if k in kolumny})
    return sprawdziany


def warta_formatow(baza, sufit_przykladow=40):
    """Zgłasza pola niezgodne z formatem kanonicznym we wszystkich tabelach (pkt 101).

    Przechodzi każdą tabelę źródła i bada w niej kolumny telefonu, faksu, e-maila,
    NIP-u, REGON-u (oraz TERYT-u w tabeli kart) — w tym rejestry zawodów, gdzie pola
    kontaktowe noszą nazwy `telefony`/`emaile` albo warianty z przedrostkiem. Pola
    puste pomija. Zwraca liczbę niezgodnych na `tabela.pole` i przykłady. Warta
    zgłasza zarzut, nie kasuje wartości (WYMAGANIA-STALE.md 1.1).
    """
    istniejace = [
        n for (n,) in baza.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    ]
    liczby: dict = {}
    przyklady: list = []
    for tabela in sorted(istniejace):
        ident_kol = _identyfikator(_kolumny(baza, tabela))
        sprawdziany = sprawdziany_tabeli(baza, tabela)
        for pole in sorted(sprawdziany):
            sprawdzian = sprawdziany[pole]
            wybor = "%s, %s" % (ident_kol, pole) if ident_kol else "NULL, %s" % pole
            for ident, wartosc in baza.execute(
                'SELECT %s FROM "%s" WHERE IFNULL(%s,\'\') <> \'\'' % (wybor, tabela, pole)
            ):
                if sprawdzian(wartosc):
                    continue
                klucz = "%s.%s" % (tabela, pole)
                liczby[klucz] = liczby.get(klucz, 0) + 1
                if len(przyklady) < sufit_przykladow:
                    przyklady.append({"tabela": tabela, "id": ident, "pole": pole, "wartosc": wartosc})
    return {"niezgodne": liczby, "razem": sum(liczby.values()), "przyklady": przyklady}
