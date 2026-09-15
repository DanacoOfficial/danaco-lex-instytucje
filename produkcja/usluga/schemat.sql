-- Repozytorium Instytucji — schemat bazy /srv/danaco/45-repozytorium-instytucji/instytucje.db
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
