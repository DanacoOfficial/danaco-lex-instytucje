"""Dopasowanie kart do Katalogu Podmiotów Publicznych (pkt 103, wchłania 28).

Kolejność dopasowania Operatora: **po NIP, po REGON, a w braku — po nazwie
i obszarze** (TERYT/gmina). Obejmuje wszystkie karty, także te bez `zrodlo_id`,
dziś poza zasięgiem biegu (18 008 kart, pkt 28). Karta bez dopasowania idzie do
źródła „strona instytucji" (pkt 103) — tu ją tylko odnotowujemy jako niedopasowaną.

Dopasowanie nie może podstawić danych obcego podmiotu pod kartę (WYMAGANIA-STALE
2.5, zarzuty Z3, Z4 rundy 1). Do wykazu konfliktów — nie do podmian — trafia:

- karta o identyfikatorze wieloznacznym (NIP/REGON wspólny kilku rekordom KPP,
  np. „Gmina X" i „Urząd Gminy X"): rekord jednostki samorządu podstawiony pod
  kartę urzędu daje cudzy REGON;
- karta dopasowana po NIP/REGON do rekordu z innego obszaru (inne województwo albo
  powiat): ten sam NIP nosi kilka gmin o tej samej nazwie;
- rekord KPP przypisany więcej niż jednej karcie.

Konflikty rozstrzyga człowiek w przedsionku (pkt 97); bieg ich nie zgaduje.
"""

import os
import sys

_TU = os.path.dirname(os.path.abspath(__file__))
_KOD = os.path.dirname(_TU)
for _p in (os.path.join(_KOD, "szukaj"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from normalizacja import bez_znakow  # noqa: E402


def _norm(tekst):
    return bez_znakow((tekst or "").strip().lower())


def _norm_powiat(tekst):
    """Powiat bez oznaczeń grodzkich („m. ", „m.st. ", „powiat ")."""
    t = _norm(tekst)
    for przedrostek in ("m st ", "m ", "powiat "):
        if t.startswith(przedrostek):
            t = t[len(przedrostek):]
    return t.strip()


def indeks_po_nazwie(rekordy_kpp):
    """nazwa_norm → lista rekordów KPP (rozstrzyganie po gminie w dopasowaniu)."""
    indeks = {}
    for rekord in rekordy_kpp:
        indeks.setdefault(_norm(rekord["nazwa"]), []).append(rekord)
    return indeks


def _obszar_zgodny(karta, rekord):
    """Czy karta i rekord opisują ten sam obszar (województwo i powiat).

    Sprawdzamy tylko wtedy, gdy obie wartości są podane. Województwo to słownik
    zamknięty — jego niezgodność jest pewnym sygnałem obcego podmiotu. Powiat
    porównujemy po zdjęciu oznaczeń grodzkich, żeby „m. Radom" i „Radom" nie
    uchodziły za różne.
    """
    kw, rw = _norm(karta.get("wojewodztwo")), _norm(rekord.get("wojewodztwo"))
    if kw and rw and kw != rw:
        return False
    kp, rp = _norm_powiat(karta.get("powiat")), _norm_powiat(rekord.get("powiat"))
    if kp and rp and kp != rp:
        return False
    return True


def _konflikt_jst_urzad(karta, rekord):
    """Rekord jednostki samorządu (gmina, powiat, województwo) podstawiony pod

    kartę urzędu (WYMAGANIA-STALE 2.5, zarzut Z3). Gmina i jej urząd dzielą NIP,
    ale mają odrębne REGON-y — identyfikator ma iść za podmiotem karty, więc taki
    rekord idzie do konfliktu, nie do podmiany.
    """
    typ = _norm(rekord.get("typ"))
    if "samorzad" not in typ:
        return False
    return _norm(karta.get("nazwa")).startswith("urzad")


def dopasuj_karte(karta, indeks, indeks_nazw=None):
    """Zwraca (rekord_kpp, metoda). Rekord None znaczy brak albo konflikt —

    wtedy `metoda` zaczyna się od „konflikt". `indeks` — z `kpp.indeksuj`.
    """
    nip = "".join(ch for ch in (karta.get("nip") or "") if ch.isdigit())
    regon = "".join(ch for ch in (karta.get("regon") or "") if ch.isdigit())
    nip_wiele = indeks.get("nip_wiele", set())
    regon_wiele = indeks.get("regon_wiele", set())

    if nip and nip in indeks["nip"]:
        if nip in nip_wiele:
            return None, "konflikt: NIP wspólny kilku rekordom KPP"
        rekord = indeks["nip"][nip]
        if _konflikt_jst_urzad(karta, rekord):
            return None, "konflikt: rekord jednostki samorządu pod kartą urzędu"
        if not _obszar_zgodny(karta, rekord):
            return None, "konflikt: dopasowanie po NIP z innego obszaru"
        return rekord, "nip"
    if regon and regon in indeks["regon"]:
        if regon in regon_wiele:
            return None, "konflikt: REGON wspólny kilku rekordom KPP"
        rekord = indeks["regon"][regon]
        if _konflikt_jst_urzad(karta, rekord):
            return None, "konflikt: rekord jednostki samorządu pod kartą urzędu"
        if not _obszar_zgodny(karta, rekord):
            return None, "konflikt: dopasowanie po REGON z innego obszaru"
        return rekord, "regon"

    if indeks_nazw is not None:
        nazwa = karta.get("nazwa_norm") or _norm(karta.get("nazwa"))
        kandydaci = indeks_nazw.get(nazwa, [])
        if len(kandydaci) == 1 and _obszar_zgodny(karta, kandydaci[0]):
            return kandydaci[0], "nazwa"
        gmina = _norm(karta.get("gmina"))
        miejscowosc = _norm(karta.get("miejscowosc"))
        for obszar, metoda in ((gmina, "nazwa+gmina"), (miejscowosc, "nazwa+miejscowosc")):
            if not obszar:
                continue
            zgodni = [k for k in kandydaci if _norm(k["gmina"]) == obszar
                      or _norm(k["miejscowosc"]) == obszar]
            if len(zgodni) == 1:
                return zgodni[0], metoda
    return None, "brak"


def _cyfry(wartosc):
    return "".join(ch for ch in (wartosc or "") if ch.isdigit())


def _rekordy_konfliktu(karta, indeks, metoda):
    """Rekordy KPP, których dotyczy konflikt karty — do wykazu z KPPID i numerem

    wiersza oryginału (zarzut R8). Przy identyfikatorze wspólnym kilku rekordom
    zwracamy wszystkie; przy dopasowaniu z innego obszaru albo pod jednostkę
    samorządu — ten jeden rekord, który zawinił.
    """
    nip = _cyfry(karta.get("nip"))
    regon = _cyfry(karta.get("regon"))
    if metoda.endswith("NIP wspólny kilku rekordom KPP"):
        return indeks.get("nip_wszystkie", {}).get(nip, [])
    if metoda.endswith("REGON wspólny kilku rekordom KPP"):
        return indeks.get("regon_wszystkie", {}).get(regon, [])
    if "po NIP" in metoda:
        rekord = indeks["nip"].get(nip)
        return [rekord] if rekord else []
    if "po REGON" in metoda:
        rekord = indeks["regon"].get(regon)
        return [rekord] if rekord else []
    if "jednostki samorządu" in metoda:
        rekord = indeks["nip"].get(nip) or indeks["regon"].get(regon)
        return [rekord] if rekord else []
    return []


def _opisz_kpp(konflikt, rekordy):
    """Dokłada do wpisu konfliktu KPPID i numer wiersza oryginału (zarzut R8).

    Jeden rekord — pola pojedyncze; kilka (identyfikator wspólny) — listy, żeby
    weryfikacja widziała wszystkie rekordy, które trzeba rozstrzygnąć.
    """
    rekordy = [r for r in rekordy if r]
    kpp_id = [r.get("kpp_id") for r in rekordy]
    wiersze = [r.get("wiersz_zrodla") for r in rekordy]
    if len(rekordy) == 1:
        konflikt["kpp_id"] = kpp_id[0]
        konflikt["wiersz_oryginalu"] = wiersze[0]
    else:
        konflikt["kpp_id"] = kpp_id
        konflikt["wiersze_oryginalu"] = wiersze
    return konflikt


def dopasuj(karty, indeks, indeks_nazw=None):
    """Dopasowuje wiele kart.

    Zwraca (dopasowania, niedopasowane, licznik_metod, konflikty). `konflikty` to
    lista słowników {karta_id, powod, kpp_id, wiersz(e)_oryginalu} — kart, których
    nie wolno automatycznie podmieniać (zarzut R8). Rekord przypisany kilku kartom
    jest przenoszony z podmian do konfliktów po przejściu wszystkich kart.
    """
    dopasowania = {}
    niedopasowane = []
    konflikty = []
    licznik = {}
    rekord_do_kart = {}
    for karta in karty:
        rekord, metoda = dopasuj_karte(karta, indeks, indeks_nazw)
        licznik[metoda] = licznik.get(metoda, 0) + 1
        if rekord is None:
            if metoda.startswith("konflikt"):
                konflikt = {"karta_id": karta.get("id"), "powod": metoda}
                _opisz_kpp(konflikt, _rekordy_konfliktu(karta, indeks, metoda))
                konflikty.append(konflikt)
            else:
                niedopasowane.append(karta.get("id"))
            continue
        kid = karta.get("id")
        dopasowania[kid] = {"kpp": rekord, "metoda": metoda}
        rekord_do_kart.setdefault(rekord.get("kpp_id") or id(rekord), []).append(kid)

    # Rekord przypisany więcej niż jednej karcie — konflikt dla każdej z tych kart.
    for kpp_id, karty_id in rekord_do_kart.items():
        if len(karty_id) > 1:
            for kid in karty_id:
                rekord = (dopasowania.get(kid) or {}).get("kpp") or {}
                dopasowania.pop(kid, None)
                konflikty.append({"karta_id": kid, "powod":
                                  "konflikt: rekord KPP przypisany kilku kartom",
                                  "kpp_id": kpp_id,
                                  "wiersz_oryginalu": rekord.get("wiersz_zrodla")})
                licznik["konflikt: rekord KPP przypisany kilku kartom"] = \
                    licznik.get("konflikt: rekord KPP przypisany kilku kartom", 0) + 1
    return dopasowania, niedopasowane, licznik, konflikty
