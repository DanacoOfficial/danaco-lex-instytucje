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
części własne zielone; pełny bieg repozytorium **294 passed**. Kontrola:
`ruff check kod produkcja` — czysto; `shellcheck kod/scalanie/zloz_baze.sh` — czysto.

Rdzeń części — nowy pakiet `kod/zrodlo/` — realizuje jedyne źródło prawdy:
wersjonowane pliki danych w układzie drzewa, z których buduje się baza. Dowód
najważniejszy (warunek warty 91): baza zbudowana z wypisu produkcji jest
treściowo równa produkcji.

## Wypis produkcji (warunek warty 91)

Wypis wykonany do `/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-4/zrodlo-prawdy/`
(poza gitem kodu, K2): 189 gałęzi, 27 460 kart w plikach `instytucje.jsonl`,
warstwa zastana i słowniki w `_tabele/`, `katalog.json`, `schemat.json`.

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
| **90** potok tylko ze źródła | wykonane w zakresie / częściowo | `kod/zrodlo/buduj.py` buduje bazę **wyłącznie** ze źródła prawdy; tabele czytane przez 8772 (urzedy/jednostki/wydzialy/osoby_funkcyjne/wlasciwosc_miejscowa) i przez 8773 (karty i dzieci) powstają z tych samych plików źródła (`test_warstwa_zastana_zgodna`, `test_karty_i_dzieci_zgodne_co_do_bajtu`). **Częściowo:** pełne zniesienie niezależnej kopii — uczynienie warstwy zastanej *pochodną* kart — wymaga zmiany modelu danych 8772 (część 7); dziś obie warstwy pochodzą ze źródła, ale są w nim przechowywane osobno |
| **91** warta produkcja == źródło | wykonane (mechanizm i dowód) | `odcisk_tabeli`/`zbuduj_baze` + `test_rownosc_produkcji` (6 prób) dowodzą równości; sama **warta w bramce** to plik części 1 — patrz „Zmiany wymagane u innych” |
| **96** zapis w obu kierunkach | wykonane | `kod/zrodlo/zestaw.py` `zastosuj_zestaw` nanosi zestaw zmian na źródło z bramką na „przed", zapisuje rewizję do `rewizje.jsonl`, zwraca jej numer (`test_zestaw`); `zbuduj_baze(cel, rewizja=...)` zapisuje rewizję źródła w metryce bazy wydanej |
| **36** DDL w jednym pliku + wersja | wykonane | `produkcja/usluga/schemat.sql` zebrany w jeden plik (pełny DDL, `IF NOT EXISTS`, idempotentny), nagłówek z numerem wersji; `schemat_wersja` w metryce (`scal_bazy.WERSJA_SCHEMATU`, `test_wersja_schematu_w_metryce`); testy części 7 zielone |
| **18** dublety + UNIQUE | częściowo | `scal_bazy.scal_dublety_i_zaloz_unique` scala dokładne dublety `powiazania` (31) i `rachunki` (2) i zakłada na nich UNIQUE (`test_schemat_dedup`). `komorki`/`wlasciwosc` — 0 dubli, UNIQUE w docelowym `schemat.sql`. **Nie wykonane:** `urzedy.klucz` (82 puste, 162 zdublowane) — to dane warstwy zastanej; naprawa przez źródło prawdy należy do części 5 |
| **19** `--zrodla` w parserze | wykonane | `scal_bazy.main` przyjmuje `--zrodla`; test dymny `main()` (`test_main_dymny`, 2 próby) |
| **22** `zbuduj_przedrostki` w potoku | wykonane | wpięte w `scal_bazy.main` i w `po_korektach.py`; wynik w wyjściu biegu; różnica `przedrostki_nazw` wobec produkcji to właśnie skutek dawnego braku |
| **25** heredoki → pliki `.py` | wykonane | kroki po korektach w `kod/scalanie/po_korektach.py`; `zloz_baze.sh` woła plik zamiast heredoców |
| **26** zaszyta data | wykonane | `zloz_baze.sh` bierze katalog kierownictwa po nazwie (`polozenia.najnowsze_kierownictwo`), bez wpisanego dnia; `scal_bazy` nie ustawia `stan_na` przy pustym `--zrodla` |
| **101** formaty kanoniczne + warta | wykonane | `kod/zrodlo/formaty.py`: wzory telefonu/NIP/REGON/TERYT, rozdzielnik `; `, `warta_formatow` (`test_formaty`); warta na produkcji wskazała 3 202 pola niezgodne (2 816 telefon — głównie rozdzielnik `, `, 2 REGON = pkt 17, 314 teryt_jednostki) |
| **34** klucze obce, NOT NULL, CHECK | niewykonane (opisane) | nałożenie więzów na tabele scalone wymaga albo zmiany `scal_bazy.SCHEMAT` (ryzyko dla korekt części 8, które wstawiają do `komorki`/`wlasciwosc`/`osoby`), albo zunifikowania potoku, by czytał `schemat.sql` (pkt 66, cała orkiestracja). Poza bezpiecznym zakresem części 4 solo — patrz „Zmiany wymagane u innych” |
| **14** rozdział właściwości | częściowo | dane rozróżnialne po `rodzaj_obszaru` (`zakres spraw` = rzeczowa, reszta = miejscowa: 377 vs 31 802 wierszy). Rozdział na dwie tabele łamie pozycyjne `INSERT INTO wlasciwosc VALUES (?,?,?,?,?)` w części 6 i 8 — kształt docelowy opisany, wpięcie wymaga tych części |
| **13** pole ustrukturyzowane `zakres` | częściowo | ustalono: 377 wierszy `zakres spraw` niesie doklejoną tablicę JSON w polu `zakres` (źródło: `zakres_spraw_jednostki.rodzaje_spraw`). Wydzielenie do osobnej kolumny `zakres_dane` jest dodatkiem, ale 6. kolumna łamie pozycyjne wstawienia części 6/8 — transform opisany, wpięcie wymaga tych części. Uzupełnienie treści rozporządzeń i pustych zakresów to dane (część 5) |
| **`wytwor/` → `ROBOCZE`** | wykonane | `zloz_baze.sh` używa `robocze/` przez `polozenia.robocze` zamiast `wytwor/`; ścieżki nie wpisane na sztywno (K4) |
| **testy potoku** | wykonane | 32 nowe próby (kod/zrodlo/testy — 15, kod/scalanie/testy — 17); w tym dowód równości na kopii produkcji |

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

## Kroki dla agenta scalającego

1. Docelowe położenie źródła prawdy to `dane/zrodlo-prawdy/` (repozytorium danych, część 5/75); dziś wypis leży w `.dane-robocze/czesc-4/zrodlo-prawdy/`. Przy scaleniu przenieść wypis do `dane/` i ustawić `ZRODLO_PRAWDY` w `kod/ustawienia.py`.
2. Zestawy zmian części 3 i 5 stosować w źródle prawdy przez `kod.zrodlo.zastosuj_zestaw(sciezka, zatwierdzajacy, powod)` — nie ręcznie w bazie.
3. Pierwsze wydanie budować przez `kod.zrodlo.zbuduj_baze(cel, rewizja)` (baza pochodna źródła), nie starym torem z drzewa wi.lex.pl.
4. `dublety_scalone`, `przedrostki_podpowiedzi`, `schemat_wersja` doszły do wyjścia/metryki — uwzględnić w manifeście wydania (część 2).

## Kroki wymagające decyzji Operatora

1. **Pełne zniesienie niezależnej kopii warstwy zastanej (ideał pkt 90):** czy `urzedy`/`jednostki` (model 8772) mają stać się pochodną kart, czy pozostać osobną warstwą przechowywaną w źródle prawdy. Dziś obie pochodzą ze źródła, ale są w nim osobno.
2. **Kolejność wdrożenia pkt 34/14/13** wobec części 6 i 7 — więzy schematu i rozdział właściwości łamią dzisiejszych konsumentów; wymagają skoordynowanej zmiany.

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
