#!/usr/bin/env python3
"""Baza instytucji w SQLite — obok repozytorium HTML, dla tego, co trzeba odpytać, a nie odklikać.

Repozytorium odpowiada na „pokaż mi", ta baza na „wypisz wszystkie". Jedno i drugie powstaje
z tego samego materiału po scaleniu, więc nie mogą się rozjechać.

Tabele budują się z nagłówków plików TSV — kolumny są tekstowe, bo źródłem jest tekst i żadna
konwersja nie jest tu bezpieczna (numer domu bywa „7B", REGON ma wiodące zera). Do szukania
po nazwie, mieście i ulicy dokładamy indeks pełnotekstowy FTS5; gdy SQLite go nie ma, baza
powstaje bez niego i mówi o tym w metryce, zamiast się wywalić.

Wejście:  --baza (baza-instytucji-20260915) + --zawody (pliki rejestrów zawodowych)
Wyjście:  --plik (instytucje-20260915.db)
"""
import argparse
import csv
import json
import os
import sqlite3
import unicodedata

csv.field_size_limit(10 ** 7)


def bez_ogonkow(s):
    """Nazwa sprowadzona do liter bez znaków diakrytycznych — razem z „ł", którego NFKD nie rozkłada."""
    rozlozone = unicodedata.normalize("NFKD", s or "")
    goly = "".join(z for z in rozlozone if not unicodedata.combining(z))
    return goly.replace("ł", "l").replace("Ł", "L").lower()

TABELE_TSV = ["jednostki", "urzedy", "osoby_funkcyjne", "wydzialy", "izby_komornicze",
              "komornicy_dodatkowe", "wlasciwosc_miejscowa", "urzedy_wlasciwosc_miejscowa",
              "urzedy_rachunki", "zakres_spraw_jednostki", "jednostki_identyfikatory",
              "slownik_wlasciwosci_rzeczowej", "biegi_aktualizacji"]

INDEKSY = {
    "jednostki": ["rodzaj", "miejscowosc", "kod_pocztowy", "wojewodztwo", "jednostka_nadrzedna_id"],
    "urzedy": ["rodzaj", "miejscowosc", "kod_pocztowy", "wojewodztwo", "powiat", "gmina",
               "teryt_siedziby", "jednostka_nadrzedna_id", "nip", "regon"],
    "osoby_funkcyjne": ["jednostka_id", "funkcja", "nazwisko"],
    "wydzialy": ["jednostka_id"],
    "wlasciwosc_miejscowa": ["jednostka_id", "nazwa_norm", "teryt"],
    "urzedy_wlasciwosc_miejscowa": ["urzad_id", "nazwa_norm", "teryt"],
    "urzedy_rachunki": ["urzad_id"],
    "komornicy_dodatkowe": ["jednostka_id", "sad_rejonowy_id"],
}

ZAWODY = [("adwokaci", "adwokaci.jsonl"), ("radcowie_prawni", "radcowie_prawni.jsonl"),
          ("notariusze_izby", "notariusze-izby.jsonl"), ("notariusze_kin", "notariusze.jsonl"),
          ("zus_placowki", "zus_placowki.jsonl")]


def bezpieczna(nazwa):
    """Nazwa kolumny do wstawienia w SQL — tylko to, co przyszło z nagłówka i wygląda jak nazwa."""
    czysta = "".join(z for z in (nazwa or "") if z.isalnum() or z == "_")
    return czysta or "kolumna"


def wczytaj_tsv(sciezka):
    if not os.path.exists(sciezka):
        return None, []
    with open(sciezka, encoding="utf-8", newline="") as f:
        czytnik = csv.reader(f, delimiter="\t")
        try:
            naglowek = [bezpieczna(k) for k in next(czytnik)]
        except StopIteration:
            return None, []
        return naglowek, [w for w in czytnik]


def zaladuj_tabele(baza, nazwa, naglowek, wiersze):
    kolumny = ", ".join(f'"{k}" TEXT' for k in naglowek)
    baza.execute(f'DROP TABLE IF EXISTS "{nazwa}"')
    baza.execute(f'CREATE TABLE "{nazwa}" ({kolumny})')
    znaki = ", ".join("?" * len(naglowek))
    baza.executemany(f'INSERT INTO "{nazwa}" VALUES ({znaki})',
                     (w[:len(naglowek)] + [""] * (len(naglowek) - len(w)) for w in wiersze))
    for kol in INDEKSY.get(nazwa, []):
        if kol in naglowek:
            baza.execute(f'CREATE INDEX "ix_{nazwa}_{kol}" ON "{nazwa}"("{kol}")')
    return len(wiersze)


def zaladuj_jsonl(baza, nazwa, sciezka):
    if not os.path.exists(sciezka):
        return 0
    wiersze, klucze = [], []
    widziane = set()
    with open(sciezka, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                o = json.loads(ln)
            except json.JSONDecodeError:
                continue
            for k in o:
                if k not in widziane:
                    widziane.add(k)
                    klucze.append(bezpieczna(k))
            wiersze.append(o)
    if not wiersze:
        return 0
    baza.execute(f'DROP TABLE IF EXISTS "{nazwa}"')
    baza.execute(f'CREATE TABLE "{nazwa}" ({", ".join(chr(34) + k + chr(34) + " TEXT" for k in klucze)})')
    znaki = ", ".join("?" * len(klucze))

    def wartosc(v):
        return v if v is None or isinstance(v, str) else json.dumps(v, ensure_ascii=False)

    baza.executemany(f'INSERT INTO "{nazwa}" VALUES ({znaki})',
                     ([wartosc(o.get(k)) for k in klucze] for o in wiersze))
    return len(wiersze)


def zbuduj(katalog_bazy, katalog_zawodow, plik):
    if os.path.exists(plik):
        os.remove(plik)
    baza = sqlite3.connect(plik)
    baza.execute("PRAGMA journal_mode=OFF")
    metryka = {"tabele": {}, "fts": False}

    for nazwa in TABELE_TSV:
        naglowek, wiersze = wczytaj_tsv(os.path.join(katalog_bazy, f"{nazwa}.tsv"))
        if naglowek:
            metryka["tabele"][nazwa] = zaladuj_tabele(baza, nazwa, naglowek, wiersze)

    if katalog_zawodow:
        for nazwa, plik_zrodlowy in ZAWODY:
            ile = zaladuj_jsonl(baza, nazwa, os.path.join(katalog_zawodow, plik_zrodlowy))
            if ile:
                metryka["tabele"][nazwa] = ile

    # Widoki zgodności z bazą serwowaną przez `api_instytucje.py`. API pyta o nie
    # wprost, więc baza bez nich nie da się podmienić pod działającą usługą:
    # `/komornicy` czyta `v_komornicy`, a `/wydzialy` — `v_wydzialy_pelne`.
    baza.execute("""
        CREATE VIEW v_komornicy AS
        SELECT j.id AS jednostka_id, d.imie_nazwisko,
               j.nazwa AS nazwa_kancelarii, d.numer_kancelarii, d.czy_zastepca,
               d.zastepowany_komornik, d.sad_rejonowy, d.sad_okregowy,
               d.izba_komornicza,
               j.ulica, j.nr_domu, j.kod_pocztowy, j.miejscowosc,
               j.telefon, j.email, j.www, j.epuap,
               d.rachunek_bankowy, d.bank, d.status_kancelarii,
               d.wybor_wierzyciela, d.wybor_wierzyciela_zrodlo,
               j.zrodlo_url, j.pobrano
          FROM jednostki j
          JOIN komornicy_dodatkowe d ON d.jednostka_id = j.id
         WHERE j.aktywna = 1
    """)
    baza.execute("""
        CREATE VIEW v_wydzialy_pelne AS
        SELECT w.id AS wydzial_id, j.id AS jednostka_id, j.rodzaj, j.szczebel,
               j.nazwa AS jednostka, w.numer, w.nazwa AS wydzial, w.rodzaj_spraw,
               s.nazwa AS rodzaj_spraw_nazwa,
               COALESCE(w.ulica, j.ulica)               AS ulica,
               COALESCE(w.nr_domu, j.nr_domu)           AS nr_domu,
               COALESCE(w.kod_pocztowy, j.kod_pocztowy) AS kod_pocztowy,
               COALESCE(w.miejscowosc, j.miejscowosc)   AS miejscowosc,
               j.wojewodztwo,
               COALESCE(w.telefon, j.telefon)           AS telefon,
               COALESCE(w.email, j.email)               AS email,
               w.przewodniczacy, w.zrodlo_url, w.pobrano
          FROM wydzialy w
          JOIN jednostki j ON j.id = w.jednostka_id
          LEFT JOIN slownik_wlasciwosci_rzeczowej s ON s.kod = w.rodzaj_spraw
         WHERE w.aktywna = 1 AND j.aktywna = 1
    """)

    # Widok scalający jednostki i urzędy — pytający nie musi wiedzieć, w której tabeli co leży.
    baza.execute("""
        CREATE VIEW instytucje AS
        SELECT 'jednostki' AS tabela, id, rodzaj, szczebel, nazwa, ulica, nr_domu, kod_pocztowy,
               miejscowosc, wojewodztwo, '' AS powiat, '' AS gmina, '' AS teryt_siedziby,
               telefon, faks, email, www, nip, regon, epuap, '' AS ade, jednostka_nadrzedna_id
        FROM jednostki
        UNION ALL
        SELECT 'urzedy', id, rodzaj, szczebel, nazwa, ulica, nr_domu, kod_pocztowy,
               miejscowosc, wojewodztwo, powiat, gmina, teryt_siedziby,
               telefon, faks, email, www, nip, regon, epuap, ade, jednostka_nadrzedna_id
        FROM urzedy""")

    # `remove_diacritics 2` w unicode61 rozkłada ó→o i ź→z, ale **nie zna ł** — to osobna litera,
    # nie litera z kreską. Bez tego „lodz" nie znajduje Łodzi, a „kozlowo" Kozłowa. Dlatego tekst
    # do szukania normalizujemy sami, a do wyświetlenia trzymamy osobno, nieindeksowany.
    try:
        baza.execute("CREATE VIRTUAL TABLE szukaj USING fts5("
                     "tabela UNINDEXED, id UNINDEXED, nazwa_oryginal UNINDEXED, "
                     "miejscowosc_oryginal UNINDEXED, "
                     "nazwa, miejscowosc, ulica, rodzaj, wojewodztwo, "
                     "tokenize='unicode61 remove_diacritics 2')")
        wiersze_fts = baza.execute(
            "SELECT tabela, id, nazwa, miejscowosc, ulica, nr_domu, rodzaj, wojewodztwo "
            "FROM instytucje").fetchall()
        baza.executemany(
            "INSERT INTO szukaj VALUES (?,?,?,?,?,?,?,?,?)",
            [(t, i, nazwa, msc, bez_ogonkow(nazwa), bez_ogonkow(msc),
              bez_ogonkow(f"{ulica or ''} {nr or ''}".strip()), bez_ogonkow(rodz), bez_ogonkow(woj))
             for t, i, nazwa, msc, ulica, nr, rodz, woj in wiersze_fts])
        metryka["fts"] = True
        metryka["tabele"]["szukaj"] = len(wiersze_fts)
    except sqlite3.OperationalError as blad:
        metryka["fts_powod"] = str(blad)

    baza.commit()
    baza.execute("VACUUM")
    baza.close()
    metryka["rozmiar_b"] = os.path.getsize(plik)
    return metryka


def main():
    p = argparse.ArgumentParser(description="Buduje bazę instytucji w SQLite z plików po scaleniu.")
    p.add_argument("--baza", required=True, help="katalog z jednostki.tsv / urzedy.tsv / …")
    p.add_argument("--zawody", default=None, help="katalog z adwokaci.jsonl / radcowie_prawni.jsonl / …")
    p.add_argument("--plik", required=True, help="docelowy plik .db")
    a = p.parse_args()
    print(json.dumps(zbuduj(a.baza, a.zawody, a.plik), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
