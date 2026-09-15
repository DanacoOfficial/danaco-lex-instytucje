#!/usr/bin/env python3
"""Scalenie poprawek ośmiu sekcji w jedną bazę instytucji.

Zasada nadrzędna: **poprawka bez źródła nie wchodzi**. Osiem sekcji pracowało niezależnie, na
częściowo zachodzących zbiorach (ten sam urząd bywa widziany przez sekcję terytorialną i przez
rzeczową), więc scalanie musi umieć trzy rzeczy: odrzucić wiersz bez dowodu, rozstrzygnąć dwa
sprzeczne zdania o tym samym polu i nie dopisać drugi raz instytucji, która już jest.

Rozstrzyganie sporów jest celowo zachowawcze. Gdy dwie sekcje podają różne wartości i mają równą
pewność, **zostaje wartość pierwotna**, a spór idzie do `sporne.jsonl` — lepiej zostawić stary
adres z adnotacją niż wpisać nowy, o którym nie wiadomo, czy jest lepszy.

Wejście:  --wykazy (wykazy-20260914) + --sekcje (katalog z S1..S9)
Wyjście:  --wyjscie (baza-instytucji-20260915): pliki TSV bazy, zmiany, sporne, odrzucone, metryka
"""
import argparse
import csv
import json
import os
import re
from collections import Counter, defaultdict
from urllib.parse import urlparse

csv.field_size_limit(10 ** 7)

WAGA_PEWNOSCI = {"wysoka": 3, "srednia": 2, "średnia": 2, "niska": 1, "": 0, None: 0}
SEKCJE = [f"S{n}" for n in range(1, 10)]
ID_NOWYCH_OD = 200000


RE_KOD = re.compile(r"\d{2}-\d{3}")

KANALY = ("email", "epuap", "ade")

# Komórka organizacyjna nie jest odrębnym podmiotem, więc nie ma własnego adresu do doręczeń;
# skrytka widoczna na jej stronie należy do jednostki, w której skład wchodzi.
KOMORKI_BEZ_SKRYTKI = frozenset({
    "zespol_kuratorskiej_sluzby", "opiniodawczy_zespol_specjalistow", "zus_inspektorat",
    "zus_biuro_terenowe", "zus_punkt_obslugi", "urzad_stanu_cywilnego", "krus_placowka",
})


def wczytaj_tsv(sciezka):
    if not os.path.exists(sciezka):
        return [], []
    with open(sciezka, encoding="utf-8", newline="") as f:
        czytnik = csv.DictReader(f, delimiter="\t")
        return list(czytnik), list(czytnik.fieldnames or [])


def zapisz_tsv(sciezka, wiersze, kolumny):
    with open(sciezka, "w", encoding="utf-8", newline="") as f:
        pisarz = csv.DictWriter(f, fieldnames=kolumny, delimiter="\t", extrasaction="ignore")
        pisarz.writeheader()
        for w in wiersze:
            pisarz.writerow(w)


def wczytaj_jsonl(sciezka):
    if not os.path.exists(sciezka):
        return []
    wiersze = []
    with open(sciezka, encoding="utf-8") as f:
        for nr, ln in enumerate(f, 1):
            ln = ln.strip()
            if not ln:
                continue
            try:
                wiersze.append(json.loads(ln))
            except json.JSONDecodeError:
                wiersze.append({"__blad__": f"wiersz {nr} nie jest poprawnym JSON-em"})
    return wiersze


def domena(adres):
    if not adres:
        return ""
    try:
        gospodarz = urlparse(adres if "//" in adres else "https://" + adres).netloc.lower()
    except ValueError:
        return ""
    return gospodarz[4:] if gospodarz.startswith("www.") else gospodarz


def klucz_tozsamosci(rekord, domeny_wspolne=frozenset()):
    """Zestaw cech, po których poznajemy, że dwie instytucje to ta sama.

    `domeny_wspolne` to hosty, pod którymi siedzi wiele różnych urzędów — `gov.pl` z tysiącem
    stron `/web/…`, `samorzad.gov.pl`, `praca.gov.pl`. Domena jest tam cechą portalu, nie
    instytucji, więc jako znak tożsamości musi odpaść: inaczej każdy nowy urząd o adresie
    `gov.pl/web/…` zderza się z kilkudziesięcioma już wpisanymi i nie wchodzi do bazy.
    """
    cechy = set()
    for pole in ("regon", "nip"):
        wartosc = (rekord.get(pole) or "").strip()
        if len(wartosc) >= 9:
            cechy.add(f"{pole}:{wartosc}")
    nazwa = re.sub(r"\s+", " ", (rekord.get("nazwa") or "")).strip().lower()
    teryt = (rekord.get("teryt_siedziby") or "").strip()
    if nazwa and teryt:
        cechy.add(f"nazwa-teryt:{nazwa}|{teryt}")
    if nazwa and rekord.get("miejscowosc"):
        cechy.add(f"nazwa-miasto:{nazwa}|{rekord['miejscowosc'].strip().lower()}")
    # Domena gminy obsługuje urząd gminy i jego urząd stanu cywilnego — to dwie instytucje,
    # nie jedna, więc domena rozpoznaje tożsamość dopiero razem z rodzajem.
    d = domena(rekord.get("www"))
    if d and d.count(".") >= 1 and d not in domeny_wspolne:
        cechy.add(f"domena:{d}|{(rekord.get('rodzaj') or '').strip()}")
    return cechy


def wspolne_domeny(rekordy, prog=3):
    """Hosty obsługujące więcej niż `prog` instytucji — portale, nie adresy własne."""
    ile = Counter()
    for w in rekordy:
        d = domena(w.get("www"))
        if d:
            ile[d] += 1
    return {d for d, n in ile.items() if n > prog}


def scal(wykazy, katalog_sekcji, wyjscie):
    os.makedirs(wyjscie, exist_ok=True)
    pliki_bazy = ["jednostki", "urzedy", "osoby_funkcyjne", "wydzialy", "izby_komornicze",
                  "komornicy_dodatkowe", "wlasciwosc_miejscowa", "urzedy_rachunki",
                  "zakres_spraw_jednostki", "jednostki_identyfikatory", "urzedy_wlasciwosc_miejscowa",
                  "slownik_wlasciwosci_rzeczowej", "biegi_aktualizacji"]
    baza, kolumny = {}, {}
    for nazwa in pliki_bazy:
        baza[nazwa], kolumny[nazwa] = wczytaj_tsv(os.path.join(wykazy, f"{nazwa}.tsv"))

    indeks = {}                      # (plik, id) -> wiersz
    for nazwa, wiersze in baza.items():
        for w in wiersze:
            if w.get("id"):
                indeks[(nazwa, str(w["id"]))] = w

    odrzucone, sporne, dziennik = [], [], []
    licznik = Counter()

    # ---------------------------------------------------------------- poprawki i uzupełnienia
    zgloszenia = defaultdict(list)   # (plik, id, pole) -> [(sekcja, rodzaj, wiersz)]
    for sekcja in SEKCJE:
        for rodzaj in ("poprawki", "uzupelnienia"):
            for w in wczytaj_jsonl(os.path.join(katalog_sekcji, sekcja, f"{rodzaj}.jsonl")):
                licznik[f"{sekcja}.{rodzaj}"] += 1
                if w.get("__blad__"):
                    odrzucone.append({"sekcja": sekcja, "rodzaj": rodzaj, "powod": w["__blad__"]})
                    continue
                brakuje = [p for p in ("plik", "pole") if not w.get(p)]
                if w.get("id") in (None, ""):
                    brakuje.append("id")
                if brakuje:
                    odrzucone.append({"sekcja": sekcja, "rodzaj": rodzaj, "wiersz": w,
                                      "powod": f"brak pól: {', '.join(brakuje)}"})
                    continue
                if not (w.get("zrodlo") or "").strip():
                    odrzucone.append({"sekcja": sekcja, "rodzaj": rodzaj, "wiersz": w,
                                      "powod": "brak źródła — poprawka bez dowodu nie wchodzi"})
                    continue
                cel = (w["plik"].replace(".tsv", ""), str(w["id"]))
                if cel not in indeks:
                    odrzucone.append({"sekcja": sekcja, "rodzaj": rodzaj, "wiersz": w,
                                      "powod": f"nie ma rekordu {cel[0]}#{cel[1]}"})
                    continue
                # Pole spoza nagłówka pliku docelowego zostałoby przy zapisie po cichu pominięte
                # (`extrasaction="ignore"`), czyli poprawka wyglądałaby na naniesioną, a nie byłoby
                # jej w bazie. Lepiej odrzucić głośno — np. `imie|nazwisko` nie jest kolumną urzędu.
                if w["pole"] not in (kolumny.get(cel[0]) or []):
                    odrzucone.append({"sekcja": sekcja, "rodzaj": rodzaj, "wiersz": w,
                                      "powod": f"{cel[0]}.tsv nie ma kolumny {w['pole']!r}"})
                    continue
                # Kod pocztowy ma jedną dopuszczalną postać. Zgłoszenie „8-400" zamiast „38-400"
                # nie jest wyborem między dwiema wartościami, tylko wartością niepoprawną.
                if w["pole"] == "kod_pocztowy" and str(w.get("jest", "")).strip() \
                        and not RE_KOD.fullmatch(str(w["jest"]).strip()):
                    odrzucone.append({"sekcja": sekcja, "rodzaj": rodzaj, "wiersz": w,
                                      "powod": "kod pocztowy nie ma postaci NN-NNN"})
                    licznik["odrzucone_zla_postac_kodu"] += 1
                    continue
                zgloszenia[(cel[0], cel[1], w["pole"])].append((sekcja, rodzaj, w))

    # Strona placówki terenowej podaje zwykle adres jednostki macierzystej, więc wyłuskiwanie
    # kontaktu ze strony daje adres, który do tej placówki nie należy. Dzielenie adresu samo
    # w sobie wadą nie jest: oddziały wojewódzkiego inspektoratu ochrony roślin to jeden podmiot
    # i jedna skrytka. Wadą jest dopiero adres wspólny dla instytucji z różnych miejscowości,
    # których nic nie łączy — żadna nie jest jednostką nadrzędną pozostałych.
    nadrzedne = {}
    for (plik, ident), rekord in indeks.items():
        nadrzedne[(plik, ident)] = (rekord.get("jednostka_nadrzedna_id") or "").strip()
    for (plik, ident, pole), lista in zgloszenia.items():
        if pole == "jednostka_nadrzedna_id" and lista:
            nadrzedne[(plik, ident)] = str(lista[0][2].get("jest", "")).strip()

    wg_wartosci = defaultdict(list)
    for (plik, ident, pole), lista in zgloszenia.items():
        if pole in KANALY and str(lista[0][2].get("jest", "")).strip():
            wg_wartosci[(pole, str(lista[0][2].get("jest", "")).strip().lower())].append((plik, ident, pole))

    macierzyste = set()
    for cele in wg_wartosci.values():
        if len(cele) < 2:
            continue
        if len({(indeks[(p, i)].get("miejscowosc") or "").strip().lower() for p, i, _ in cele}) < 2:
            continue
        rodzice = {nadrzedne.get((p, i), "") for p, i, _ in cele}
        wlasne_id = {i for _, i, _ in cele}
        if (len(rodzice) == 1 and next(iter(rodzice))) or (rodzice & wlasne_id):
            continue          # jeden podmiot z oddziałami — adres wspólny jest tu prawidłowy
        if len({indeks[(p, i)].get("rodzaj") for p, i, _ in cele}) < 2:
            continue          # jeden rodzaj w kilku miejscowościach bywa siecią jednego podmiotu
        macierzyste |= set(cele)
    for (plik, ident, pole) in list(zgloszenia):
        if pole in ("epuap", "ade") and indeks[(plik, ident)].get("rodzaj") in KOMORKI_BEZ_SKRYTKI:
            macierzyste.add((plik, ident, pole))

    for cel in macierzyste:
        komorka = (cel[2] in ("epuap", "ade")
                   and indeks[(cel[0], cel[1])].get("rodzaj") in KOMORKI_BEZ_SKRYTKI)
        for sekcja, rodzaj, w in zgloszenia.pop(cel):
            odrzucone.append({"sekcja": sekcja, "rodzaj": rodzaj, "wiersz": w,
                              "powod": "adres jednostki macierzystej, nie tej placówki — "
                                       + ("komórka organizacyjna nie ma własnej skrytki" if komorka
                                          else "ten sam adres u instytucji różnego rodzaju "
                                               "z różnych miejscowości, których nie łączy "
                                               "jednostka nadrzędna")})
            licznik["odrzucone_jako_adres_macierzysty"] += 1

    for (plik, ident, pole), lista in sorted(zgloszenia.items()):
        rekord = indeks[(plik, ident)]
        obecna = (rekord.get(pole) or "").strip()
        propozycje = defaultdict(list)
        for sekcja, rodzaj, w in lista:
            propozycje[str(w.get("jest", "")).strip()].append((sekcja, rodzaj, w))
        if len(propozycje) > 1:
            najlepsza = max(WAGA_PEWNOSCI.get(w.get("pewnosc"), 0)
                            for _, _, w in lista)
            czolowe = {wartosc for wartosc, wpisy in propozycje.items()
                       if any(WAGA_PEWNOSCI.get(w.get("pewnosc"), 0) == najlepsza for _, _, w in wpisy)}
            if len(czolowe) > 1:
                # Przy równej pewności rozstrzyga liczba niezależnych sekcji za wartością —
                # dwie sekcje, które doszły do tego samego osobnymi drogami, ważą więcej
                # niż jedna. Dopiero gdy i to jest równe, zostaje wartość pierwotna.
                glosy = {wartosc: len({s for s, _, _ in wpisy})
                         for wartosc, wpisy in propozycje.items() if wartosc in czolowe}
                najwiecej = max(glosy.values())
                if sum(1 for v in glosy.values() if v == najwiecej) == 1:
                    czolowe = {w for w, v in glosy.items() if v == najwiecej}
            if len(czolowe) > 1:
                sporne.append({"plik": plik, "id": ident, "pole": pole, "obecna": obecna,
                               "propozycje": {k: [s for s, _, _ in v] for k, v in propozycje.items()},
                               "rozstrzygniecie": "zostaje wartość pierwotna — równa pewność, różne wartości"})
                licznik["sporne"] += 1
                continue
            wybrana = czolowe.pop()
        else:
            wybrana = next(iter(propozycje))
        # Pola logiczne w wykazie mają wyłącznie postać „1"/„0"; sekcje piszą je czasem słowem.
        # Normalizujemy tu, a nie w sekcjach, żeby jedna baza nie miała trzech zapisów tej samej rzeczy.
        if pole == "aktywna":
            wybrana = {"nie": "0", "false": "0", "tak": "1", "true": "1"}.get(wybrana.lower(), wybrana)
        if wybrana == obecna:
            licznik["bez_zmiany"] += 1
            continue
        zrodla = "; ".join(sorted({w.get("zrodlo", "") for _, _, w in propozycje[wybrana]}))
        sekcje_zrodlowe = ",".join(sorted({s for s, _, _ in propozycje[wybrana]}))
        dziennik.append({"plik": plik, "id": ident, "pole": pole, "bylo": obecna, "jest": wybrana,
                         "sekcje": sekcje_zrodlowe, "zrodlo": zrodla,
                         "rodzaj": "uzupelnienie" if not obecna else "poprawka"})
        rekord[pole] = wybrana
        poprzednie = (rekord.get("zrodla_uzupelniajace") or "").strip()
        if "zrodla_uzupelniajace" in (kolumny.get(plik) or []):
            rekord["zrodla_uzupelniajace"] = "; ".join(x for x in (poprzednie, f"{pole}←{sekcje_zrodlowe}") if x)
        licznik["uzupelnien" if not obecna else "poprawek"] += 1

    # ---------------------------------------------------------------- nowe instytucje
    domeny_portali = wspolne_domeny(baza["jednostki"] + baza["urzedy"])
    znane = defaultdict(set)
    for nazwa in ("jednostki", "urzedy"):
        for w in baza[nazwa]:
            for cecha in klucz_tozsamosci(w, domeny_portali):
                znane[cecha].add((nazwa, str(w.get("id"))))
    nastepny_id = ID_NOWYCH_OD
    # Sekcja, która dopisuje instytucję, nie zna jeszcze jej `id` — nadajemy je dopiero tutaj.
    # Osoby przy takiej instytucji wskazują ją przez `klucz_nowej`, więc trzymamy mapę nazwa → id.
    nowe_po_kluczu = {}
    for sekcja in SEKCJE:
        for w in wczytaj_jsonl(os.path.join(katalog_sekcji, sekcja, "nowe.jsonl")):
            licznik[f"{sekcja}.nowe"] += 1
            if w.get("__blad__") or not (w.get("nazwa") or "").strip():
                odrzucone.append({"sekcja": sekcja, "rodzaj": "nowe", "wiersz": w,
                                  "powod": w.get("__blad__", "brak nazwy")})
                continue
            if not (w.get("zrodlo_url") or w.get("zrodlo") or "").strip():
                odrzucone.append({"sekcja": sekcja, "rodzaj": "nowe", "wiersz": w,
                                  "powod": "brak źródła"})
                continue
            kolizje = set()
            for cecha in klucz_tozsamosci(w, domeny_portali):
                kolizje |= znane.get(cecha, set())
            if kolizje:
                sporne.append({"rodzaj": "nowe", "sekcja": sekcja, "nazwa": w.get("nazwa"),
                               "koliduje_z": sorted(f"{p}#{i}" for p, i in kolizje),
                               "rozstrzygniecie": "nie dopisano — instytucja już jest w bazie"})
                licznik["nowe_odrzucone_jako_duplikat"] += 1
                continue
            docelowy = "jednostki" if w.get("rodzaj") in ("sad", "prokuratura", "kancelaria_komornicza") else "urzedy"
            wiersz = {k: w.get(k, "") for k in kolumny[docelowy]}
            wiersz["id"] = nastepny_id
            wiersz["aktywna"] = w.get("aktywna", "1")
            if "stan_danych" in kolumny[docelowy]:
                wiersz["stan_danych"] = w.get("stan_danych") or "2026-09-15"
            if "uwagi" in kolumny[docelowy]:
                wiersz["uwagi"] = "; ".join(x for x in (w.get("uwagi", ""),
                                                        f"dodane przez {sekcja}: {w.get('powod_dodania', '')}") if x)
            baza[docelowy].append(wiersz)
            indeks[(docelowy, str(nastepny_id))] = wiersz
            for klucz_nowej in (w.get("klucz_nowej"), w.get("nazwa")):
                if klucz_nowej:
                    nowe_po_kluczu.setdefault((sekcja, str(klucz_nowej)), (docelowy, str(nastepny_id)))
            for cecha in klucz_tozsamosci(wiersz, domeny_portali):
                znane[cecha].add((docelowy, str(nastepny_id)))
            dziennik.append({"plik": docelowy, "id": nastepny_id, "pole": "(cały rekord)",
                             "bylo": "", "jest": w.get("nazwa"), "sekcje": sekcja,
                             "zrodlo": w.get("zrodlo_url") or w.get("zrodlo", ""), "rodzaj": "nowa-instytucja"})
            nastepny_id += 1
            licznik["nowych"] += 1

    # ---------------------------------------------------------------- usunięcia dubletów
    # Dublet to rekord widmo — ta sama instytucja wpisana dwa razy. Oznaczenie go jako
    # nieczynnego byłoby kłamstwem (instytucja działa), więc rekord wychodzi z bazy razem
    # z wierszami, które go wskazują. Sekcja podaje `zostaje` — rekord, który reprezentuje
    # tę instytucję dalej — żeby dało się prześledzić, co z czym scalono.
    do_usuniecia, zastapione = {}, {}
    for sekcja in SEKCJE:
        for w in wczytaj_jsonl(os.path.join(katalog_sekcji, sekcja, "usuniecia.jsonl")):
            licznik[f"{sekcja}.usuniecia"] += 1
            cel = ((w.get("plik") or "").replace(".tsv", ""), str(w.get("id")))
            if cel not in indeks:
                odrzucone.append({"sekcja": sekcja, "rodzaj": "usuniecia", "wiersz": w,
                                  "powod": f"nie ma rekordu {cel[0]}#{cel[1]}"})
                continue
            if not (w.get("zrodlo") or "").strip():
                odrzucone.append({"sekcja": sekcja, "rodzaj": "usuniecia", "wiersz": w,
                                  "powod": "brak źródła — usunięcie bez dowodu nie wchodzi"})
                continue
            do_usuniecia[cel] = (sekcja, w)

    for (plik, ident), (sekcja, w) in do_usuniecia.items():
        rekord = indeks[(plik, ident)]
        baza[plik] = [r for r in baza[plik] if str(r.get("id")) != ident]
        for nazwa in ("osoby_funkcyjne", "urzedy_rachunki", "urzedy_wlasciwosc_miejscowa",
                      "jednostki_identyfikatory", "wydzialy", "zakres_spraw_jednostki"):
            if nazwa not in baza:
                continue
            baza[nazwa] = [r for r in baza[nazwa]
                           if not (str(r.get("jednostka_id")) == ident
                                   and (r.get("tabela") or plik) == plik)]
        for r in baza["urzedy"] + baza["jednostki"]:
            if str(r.get("jednostka_nadrzedna_id")) == ident and plik == "urzedy":
                r["jednostka_nadrzedna_id"] = str(w.get("zostaje") or "")
        del indeks[(plik, ident)]
        dziennik.append({"plik": plik, "id": ident, "pole": "(cały rekord)",
                         "bylo": rekord.get("nazwa", ""), "jest": "", "sekcje": sekcja,
                         "zrodlo": w.get("zrodlo", ""), "rodzaj": "dublet-usuniety"})
        licznik["usunietych_dubletow"] += 1
        if w.get("zostaje"):
            zastapione[(plik, ident)] = str(w["zostaje"])

    # ---------------------------------------------------------------- osoby funkcyjne
    kolumny_osob = kolumny.get("osoby_funkcyjne") or [
        "id", "jednostka_id", "klucz", "funkcja", "imie", "nazwisko", "tytul", "od_kiedy",
        "telefon", "email", "zrodlo_url", "pobrano", "aktywna", "utworzono", "zmieniono"]
    # `jednostka_id` sam w sobie nie mówi, do której tabeli wskazuje: izba komornicza nr 1 i sąd
    # nr 1 to dwie różne instytucje o tym samym numerze. Dokładamy kolumnę `tabela`; wiersze
    # zastane pochodzą wyłącznie z `jednostki.tsv` i taką wartość dostają.
    if "tabela" not in kolumny_osob:
        kolumny_osob = kolumny_osob[:2] + ["tabela"] + kolumny_osob[2:]
        kolumny["osoby_funkcyjne"] = kolumny_osob
    for o in baza["osoby_funkcyjne"]:
        o.setdefault("tabela", "jednostki")
    istniejace = {(o.get("tabela") or "jednostki", str(o.get("jednostka_id")),
                   (o.get("funkcja") or "").lower(),
                   (o.get("imie") or "").lower(), (o.get("nazwisko") or "").lower())
                  for o in baza["osoby_funkcyjne"]}
    nastepny_id_osoby = max([int(o["id"]) for o in baza["osoby_funkcyjne"] if str(o.get("id")).isdigit()]
                            or [0]) + 1
    for sekcja in SEKCJE:
        for o in wczytaj_jsonl(os.path.join(katalog_sekcji, sekcja, "osoby.jsonl")):
            licznik[f"{sekcja}.osoby"] += 1
            if o.get("__blad__") or not (o.get("nazwisko") or "").strip():
                odrzucone.append({"sekcja": sekcja, "rodzaj": "osoby", "wiersz": o,
                                  "powod": o.get("__blad__", "brak nazwiska")})
                continue
            if not (o.get("zrodlo_url") or "").strip():
                odrzucone.append({"sekcja": sekcja, "rodzaj": "osoby", "wiersz": o,
                                  "powod": "brak źródła"})
                continue
            plik_celu = (o.get("plik") or "urzedy").replace(".tsv", "")
            id_celu = str(o.get("id"))
            # Osoba zgłoszona przy rekordzie, który okazał się dubletem, należy do tej samej
            # instytucji — przenosimy ją na rekord, który został, zamiast odrzucać.
            if (plik_celu, id_celu) in zastapione:
                id_celu = zastapione[(plik_celu, id_celu)]
                o = dict(o, id=id_celu)
                licznik["osoby_przeniesione_z_dubletu"] += 1
            if (plik_celu, id_celu) not in indeks:
                # Osoba przy instytucji dopisanej w tym samym biegu — rozstrzygamy po `klucz_nowej`,
                # bo w chwili pisania `osoby.jsonl` sekcja nie znała jeszcze nadanego `id`.
                trafienie = nowe_po_kluczu.get((sekcja, str(o.get("klucz_nowej"))))
                if not trafienie:
                    odrzucone.append({"sekcja": sekcja, "rodzaj": "osoby", "wiersz": o,
                                      "powod": f"nie ma instytucji {plik_celu}#{o.get('id')}"
                                               + (f", a `klucz_nowej` {o['klucz_nowej']!r} nie pasuje "
                                                  "do żadnej dopisanej" if o.get("klucz_nowej") else "")})
                    continue
                plik_celu, id_celu = trafienie
                o = dict(o, plik=plik_celu, id=id_celu)
            sygnatura = (plik_celu, str(o.get("id")), (o.get("funkcja") or "").lower(),
                         (o.get("imie") or "").lower(), (o.get("nazwisko") or "").lower())
            if sygnatura in istniejace:
                licznik["osoby_juz_byly"] += 1
                continue
            istniejace.add(sygnatura)
            baza["osoby_funkcyjne"].append({
                "id": nastepny_id_osoby, "jednostka_id": o.get("id"), "tabela": plik_celu,
                "klucz": f"{plik_celu}-{o.get('id')}-{nastepny_id_osoby}",
                "funkcja": o.get("funkcja", ""), "imie": o.get("imie", ""),
                "nazwisko": o.get("nazwisko", ""), "tytul": o.get("tytul", ""),
                "od_kiedy": o.get("od_kiedy") or "", "telefon": o.get("telefon") or "",
                "email": o.get("email") or "", "zrodlo_url": o.get("zrodlo_url", ""),
                "pobrano": o.get("pobrano", ""), "aktywna": "1",
                "utworzono": "2026-09-15", "zmieniono": "2026-09-15"})
            nastepny_id_osoby += 1
            licznik["osob_dodanych"] += 1

    # Ta sama osoba zapisana przy jednej jednostce raz jako szef, raz jako jego zastępca,
    # to ślad wady wydobywania: reguła bierze nazwisko szefa także pod nagłówkiem zastępcy.
    # Sprawdzenie na stronach prokuratur potwierdziło, że prawdziwy jest wpis szefa.
    szefowie = {(o.get("tabela") or "jednostki", str(o.get("jednostka_id")),
                 (o.get("imie") or "").lower(), (o.get("nazwisko") or "").lower())
                for o in baza["osoby_funkcyjne"]
                if not (o.get("funkcja") or "").lower().startswith("zast")}
    przed = len(baza["osoby_funkcyjne"])
    baza["osoby_funkcyjne"] = [
        o for o in baza["osoby_funkcyjne"]
        if not ((o.get("funkcja") or "").lower().startswith("zast")
                and ((o.get("tabela") or "jednostki", str(o.get("jednostka_id")),
                      (o.get("imie") or "").lower(), (o.get("nazwisko") or "").lower()) in szefowie))]
    licznik["zastepcy_bedacy_powtorzeniem_szefa"] = przed - len(baza["osoby_funkcyjne"])

    # ---------------------------------------------------------------- zapis
    for nazwa in pliki_bazy:
        if baza[nazwa]:
            zapisz_tsv(os.path.join(wyjscie, f"{nazwa}.tsv"), baza[nazwa], kolumny[nazwa])
    zapisz_tsv(os.path.join(wyjscie, "zmiany-20260915.tsv"), dziennik,
               ["plik", "id", "pole", "bylo", "jest", "sekcje", "zrodlo", "rodzaj"])
    for nazwa, dane in (("sporne", sporne), ("odrzucone", odrzucone)):
        with open(os.path.join(wyjscie, f"{nazwa}.jsonl"), "w", encoding="utf-8") as f:
            for w in dane:
                f.write(json.dumps(w, ensure_ascii=False) + "\n")

    # wątpliwe przepisujemy bez zmian — to materiał dla człowieka, nie dla scalania
    with open(os.path.join(wyjscie, "watpliwe-zbiorczo.jsonl"), "w", encoding="utf-8") as f:
        for sekcja in SEKCJE:
            for w in wczytaj_jsonl(os.path.join(katalog_sekcji, sekcja, "watpliwe.jsonl")):
                w["sekcja"] = sekcja
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
                licznik["watpliwych"] += 1

    metryka = {"jednostek": len(baza["jednostki"]), "urzedow": len(baza["urzedy"]),
               "osob_funkcyjnych": len(baza["osoby_funkcyjne"]),
               "zmian_w_dzienniku": len(dziennik), "spornych": len(sporne),
               "usunietych_dubletow": licznik["usunietych_dubletow"],
               "odrzuconych": len(odrzucone), **dict(sorted(licznik.items()))}
    with open(os.path.join(wyjscie, "METRYKA.json"), "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=2)
    return metryka


def main():
    p = argparse.ArgumentParser(description="Scala poprawki sekcji S1–S9 w jedną bazę instytucji.")
    p.add_argument("--wykazy", required=True)
    p.add_argument("--sekcje", required=True, help="katalog zawierający S1..S9")
    p.add_argument("--wyjscie", required=True)
    a = p.parse_args()
    print(json.dumps(scal(a.wykazy, a.sekcje, a.wyjscie), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
