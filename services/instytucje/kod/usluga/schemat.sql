-- Schemat bazy instytucji Danaco LEX — jedyny, wierny DDL (pkt 36).
-- Wygenerowany ze schematu produkcji i uzupełniony o świadome zmiany części 4:
--  * klucze obce, NOT NULL i CHECK na tabelach scalonych (pkt 34);
--  * tabela wlasciwosc_rzeczowa i pole zakres_dane (pkt 13, 14);
--  * indeksy UNIQUE ux_*_tresc z IFNULL przeciw dubletom (pkt 18).
-- Oba tory (pusta baza z tego pliku i zbuduj_baze ze źródła) budują z niego.
-- Zmiany scalenia (zmiany wymagane między częściami, wersja 2026.09.19.1):
--  * `telefon_dopisek`, `faks_dopisek` w kartach, komórkach i osobach — dopisek
--    numeru (wewnętrzny, objaśnienie) obok numeru kanonicznego (część 5, pkt 101);
--  * `zrodlo_domena` karty — domena źródła instytucjonalnego do stopki (część 6, pkt 102);
--  * indeksy filtrów obszaru i TERYT kart; zbędny `i_sciezki_inst` zdjęty — pokrywa go
--    `i_sciezki_jednoznacznie` (część 6, pkt 37).

CREATE TABLE katalog (
    tree TEXT PRIMARY KEY, grupa TEXT, podgrupa TEXT, rodzaj TEXT,
    kolejnosc INTEGER, liczba INTEGER, zrodlo TEXT
);
CREATE TABLE karty (
    id INTEGER PRIMARY KEY, tree TEXT, rodzaj_zastany TEXT, szczebel TEXT, kategoria TEXT,
    nazwa TEXT, nazwa_glowna TEXT, nazwa_norm TEXT, nazwa_skrocona TEXT,
    grupa TEXT, podgrupa TEXT, rodzaj TEXT,
    ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT, miejscowosc_norm TEXT,
    wojewodztwo TEXT, powiat TEXT, gmina TEXT, teryt_siedziby TEXT,
    telefon TEXT, faks TEXT, email TEXT, www TEXT, epuap TEXT,
    edoreczenia TEXT, nip TEXT, regon TEXT, rachunki TEXT, uwagi TEXT,
    jednostka_nadrzedna_id INTEGER, tabela_zastana TEXT, id_zastany TEXT,
    zrodlo_id INTEGER, kind TEXT, zrodlo_url TEXT, zrodla TEXT, tekst TEXT
, telefon_zrodlowy TEXT, faks_zrodlowy TEXT, teryt_jednostki TEXT, teryt_miejscowosci TEXT, szerokosc REAL, dlugosc REAL, dokladnosc_polozenia TEXT, zrodlo_polozenia TEXT, potwierdzono TEXT NOT NULL DEFAULT '', telefon_dopisek TEXT, faks_dopisek TEXT, zrodlo_domena TEXT);
CREATE TABLE komorki (
    id INTEGER PRIMARY KEY,
    instytucja_id INTEGER NOT NULL REFERENCES karty(id), numer TEXT, nazwa TEXT, nazwa_norm TEXT,
    rodzaj_spraw TEXT, rodzaj_spraw_nazwa TEXT, ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT,
    telefon TEXT, faks TEXT, email TEXT, www TEXT, przewodniczacy TEXT,
    uwagi TEXT, jednostka_odwolawcza_id INTEGER, komorka_odwolawcza_id INTEGER, zrodla TEXT,
    telefon_dopisek TEXT, faks_dopisek TEXT
);
CREATE TABLE osoby (
    id INTEGER PRIMARY KEY,
    instytucja_id INTEGER NOT NULL REFERENCES karty(id), funkcja TEXT, funkcja_norm TEXT,
    kieruje INTEGER, tytul TEXT, imie TEXT, nazwisko TEXT, od_kiedy TEXT,
    telefon TEXT, email TEXT, zrodlo_url TEXT, telefon_dopisek TEXT
);
CREATE TABLE wlasciwosc (
    instytucja_id INTEGER NOT NULL REFERENCES karty(id),
    obszar TEXT, rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT,
    -- Właściwość rzeczowa (zakres spraw) leży w osobnej tabeli (pkt 14).
    CHECK (IFNULL(rodzaj_obszaru,'') <> 'zakres spraw')
);
CREATE TABLE wlasciwosc_rzeczowa (
    instytucja_id INTEGER NOT NULL REFERENCES karty(id),
    obszar TEXT, teryt TEXT,
    -- `zakres` to treść opisowa, `zakres_dane` — ustrukturyzowana lista rodzajów
    -- spraw wydzielona z doklejonej tablicy JSON (pkt 13).
    zakres TEXT, zakres_dane TEXT,
    CHECK (zakres_dane IS NULL OR substr(zakres_dane,1,1) = '[')
);
CREATE TABLE rachunki (
    instytucja_id INTEGER NOT NULL REFERENCES karty(id), rodzaj_rachunku TEXT, numer TEXT, opis TEXT
);
CREATE TABLE powiazania (
    instytucja_id INTEGER NOT NULL REFERENCES karty(id), cel_id INTEGER, rola TEXT, cel_nazwa TEXT
);
CREATE TABLE slowa (
    klucz TEXT, instytucja_id INTEGER, waga INTEGER,
    PRIMARY KEY (klucz, instytucja_id)
) WITHOUT ROWID;
CREATE TABLE slowa_pelne (
    slowo TEXT, instytucja_id INTEGER, PRIMARY KEY (slowo, instytucja_id)
) WITHOUT ROWID;
CREATE TABLE "jednostki" ("id" TEXT, "klucz" TEXT, "rodzaj" TEXT, "szczebel" TEXT, "nazwa" TEXT, "nazwa_skrocona" TEXT, "ulica" TEXT, "nr_domu" TEXT, "kod_pocztowy" TEXT, "miejscowosc" TEXT, "wojewodztwo" TEXT, "telefon" TEXT, "faks" TEXT, "email" TEXT, "www" TEXT, "nip" TEXT, "regon" TEXT, "epuap" TEXT, "jednostka_nadrzedna_id" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "aktywna" TEXT, "utworzono" TEXT, "zmieniono" TEXT);
CREATE TABLE "urzedy" ("id" TEXT, "klucz" TEXT, "rodzaj" TEXT, "szczebel" TEXT, "nazwa" TEXT, "nazwa_skrocona" TEXT, "ulica" TEXT, "nr_domu" TEXT, "kod_pocztowy" TEXT, "miejscowosc" TEXT, "wojewodztwo" TEXT, "telefon" TEXT, "faks" TEXT, "email" TEXT, "www" TEXT, "nip" TEXT, "regon" TEXT, "epuap" TEXT, "jednostka_nadrzedna_id" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "aktywna" TEXT, "utworzono" TEXT, "zmieniono" TEXT, "kategoria" TEXT, "powiat" TEXT, "gmina" TEXT, "teryt_siedziby" TEXT, "ade" TEXT, "krs" TEXT, "nip_jst" TEXT, "regon_jst" TEXT, "teryt_jst" TEXT, "id_zrodlowe" TEXT, "kpp_id" TEXT, "zrodla_uzupelniajace" TEXT, "stan_danych" TEXT, "uwagi" TEXT);
CREATE TABLE "osoby_funkcyjne" ("id" TEXT, "jednostka_id" TEXT, "tabela" TEXT, "klucz" TEXT, "funkcja" TEXT, "imie" TEXT, "nazwisko" TEXT, "tytul" TEXT, "od_kiedy" TEXT, "telefon" TEXT, "email" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "aktywna" TEXT, "utworzono" TEXT, "zmieniono" TEXT);
CREATE TABLE "wydzialy" ("id" TEXT, "jednostka_id" TEXT, "klucz" TEXT, "numer" TEXT, "numer_arabski" TEXT, "nazwa" TEXT, "rodzaj_spraw" TEXT, "ulica" TEXT, "nr_domu" TEXT, "kod_pocztowy" TEXT, "miejscowosc" TEXT, "telefon" TEXT, "faks" TEXT, "email" TEXT, "przewodniczacy" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "aktywna" TEXT, "utworzono" TEXT, "zmieniono" TEXT);
CREATE TABLE "izby_komornicze" ("id" TEXT, "nazwa" TEXT, "miejscowosc" TEXT, "kod_pocztowy" TEXT, "obszar_sad_apelacyjny" TEXT, "telefon" TEXT, "email" TEXT, "www" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT);
CREATE TABLE "komornicy_dodatkowe" ("jednostka_id" TEXT, "izba_komornicza" TEXT, "sad_apelacyjny_obszar" TEXT, "sad_okregowy" TEXT, "sad_rejonowy" TEXT, "rewir" TEXT, "numer_kancelarii" TEXT, "siedziba_kancelarii" TEXT, "imie_nazwisko" TEXT, "czy_zastepca" TEXT, "zastepowany_komornik" TEXT, "rachunek_bankowy" TEXT, "bank" TEXT, "telefony" TEXT, "emaile" TEXT, "status_kancelarii" TEXT, "wybor_wierzyciela" TEXT, "wybor_wierzyciela_zrodlo" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "sad_rejonowy_id" TEXT);
CREATE TABLE "wlasciwosc_miejscowa" ("id" TEXT, "jednostka_id" TEXT, "wydzial_id" TEXT, "rodzaj_obszaru" TEXT, "nazwa_obszaru" TEXT, "nazwa_norm" TEXT, "teryt" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "aktywna" TEXT, "utworzono" TEXT, "zmieniono" TEXT);
CREATE TABLE "urzedy_wlasciwosc_miejscowa" ("id" TEXT, "urzad_id" TEXT, "rodzaj_obszaru" TEXT, "nazwa_obszaru" TEXT, "nazwa_norm" TEXT, "teryt" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT, "aktywna" TEXT, "utworzono" TEXT, "uwagi" TEXT);
CREATE TABLE "urzedy_rachunki" ("urzad_id" TEXT, "kod_urzedu" TEXT, "nazwa_urzedu" TEXT, "rodzaj_rachunku" TEXT, "numer_rachunku" TEXT, "zrodlo_url" TEXT, "stan_danych" TEXT, "pobrano" TEXT);
CREATE TABLE "zakres_spraw_jednostki" ("jednostka_id" TEXT, "zakres_spraw" TEXT, "rodzaje_spraw" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT);
CREATE TABLE "jednostki_identyfikatory" ("jednostka_id" TEXT, "teryt_siedziby" TEXT, "ade" TEXT, "krs" TEXT, "kpp_id" TEXT, "kpp_status" TEXT, "zrodlo_url" TEXT, "pobrano" TEXT);
CREATE TABLE "slownik_wlasciwosci_rzeczowej" ("kod" TEXT, "nazwa" TEXT, "opis" TEXT);
CREATE TABLE "biegi_aktualizacji" ("id" TEXT, "rodzaj" TEXT, "start" TEXT, "koniec" TEXT, "nowe" TEXT, "zmienione" TEXT, "usuniete" TEXT, "blad" TEXT, "uwagi" TEXT);
CREATE TABLE "adwokaci" ("id" TEXT, "url" TEXT, "nazwisko" TEXT, "imie" TEXT, "imie2" TEXT, "miejscowosc" TEXT, "izba" TEXT, "status" TEXT, "pobrano" TEXT, "numer_wpisu" TEXT, "email" TEXT, "miejsca_wykonywania" TEXT, "zrodlo" TEXT);
CREATE TABLE "radcowie_prawni" ("nazwisko" TEXT, "imiona" TEXT, "numer_wpisu" TEXT, "izba" TEXT, "miejscowosc" TEXT, "status" TEXT, "strona" TEXT, "zrodlo" TEXT, "pobrano" TEXT);
CREATE TABLE "notariusze_izby" ("klucz" TEXT, "izba" TEXT, "imie" TEXT, "nazwisko" TEXT, "imie_nazwisko" TEXT, "adres_kancelarii" TEXT, "telefon" TEXT, "faks" TEXT, "email" TEXT, "zrodlo" TEXT, "pobrano" TEXT);
CREATE TABLE "notariusze_kin" ("klucz" TEXT, "izba" TEXT, "imie_nazwisko" TEXT, "wspolnicy_spolki" TEXT, "adres_kancelarii" TEXT, "telefon" TEXT, "faks" TEXT, "email" TEXT, "zrodlo" TEXT, "pobrano" TEXT);
CREATE TABLE "zus_placowki" ("nazwa" TEXT, "nadrzedna" TEXT, "kod_miejscowosc" TEXT, "ulica" TEXT, "telefon_jawny" TEXT, "telefon_centrum_obslugi" TEXT, "telefon_placowki_z_komentarza_html" TEXT, "faks_z_komentarza_html" TEXT, "zasieg" TEXT, "ade" TEXT, "uwaga" TEXT, "zrodlo" TEXT, "pobrano" TEXT);
CREATE TABLE skroty (
    skrot TEXT NOT NULL, rozwiniecie TEXT NOT NULL, uwaga TEXT,
    PRIMARY KEY (skrot, rozwiniecie)) WITHOUT ROWID;
CREATE TABLE metryka (klucz TEXT PRIMARY KEY, wartosc TEXT) WITHOUT ROWID;
CREATE TABLE karty_katalog (
    karta_id INTEGER NOT NULL REFERENCES karty(id),
    tree TEXT NOT NULL,
    glowna INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (karta_id, tree)
) WITHOUT ROWID;
CREATE TABLE terminy_zaskarzenia (
            tryb TEXT PRIMARY KEY, nazwa TEXT NOT NULL, termin TEXT NOT NULL,
            liczony_od TEXT NOT NULL, podstawa_prawna TEXT NOT NULL, uwaga TEXT
        ) WITHOUT ROWID
        ;
CREATE TABLE sciezki_odwolawcze (
            id INTEGER PRIMARY KEY,
            instytucja_id INTEGER NOT NULL REFERENCES karty(id),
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
CREATE TABLE podstawy_prawne (
    instytucja_id INTEGER NOT NULL REFERENCES karty(id),
    eli TEXT NOT NULL,
    jednostka_redakcyjna TEXT NOT NULL DEFAULT '',
    tytul TEXT, adres_publikacyjny TEXT, rocznik INTEGER, pozycja INTEGER,
    data_ogloszenia TEXT, data_wejscia_w_zycie TEXT, zrodlo_daty TEXT,
    status TEXT, w_mocy INTEGER, tekst_jednolity_dla TEXT,
    zakres TEXT, nazwa_w_akcie TEXT, pobrano TEXT,
    PRIMARY KEY (instytucja_id, eli, jednostka_redakcyjna)
) WITHOUT ROWID;
CREATE TABLE przedrostki_nazw (
    przedrostek TEXT NOT NULL,
    instytucja_id INTEGER NOT NULL,
    ranga REAL NOT NULL,
    PRIMARY KEY (przedrostek, instytucja_id)
) WITHOUT ROWID;
CREATE TABLE opisy_rodzajow (
    rodzaj    TEXT PRIMARY KEY,
    sprawy    TEXT NOT NULL,
    potocznie TEXT NOT NULL DEFAULT ''
);

CREATE VIRTUAL TABLE karty_szukaj USING fts5(
    nazwa, miejscowosc, rodzaj, osoby, tresc,
    content='', tokenize='unicode61 remove_diacritics 2'
);
CREATE VIRTUAL TABLE szukaj USING fts5(tabela UNINDEXED, id UNINDEXED, nazwa_oryginal UNINDEXED, miejscowosc_oryginal UNINDEXED, nazwa, miejscowosc, ulica, rodzaj, wojewodztwo, tokenize='unicode61 remove_diacritics 2');

CREATE INDEX i_inst_tree ON karty(tree);
CREATE INDEX i_inst_miejsce ON karty(miejscowosc_norm);
CREATE INDEX i_inst_nadrzedna ON karty(jednostka_nadrzedna_id);
CREATE INDEX i_inst_zastany ON karty(tabela_zastana, id_zastany);
CREATE INDEX i_kom_inst ON komorki(instytucja_id);
CREATE INDEX i_osoby_inst ON osoby(instytucja_id);
CREATE INDEX i_osoby_nazwisko ON osoby(nazwisko);
CREATE INDEX i_wlasc_inst ON wlasciwosc(instytucja_id);
CREATE INDEX i_rach_inst ON rachunki(instytucja_id);
CREATE INDEX i_pow_inst ON powiazania(instytucja_id);
CREATE INDEX "ix_jednostki_rodzaj" ON "jednostki"("rodzaj");
CREATE INDEX "ix_jednostki_miejscowosc" ON "jednostki"("miejscowosc");
CREATE INDEX "ix_jednostki_kod_pocztowy" ON "jednostki"("kod_pocztowy");
CREATE INDEX "ix_jednostki_wojewodztwo" ON "jednostki"("wojewodztwo");
CREATE INDEX "ix_jednostki_jednostka_nadrzedna_id" ON "jednostki"("jednostka_nadrzedna_id");
CREATE INDEX "ix_urzedy_rodzaj" ON "urzedy"("rodzaj");
CREATE INDEX "ix_urzedy_miejscowosc" ON "urzedy"("miejscowosc");
CREATE INDEX "ix_urzedy_kod_pocztowy" ON "urzedy"("kod_pocztowy");
CREATE INDEX "ix_urzedy_wojewodztwo" ON "urzedy"("wojewodztwo");
CREATE INDEX "ix_urzedy_powiat" ON "urzedy"("powiat");
CREATE INDEX "ix_urzedy_gmina" ON "urzedy"("gmina");
CREATE INDEX "ix_urzedy_teryt_siedziby" ON "urzedy"("teryt_siedziby");
CREATE INDEX "ix_urzedy_jednostka_nadrzedna_id" ON "urzedy"("jednostka_nadrzedna_id");
CREATE INDEX "ix_urzedy_nip" ON "urzedy"("nip");
CREATE INDEX "ix_urzedy_regon" ON "urzedy"("regon");
CREATE INDEX "ix_osoby_funkcyjne_jednostka_id" ON "osoby_funkcyjne"("jednostka_id");
CREATE INDEX "ix_osoby_funkcyjne_funkcja" ON "osoby_funkcyjne"("funkcja");
CREATE INDEX "ix_osoby_funkcyjne_nazwisko" ON "osoby_funkcyjne"("nazwisko");
CREATE INDEX "ix_wydzialy_jednostka_id" ON "wydzialy"("jednostka_id");
CREATE INDEX "ix_komornicy_dodatkowe_jednostka_id" ON "komornicy_dodatkowe"("jednostka_id");
CREATE INDEX "ix_komornicy_dodatkowe_sad_rejonowy_id" ON "komornicy_dodatkowe"("sad_rejonowy_id");
CREATE INDEX "ix_wlasciwosc_miejscowa_jednostka_id" ON "wlasciwosc_miejscowa"("jednostka_id");
CREATE INDEX "ix_wlasciwosc_miejscowa_nazwa_norm" ON "wlasciwosc_miejscowa"("nazwa_norm");
CREATE INDEX "ix_wlasciwosc_miejscowa_teryt" ON "wlasciwosc_miejscowa"("teryt");
CREATE INDEX "ix_urzedy_wlasciwosc_miejscowa_urzad_id" ON "urzedy_wlasciwosc_miejscowa"("urzad_id");
CREATE INDEX "ix_urzedy_wlasciwosc_miejscowa_nazwa_norm" ON "urzedy_wlasciwosc_miejscowa"("nazwa_norm");
CREATE INDEX "ix_urzedy_wlasciwosc_miejscowa_teryt" ON "urzedy_wlasciwosc_miejscowa"("teryt");
CREATE INDEX "ix_urzedy_rachunki_urzad_id" ON "urzedy_rachunki"("urzad_id");
CREATE INDEX karty_katalog_tree ON karty_katalog(tree);
CREATE INDEX i_inst_nazwa_norm ON karty(nazwa_norm);
CREATE INDEX i_inst_regon ON karty(regon);
CREATE INDEX i_inst_nip ON karty(nip);
CREATE INDEX i_inst_wojewodztwo ON karty(wojewodztwo);
CREATE INDEX i_inst_powiat ON karty(powiat);
CREATE INDEX i_inst_grupa ON karty(grupa);
CREATE INDEX i_inst_podgrupa ON karty(podgrupa);
CREATE INDEX i_inst_teryt_siedziby ON karty(teryt_siedziby);
CREATE INDEX i_inst_teryt_jednostki ON karty(teryt_jednostki);
CREATE INDEX i_inst_teryt_miejscowosci ON karty(teryt_miejscowosci);
CREATE INDEX i_podst_inst ON podstawy_prawne(instytucja_id);
CREATE INDEX i_inst_polozenie ON karty(szerokosc, dlugosc);
CREATE UNIQUE INDEX i_sciezki_jednoznacznie ON sciezki_odwolawcze(instytucja_id, wariant, krok, tryb);
CREATE INDEX i_przedrostki_ranga
    ON przedrostki_nazw(przedrostek, ranga);
CREATE INDEX i_wlasc_teryt ON wlasciwosc(teryt);
CREATE INDEX i_wlasc_obszar ON wlasciwosc(obszar);
CREATE INDEX i_karty_teryt_powiat ON karty(substr(COALESCE(NULLIF(teryt_jednostki,''),teryt_siedziby),1,4), rodzaj);
-- Świadome indeksy UNIQUE przeciw dubletom treści (pkt 18); IFNULL obejmuje NULL-e.
CREATE UNIQUE INDEX ux_powiazania_tresc ON powiazania (IFNULL(instytucja_id,''), IFNULL(cel_id,''), IFNULL(rola,''), IFNULL(cel_nazwa,''));
CREATE UNIQUE INDEX ux_rachunki_tresc ON rachunki (IFNULL(instytucja_id,''), IFNULL(rodzaj_rachunku,''), IFNULL(numer,''), IFNULL(opis,''));
CREATE UNIQUE INDEX ux_komorki_tresc ON komorki (IFNULL(instytucja_id,''), IFNULL(numer,''), IFNULL(nazwa,''));
CREATE UNIQUE INDEX ux_wlasciwosc_tresc ON wlasciwosc (IFNULL(instytucja_id,''), IFNULL(obszar,''), IFNULL(rodzaj_obszaru,''), IFNULL(teryt,''));
CREATE INDEX i_wlasc_rzecz_inst ON wlasciwosc_rzeczowa (instytucja_id);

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
         WHERE j.aktywna = 1;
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
         WHERE w.aktywna = 1 AND j.aktywna = 1;
CREATE VIEW instytucje AS
        SELECT 'jednostki' AS tabela, id, rodzaj, szczebel, nazwa, ulica, nr_domu, kod_pocztowy,
               miejscowosc, wojewodztwo, '' AS powiat, '' AS gmina, '' AS teryt_siedziby,
               telefon, faks, email, www, nip, regon, epuap, '' AS ade, jednostka_nadrzedna_id
        FROM jednostki
        UNION ALL
        SELECT 'urzedy', id, rodzaj, szczebel, nazwa, ulica, nr_domu, kod_pocztowy,
               miejscowosc, wojewodztwo, powiat, gmina, teryt_siedziby,
               telefon, faks, email, www, nip, regon, epuap, ade, jednostka_nadrzedna_id
        FROM urzedy;
