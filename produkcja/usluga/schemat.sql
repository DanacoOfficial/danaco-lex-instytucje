-- Repozytorium Instytucji — schemat warstwy zastanej w produkcja/biezaca/instytucje.db
-- Danaco Core CRS — projekt "repozytorium instytucji", 2026-09-05
-- Zasada: kazdy rekord merytoryczny ma zrodlo_url i pobrano. Braki = NULL.

PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

-- ------------------------------------------------------------------
-- 1. Slownik wlasciwosci RZECZOWEJ (rodzaj spraw wydzialu)
-- ------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS slownik_wlasciwosci_rzeczowej (
    kod    TEXT PRIMARY KEY,
    nazwa  TEXT NOT NULL,
    opis   TEXT
);

-- ------------------------------------------------------------------
-- 2. Jednostki (sady, prokuratury, kancelarie komornicze)
-- ------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS jednostki (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    klucz                 TEXT NOT NULL UNIQUE,   -- klucz naturalny (idempotencja)
    rodzaj                TEXT NOT NULL CHECK (rodzaj IN ('sad','prokuratura','kancelaria_komornicza')),
    szczebel              TEXT CHECK (szczebel IN ('rejonowy','okregowy','apelacyjny','regionalny','krajowy','wojewodzki','najwyzszy','inny')),
    nazwa                 TEXT NOT NULL,
    nazwa_skrocona        TEXT,
    ulica                 TEXT,
    nr_domu               TEXT,
    kod_pocztowy          TEXT,
    miejscowosc           TEXT,
    wojewodztwo           TEXT,
    telefon               TEXT,
    faks                  TEXT,
    email                 TEXT,
    www                   TEXT,
    nip                   TEXT,
    regon                 TEXT,
    epuap                 TEXT,
    jednostka_nadrzedna_id INTEGER REFERENCES jednostki(id) ON DELETE SET NULL,
    zrodlo_url            TEXT,
    pobrano               TEXT,                   -- ISO 8601 UTC
    aktywna               INTEGER NOT NULL DEFAULT 1,
    utworzono             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    zmieniono             TEXT
);
CREATE INDEX IF NOT EXISTS ix_jednostki_miejscowosc ON jednostki(miejscowosc);
CREATE INDEX IF NOT EXISTS ix_jednostki_kod         ON jednostki(kod_pocztowy);
CREATE INDEX IF NOT EXISTS ix_jednostki_nazwa       ON jednostki(nazwa);
CREATE INDEX IF NOT EXISTS ix_jednostki_rodzaj      ON jednostki(rodzaj, szczebel);
CREATE INDEX IF NOT EXISTS ix_jednostki_wojewodztwo ON jednostki(wojewodztwo);
CREATE INDEX IF NOT EXISTS ix_jednostki_nadrzedna   ON jednostki(jednostka_nadrzedna_id);
CREATE INDEX IF NOT EXISTS ix_jednostki_aktywna     ON jednostki(aktywna);

-- ------------------------------------------------------------------
-- 3. Wydzialy
-- ------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS wydzialy (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    jednostka_id  INTEGER NOT NULL REFERENCES jednostki(id) ON DELETE CASCADE,
    klucz         TEXT NOT NULL,                  -- unikalny w obrebie jednostki
    numer         TEXT,                           -- rzymski ("VII") lub arabski ("7")
    numer_arabski INTEGER,                        -- do sortowania, NULL gdy brak
    nazwa         TEXT NOT NULL,
    rodzaj_spraw  TEXT REFERENCES slownik_wlasciwosci_rzeczowej(kod),
    ulica         TEXT,
    nr_domu       TEXT,
    kod_pocztowy  TEXT,
    miejscowosc   TEXT,
    telefon       TEXT,
    faks          TEXT,
    email         TEXT,
    przewodniczacy TEXT,
    zrodlo_url    TEXT,
    pobrano       TEXT,
    aktywna       INTEGER NOT NULL DEFAULT 1,
    utworzono     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    zmieniono     TEXT,
    UNIQUE (jednostka_id, klucz)
);
CREATE INDEX IF NOT EXISTS ix_wydzialy_jednostka   ON wydzialy(jednostka_id);
CREATE INDEX IF NOT EXISTS ix_wydzialy_rodzaj      ON wydzialy(rodzaj_spraw);
CREATE INDEX IF NOT EXISTS ix_wydzialy_miejscowosc ON wydzialy(miejscowosc);
CREATE INDEX IF NOT EXISTS ix_wydzialy_kod         ON wydzialy(kod_pocztowy);
CREATE INDEX IF NOT EXISTS ix_wydzialy_nazwa       ON wydzialy(nazwa);

-- ------------------------------------------------------------------
-- 4. Osoby funkcyjne
-- ------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS osoby_funkcyjne (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    jednostka_id INTEGER NOT NULL REFERENCES jednostki(id) ON DELETE CASCADE,
    klucz        TEXT NOT NULL,                   -- unikalny w obrebie jednostki
    funkcja      TEXT NOT NULL CHECK (funkcja IN (
                    'prezes','wiceprezes','przewodniczacy_wydzialu',
                    'prokurator_rejonowy','prokurator_okregowy','prokurator_regionalny','prokurator_krajowy',
                    'komornik','asesor_komorniczy','kierownik','dyrektor','rzecznik','inna')),
    imie         TEXT,
    nazwisko     TEXT,
    tytul        TEXT,
    od_kiedy     TEXT,
    telefon      TEXT,
    email        TEXT,
    zrodlo_url   TEXT,
    pobrano      TEXT,
    aktywna      INTEGER NOT NULL DEFAULT 1,
    utworzono    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    zmieniono    TEXT,
    UNIQUE (jednostka_id, klucz)
);
CREATE INDEX IF NOT EXISTS ix_osoby_jednostka ON osoby_funkcyjne(jednostka_id);
CREATE INDEX IF NOT EXISTS ix_osoby_funkcja   ON osoby_funkcyjne(funkcja);
CREATE INDEX IF NOT EXISTS ix_osoby_nazwisko  ON osoby_funkcyjne(nazwisko);

-- ------------------------------------------------------------------
-- 5. Wlasciwosc miejscowa (wiele-do-wielu jednostka/wydzial <-> obszar)
-- ------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS wlasciwosc_miejscowa (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    jednostka_id  INTEGER NOT NULL REFERENCES jednostki(id) ON DELETE CASCADE,
    wydzial_id    INTEGER REFERENCES wydzialy(id) ON DELETE CASCADE,   -- NULL = cala jednostka
    rodzaj_obszaru TEXT NOT NULL CHECK (rodzaj_obszaru IN ('gmina','powiat','miejscowosc','dzielnica','wojewodztwo')),
    nazwa_obszaru TEXT NOT NULL,
    nazwa_norm    TEXT NOT NULL,                  -- do klucza naturalnego i wyszukiwania
    teryt         TEXT,
    zrodlo_url    TEXT,
    pobrano       TEXT,
    aktywna       INTEGER NOT NULL DEFAULT 1,
    utworzono     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    zmieniono     TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_wlasciwosc
    ON wlasciwosc_miejscowa(jednostka_id, IFNULL(wydzial_id,0), rodzaj_obszaru, nazwa_norm);
CREATE INDEX IF NOT EXISTS ix_wlasciwosc_obszar    ON wlasciwosc_miejscowa(nazwa_norm);
CREATE INDEX IF NOT EXISTS ix_wlasciwosc_teryt     ON wlasciwosc_miejscowa(teryt);
CREATE INDEX IF NOT EXISTS ix_wlasciwosc_jednostka ON wlasciwosc_miejscowa(jednostka_id);
CREATE INDEX IF NOT EXISTS ix_wlasciwosc_wydzial   ON wlasciwosc_miejscowa(wydzial_id);

-- ------------------------------------------------------------------
-- 6. Rejestr biegow aktualizacji
-- ------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS biegi_aktualizacji (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    rodzaj    TEXT NOT NULL,      -- np. 'sady','prokuratury','komornicy','wlasciwosc'
    start     TEXT NOT NULL,
    koniec    TEXT,
    nowe      INTEGER NOT NULL DEFAULT 0,
    zmienione INTEGER NOT NULL DEFAULT 0,
    usuniete  INTEGER NOT NULL DEFAULT 0,
    blad      TEXT,
    uwagi     TEXT
);
CREATE INDEX IF NOT EXISTS ix_biegi_rodzaj ON biegi_aktualizacji(rodzaj, start);

-- ------------------------------------------------------------------
-- 7. Widoki pomocnicze dla serwisow
-- ------------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_wydzialy_pelne AS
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
WHERE w.aktywna = 1 AND j.aktywna = 1;

-- ==================================================================
-- CZESC 4 (pkt 36): pelny DDL bazy scalonej zebrany w jednym pliku.
-- Wersja schematu: 2026.09.19 (metryka `schemat_wersja`; usluga
-- porownuje ja z baza przy starcie, pkt 98). Warstwy: katalogowa,
-- scalona (karty i dzieci), warstwa zastana rozszerzona, indeks i
-- wyszukiwarka. Wszystko IF NOT EXISTS — bezpieczne obok sekcji wyzej.
-- ==================================================================

-- Tabele
CREATE TABLE IF NOT EXISTS katalog (
    tree TEXT PRIMARY KEY, grupa TEXT, podgrupa TEXT, rodzaj TEXT,
    kolejnosc INTEGER, liczba INTEGER, zrodlo TEXT
);
CREATE TABLE IF NOT EXISTS karty (
    id INTEGER PRIMARY KEY, tree TEXT, rodzaj_zastany TEXT, szczebel TEXT, kategoria TEXT,
    nazwa TEXT, nazwa_glowna TEXT, nazwa_norm TEXT, nazwa_skrocona TEXT,
    grupa TEXT, podgrupa TEXT, rodzaj TEXT,
    ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT, miejscowosc_norm TEXT,
    wojewodztwo TEXT, powiat TEXT, gmina TEXT, teryt_siedziby TEXT,
    telefon TEXT, faks TEXT, email TEXT, www TEXT, epuap TEXT,
    edoreczenia TEXT, nip TEXT, regon TEXT, rachunki TEXT, uwagi TEXT,
    jednostka_nadrzedna_id INTEGER, tabela_zastana TEXT, id_zastany TEXT,
    zrodlo_id INTEGER, kind TEXT, zrodlo_url TEXT, zrodla TEXT, tekst TEXT
, telefon_zrodlowy TEXT, faks_zrodlowy TEXT, teryt_jednostki TEXT, teryt_miejscowosci TEXT, szerokosc REAL, dlugosc REAL, dokladnosc_polozenia TEXT, zrodlo_polozenia TEXT, potwierdzono TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS komorki (
    id INTEGER PRIMARY KEY, instytucja_id INTEGER, numer TEXT, nazwa TEXT, nazwa_norm TEXT,
    rodzaj_spraw TEXT, rodzaj_spraw_nazwa TEXT, ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT,
    telefon TEXT, faks TEXT, email TEXT, www TEXT, przewodniczacy TEXT,
    uwagi TEXT, jednostka_odwolawcza_id INTEGER, komorka_odwolawcza_id INTEGER, zrodla TEXT
);
CREATE TABLE IF NOT EXISTS osoby (
    id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT, funkcja_norm TEXT,
    kieruje INTEGER, tytul TEXT, imie TEXT, nazwisko TEXT, od_kiedy TEXT,
    telefon TEXT, email TEXT, zrodlo_url TEXT
);
CREATE TABLE IF NOT EXISTS wlasciwosc (
    instytucja_id INTEGER, obszar TEXT, rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT
);
CREATE TABLE IF NOT EXISTS rachunki (
    instytucja_id INTEGER, rodzaj_rachunku TEXT, numer TEXT, opis TEXT
);
CREATE TABLE IF NOT EXISTS powiazania (
    instytucja_id INTEGER, cel_id INTEGER, rola TEXT, cel_nazwa TEXT
);
CREATE TABLE IF NOT EXISTS slowa (
    klucz TEXT, instytucja_id INTEGER, waga INTEGER,
    PRIMARY KEY (klucz, instytucja_id)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS slowa_pelne (
    slowo TEXT, instytucja_id INTEGER, PRIMARY KEY (slowo, instytucja_id)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS "urzedy" ("id" TEXT, "klucz" TEXT, "rodzaj" TEXT, "szczebel" TEXT, "nazwa" TEXT, "nazwa_skrocona" TEXT, "ulica" TEXT, "nr_domu" TEXT, "kod_pocztowy" TEXT, "miejscowosc" TEXT, "wojewodztwo" TEXT, "telefon" TEXT, "faks" TEXT, "email" TEXT, "www" TEXT, "nip" TEXT, "regon" TEXT, "epuap" TEXT, "jednostka_nadrzedna_id" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "aktywna" TEXT, "utworzono" TEXT, "zmieniono" TEXT, "kategoria" TEXT, "powiat" TEXT, "gmina" TEXT, "teryt_siedziby" TEXT, "ade" TEXT, "krs" TEXT, "nip_jst" TEXT, "regon_jst" TEXT, "teryt_jst" TEXT, "id_zrodlowe" TEXT, "kpp_id" TEXT, "zrodla_uzupelniajace" TEXT, "stan_danych" TEXT, "uwagi" TEXT);
CREATE TABLE IF NOT EXISTS "izby_komornicze" ("id" TEXT, "nazwa" TEXT, "miejscowosc" TEXT, "kod_pocztowy" TEXT, "obszar_sad_apelacyjny" TEXT, "telefon" TEXT, "email" TEXT, "www" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT);
CREATE TABLE IF NOT EXISTS "komornicy_dodatkowe" ("jednostka_id" TEXT, "izba_komornicza" TEXT, "sad_apelacyjny_obszar" TEXT, "sad_okregowy" TEXT, "sad_rejonowy" TEXT, "rewir" TEXT, "numer_kancelarii" TEXT, "siedziba_kancelarii" TEXT, "imie_nazwisko" TEXT, "czy_zastepca" TEXT, "zastepowany_komornik" TEXT, "rachunek_bankowy" TEXT, "bank" TEXT, "telefony" TEXT, "emaile" TEXT, "status_kancelarii" TEXT, "wybor_wierzyciela" TEXT, "wybor_wierzyciela_zrodlo" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "sad_rejonowy_id" TEXT);
CREATE TABLE IF NOT EXISTS "urzedy_wlasciwosc_miejscowa" ("id" TEXT, "urzad_id" TEXT, "rodzaj_obszaru" TEXT, "nazwa_obszaru" TEXT, "nazwa_norm" TEXT, "teryt" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "aktywna" TEXT, "utworzono" TEXT, "uwagi" TEXT);
CREATE TABLE IF NOT EXISTS "urzedy_rachunki" ("urzad_id" TEXT, "kod_urzedu" TEXT, "nazwa_urzedu" TEXT, "rodzaj_rachunku" TEXT, "numer_rachunku" TEXT, "zrodlo_url" TEXT, "stan_danych" TEXT, "pobrano" TEXT);
CREATE TABLE IF NOT EXISTS "zakres_spraw_jednostki" ("jednostka_id" TEXT, "zakres_spraw" TEXT, "rodzaje_spraw" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT);
CREATE TABLE IF NOT EXISTS "jednostki_identyfikatory" ("jednostka_id" TEXT, "teryt_siedziby" TEXT, "ade" TEXT, "krs" TEXT, "kpp_id" TEXT, "kpp_status" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT);
CREATE TABLE IF NOT EXISTS "adwokaci" ("id" TEXT, "url" TEXT, "nazwisko" TEXT, "imie" TEXT, "imie2" TEXT, "miejscowosc" TEXT, "izba" TEXT, "status" TEXT, "pobrano" TEXT, "numer_wpisu" TEXT, "email" TEXT, "miejsca_wykonywania" TEXT, "zrodlo" TEXT);
CREATE TABLE IF NOT EXISTS "radcowie_prawni" ("nazwisko" TEXT, "imiona" TEXT, "numer_wpisu" TEXT, "izba" TEXT, "miejscowosc" TEXT, "status" TEXT, "strona" TEXT, "zrodlo" TEXT, "pobrano" TEXT);
CREATE TABLE IF NOT EXISTS "notariusze_izby" ("klucz" TEXT, "izba" TEXT, "imie" TEXT, "nazwisko" TEXT, "imie_nazwisko" TEXT, "adres_kancelarii" TEXT, "telefon" TEXT, "faks" TEXT, "email" TEXT, "zrodlo" TEXT, "pobrano" TEXT);
CREATE TABLE IF NOT EXISTS "notariusze_kin" ("klucz" TEXT, "izba" TEXT, "imie_nazwisko" TEXT, "wspolnicy_spolki" TEXT, "adres_kancelarii" TEXT, "telefon" TEXT, "faks" TEXT, "email" TEXT, "zrodlo" TEXT, "pobrano" TEXT);
CREATE TABLE IF NOT EXISTS "zus_placowki" ("nazwa" TEXT, "nadrzedna" TEXT, "kod_miejscowosc" TEXT, "ulica" TEXT, "telefon_jawny" TEXT, "telefon_centrum_obslugi" TEXT, "telefon_placowki_z_komentarza_html" TEXT, "faks_z_komentarza_html" TEXT, "zasieg" TEXT, "ade" TEXT, "uwaga" TEXT, "zrodlo" TEXT, "pobrano" TEXT);
CREATE TABLE IF NOT EXISTS skroty (
    skrot TEXT NOT NULL, rozwiniecie TEXT NOT NULL, uwaga TEXT,
    PRIMARY KEY (skrot, rozwiniecie)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS metryka (klucz TEXT PRIMARY KEY, wartosc TEXT) WITHOUT ROWID;
CREATE VIRTUAL TABLE IF NOT EXISTS karty_szukaj USING fts5(
    nazwa, miejscowosc, rodzaj, osoby, tresc,
    content='', tokenize='unicode61 remove_diacritics 2'
);
CREATE VIRTUAL TABLE IF NOT EXISTS szukaj USING fts5(tabela UNINDEXED, id UNINDEXED, nazwa_oryginal UNINDEXED, miejscowosc_oryginal UNINDEXED, nazwa, miejscowosc, ulica, rodzaj, wojewodztwo, tokenize='unicode61 remove_diacritics 2');
CREATE TABLE IF NOT EXISTS karty_katalog (
    karta_id INTEGER NOT NULL,
    tree TEXT NOT NULL,
    glowna INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (karta_id, tree)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS terminy_zaskarzenia (
            tryb TEXT PRIMARY KEY, nazwa TEXT NOT NULL, termin TEXT NOT NULL,
            liczony_od TEXT NOT NULL, podstawa_prawna TEXT NOT NULL, uwaga TEXT
        ) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS sciezki_odwolawcze (
            id INTEGER PRIMARY KEY,
            instytucja_id INTEGER NOT NULL,
            wariant INTEGER NOT NULL,
            krok INTEGER NOT NULL,
            warunek TEXT,
            tryb TEXT NOT NULL,
            organ_id INTEGER,
            organ_nazwa TEXT NOT NULL,
            podstawa_prawna TEXT NOT NULL,
            pewnosc TEXT NOT NULL,
            uwaga TEXT
        );
CREATE TABLE IF NOT EXISTS podstawy_prawne (
    instytucja_id INTEGER NOT NULL,
    eli TEXT NOT NULL,
    jednostka_redakcyjna TEXT NOT NULL DEFAULT '',
    tytul TEXT, adres_publikacyjny TEXT, rocznik INTEGER, pozycja INTEGER,
    data_ogloszenia TEXT, data_wejscia_w_zycie TEXT, zrodlo_daty TEXT,
    status TEXT, w_mocy INTEGER, tekst_jednolity_dla TEXT,
    zakres TEXT, nazwa_w_akcie TEXT, pobrano TEXT,
    PRIMARY KEY (instytucja_id, eli, jednostka_redakcyjna)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS przedrostki_nazw (
    przedrostek TEXT NOT NULL,
    instytucja_id INTEGER NOT NULL,
    ranga REAL NOT NULL,
    PRIMARY KEY (przedrostek, instytucja_id)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS opisy_rodzajow (
    rodzaj    TEXT PRIMARY KEY,
    sprawy    TEXT NOT NULL,
    potocznie TEXT NOT NULL DEFAULT ''
);

-- Indeksy
CREATE INDEX IF NOT EXISTS i_inst_tree ON karty(tree);
CREATE INDEX IF NOT EXISTS i_inst_miejsce ON karty(miejscowosc_norm);
CREATE INDEX IF NOT EXISTS i_inst_nadrzedna ON karty(jednostka_nadrzedna_id);
CREATE INDEX IF NOT EXISTS i_inst_zastany ON karty(tabela_zastana, id_zastany);
CREATE INDEX IF NOT EXISTS i_kom_inst ON komorki(instytucja_id);
CREATE INDEX IF NOT EXISTS i_osoby_inst ON osoby(instytucja_id);
CREATE INDEX IF NOT EXISTS i_osoby_nazwisko ON osoby(nazwisko);
CREATE INDEX IF NOT EXISTS i_wlasc_inst ON wlasciwosc(instytucja_id);
CREATE INDEX IF NOT EXISTS i_rach_inst ON rachunki(instytucja_id);
CREATE INDEX IF NOT EXISTS i_pow_inst ON powiazania(instytucja_id);
CREATE INDEX IF NOT EXISTS "ix_jednostki_rodzaj" ON "jednostki"("rodzaj");
CREATE INDEX IF NOT EXISTS "ix_jednostki_miejscowosc" ON "jednostki"("miejscowosc");
CREATE INDEX IF NOT EXISTS "ix_jednostki_kod_pocztowy" ON "jednostki"("kod_pocztowy");
CREATE INDEX IF NOT EXISTS "ix_jednostki_wojewodztwo" ON "jednostki"("wojewodztwo");
CREATE INDEX IF NOT EXISTS "ix_jednostki_jednostka_nadrzedna_id" ON "jednostki"("jednostka_nadrzedna_id");
CREATE INDEX IF NOT EXISTS "ix_urzedy_rodzaj" ON "urzedy"("rodzaj");
CREATE INDEX IF NOT EXISTS "ix_urzedy_miejscowosc" ON "urzedy"("miejscowosc");
CREATE INDEX IF NOT EXISTS "ix_urzedy_kod_pocztowy" ON "urzedy"("kod_pocztowy");
CREATE INDEX IF NOT EXISTS "ix_urzedy_wojewodztwo" ON "urzedy"("wojewodztwo");
CREATE INDEX IF NOT EXISTS "ix_urzedy_powiat" ON "urzedy"("powiat");
CREATE INDEX IF NOT EXISTS "ix_urzedy_gmina" ON "urzedy"("gmina");
CREATE INDEX IF NOT EXISTS "ix_urzedy_teryt_siedziby" ON "urzedy"("teryt_siedziby");
CREATE INDEX IF NOT EXISTS "ix_urzedy_jednostka_nadrzedna_id" ON "urzedy"("jednostka_nadrzedna_id");
CREATE INDEX IF NOT EXISTS "ix_urzedy_nip" ON "urzedy"("nip");
CREATE INDEX IF NOT EXISTS "ix_urzedy_regon" ON "urzedy"("regon");
CREATE INDEX IF NOT EXISTS "ix_osoby_funkcyjne_jednostka_id" ON "osoby_funkcyjne"("jednostka_id");
CREATE INDEX IF NOT EXISTS "ix_osoby_funkcyjne_funkcja" ON "osoby_funkcyjne"("funkcja");
CREATE INDEX IF NOT EXISTS "ix_osoby_funkcyjne_nazwisko" ON "osoby_funkcyjne"("nazwisko");
CREATE INDEX IF NOT EXISTS "ix_wydzialy_jednostka_id" ON "wydzialy"("jednostka_id");
CREATE INDEX IF NOT EXISTS "ix_komornicy_dodatkowe_jednostka_id" ON "komornicy_dodatkowe"("jednostka_id");
CREATE INDEX IF NOT EXISTS "ix_komornicy_dodatkowe_sad_rejonowy_id" ON "komornicy_dodatkowe"("sad_rejonowy_id");
CREATE INDEX IF NOT EXISTS "ix_wlasciwosc_miejscowa_jednostka_id" ON "wlasciwosc_miejscowa"("jednostka_id");
CREATE INDEX IF NOT EXISTS "ix_wlasciwosc_miejscowa_nazwa_norm" ON "wlasciwosc_miejscowa"("nazwa_norm");
CREATE INDEX IF NOT EXISTS "ix_wlasciwosc_miejscowa_teryt" ON "wlasciwosc_miejscowa"("teryt");
CREATE INDEX IF NOT EXISTS "ix_urzedy_wlasciwosc_miejscowa_urzad_id" ON "urzedy_wlasciwosc_miejscowa"("urzad_id");
CREATE INDEX IF NOT EXISTS "ix_urzedy_wlasciwosc_miejscowa_nazwa_norm" ON "urzedy_wlasciwosc_miejscowa"("nazwa_norm");
CREATE INDEX IF NOT EXISTS "ix_urzedy_wlasciwosc_miejscowa_teryt" ON "urzedy_wlasciwosc_miejscowa"("teryt");
CREATE INDEX IF NOT EXISTS "ix_urzedy_rachunki_urzad_id" ON "urzedy_rachunki"("urzad_id");
CREATE INDEX IF NOT EXISTS karty_katalog_tree ON karty_katalog(tree);
CREATE INDEX IF NOT EXISTS i_inst_nazwa_norm ON karty(nazwa_norm);
CREATE INDEX IF NOT EXISTS i_inst_regon ON karty(regon);
CREATE INDEX IF NOT EXISTS i_inst_nip ON karty(nip);
CREATE INDEX IF NOT EXISTS i_sciezki_inst ON sciezki_odwolawcze(instytucja_id, wariant, krok);
CREATE INDEX IF NOT EXISTS i_podst_inst ON podstawy_prawne(instytucja_id);
CREATE INDEX IF NOT EXISTS i_inst_polozenie ON karty(szerokosc, dlugosc);
CREATE UNIQUE INDEX IF NOT EXISTS i_sciezki_jednoznacznie ON sciezki_odwolawcze(instytucja_id, wariant, krok, tryb);
CREATE INDEX IF NOT EXISTS i_przedrostki_ranga
    ON przedrostki_nazw(przedrostek, ranga);
CREATE INDEX IF NOT EXISTS i_wlasc_teryt ON wlasciwosc(teryt);
CREATE INDEX IF NOT EXISTS i_wlasc_obszar ON wlasciwosc(obszar);
CREATE INDEX IF NOT EXISTS i_karty_teryt_powiat ON karty(substr(COALESCE(NULLIF(teryt_jednostki,''),teryt_siedziby),1,4), rodzaj);

-- Widoki
CREATE VIEW IF NOT EXISTS v_komornicy AS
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
         WHERE j.aktywna = 1;
CREATE VIEW IF NOT EXISTS instytucje AS
        SELECT 'jednostki' AS tabela, id, rodzaj, szczebel, nazwa, ulica, nr_domu, kod_pocztowy,
               miejscowosc, wojewodztwo, '' AS powiat, '' AS gmina, '' AS teryt_siedziby,
               telefon, faks, email, www, nip, regon, epuap, '' AS ade, jednostka_nadrzedna_id
        FROM jednostki
        UNION ALL
        SELECT 'urzedy', id, rodzaj, szczebel, nazwa, ulica, nr_domu, kod_pocztowy,
               miejscowosc, wojewodztwo, powiat, gmina, teryt_siedziby,
               telefon, faks, email, www, nip, regon, epuap, ade, jednostka_nadrzedna_id
        FROM urzedy;
