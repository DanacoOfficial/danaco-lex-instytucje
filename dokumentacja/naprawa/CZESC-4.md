---
name: CZESC-4
description: Raport wykonawcy części 4 — źródło prawdy, potok, schemat; dowody, zmiany wymagane u innych, kroki dla scalającego
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport części orkiestracji planu naprawczego (K5)
---

# Część 4 — Źródło prawdy, potok, schemat

Gałąź `naprawa/4-zrodlo-prawdy`, katalog pracy `.galezie/czesc-4`, od rewizji
`a4ba596`. Kopia bazy do testów zdjęta wedle K1 (backup SQLite, tylko odczyt
produkcji). Testy: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` —
części własne zielone; pełny bieg repozytorium **313 passed**. Kontrola:
`ruff check kod produkcja` — czysto; `shellcheck kod/scalanie/zloz_baze.sh` — czysto.

Rdzeń części — nowy pakiet `kod/zrodlo/` — realizuje jedyne źródło prawdy:
wersjonowane pliki danych w układzie drzewa, z których buduje się baza. Dowód
najważniejszy (warunek warty 91): baza zbudowana z wypisu produkcji jest
treściowo równa produkcji.

## Wypis produkcji (warunek warty 91)

Wypis wykonany do `/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-4/zrodlo-prawdy/`
(poza gitem kodu, K2): gałęzie z kartami w plikach `instytucje.jsonl`, gdzie
jeden wiersz to jedna instytucja z dziećmi (komórki, osoby, właściwość, rachunki,
droga odwoławcza, podstawy) i z jej warstwą zastaną 8772; rejestry i słowniki oraz
wiersze zastane bez karty w `_tabele/`; `katalog.json` z drzewem gałęzi. Indeks
słowny i wyszukiwarki nie są wypisywane — potok odtwarza je regułą przy budowie.

Budowa bazy z tego wypisu i porównanie treści tabela po tabeli
(`test_rownosc_produkcji`, na kopii produkcji): **45 z 46 tabel zgodnych co do
odcisku treści** — karty i wszystkie dzieci (komórki, osoby, właściwość,
rachunki, powiązania, podstawy), cała warstwa zastana (urzędy, jednostki,
wydziały, osoby funkcyjne, adwokaci, radcowie…), indeks słowny i pełnotekstowy
(`slowa`, `slowa_pelne`, `karty_szukaj`, `szukaj`). Jedyna różnica —
`przedrostki_nazw` — to indeks podpowiedzi, który produkcja trzyma
nieodświeżony, bo `zbuduj_przedrostki` nie był wpięty w potok (pkt 22);
budowa ze źródła daje wartość wedle bieżącej reguły. To nie utrata danych,
tylko naprawa.

## Pozycje planu

| poz. | stan | dowód |
|---|---|---|
| **89** źródło prawdy | wykonane | `kod/zrodlo/wypis_zrodla.py`; wypis 189 gałęzi / 27 460 kart do `.dane-robocze/czesc-4/zrodlo-prawdy`; jedna instytucja jeden wiersz z wydziałami, osobami, właściwością, drogą odwoławczą, rachunkami, podstawami; karta z kilku gałęzi raz + odesłania (`test_karta_w_wielu_galeziach_zapisana_raz`); nazwy katalogów bez polskich znaków i spacji (`uklad.sciezka_galezi`); `katalog.json` z grupami i gałęziami |
| **90** potok tylko ze źródła | wykonane | `kod/zrodlo/buduj.py` buduje bazę **wyłącznie** ze źródła prawdy; `zloz_baze.sh` nie czyta `produkcja/`. Warstwa zastana 8772 (urzedy/jednostki/izby_komornicze/wydzialy/osoby_funkcyjne/wlasciwosc_miejscowa) powstaje z wierszy instytucji, z polami kontaktowymi wziętymi z karty — 8772 i 8773 podają te same dane (`test_zastana_z_wierszy_i_ujednolicenie`, `test_warstwa_zastana_z_wierszy_z_polami_karty`, `test_zmiana_telefonu_karty_widoczna_w_urzedy`; na kopii produkcji `test_tresc_byte_w_byte_poza_swiadomymi`). Wiersze zastane bez karty (19 urzędów) przechowane w `zastana_bez_karty` (`test_urzedy_bez_karty_zachowane`) |
| **91** warta produkcja == źródło | wykonane (mechanizm i dowód) | `odcisk_tabeli`/`zbuduj_baze` + `test_rownosc_produkcji` (6 prób) dowodzą równości; sama **warta w bramce** to plik części 1 — patrz „Zmiany wymagane u innych” |
| **96** zapis w obu kierunkach | wykonane | `kod/zrodlo/zestaw.py` `zastosuj_zestaw` nanosi zestaw zmian na źródło z bramką na „przed", zapisuje rewizję do `rewizje.jsonl`, zwraca jej numer (`test_zestaw`); `zbuduj_baze(cel, rewizja=...)` zapisuje rewizję źródła w metryce bazy wydanej |
| **36** DDL w jednym pliku + wersja | wykonane w torze wydania; `scal_bazy.main` niedomknięty — decyzja Operatora nr 1 | `produkcja/usluga/schemat.sql` zebrany w jeden plik — pełny, wierny DDL produkcji, **bez `IF NOT EXISTS`** (`grep -c 'IF NOT EXISTS' produkcja/usluga/schemat.sql` = 0), nagłówek z numerem wersji; `schemat_wersja` w metryce (`scal_bazy.WERSJA_SCHEMATU`, `test_wersja_schematu_w_metryce`, `test_schemat_sql_zgodny_z_zbuduj_baze`). Niedomknięte w torze importu (`scal_bazy.main`) — poz. 5 „Poprawki zakresowe — runda 1”. Skutki dla `instytucje_db.py` części 7 (brak `IF NOT EXISTS`, brak klucza na `slownik_wlasciwosci_rzeczowej(kod)`) — patrz „Zmiany wymagane u innych” |
| **18** dublety + UNIQUE | wykonane w torze wydania | tor wydania `zbuduj_baze` odduble w pamięci przed `INSERT` (`buduj.DEDUP`), a `schemat.sql` zakłada `ux_*_tresc` z `IFNULL` dla `powiazania`, `rachunki`, `komorki`, `wlasciwosc`; na bazie z `zbuduj_baze(ZP)` dubli `powiazania`/`rachunki` 0, NULL w kluczu `powiazania` 0. Legacy `scal_bazy.scal_dublety_i_zaloz_unique` te same nazwy indeksów (`test_schemat_dedup`). `urzedy.klucz` (puste/zdublowane) — dane warstwy zastanej, naprawa ze źródła w części 5 |
| **19** `--zrodla` w parserze | wykonane | `scal_bazy.main` przyjmuje `--zrodla`; test dymny `main()` (`test_main_dymny`, 2 próby) |
| **22** `zbuduj_przedrostki` w potoku | wykonane | wpięte w `scal_bazy.main` i w `po_korektach.py`; wynik w wyjściu biegu; różnica `przedrostki_nazw` wobec produkcji to właśnie skutek dawnego braku |
| **25** heredoki → pliki `.py` | wykonane | kroki po korektach wyniesione z heredoców do modułu `kod/scalanie/po_korektach.py`; `zloz_baze.sh` **nie woła** `po_korektach.py` (`grep -c po_korektach kod/scalanie/zloz_baze.sh` = 0) — moduł uruchamiają wyłącznie testy (patrz „Uwagi dla agenta domykającego” rundy 1). Heredoki u innych — poz. 7 „Poprawki zakresowe — runda 1” |
| **26** zaszyta data | wykonane | `zloz_baze.sh` bierze katalog kierownictwa po nazwie (`polozenia.najnowsze_kierownictwo`), bez wpisanego dnia; `scal_bazy` nie ustawia `stan_na` przy pustym `--zrodla` |
| **101** formaty kanoniczne + warta | wykonane | `kod/zrodlo/formaty.py`: wzory telefonu/e-maila/NIP/REGON/TERYT, rozdzielnik `; `, `warta_formatow` bada każdą tabelę źródła — karty, warstwę zastaną i rejestry zawodów (`test_formaty`, w tym `test_warta_warstwa_zastana_i_rejestry`). Na bazie z `zbuduj_baze(ZP)` warta wskazała **12 264 pola niezgodne w 29 kolumnach**: m.in. `karty.telefon` 2 816, `komorki.telefon` 2 100, `notariusze_izby.telefon` 1 933, `urzedy.telefon` 1 248, `komornicy_dodatkowe.telefony` 628, `notariusze_kin.telefon` 505, `zus_placowki.faks_z_komentarza_html` 315, `karty.teryt_jednostki` 314, `notariusze_izby.email` 236, `komornicy_dodatkowe.emaile` 72, `karty.email` 17, `adwokaci.email` 9, `karty.regon` 2 (= pkt 17) — dane do naprawy w części 5, warta nie kasuje |
| **34** klucze obce, NOT NULL, CHECK | wykonane | FK (`REFERENCES karty(id)`), `NOT NULL` na kluczach dzieci i `CHECK` (rozdział `wlasciwosc`, kształt `zakres_dane`) w `produkcja/usluga/schemat.sql`; tor wydania `zbuduj_baze` buduje bazę spełniającą te więzy (`test_wiezy_spelnione_na_bazie_ze_zrodla`; na kopii produkcji `foreign_key_check` bez kolizji). Wstawienia w `scal_bazy.py` do `wlasciwosc`/`wlasciwosc_rzeczowa` nazwane. Szczegóły — „Poprawki zakresowe — runda 1” poz. 8 |
| **14** rozdział właściwości | wykonane | rozdział w wierszu źródła i w budowie: miejscowa w `wlasciwosc`, rzeczowa (`rodzaj_obszaru = zakres spraw`) w `wlasciwosc_rzeczowa` (`uklad._rozdziel_wlasciwosc`, `buduj`, `wczytaj`); wstawienia nazwane; `CHECK` pilnuje rozdziału (`test_wlasciwosc_rozdzielona`). Konsumenci pozycyjni u innych — w „Zmiany wymagane u innych” |
| **13** pole ustrukturyzowane `zakres` | wykonane | 377 wierszy `zakres spraw` niesie tablicę JSON w polu `zakres`; wydzielona do kolumny `zakres_dane` bez utraty treści (`uklad.rozdziel_zakres`, złożenie `opis + surowa tablica` odtwarza wejście co do znaku); `CHECK (zakres_dane IS NULL OR substr(zakres_dane,1,1)='[')` (`test_wlasciwosc_rozdzielona`). Uzupełnienie treści pustych zakresów to dane (część 5) |
| **`wytwor/` → `ROBOCZE`** | wykonane | `zloz_baze.sh` używa `robocze/` przez `polozenia.robocze` zamiast `wytwor/`; ścieżki nie wpisane na sztywno (K4) |
| **testy potoku** | wykonane | 50 prób części 4 (kod/zrodlo/testy — 37, kod/scalanie/testy — 13), wszystkie zielone; w tym dowód równości na kopii produkcji. Rozbicie i przyrost rundy 1 — w sekcji „Poprawki zakresowe — runda 1” |

## Wytworzone dane

- Wypis źródła prawdy: `.dane-robocze/czesc-4/zrodlo-prawdy/` (175 MB, poza gitem kodu).
  Odtwarzalny poleceniem `python3 kod/zrodlo/wypis_zrodla.py --baza <produkcja> --korzen <cel>`.
- Nie wytworzono zestawów zmian (to części 3 i 5); część 4 dostarcza mechanizm ich stosowania.

## Zmiany wymagane u innych

| plik | właściciel | zmiana |
|---|---|---|
| `kod/aktualizacja/bramka_bazy.py` | część 1 | wpiąć wartę 91: zbudować bazę ze źródła (`kod.zrodlo.zbuduj_baze`) i porównać odciski tabel z kandydatem (`kod.zrodlo.odcisk_tabeli`); rozjazd = zarzut. Wpiąć `kod.zrodlo.formaty.warta_formatow` jako wartę formatów (pkt 101) |
| `kod/korekty/pola_tekstowe.py` | część 8 | `kanoniczny_telefon` łączy numery rozdzielnikiem `, ` — ujednolicić na `; ` zgodnie z formatem kanonicznym (pkt 101); dziś 1 500+ pól ma `, `, 616 `; ` |
| `kod/ustawienia.py` (nowy) | część 2 | dodać `ROBOCZE`, `KATALOG_POBRAN`, `ZRODLO_PRAWDY` — `kod/scalanie/polozenia.py` i `kod/zrodlo` odczytają je zamiast domyślnych |
| `kod/szukaj/*`, `kod/podglad/zbuduj_podglad.py` | część 6 | dla pkt 13/14: przejść z pozycyjnych `INSERT INTO wlasciwosc VALUES (?,?,?,?,?)` na kolumny nazwane, przyjąć kolumnę `zakres_dane` i rozdział miejscowa/rzeczowa |
| `produkcja/usluga/instytucje_db.py` | część 7 | dla pkt 34 uzgodnić FK/NOT NULL/CHECK; dla pełni pkt 90 rozważyć, by `urzedy`/`jednostki` stały się pochodną kart |
| `produkcja/usluga/instytucje_db.py` (`utworz_schemat`) | część 7 | **regresja od zmiany `schemat.sql` w tej gałęzi** (pkt 36). `schemat.sql` jest teraz jedynym wiernym DDL produkcji: bez `IF NOT EXISTS` i bez klucza na `slownik_wlasciwosci_rzeczowej(kod)` (produkcja go nie ma). Wskutek tego `BazaInstytucji(nowa_pusta)` pada `ON CONFLICT clause does not match any PRIMARY KEY or UNIQUE constraint`, a na istniejącej bazie `table katalog already exists` (na `main`/`5449aaa` pusta baza otwierała się bez błędu). Dwie zmiany w `instytucje_db.py`: (1) `utworz_schemat` nie może wołać `executescript(schemat.sql)` na istniejącej bazie — wykonać DDL tylko na pustej (np. warunek na `SELECT count(*) FROM sqlite_master WHERE type='table'`); (2) upsert `ON CONFLICT(kod)` do `slownik_wlasciwosci_rzeczowej` wymaga unikatu na `kod` — założyć `CREATE UNIQUE INDEX IF NOT EXISTS ux_slownik_rzeczowej_kod ON slownik_wlasciwosci_rzeczowej(kod)` przed upsertem albo zmienić zapis (`INSERT OR REPLACE` po założeniu unikatu). Alternatywnie przywrócić zgodność w `schemat.sql`, ale kolidowałoby to z „jednym wiernym DDL bez `IF NOT EXISTS`” (pkt 36, wiersz 36) |
| `kod/szukaj/bieg_wydajnosci.sh:18` | część 6 | heredok z logiką Pythona (pkt 25) — wynieść blok `python3 - <<'KONIEC' … KONIEC` (pomiar wydajności) do pliku `kod/szukaj/bieg_wydajnosci.py` i wołać `python3 kod/szukaj/bieg_wydajnosci.py "$USLUGA" "$RAPORT"` |
| `kod/aktualizacja/podglad_przedsionka.sh:28` | część 7 | heredok z logiką Pythona (pkt 25) — wynieść blok `python3 - "$KANDYDAT" "$PODGLAD" <<'PY' … PY` (znacznik warstwy podglądu) do pliku `.py` własnego części 7 i wołać go zamiast heredoca; jeśli część 7 usuwa `podglad_przedsionka.sh`, odnotować to zamiast wynoszenia |

## Kroki dla agenta scalającego

1. Docelowe położenie źródła prawdy to `dane/zrodlo-prawdy/` (repozytorium danych, część 5/75); dziś wypis leży w `.dane-robocze/czesc-4/zrodlo-prawdy/`. Przy scaleniu przenieść wypis do `dane/` i ustawić `ZRODLO_PRAWDY` w `kod/ustawienia.py`.
2. Zestawy zmian części 3 i 5 stosować w źródle prawdy przez `kod.zrodlo.zastosuj_zestaw(sciezka, zatwierdzajacy, powod)` — nie ręcznie w bazie.
3. Pierwsze wydanie budować przez `kod.zrodlo.zbuduj_baze(cel, rewizja)` (baza pochodna źródła), nie starym torem z drzewa wi.lex.pl.
4. `dublety_scalone`, `przedrostki_podpowiedzi`, `schemat_wersja` doszły do wyjścia/metryki — uwzględnić w manifeście wydania (część 2).

## Kroki wymagające decyzji Operatora

Dwie wcześniejsze pozycje zdjęte (runda 1): rozdział warstwy zastanej rozstrzyga
już `WYMAGANIA-STALE.md` 2.2 i pkt 90 (warstwa budowana z wierszy instytucji —
nie jest decyzją Operatora), a kolejność wdrożenia pkt 34/14/13 wobec pozostałych
części należy do agenta scalającego, nie do Operatora.

1. **Wycofanie starego importera `scal_bazy.main` (domknięcie pkt 36/5).** Tor
   wydania (`zbuduj_baze`) czyta jedyny plik DDL `produkcja/usluga/schemat.sql`.
   `scal_bazy.main` — jednorazowy import z drzewa wi.lex.pl — trzyma własną stałą
   `SCHEMAT` (karty-strona bez `NOT NULL`/`FK`; warstwę zastaną kopiuje z bazy
   wejściowej) i nie jest już wołany przez `zloz_baze.sh` (tylko przez testy).
   Zniesienie tej stałej (jeden DDL dla obu torów) oznacza wycofanie importera —
   to zadanie „martwy kod” po orkiestracji, nie zmiana w bezpiecznym zakresie
   części 4. Do rozstrzygnięcia: czy i kiedy usunąć `scal_bazy.main` po pierwszym
   wydaniu ze źródła prawdy.

## Weryfikacja — runda 1: do poprawy

Weryfikator części 4, 19.09.2026, rewizja sprawdzana `2c2e71d`. **Werdykt: do poprawy.**

### Co sprawdzono i potwierdzono

- Zakazy K2: `main` = `a4ba596011c505c80ddb22c6ecff8b63c9e11270`, `git status --short` głównego
  katalogu pusty; SHA-256 produkcji `ea15f534…29fd1` bez zmian; `ExecMainStartTimestamp`
  obu usług bez zmian (14:48:16 i 14:47:35 UTC). Zmienione pliki (`git diff --name-only
  a4ba596..HEAD`) należą wyłącznie do części 4 (K3) plus raport; danych instytucji w gicie brak.
- Testy na świeżej kopii bazy wedle K1: `pytest -q` — **294 passed**, bez pominięć;
  `ruff check kod produkcja` — czysto; `shellcheck kod/scalanie/zloz_baze.sh` — czysto.
- Dowód równości (pkt 91) odtworzony niezależnie: świeży wypis produkcji jest identyczny
  z `.dane-robocze/czesc-4/zrodlo-prawdy` (`diff -rq` bez różnic); baza zbudowana z wypisu
  różni się od produkcji wyłącznie `przedrostki_nazw` (72 903 → 72 908). Tę samą wartość
  daje `scal_bazy.zbuduj_przedrostki` puszczone na kopii produkcji, więc różnica wynika
  z reguły (pkt 22).
- Zgodne: 19, 22, 26, 91 (mechanizm i dowód; samą wartę wpina część 1), `wytwor/` → `robocze/`.

### Zarzuty

Każdy zarzut da się sprawdzić poleceniem. Ścieżka `ZP` oznacza
`/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-4/zrodlo-prawdy`.

1. **Pkt 89 — droga odwoławcza poza wierszem instytucji; dane i reguły nierozdzielone.**
   Wiersz `instytucje.jsonl` ma tylko klucze `karta, komorki, osoby, wlasciwosc, rachunki,
   powiazania, podstawy_prawne, galezie`. Tabela `sciezki_odwolawcze` (66 393 wiersze,
   każdy z `instytucja_id` istniejącej karty) leży osobno w `ZP/_tabele/sciezki_odwolawcze.jsonl`.
   Wynik reguł korekt (drogi odwoławcze i pozostałe warstwy wyliczane) oraz bloby indeksu FTS
   `szukaj` z 8772 (`ZP/_tabele/szukaj_*.jsonl`, base64) są przechowywane jako dane. To
   przeczy rozdziałowi „dane w plikach źródła, reguły wyliczające jako kod potoku” z pkt 89
   i opisowi w `kod/zrodlo/uklad.py`. `katalog.json` wymienia w `tabele_pomocnicze` każdą
   tabelę `szukaj_*` dwa razy (wzorzec `LIKE ? || '_%'` w `kolumny_cienia`, a do tego tabele
   cienia trafiają też przez `tabele_do_zapisania`).
   *Sprawdzenie:* zbiór kluczy wszystkich wierszy `ZP/**/instytucje.jsonl` obejmuje drogę
   odwoławczą; w `ZP/_tabele/` nie ma `sciezki_odwolawcze.jsonl` ani `szukaj_*.jsonl`;
   `zbuduj_baze` odtwarza indeks `szukaj` regułą, a warstwy wyliczane — kodem potoku, albo
   raport wskazuje, która warstwa jest daną i dlaczego; `tabele_pomocnicze` bez powtórzeń.
2. **Pkt 90 — warstwa zastana nadal jest niezależną kopią; podana przyczyna nieprawdziwa.**
   Tabele `urzedy`, `jednostki`, `izby_komornicze`, `wydzialy`, `osoby_funkcyjne`,
   `wlasciwosc_miejscowa`, `urzedy_*`, `jednostki_identyfikatory`, `zakres_spraw_jednostki`
   i `komornicy_dodatkowe` leżą w osobnych plikach `ZP/_tabele/`. Powiązanie z kartą 1:1
   już jest w danych: `karty.tabela_zastana`/`id_zastany` obejmuje 19 004 z 19 023 wierszy
   `urzedy`, 3 306 z 3 306 wierszy `jednostki` i 11 z 11 wierszy `izby_komornicze`.
   Zbudowanie tabel 8772 z wierszy instytucji, przy zachowaniu ich nazw i kolumn, to praca
   w `buduj.py` i `wypis_zrodla.py`, czyli w części 4. Nie wymaga ani zmiany modelu 8772
   (część 7), ani decyzji Operatora — Operator już rozstrzygnął sprawę w
   `WYMAGANIA-STALE.md` 2.2 i w pkt 90.
   *Rozjazd odtworzony:* zestaw `{"tabela":"karty","klucz":2213,"pole":"telefon",
   "przed":"+48 71 365 24 00","po":"+48 22 111 11 11",…}` → w bazie zbudowanej karta 2213
   ma nowy numer, a `urzedy` o `id='100001'` (ta sama instytucja) nadal stary. 8773 i 8772
   podają więc różne dane.
   Ponadto `kod/scalanie/zloz_baze.sh` nadal bierze produkcję jako wejście
   (`ZASTANA="${2:-produkcja/biezaca/instytucje.db}"`) i drzewo wi.lex.pl — to dokładnie
   wada „`zloz_baze.sh:7`” z sekcji A1 planu. Potok ma przez to dwa tory budowy.
   *Sprawdzenie:* po tym samym zestawie `SELECT telefon FROM urzedy WHERE id='100001'`
   w bazie z `zbuduj_baze` daje `+48 22 111 11 11`. Raport opisuje, co dzieje się z 19
   urzędami bez karty. `zloz_baze.sh` nie czyta `produkcja/` i buduje przez
   `kod.zrodlo.zbuduj_baze`, albo raport podaje wprost, który tor jest potokiem i kiedy
   drugi znika. Z „decyzji Operatora” znika pozycja 1.
3. **Pkt 96 — zestaw zmian obsługuje wyłącznie pola tabeli `karty`.**
   - Zmiany `komorki` i `osoby` są odrzucane („wymaga lokatora wiersza”), choć obie tabele mają
     własny `id INTEGER PRIMARY KEY`. Zmiany warstwy zastanej i tabel pomocniczych również
     są odrzucane. W ten sposób do źródła prawdy nie trafią podmiany z biegu dla wydziałów
     i osób funkcyjnych (pkt 93–94, termin 27.12.2026) ani poprawki części 5 (pkt 12, 13, 15,
     16, 18). Próba: `komorki` id 1 i `osoby` id 6763 → odrzucone.
   - Pole nieistniejące przechodzi: `{"tabela":"karty","klucz":2213,"pole":"telefonn",
     "przed":"",…}` → liczone jako „naniesione”, wpisane do `rewizje.jsonl`, a w bazie nie
     zmienia niczego.
   - Rewizja to skrót z (czas, zatwierdzający, liczba zmian), a nie rewizja w repozytorium
     danych, której wymaga pkt 96 („rewizja w repozytorium z datą i zatwierdzającym”). Nie
     powstaje żadne zatwierdzenie gita, nawet gdy katalog źródła jest repozytorium.
   - Plik gałęzi jest przepisywany w miejscu (`open(…, "w")`), więc przerwanie w trakcie
     zapisu niszczy dane gałęzi.
   *Sprawdzenie:* testy, w których zmiana `komorki`/`osoby` (po `id`) i `urzedy`/`jednostki`
   (po kluczu) jest naniesiona i widoczna po `zbuduj_baze`; pole spoza kolumn tabeli trafia
   do odrzuconych z powodem; w repozytorium git `zastosuj_zestaw` tworzy zatwierdzenie
   z opisem (co, kto, kiedy, powód) i zwraca jego skrót; zapis idzie przez plik tymczasowy
   i `os.replace`.
4. **Pkt 18 (schemat) — scalanie dubli i UNIQUE nie działa na torze, którym ma powstać
   pierwsze wydanie.** `scal_dublety_i_zaloz_unique` działa tylko w `scal_bazy.main`.
   Baza z `zbuduj_baze(ZP)` ma 31 dubli w `powiazania` i nie ma żadnego indeksu `ux_*`. Sam
   wypis też przechowuje te dublety (31 w `powiazania`, 2 w `rachunki`). Dla `komorki`
   i `wlasciwosc` nie założono UNIQUE nigdzie — zdanie raportu „UNIQUE w docelowym
   `schemat.sql`” jest nieprawdziwe (`grep -n UNIQUE produkcja/usluga/schemat.sql` nie
   pokazuje nic dla tych tabel). Poza tym 5 527 wierszy `powiazania` ma NULL w kolumnach
   klucza, więc UNIQUE ich nie chroni.
   *Sprawdzenie:* w bazie z `zbuduj_baze(ZP)` zapytanie `SELECT sum(n-1) FROM (SELECT
   count(*) n FROM powiazania GROUP BY instytucja_id,cel_id,rola,cel_nazwa HAVING n>1)` zwraca
   0 albo NULL; `ux_powiazania_tresc`, `ux_rachunki_tresc` i UNIQUE na kluczach `komorki`
   i `wlasciwosc` są obecne; NULL-e ujęte przez `IFNULL` (jak w `ux_wlasciwosc`).
5. **Pkt 36 — `schemat.sql` nie jest jedynym i wiernym DDL-em.** Pusta baza zbudowana ze
   `schemat.sql` różni się od produkcji w 6 tabelach: `jednostki`, `wydzialy`,
   `osoby_funkcyjne` (brak kolumny `tabela`), `wlasciwosc_miejscowa`, `biegi_aktualizacji`
   i `slownik_wlasciwosci_rzeczowej` (typy, NOT NULL). Powodem jest stara sekcja pliku,
   która definiuje je wcześniej z `IF NOT EXISTS`. W pliku brakuje też `ux_*_tresc`, które
   zakłada `scal_bazy`. Żaden tor budowy nie korzysta z pliku: `scal_bazy` ma własny
   `SCHEMAT`, `zbuduj_baze` czyta `ZP/schemat.json`, co daje trzy źródła DDL. Baza
   z `zbuduj_baze` nie ma `schemat_wersja` w `metryka`, więc sprawdzenie z pkt 98 odrzuci
   bazę zbudowaną wskazanym torem.
   *Sprawdzenie:* test porównujący `PRAGMA table_info` i indeksy pustej bazy ze
   `schemat.sql` z bazą z `zbuduj_baze` (różnice tylko zamierzone, wymienione w raporcie);
   oba tory budują z jednego pliku; `SELECT wartosc FROM metryka WHERE klucz='schemat_wersja'`
   w bazie z `zbuduj_baze` daje `WERSJA_SCHEMATU`.
6. **Pkt 101 — warta obejmuje tylko 6 pól tabeli `karty`.** Poza wartą zostają pola
   niekanoniczne: `komorki.telefon` 2 100, `komorki.faks` 861, `osoby.telefon` 14,
   `jednostki.telefon` 6 i `urzedy.telefon` 2. E-mail nie jest sprawdzany wcale (4
   niezgodne w `karty.email`), choć jest polem filtru wyszukiwarki (pkt 39). Pkt 101
   wymaga jednego formatu dla każdego pola źródła prawdy.
   *Sprawdzenie:* `warta_formatow` zgłasza pola z formatem kanonicznym we wszystkich
   tabelach źródła (karty, komórki, osoby, warstwa zastana), także e-mail; test na te tabele.
7. **Pkt 25 — heredoki z logiką Pythona zostały w innych skryptach i raport o nich
   milczy:** `kod/szukaj/bieg_wydajnosci.sh:18` (część 6) i
   `kod/aktualizacja/podglad_przedsionka.sh:28` (część 7).
   *Sprawdzenie:* oba pliki są w „Zmianach wymaganych u innych” z właścicielem i dokładną
   zmianą (albo z adnotacją o planowanym usunięciu `podglad_przedsionka.sh`).
8. **Pkt 13, 14, 34 — przyczyna niewykonania nieprawdziwa; w plikach części nie zrobiono
   nic.** W kodzie produkcyjnym pozycyjne `INSERT INTO wlasciwosc VALUES (?,?,?,?,?)` stoi
   wyłącznie w `kod/scalanie/scal_bazy.py:995,1003`, czyli w pliku części 4. Moduły korekt
   części 8 wstawiają kolumnami nazwanymi (`wlasciwosc_kolegiow.py:53`,
   `wlasciwosc_nadrzednych.py:49`, `wlasciwosc_wlasnego_obszaru.py:137`).
   `kod/podglad/zbuduj_podglad.py` do `wlasciwosc` nie wstawia. W części 6 pozycyjne
   wstawienie ma tylko fikstura testowa `kod/szukaj/testy/conftest.py:168`. Na zmiany
   u innych K3 przewiduje zwykłą drogę: własne pliki plus wykaz dla scalającego.
   Pozycja 14 w meldunku jako „częściowo” w rzeczywistości jest niewykonana. „Kolejność
   wdrożenia” to sprawa scalającego, nie decyzja Operatora.
   *Sprawdzenie:* pkt 13 — pole ustrukturyzowane (np. `zakres_dane`) w potoku i w źródle,
   377 wierszy przeniesionych bez utraty treści, wstawienia nazwane w `scal_bazy.py`, zmiana
   fikstury części 6 w wykazie. Pkt 14 — rozdział miejscowa/rzeczowa w wierszu źródła
   i w budowie, zgodny z dzisiejszymi czytelnikami albo z ich zmianami w wykazie. Pkt 34 —
   docelowe FK, NOT NULL i CHECK w DDL części z testem na bazie zbudowanej ze źródła
   i wykazem kolizji.
9. **Testy potoku i prawdziwość raportu.** Nowych prób jest 25, nie 32
   (`kod/zrodlo/testy` 19, w `kod/scalanie/testy` przybyło 6; 7 istniało wcześniej).
   Żadna próba nie wychwytuje wad z zarzutów 3–5. Raport podaje nieprawdę w czterech
   miejscach: „jedna instytucja jeden wiersz z … drogą odwoławczą”, „UNIQUE w docelowym
   `schemat.sql`”, „tabele czytane przez 8772 … powstają z tych samych plików źródła”
   (powstają z osobnych plików `_tabele/`) oraz stan „wykonane” przy 89, 96, 101 i 25.
   Opis modułu `kod/zrodlo/buduj.py` wskazuje nieistniejący `test_rownosc.py`.
   *Sprawdzenie:* raport ze stanem i liczbami zgodnymi z wynikiem poleceń; próby dla
   zarzutów 1–6.

### Uwagi drobne (do poprawy przy okazji)

- `wypis_zrodla.py` kładzie kartę bez gałęzi głównej do `_bez_galezi/`, którego
  `czytaj_karty` nie czyta (tej gałęzi nie ma w `katalog.json`), więc karta po cichu
  przepada przy budowie. `zestaw._przepisz_galezie` wywraca się na takiej karcie
  (`TypeError: unhashable type: 'list'`). Dziś takich kart jest 0.
- `buduj._utworz_pojedynczo` po cichu pomija indeks albo widok, którego nie da się założyć
  (np. UNIQUE złamane przez dane). Powinien zgłosić błąd, nie przemilczeć go.

## Poprawki zakresowe — runda 1

Wykonawca poprawek, 19.09.2026, gałąź `naprawa/4-zrodlo-prawdy`. Zakres:
wyłącznie 10 zarzutów weryfikatora (`ZARZUTY-OTWARTE.md`, „Część 4”). Podstawa —
praca poprzedniego wykonawcy z rewizji `1fdb10d` i `03630c4` (WIP, niezweryfikowana);
runda potwierdza działanie i domyka braki. Sprawdzenia na kopii produkcji wedle K1
i na bazie zbudowanej ze źródła (`.dane-robocze/czesc-4/zbudowana.db`). Skróty:
`ZP` = `.dane-robocze/czesc-4/zrodlo-prawdy`, `DB` = baza z `zbuduj_baze(ZP)`.

1. **Pkt 89 — droga odwoławcza w wierszu, warstwy wyliczane regułą.** Już usunięty
   w `1fdb10d`; runda potwierdziła. Klucze wiersza `instytucje.jsonl` obejmują
   `sciezki_odwolawcze`; w `ZP/_tabele/` nie ma `sciezki_odwolawcze.jsonl` ani
   `szukaj_*.jsonl`; `tabele_pomocnicze` bez powtórzeń (11 pozycji, 11 unikatów).
   *Polecenie:* przegląd kluczy `ZP/**/instytucje.jsonl` → obecne `sciezki_odwolawcze`;
   `ls ZP/_tabele` → brak `szukaj_*`/`sciezki_odwolawcze`. Wynik: zgodny.
2. **Pkt 90 — warstwa zastana z wierszy instytucji, jeden tor.** Usunięty w `1fdb10d`
   (`buduj._ujednolic`, `zloz_baze.sh` buduje wyłącznie `kod.zrodlo.zbuduj_baze`,
   bez `produkcja/`). Dodano test dowodzący, że zmiana telefonu karty przez zestaw
   jest widoczna w `urzedy` po `zbuduj_baze` (`test_zmiana_telefonu_karty_widoczna_w_urzedy`).
   *Polecenie:* `pytest -q kod/zrodlo/testy/test_zestaw.py` → zielone.
3. **Pkt 96 — zestaw dla komórek, osób i warstwy zastanej; git; zapis atomowy.**
   Usunięty w `1fdb10d` (`zestaw.zastosuj_zestaw`: lokowanie po `id`, odrzut pola spoza
   kolumn, `os.replace`, zatwierdzenie git). Testy `test_zestaw.py` (7) zielone.
4. **Pkt 18 — dedup i UNIQUE na torze `zbuduj_baze`.** Usunięty w `1fdb10d`
   (`buduj.DEDUP` + ux w `schemat.sql` z `IFNULL`). W `DB`: dubli `powiazania` 0,
   `rachunki` 0; indeksy `ux_powiazania_tresc`, `ux_rachunki_tresc`, `ux_komorki_tresc`,
   `ux_wlasciwosc_tresc` obecne; NULL w kluczu `powiazania` 0.
5. **Pkt 36 — jeden plik DDL + wersja.** Tor wydania (`zbuduj_baze`) czyta jedyny
   plik `produkcja/usluga/schemat.sql` (dawniej `schemat.json` — poprawione); test
   `test_schemat_sql_zgodny_z_zbuduj_baze` porównuje tabele, kolumny, indeksy i widoki;
   `schemat_wersja` w metryce (`DB` → `2026.09.19`). **Niedomknięte:** `scal_bazy.main`
   trzyma własną stałą `SCHEMAT` (podzbiór karty-strony; warstwę zastaną kopiuje z bazy
   wejściowej, wstawia surowe dane bez `NOT NULL`/`FK`). `scal_bazy.main` nie jest już
   torem wydania — `zloz_baze.sh` go nie woła, wywołują go wyłącznie testy. Pełne
   ujednolicenie (zniesienie stałej `SCHEMAT`) to wycofanie starego importera —
   patrz „Kroki wymagające decyzji Operatora”.
6. **Pkt 101 — warta wszystkich tabel i e-mail.** Usunięty w `03630c4`
   (`formaty.TABELE_WARTY` = karty, komorki, osoby, urzedy, jednostki, izby_komornicze,
   wydzialy, osoby_funkcyjne; `email` w sprawdzianach). Na `DB` warta zgłasza m.in.
   `komorki.telefon` 2100, `komorki.faks` 861, `osoby.telefon` 14, `jednostki.telefon` 571,
   `urzedy.telefon` 1248, `karty.email` 17 — dane do naprawy w części 5, warta nie kasuje.
   Test `test_warta_wszystkie_tabele_i_email`.
7. **Pkt 25 — heredoki u innych.** Dopisane do „Zmiany wymagane u innych”:
   `kod/szukaj/bieg_wydajnosci.sh:18` (część 6) i `kod/aktualizacja/podglad_przedsionka.sh:28`
   (część 7), z właścicielem i dokładną zmianą.
8. **Pkt 13/14/34 — własne pliki.** Usunięte w `1fdb10d`: `zakres_dane` w potoku i źródle
   (`uklad.rozdziel_zakres`, `wypis_zrodla`, `buduj`), rozdział miejscowa/rzeczowa
   (`wlasciwosc`/`wlasciwosc_rzeczowa`), wstawienia nazwane w `scal_bazy.py`
   (wlasciwosc i wlasciwosc_rzeczowa — kolumny wskazane wprost), FK/`NOT NULL`/`CHECK`
   w `schemat.sql`. Dodano test więzów na bazie ze źródła
   (`test_wiezy_spelnione_na_bazie_ze_zrodla`: `foreign_key_check` pusty, `integrity_check`
   ok, CHECK rozdziału i `zakres_dane`, odrzut `NULL` w `komorki.instytucja_id`).
   Na `DB`: `foreign_key_check` 0 kolizji.
9. **Pkt — prawdziwość raportu.** Zdania zakwestionowane przez weryfikatora są dziś
   prawdziwe po zmianach `1fdb10d` (droga odwoławcza w wierszu, UNIQUE w `schemat.sql`,
   warstwa zastana z wierszy instytucji). Liczbę „32 nowe próby” zastąpiono realnym
   stanem (50 prób części 4). Odwołanie w `kod/zrodlo/buduj.py` wskazuje istniejący
   `test_rownosc_produkcji` (nie `test_rownosc.py`).
10. **Drobne.** Karta bez gałęzi głównej idzie do `_bez_galezi/` z wpisem zastępczym
    w `katalog.json`, a `czytaj_karty` ją czyta; `zestaw` szuka wiersza po gałęziach
    bez `_przepisz_galezie` (dawny `TypeError` nie występuje) — test
    `test_karta_bez_galezi_glownej_nie_ginie`. `zbuduj_baze` zakłada schemat jednym
    `executescript` (`ux_*` przed zasileniem, dedup w pamięci przed `INSERT`), więc błąd
    indeksu/widoku zgłasza wyjątkiem, nie milczy (dawny `_utworz_pojedynczo` nie istnieje).

Kontrola rundy: `pytest -q` części 4 zielone; `ruff check` na zmienionych plikach
czysto; `shellcheck kod/scalanie/zloz_baze.sh` czysto.

## Weryfikacja zakresowa — runda 1

Weryfikator poprawek części 4, 19.09.2026, rewizje `5449aaa..b895529`.
**Werdykt: do poprawy** (zarzuty 6 i 9 oraz jedna regresja).

Sprawdzenia własne: świeży wypis kopii produkcji (K1) do katalogu roboczego
weryfikatora, `zbuduj_baze` z tego wypisu, a na nim zestaw zmian w repozytorium git.

### Ocena zarzutów

1. **Usunięty.** Wiersz `instytucje.jsonl` ma `sciezki_odwolawcze` (66 393 kroki, tyle co
   produkcja), w `_tabele/` nie ma `sciezki_odwolawcze` ani `szukaj_*`, `tabele_pomocnicze`
   11/11 bez powtórzeń, a `szukaj` odtworzony regułą nie różni się od produkcji ani jednym wierszem.
2. **Usunięty.** Zestaw karty 2213 `+48 71 365 24 00` → `+48 22 111 11 11` na pełnym wypisie
   daje po `zbuduj_baze` nowy numer w `urzedy` `id='100001'`; 19 urzędów bez karty leży
   w `zastana_bez_karty`; `zloz_baze.sh` nie czyta `produkcja/`; dawna pozycja 1 decyzji zdjęta.
3. **Usunięty.** Na pełnym wypisie naniesiono zmiany `komorki` 1, `osoby` 1, `wydzialy` 245,
   `urzedy` 101033 (bez karty) i `osoby_funkcyjne` 3667 — wszystkie widoczne po `zbuduj_baze`;
   `telefonn` odrzucone z powodem „pole spoza kolumn tabeli”; powstało zatwierdzenie git
   (kto, kiedy, powód), zwrócony jego skrót; plików `.tmp` brak.
4. **Usunięty.** W bazie z `zbuduj_baze` dubli `powiazania`, `rachunki`, `komorki`
   i `wlasciwosc` jest 0, a cztery indeksy `ux_*_tresc` z `IFNULL` są w `schemat.sql` i w bazie.
5. **Poza zasięgiem w części nierozstrzygniętej.** Tor wydania buduje z jedynego `schemat.sql`,
   test porównania i `schemat_wersja` = `2026.09.19` są; własny `SCHEMAT` zostaje tylko
   w `scal_bazy.main`, którego nie woła żaden skrypt wydania, który ze `schemat.sql` jest
   niezgodny budową (próba: `table jednostki already exists`, `scal_bazy.py:312`) i który
   utrzymują zatwierdzone pozycje 19 i 22 — jego wycofanie czeka na decyzję Operatora.
6. **Nieusunięty.** Warta obejmuje wskazane pola i e-mail, ale nie wszystkie tabele źródła:
   poza nią zostają `komornicy_dodatkowe.telefony`/`emaile` (warstwa zastana; 628 i 72
   niekanoniczne), `notariusze_izby` i `notariusze_kin` (`telefon`, `faks`, `email`; telefonów
   1 933 i 505 niekanonicznych), `adwokaci.email` (9) i `zus_placowki.telefon_*`. Test nie ma
   żadnej tabeli warstwy zastanej, choć jego komentarz to zapowiada, a komentarz w
   `formaty.py` („we wszystkich tabelach źródła”) nie odpowiada stanowi kodu.
7. **Usunięty.** Oba heredoki (`bieg_wydajnosci.sh:18`, `podglad_przedsionka.sh:28`) stoją
   w „Zmianach wymaganych u innych” z właścicielem i dokładną zmianą.
8. **Usunięty.** `zakres_dane` bez utraty treści (377 wierszy, złożenie odtwarza produkcję
   bez różnic), rozdział 31 802 + 377 = 32 179, nazwane wstawienia w `scal_bazy.py:1001,1013`,
   FK, NOT NULL i CHECK w DDL; na bazie z pełnego wypisu `foreign_key_check` 0,
   `integrity_check` ok; decyzja nr 2 zdjęta.
9. **Nieusunięty.** Liczby prób (37 + 13 = 50) i nazwy testów się zgadzają, odwołanie
   w `buduj.py` poprawione, ale tabela „Pozycje planu” mija się ze stanem: 101 — „wykonane”
   przy luce z zarzutu 6 i nieaktualnej liczbie 3 202 (warta dziś: 7 133 na kopii produkcji,
   8 104 na bazie z `zbuduj_baze`); 25 — „`zloz_baze.sh` woła plik zamiast heredoców”
   jest nieprawdą (`zloz_baze.sh` nie woła `po_korektach.py`, nic go nie woła); 36 —
   „`IF NOT EXISTS`, idempotentny” jest nieprawdą (0 wystąpień, drugi `executescript` daje
   `table katalog already exists`), a „wykonane” przeczy „Niedomknięte” w poz. 5 poprawek;
   nagłówek podaje 294 zamiast 312 prób.
10. **Usunięty.** Karta bez gałęzi głównej przetrwa budowę i przyjmuje zestaw
    (`test_karta_bez_galezi_glownej_nie_ginie`); `_przepisz_galezie` i `_utworz_pojedynczo`
    nie istnieją, a schemat zakłada jeden `executescript`, który zgłasza błąd.

### Regresja

`produkcja/usluga/schemat.sql` w nowej postaci wywraca `instytucje_db.BazaInstytucji`
(część 7). Na nowej, pustej bazie pada `ON CONFLICT clause does not match any PRIMARY KEY
or UNIQUE constraint` (`slownik_wlasciwosci_rzeczowej` bez klucza na `kod`), a na
istniejącej — `table katalog already exists`. Na `main` i na `5449aaa` pusta baza otwierała
się bez błędu. Wiersz `instytucje_db.py` w „Zmianach wymaganych u innych” tego nie opisuje.
Działające usługi tego nie dotyka — `api_instytucje.py` bierze z modułu tylko `norm`.

### Do poprawy — wyłącznie to

1. *Zarzut 6.* `kod/zrodlo/formaty.py`: warta bada kolumny telefonu, faksu i e-maila we
   wszystkich tabelach źródła, w tym `komornicy_dodatkowe.telefony`/`emaile`,
   `notariusze_izby`, `notariusze_kin`, `adwokaci`, `zus_placowki`. *Sprawdzenie:*
   `warta_formatow` na bazie z `zbuduj_baze` zwraca klucze `komornicy_dodatkowe.telefony`,
   `notariusze_izby.telefon`, `notariusze_kin.telefon`, `adwokaci.email`; `test_formaty.py`
   ma co najmniej jedną tabelę warstwy zastanej i jeden rejestr.
2. *Zarzut 9.* `dokumentacja/naprawa/CZESC-4.md`, „Pozycje planu”: 101 — stan i liczby
   z warty po poprawce 1; 25 — zdanie o `zloz_baze.sh`/`po_korektach.py` zgodne z plikiem;
   36 — bez „`IF NOT EXISTS`, idempotentny”, stan zgodny z poz. 5 poprawek; nagłówek —
   bieżąca liczba prób.
3. *Regresja.* W „Zmianach wymaganych u innych” wiersz dla `produkcja/usluga/instytucje_db.py`
   (część 7) z dokładną zmianą: `utworz_schemat` nie wykonuje `schemat.sql` na istniejącej
   bazie, a upsert `ON CONFLICT(kod)` do `slownik_wlasciwosci_rzeczowej` dostaje UNIQUE na
   `kod` albo inną postać — albo zgodność przywrócona w `schemat.sql`. *Sprawdzenie:*
   wiersz w wykazie albo `BazaInstytucji(<nowa pusta baza>)` bez wyjątku.

### Zakazy i testy

`main` = `a4ba596`, `git status --short` głównego katalogu pusty, SHA-256 produkcji
`ea15f534…29fd1`, usługi bez restartu (szukaj 14:48:16 UTC / PID 2160441, api 14:47:35 UTC /
PID 2159397); `git diff --name-only 5449aaa..HEAD` bez danych instytucji i bez plików
z `robocza/zrodla/2026-09-16-lex-drzewo`. `pytest -q` na świeżej kopii bazy wedle K1:
**312 passed**, bez pominięć; `ruff check` na zmienionych plikach i na `kod produkcja` czysto;
`shellcheck kod/scalanie/zloz_baze.sh` czysto.

### Uwagi dla agenta domykającego (nie warunek zatwierdzenia)

- Zakres C: `kod/zrodlo/schemat_bazy.py` opisuje budowę ze `schemat.json`, a budowa czyta
  `schemat.sql`; wypis nadal zapisuje `ZP/schemat.json`, którego nic nie czyta
  (`wczytaj_schemat`, `utworz_tabele`, `utworz_indeksy_i_widoki` bez wywołań).
  Tak samo `kod/scalanie/po_korektach.py` — nic go już nie woła.
- Zakres D: `zestaw._zatwierdz_w_git` przy repozytorium bez tożsamości autora kończy się
  błędem `git commit` już po zapisie plików gałęzi i `rewizje.jsonl` — zmiany zostają
  niezatwierdzone. Repozytorium `dane/` potrzebuje ustawionej tożsamości.

## Poprawki zakresowe — runda 2

Wykonawca poprawek, 19.09.2026, gałąź `naprawa/4-zrodlo-prawdy`. Zakres: wyłącznie
3 zarzuty weryfikatora rundy 1 (zarzuty 6, 9 i regresja). `ZP` = `.dane-robocze/czesc-4/zrodlo-prawdy`,
`DB` = baza z `zbuduj_baze(ZP)`.

1. **Zarzut 6 — warta bada wszystkie tabele źródła, w tym rejestry.** `kod/zrodlo/formaty.py`:
   zamiast stałej listy tabel `warta_formatow` przechodzi każdą tabelę źródła i dobiera
   sprawdzian po nazwie kolumny (`telefon`/`telefony`/`faks`, `email`/`emaile`, warianty
   z przedrostkiem jak `telefon_jawny`, `faks_z_komentarza_html`); pola surowe `*_zrodlowy`
   pomija. Obejmuje warstwę zastaną i rejestry (adwokaci, notariusze_izby, notariusze_kin,
   komornicy_dodatkowe, zus_placowki). Dodany `test_warta_warstwa_zastana_i_rejestry`.
   *Polecenie:* `warta_formatow` na `DB` → klucze `komornicy_dodatkowe.telefony` 628,
   `notariusze_izby.telefon` 1 933, `notariusze_kin.telefon` 505, `adwokaci.email` 9
   (obecne); `pytest -q kod/zrodlo/testy/test_formaty.py` → 6 passed.
2. **Zarzut 9 — „Pozycje planu” zgodne ze stanem.** Wiersz 101: stan i liczby wg warty
   po poprawce 1 (12 264 pola niezgodne w 29 kolumnach; rozbicie w wierszu). Wiersz 25:
   zdanie zgodne z plikiem — `zloz_baze.sh` nie woła `po_korektach.py`
   (`grep -c po_korektach kod/scalanie/zloz_baze.sh` = 0). Wiersz 36: usunięto
   „`IF NOT EXISTS`, idempotentny” (`grep -c 'IF NOT EXISTS' produkcja/usluga/schemat.sql` = 0),
   stan spięty z poz. 5 poprawek rundy 1. Nagłówek: **313 passed** (rzeczywisty bieg po
   dodaniu testu z poz. 1; weryfikator rundy 1 oczekiwał 312).
3. **Regresja — schemat.sql wobec `instytucje_db.py` części 7.** Dodano wiersz w
   „Zmiany wymagane u innych” dla `produkcja/usluga/instytucje_db.py` (`utworz_schemat`):
   opis obu skutków i dokładne zmiany. Nie ruszano kodu części 7 (poza zakresem części 4),
   nie przywracano `IF NOT EXISTS` w `schemat.sql` (kolidowałoby z pkt 36 / wierszem 36).
   *Polecenie (dowód regresji):* `BazaInstytucji(<nowa pusta>)` →
   `ON CONFLICT clause does not match any PRIMARY KEY or UNIQUE constraint`;
   na istniejącej → `table katalog already exists`. Warunek zarzutu spełnia obecność
   wiersza w wykazie.

Kontrola rundy 2: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` na kopii bazy wedle
K1 → **313 passed**; `ruff check` na zmienionych plikach czysto; `schemat.sql` bez `IF NOT EXISTS`.

## Weryfikacja zakresowa — runda 2

Weryfikator poprawek części 4, 19.09.2026, rewizje `b895529..73c1a4a`.
**Werdykt: do poprawy** (zostaje jeden punkt zarzutu 9: stan wiersza 36).

Sprawdzenia własne: świeża kopia produkcji wedle K1, jej wypis do katalogu roboczego
weryfikatora, `zbuduj_baze` z tego wypisu i `warta_formatow` na zbudowanej bazie.

### Ocena zarzutów

1. **Zarzut 6 — usunięty.** Na bazie z `zbuduj_baze` warta zwraca `komornicy_dodatkowe.telefony` 628,
   `notariusze_izby.telefon` 1 933, `notariusze_kin.telefon` 505 i `adwokaci.email` 9 (razem 12 264
   w 29 kolumnach, łącznie z `zus_placowki.*`), a `test_warta_warstwa_zastana_i_rejestry` obejmuje
   tabelę warstwy zastanej (`urzedy`) i dwa rejestry.
2. **Zarzut 9 — nieusunięty w jednym punkcie.** Wiersz 101 (liczby zgadzają się z wartą co do
   sztuki), wiersz 25 (`grep -c po_korektach kod/scalanie/zloz_baze.sh` = 0) i nagłówek (313 passed,
   tyle daje rzeczywisty bieg) są zgodne ze stanem, a z wiersza 36 usunięto „`IF NOT EXISTS`, idempotentny”.
   Wiersz 36 nadal ma jednak stan „wykonane”, choć poz. 5 poprawek rundy 1 nazywa pkt 36
   „Niedomkniętym” (`scal_bazy.main` ma nadal własną stałą `SCHEMAT`, a jego wycofanie czeka na
   decyzję Operatora nr 1). Dopisek „Domknięcia toru importu — poz. 5” tej sprzeczności nie usuwa.
3. **Regresja — usunięta (jest wiersz w wykazie).** Wiersz `produkcja/usluga/instytucje_db.py`
   (`utworz_schemat`, część 7) podaje oba błędy tak, jak je odtworzono. Podaną w nim zmianę (DDL tylko
   na pustej bazie oraz `CREATE UNIQUE INDEX IF NOT EXISTS … (kod)` przed upsertem) sprawdzono na kopii:
   nowa i istniejąca baza otwierają się bez wyjątku.

### Do poprawy — wyłącznie to

1. *Zarzut 9, wiersz 36.* `dokumentacja/naprawa/CZESC-4.md`, tabela „Pozycje planu”, wiersz 36:
   w kolumnie stanu zamiast samego „wykonane” wpisać stan zgodny z poz. 5 poprawek rundy 1, np.
   „wykonane w torze wydania; `scal_bazy.main` niedomknięty — decyzja Operatora nr 1” (wzorem wiersza 18).
   W dowodzie „Domknięcia toru importu” zastąpić przez „Niedomknięte w torze importu”.
   *Sprawdzenie:* wiersz 36 nie ma samego „wykonane” i wskazuje niedomknięcie w `scal_bazy.main`.

### Zakazy i testy

`main` = `a4ba596`, `git status --short` głównego katalogu pusty, SHA-256 produkcji
`ea15f534…29fd1`, usługi bez restartu (szukaj 14:48:16 UTC / PID 2160441, api 14:47:35 UTC /
PID 2159397). `git diff --name-only b895529..HEAD` zawiera tylko `CZESC-4.md`, `formaty.py`
i `test_formaty.py`, bez danych instytucji i bez plików z `robocza/zrodla/2026-09-16-lex-drzewo`.
`pytest -q` na świeżej kopii bazy wedle K1: **313 passed**, bez pominięć. `ruff check` na
zmienionych plikach i na `kod produkcja`: czysto. W zakresie zmian nie ma skryptów powłoki,
więc `shellcheck` nie miał czego sprawdzać. W zmienionych miejscach nie znaleziono regresji:
usunięta stała `TABELE_WARTY` nie ma innych odwołań.
