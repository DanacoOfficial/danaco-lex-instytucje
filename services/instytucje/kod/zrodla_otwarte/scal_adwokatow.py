"""Scalenie odświeżonego pobrania Krajowego Rejestru Adwokatów z tabelą źródła.

Pobranie rejestru bywa przerwane (wymuszona przerwa 10 s między zapytaniami,
pełny przebieg to około 98 godzin), więc odświeżenie jest częściowe. Wymiana
tabeli w całości gubiłaby wpisy, do których pobranie nie zdążyło dojść, a samo
dopisanie gubiłoby poprawki w częściach wspólnych. Scalenie idzie po numerze
wpisu i nie usuwa nikogo:

* wpis w obu zbiorach — zostaje wiersz tabeli, z pobrania wchodzi adres profilu
  (tabela miała napis „strona własna jednostki" zamiast odnośnika), data
  pobrania, status i miejsca wykonywania, o ile pobranie je niesie; pola, których
  pobranie nie ma (e-mail, izba, miejscowość, rozbicie imion), zostają z tabeli;
* wpis tylko w pobraniu — dopisany, z rozbiciem „Nazwisko Imię Imię2" i izbą
  wyprowadzoną z przedrostka numeru wedle wierszy już w tabeli;
* wpis tylko w tabeli — nietknięty, do odświeżenia przy kolejnym biegu.

Dosłowny cytat ze strony profilu nie ma gdzie usiąść — tabela `adwokaci` ma
stałe 13 kolumn (`kod/usluga/schemat.sql`), więc dowodem zostaje adres profilu.

Uruchomienie:
    python3 -m kod.zrodla_otwarte.scal_adwokatow <tabela.jsonl> <pobranie.jsonl> <wynik.jsonl>
"""

import collections
import json
import sys

ZRODLO = "Krajowy Rejestr Adwokatów (rejestradwokatow.pl)"
KOLUMNY = ("id", "url", "nazwisko", "imie", "imie2", "miejscowosc", "izba",
           "status", "pobrano", "numer_wpisu", "email", "miejsca_wykonywania",
           "zrodlo")


def klucz(numer):
    """Numer wpisu jako klucz — tabela ma `WAW/Adw/3608`, pobranie `WAW/ADW/3608`."""
    return (numer or "").strip().upper()


def przedrostek(numer):
    """Człon izby z numeru wpisu (`KAT/ADW/2381` → `KAT`)."""
    czesci = klucz(numer).split("/")
    return czesci[0] if czesci and czesci[0] else ""


def wczytaj(sciezka):
    with open(sciezka, encoding="utf-8") as plik:
        return [json.loads(w) for w in plik if w.strip()]


def mapa_izb(tabela):
    """Przedrostek numeru → nazwa izby, wedle wierszy już w tabeli."""
    liczniki: dict = collections.defaultdict(collections.Counter)
    for wiersz in tabela:
        skrot = przedrostek(wiersz.get("numer_wpisu"))
        izba = (wiersz.get("izba") or "").strip()
        if skrot and izba:
            liczniki[skrot][izba] += 1
    return {s: lic.most_common(1)[0][0] for s, lic in liczniki.items()}


def miejscowosc_z_miejsc(miejsca):
    """Miejscowość z pierwszego miejsca wykonywania (`43-502 Czechowice` → miasto)."""
    if not isinstance(miejsca, list) or not miejsca:
        return ""
    kod_miasto = (miejsca[0].get("kod_miejscowosc") or "").strip()
    czesci = kod_miasto.split(" ", 1)
    return czesci[1].strip() if len(czesci) == 2 else ""


def rozbij_nazwisko(imie_nazwisko):
    """Rejestr podaje „Nazwisko Imię [Imię2]" — pierwszy człon to nazwisko."""
    czesci = (imie_nazwisko or "").split()
    if not czesci:
        return "", "", ""
    return czesci[0], (czesci[1] if len(czesci) > 1 else ""), " ".join(czesci[2:])


def klucz_osoby(nazwisko, imie, izba):
    """Tożsamość wpisu bez numeru — 782 wiersze tabeli numeru nie mają, a części
    adwokatów numer w rejestrze się zmienił. Bez tego klucza scalenie po samym
    numerze dopisywało te osoby drugi raz."""
    return ((nazwisko or "").strip().lower(), (imie or "").strip().lower(),
            (izba or "").strip().lower())


def _jako_tekst(miejsca):
    return json.dumps(miejsca, ensure_ascii=False) if isinstance(miejsca, list) else ""


def scal_wiersz(stary, nowy):
    """Wiersz tabeli wzbogacony pobraniem; pola spoza pobrania zostają."""
    wynik = dict(stary)
    wynik["url"] = nowy.get("url") or stary.get("url")
    wynik["pobrano"] = nowy.get("pobrano") or stary.get("pobrano")
    if nowy.get("status"):
        wynik["status"] = nowy["status"]
    if nowy.get("numer_wpisu"):
        wynik["numer_wpisu"] = nowy["numer_wpisu"]
    if nowy.get("miejsca_wykonywania"):
        wynik["miejsca_wykonywania"] = _jako_tekst(nowy["miejsca_wykonywania"])
    if not (stary.get("miejscowosc") or "").strip():
        wynik["miejscowosc"] = miejscowosc_z_miejsc(nowy.get("miejsca_wykonywania"))
    return wynik


def nowy_wiersz(nowy, nastepne_id, izby):
    nazwisko, imie, imie2 = rozbij_nazwisko(nowy.get("imie_nazwisko"))
    miejsca = nowy.get("miejsca_wykonywania")
    return {
        "id": str(nastepne_id),
        "url": nowy.get("url", ""),
        "nazwisko": nazwisko,
        "imie": imie,
        "imie2": imie2,
        "miejscowosc": miejscowosc_z_miejsc(miejsca),
        "izba": izby.get(przedrostek(nowy.get("numer_wpisu")), ""),
        "status": nowy.get("status", ""),
        "pobrano": nowy.get("pobrano", ""),
        "numer_wpisu": nowy.get("numer_wpisu", ""),
        "email": "",
        "miejsca_wykonywania": _jako_tekst(miejsca),
        "zrodlo": ZRODLO,
    }


def z_dowodem(pobranie):
    """Rekordy, przy których pobieracz odczytał treść profilu.

    Bez cytatu numer wpisu bywa cudzy: w pobraniu z 19.09 na 28 zdublowanych
    numerów 26 dotyczyło rekordów bez cytatu (adwokat Bąk i adwokat
    Jezierska-Kowalska dostali ten sam LOD/ADW/126). Rekordy bez odczytanej
    treści są więc pomijane, a nie scalane.
    """
    return [w for w in pobranie if (w.get("cytat") or "").strip()]


def scal(tabela, pobranie):
    """Zwraca (wiersze, liczby). Kolejność tabeli zachowana, nowe na końcu."""
    pobranie = z_dowodem(pobranie)
    izby = mapa_izb(tabela)
    wedle_numeru: dict[str, int] = {}
    wedle_osoby: dict = collections.defaultdict(list)
    for poz, wiersz in enumerate(tabela):
        numer = klucz(wiersz.get("numer_wpisu"))
        if numer:
            wedle_numeru.setdefault(numer, poz)
        wedle_osoby[klucz_osoby(wiersz.get("nazwisko"), wiersz.get("imie"),
                                wiersz.get("izba"))].append(poz)

    wiersze = list(tabela)
    uzyte_id = {str(w.get("id")) for w in tabela}
    nastepne = max((int(w["id"]) for w in tabela if str(w.get("id", "")).isdigit()), default=0)
    liczby: collections.Counter = collections.Counter()

    for nowy in pobranie:
        numer = klucz(nowy.get("numer_wpisu"))
        if not numer:
            liczby["pobranie_bez_numeru"] += 1
            continue
        miejsce = wedle_numeru.get(numer)
        if miejsce is None:
            # Numeru nie ma w tabeli: albo wiersz numeru nie niesie, albo numer
            # w rejestrze się zmienił. Dopasowanie po osobie tylko wtedy, gdy
            # jest jednoznaczne — przy dwóch imiennikach w izbie nie zgadujemy.
            nazwisko, imie, _ = rozbij_nazwisko(nowy.get("imie_nazwisko"))
            trafienia = wedle_osoby.get(
                klucz_osoby(nazwisko, imie, izby.get(przedrostek(numer), "")), [])
            if len(trafienia) == 1:
                miejsce = trafienia[0]
                liczby["dopasowane_po_osobie"] += 1
            elif len(trafienia) > 1:
                liczby["imiennicy_pominieci"] += 1
        if miejsce is not None:
            wiersze[miejsce] = scal_wiersz(wiersze[miejsce], nowy)
            liczby["wzbogacone"] += 1
        else:
            nastepne += 1
            while str(nastepne) in uzyte_id:
                nastepne += 1
            uzyte_id.add(str(nastepne))
            wiersze.append(nowy_wiersz(nowy, nastepne, izby))
            liczby["dopisane"] += 1
    liczby["nietkniete"] = len(tabela) - liczby["wzbogacone"]
    liczby["razem_po_scaleniu"] = len(wiersze)
    return wiersze, liczby


def main(argumenty):
    if len(argumenty) != 3:
        raise SystemExit(
            "użycie: scal_adwokatow <tabela.jsonl> <pobranie.jsonl> <wynik.jsonl>")
    sciezka_tabeli, sciezka_pobrania, sciezka_wyniku = argumenty
    wiersze, liczby = scal(wczytaj(sciezka_tabeli), wczytaj(sciezka_pobrania))
    with open(sciezka_wyniku, "w", encoding="utf-8") as plik:
        for wiersz in wiersze:
            plik.write(json.dumps({k: wiersz.get(k, "") for k in KOLUMNY},
                                  ensure_ascii=False) + "\n")
    for nazwa, wartosc in sorted(liczby.items()):
        print(f"{nazwa}: {wartosc}")


if __name__ == "__main__":
    main(sys.argv[1:])
