---
name: SCALENIE
description: Raport agenta scalającego planu naprawczego — scalenie gałęzi części 1–9, zmiany wymagane między częściami, przepis całościowy (pkt 66, 68, 70, 71), kontrola
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport agenta scalającego
---

# Scalenie gałęzi planu naprawczego

## Etap 1

Gałąź `naprawa/scalenie`, katalog pracy `.galezie/scalenie`, od `main` `a4ba596`
i rewizji orkiestratora `cad4a30`. Dane robocze etapu: `.dane-robocze/scalenie/`.
Kopia bazy do testów wedle K1 (`sqlite3 backup` produkcji otwartej `mode=ro`) leży
w `produkcja/biezaca/instytucje.db` katalogu pracy, poza gitem. `main`, katalog
główny, gałęzie `naprawa/1-…`–`naprawa/9-…` i `produkcja/` — nietknięte (sekcja 7).

### 1. Kolejność scalenia

Każda gałąź przez `git merge --no-ff` z polskim opisem.

| # | gałąź | scalona rewizja | rewizja scalenia | konflikty tekstowe |
|---|---|---|---|---|
| 1 | `naprawa/9-domkniecie` | `e86c631` | `478b78b` | brak |
| 2 | `naprawa/8-jakosc` | `00b8e9d` | `667e771` | brak |
| 3 | `naprawa/4-zrodlo-prawdy` | `46a5fec` | `191b1fd` | brak |
| 4 | `naprawa/2-wydania` | `154b442` | `c56a043` | brak |
| 5 | `naprawa/1-bramka` | `208f3ee` | `c3f4c30` | `pyproject.toml` |
| 6 | `naprawa/3-zrodla` | **`88ac743`** (przypięta; końcówka gałęzi `d37826f`) | `728a5e8` | brak |
| 7 | `naprawa/6-wyszukiwarka` | `25fb4f5` | `dfa5244` | brak |
| 8 | `naprawa/7-bezpieczenstwo` | `9ff5201` | `e779135` | brak |
| 9 | `naprawa/5-dane` | `987a27b` | `7a21fc5` | brak |

Po scaleniach: `7718def` (układ pakietowy, pierwsze zmiany między częściami),
`b2c5d2a` (ruff i mypy na całości, zmiany między częściami), rewizja domykająca
etap 1 (porządki po układzie pakietowym, rejestr TERYT we wdrożeniu, leniwe
podmoduły `kod.zrodlo`, ten raport). Konflikty policzone ponownie poleceniem
`git merge-tree --write-tree --name-only <rodzic1> <rodzic2>` dla każdej rewizji
scalenia — jedyny plik to `pyproject.toml` przy części 1.

Odstępstwo od formy opisu: w `c3f4c30` po wierszu `Co-Authored-By: …` stoi
dopisana przez git nota `# Conflicts: pyproject.toml`. Poprawienie wymagałoby
przepisania historii gałęzi w repozytorium głównym — zakazane (K2), więc zostaje
odnotowane tutaj. Pozostałe rewizje scalenia kończą się tym wierszem.

### 2. Konflikty i rozstrzygnięcia

**Tekstowe.** `pyproject.toml` (część 8: `[tool.*]`; część 1: `[project]`
i `[dependency-groups]`) — zachowane obie strony wedle K3: `[dependency-groups]`
części 1, `[tool.*]` części 8, `[project]` części 1 bez zmiany treści (uwaga części 1:
bez niego `uv lock --check` nie przechodzi).

**`STAN-PRAC.md`.** Scalił się bez konfliktu: `git diff cad4a30 478b78b --
dokumentacja/STAN-PRAC.md` to wyłącznie dopisana sekcja D z gałęzi 9 — stan
`cad4a30` zachowany. Sekcję S (scalanie) uzupełniłem stanem etapu 1.

**Wynikłe dopiero z połączenia (rozstrzygnięte wedle K3 i planu):**

| zjawisko | rozstrzygnięcie |
|---|---|
| Kolizje nazw modułów przy imporcie przez `sys.path` (`kpp`, `zestaw`, `polozenia`, `identyfikatory` w kilku pakietach) i jednakowe nazwy plików testów (`test_teryt.py` …) — po scaleniu testy importowały cudzy moduł | układ pakietowy (pkt 66, sekcja 4): `kod` i `produkcja.usluga` jako pakiety, import pełną ścieżką |
| Część 3 (Z7) i część 2 (droga zastępcza) testowały stan **bez** `kod/zrodlo`; po scaleniu części 4 moduł jest | testy budują minimalne źródło prawdy (`_zrodlo_z_bazy`) albo jawnie wchodzą w drogę zastępczą (`_bez_modulu_zrodla`); `_przez_zrodlo` rozpoznaje brak modułu po `blad.name == "kod.zrodlo"` |
| `instytucje_db.py` (część 7) wobec wiernego DDL `schemat.sql` (część 4): pusta baza padała na `ON CONFLICT`, istniejąca na `table katalog already exists` | poprawione (tabela w sekcji 3, część 4 poz. 6) |
| Wstawki pozycyjne `INSERT … VALUES` wobec nowych kolumn (`telefon_dopisek` …) | kolumny nazwane (`test_round_trip`, `odswiez_pola`) |
| Separator kilku numerów: `, ` (część 8, `kanoniczny_telefon`) wobec `; ` (K4, część 4, część 5) | `; ` (pozycja 4.2) |

### 3. Zmiany wymagane między częściami — rozstrzygnięcie każdej pozycji

W = wykonane, U = uzasadnione (niewykonane w etapie 1 z podanego powodu).

**Część 1 → inni**

| pozycja | stan | dowód / uzasadnienie |
|---|---|---|
| R12 — sprawdzenie kopii przed podmianą (cz. 2) | W | `przelaczanie.podmien_produkcje(…, sprawdz_kopie=True)` przerywa **przed** zatrzymaniem usług, gdy wydanie produkcyjne nie zgadza się z `MANIFEST.json` (`kopia_bezpieczenstwa.sprawdz_wydanie`: SHA-256, liczby tabel, `integrity_check`); test `test_podmiana_odmawia_gdy_kopia_niezgodna_z_manifestem`. Flagi `--sprawdz` nie ma: w układzie części 2 narzędzie niczego nie kopiuje, sprawdzanie jest trybem domyślnym. Cofnięcie woła podmianę z `sprawdz_kopie=False` (wraca na wydanie sprawdzone wcześniej) |
| R7 — kandydat biegu = źródło + zestaw (cz. 2) | W | nowy `kod/zrodlo/zbuduj_kandydata.py` (kopia źródła w `ROBOCZE`, `zastosuj_zestaw` na kopii, `zbuduj_baze`, kopia usunięta; źródło bez zapisu), krok 2 `bieg_kwartalny.sh`; `kod/zrodlo/testy/test_zbuduj_kandydata.py` |
| R8b — położenie rejestru TERYT (cz. 3) | W | `teryt.zapewnij_rejestr` pisze `<pobrania>/_calosc/teryt/<data>/{TERC,SIMC}.csv`, bramka (`_znajdz_plik_teryt`) czyta najnowszą datę z tego układu; w repozytorium danych rejestr leży tak samo (`pobrania/_calosc/teryt/2026-01-01/`, etap 3a) |
| R9 — drop-iny w repozytorium obok jednostek (cz. 7) | W | `kod/aktualizacja/systemd/*.service.d/` (część 7) |
| `wejscie_na_produkcje.py` → `bramka_bazy`, `--tryb`, „bez zmian” (cz. 2) | W | adapter `bramka.py` części 2; po scaleniu jedno polecenie `polecenie_bramki()` = `python3 -m kod.aktualizacja.bramka_bazy`, droga do `test_bazy.py` zdjęta |
| `bieg_kwartalny.sh`: świeżość, kopia, bramka z `--biezaca` (cz. 2) | W | krok 0: `python3 -m kod.aktualizacja.sprawdz_swiezosc --wynik …` i sprawdzenie kopii (wydanie produkcyjne wobec manifestu + `integrity_check`); bramka woła się przez `wejscie_na_produkcje` → `bramka.uruchom`, które zawsze podaje `--kandydat --biezaca --wynik --tryb` |
| `kod/zrodlo`: `zbuduj_baze`, `zastosuj_zestaw`; warta 91 (cz. 4) | W | część 4; warta 91 działa w trybie wydanie, w trybie bieg jest uwagą (R7) |
| komentarz w `ujednolicenie_wartosci.py` (cz. 8) | W | odsyła do `bramka_bazy.py` |
| `[project]` w `pyproject.toml` | W | zachowane (sekcja 2) |
| `UKLAD.md`, `README.md` — polecenie bramki z `--tryb` | W | oba dokumenty podają `python3 -m kod.aktualizacja.bramka_bazy --kandydat … --tryb …` |
| dane poza formatem (cz. 3/5) | U | to dane, nie kod: zestaw `zestaw-p101` części 5 (telefony) i `zestaw-p17` (REGON); warta formatu zostaje ostra — bramka na kopii produkcji czerwieni te pola (sekcja 6) |

**Część 2 → inni**

| pozycja | stan | dowód / uzasadnienie |
|---|---|---|
| 1. nazwy stanów bramki i `--tryb` (cz. 1) | W | `zielony` / `czerwony` / „bez zmian” i obowiązkowy `--tryb` zachowane |
| 2. wyjście `przygotuj_podmiany` (cz. 3), odrzucone z ustawień | W | przyjęte nazwy części 3: `zestaw-zmian-<bieg>.jsonl`, `podsumowanie-<bieg>.json`; wiersz zestawu niesie klucz, pole, przed, po i `zrodlo_domena`, więc służy za wykaz podmian (`ZMIANY_POL="$ZESTAW"`); `odrzucone.polozenie_domyslne()` = `ust.ODRZUCONE_PODMIANY` |
| 3. `zbuduj_kandydata.py` i klucz wersji schematu (cz. 4) | W | `zbuduj_kandydata.py` jak wyżej; `wydania.wersja_schematu` czyta `schemat_wersja` (klucz części 4), potem `indeks_wersja` — bez drugiego klucza o tym samym znaczeniu |
| 4. `api_instytucje.py`: zgodność kodu z bazą (cz. 7) | W | `zgodnosc.wymus_zgodnosc_albo_wyjdz(Path(SCIEZKA_BAZY))` w `main` |
| 4. baza przez wskaźnik, `ExecStart` z wydania | U | krok migracji żywego układu w pakiecie przełączenia (UKLAD.md, krok 1): migracja przenosi usługi do `kod/usluga`; wzorce jednostek w repozytorium są już przestawione na uruchamianie modułem z katalogu projektu (sekcja 4) |
| 5. `api_szukaj.py`: zgodność (cz. 6) | W | `zgodnosc.wymus_zgodnosc_albo_wyjdz` przy starcie |
| 6. `.gitignore` nowego układu (cz. 8) | W / U | `wydania/`, `robocze/`, `dzienniki/`, `/przedsionek` — są. Wskaźnik `produkcja`: dziś `produkcja/` to śledzony katalog kodu usług — regułę dopisze migracja, która go przenosi (komentarz w `.gitignore`). Manifesty wydań — pkt 107 (repozytorium danych) |

**Część 3 → inni**

| pozycja | stan | dowód / uzasadnienie |
|---|---|---|
| 1. warta TERYT z `zapewnij_rejestr` (cz. 1) | W | rejestr zapewnia krok **przed** bramką: `python3 -m kod.zrodla_otwarte.teryt --zapewnij` (nowe wywołanie modułu, test `test_teryt.py`) w kroku 0 biegu i we `wdroz_wytwor.sh`; awaria pobrania przerywa bieg i wdrożenie. Bramka sama nie pobiera (próby i `--na-sucho` bez sieci) — czyta najnowszy `teryt/<data>/`; bez rejestru daje uwagę |
| 2. liczba pominiętych kart w `biegi_aktualizacji` (cz. 2) | W | `wejscie_na_produkcje --podsumowanie`: `ostempluj` dopisuje do `uwagi` „pominiętych kart (bez dopasowania do źródła): N” |
| 3. `bieg_kwartalny.sh` → `przygotuj_podmiany` (cz. 2) | W | `python3 -m kod.aktualizacja.przygotuj_podmiany --bieg "$BIEG" --wyjscie "$ROBOCZE/podmiany-$BIEG"`; `ROBOCZE` i `ZRODLO_PRAWDY` są w `kod/ustawienia.py` |
| 4. `wczytaj`, `zastosuj_zestaw` K4, `id` komórek i osób (cz. 4) | W | część 4; w źródle prawdy komórki i osoby niosą `id` |
| 4. pole `potwierdzone` przy karcie | U | nie ma pisarza: `kod/zrodlo` pola nie zakłada, `przygotuj_podmiany._potwierdzone_pola` czyta je i bez niego traktuje wartość jako niepotwierdzoną (bezpieczny kierunek wedle części 3). Kto i kiedy potwierdza wartość — do ustalenia (sekcja 8) |
| 5. `odrzucone.dopisz` przy odrzuceniu (cz. 2) | W | `zatwierdzenie.zapisz_odrzucone(…, zestaw)` dopisuje do `polozenie_domyslne()` wpisy `{tabela, klucz, pole, przed, po, id_zmiany, bieg, odrzucil, czas}`; test w `test_zatwierdzenie.py` |

**Część 4 → inni**

| pozycja | stan | dowód / uzasadnienie |
|---|---|---|
| 1. warta 91 i `warta_formatow` (cz. 1) | W | 91 w trybie wydanie (część 1); `zarzuty_formatow` dokłada wartę części 4 dla kolumn spoza `FORMATY_POL` („… poza formatem kanonicznym (warta źródła prawdy)”); `_sprawdzian_kolumny` pomija `*_zrodlowy` i `*_dopisek`; `test_bramka_scalenie.py` |
| 2. `kanoniczny_telefon` z `; ` (cz. 8) | W | `pola_tekstowe.kanoniczny_telefon` dzieli po `,` i `;`, łączy `; `; `kpp.py`, `kancelarie.py` dzielą po `;`; `test_pola_tekstowe` |
| 3. `ROBOCZE`, `KATALOG_POBRAN`, `ZRODLO_PRAWDY` (cz. 2) | W | `kod/ustawienia.py` |
| 4. `kod/szukaj`: kolumny nazwane, `zakres_dane`, rozdział miejscowa/rzeczowa (cz. 6) | W | `silnik._wlasciwosc_rzeczowa` czyta `wlasciwosc_rzeczowa(obszar, teryt, zakres, zakres_dane)`, `wydawane.POLA_WLASCIWOSC` z `zakres_dane`; `test_wlasciwosc_rzeczowa.py`. Kod usługi nie pisze do `wlasciwosc`; wstawki pozycyjne zostały tylko w oprawach testów, które same zakładają tabele. `zbuduj_podglad.py` — lista C (pkt 106), nie zmieniany |
| 5. `instytucje_db.py`: FK/NOT NULL/CHECK, `urzedy`/`jednostki` jako pochodna (cz. 7) | U | pusta baza dostaje DDL z `schemat.sql`, czyli te same FK/NOT NULL/CHECK — zgodność z definicji; warstwę zastaną z kart ujednolica budowa ze źródła (`zbuduj_baze`, pkt 90), nie usługa zapisu |
| 6. `utworz_schemat` na pustej i istniejącej bazie (cz. 7) | W | DDL tylko, gdy baza nie ma tabel; `CREATE UNIQUE INDEX IF NOT EXISTS ux_slownik_rzeczowej_kod` przed upsertem; nowe wiersze dostają jawne `id` (`_nadaj_id`); testy `test_istniejaca_baza_ze_schematem_otwiera_sie_bez_wyjatku`, `test_nowy_wiersz_ma_id_w_schemacie_wiernym_produkcji`. Na kopii produkcji: `BazaInstytucji(kopia)` → `BazaSerwowanaError` (pkt 73), `inicjuj=False` + `utworz_schemat(wymus=True)` bez wyjątku |
| 7. `bieg_wydajnosci.sh`: heredok → `.py` (cz. 6) | W | `kod/szukaj/bieg_wydajnosci.py`, skrypt woła `python3 -m kod.szukaj.bieg_wydajnosci "$USLUGA" "$RAPORT"` |
| 8. `podglad_przedsionka.sh`: heredok (cz. 7) | U | heredoku w pliku już nie ma; sam skrypt jest na liście do usunięcia w pkt 106 |
| K4 — `dublety_scalone`, `przedrostki_podpowiedzi`, `schemat_wersja` w manifeście (cz. 2) | W | budowa zapisuje je w `metryka`; `wydania.KLUCZE_BUDOWY` / `liczby_budowy` → sekcja `budowa` manifestu; test w `test_wydania.py` |

**Część 5 → inni**

| pozycja | stan | dowód / uzasadnienie |
|---|---|---|
| 1. `telefon_dopisek`, `faks_dopisek` (cz. 4) | W | `schemat.sql` (wersja `2026.09.19.1`, także `WERSJA_SCHEMATU` w `scal_bazy.py`): karty i komórki — oba, osoby — `telefon_dopisek` (osoby nie mają faksu); `wydawane` wydaje dopiski |
| 1. kolumna `zakres_kategorie` (cz. 4) | U | część 4 wydzieliła tę treść jako `zakres_dane` w `wlasciwosc_rzeczowa` (pkt 13); druga kolumna o tym samym znaczeniu byłaby dublem. Zestaw `zestaw-p13` trzeba przemapować na `wlasciwosc_rzeczowa.zakres_dane` (sekcja 8) |
| 1. zastosowanie `dedup-p18`, `wykaz-p18` i wszystkich `zestaw-p*` w źródle prawdy | U | zapis do źródła prawdy to zatwierdzenie — ręczne, po weryfikacji w przedsionku (WYMAGANIA-STALE 2.1, bieg: stop w przedsionku); etap zestawów. Przeszkody wykryte przy scaleniu — sekcja 8 |
| 2. bramka: skrzynki e-Doręczeń, NIP/REGON, TERYT, telefon (cz. 1) | W | `zarzuty_sum_i_skrzynek`: nowe błędne sumy NIP/REGON i nowe niezgodności skrzynek = zarzut, zastane = uwaga; warta TERYT części 1; format telefonu — `FORMATY_POL`; `test_bramka_scalenie.py` |
| 3. `stan_na` razem z `user_version` (cz. 2) | W | część 2: `wydania.ostempluj_wersja`, `wejscie_na_produkcje.ostempluj` |

**Część 6 → inni**

| pozycja | stan | dowód / uzasadnienie |
|---|---|---|
| 1. indeksy filtrów, `i_sciezki_inst` (cz. 4) | W | `i_inst_wojewodztwo`, `i_inst_powiat`, `i_inst_grupa`, `i_inst_podgrupa`, `i_inst_teryt_siedziby`, `i_inst_teryt_jednostki`, `i_inst_teryt_miejscowosci`; `i_sciezki_inst` zdjęty — pokrywa go unikat `i_sciezki_jednoznacznie(instytucja_id, wariant, krok, tryb)` (także w `sciezki_odwolawcze.py`) |
| 2. kolumna `zrodlo_domena` (cz. 4) | W | `karty.zrodlo_domena`; usługa wydaje samą domenę |
| 3. zapis domeny źródła (cz. 3) | U | dane biegu: wiersz zestawu niesie `zrodlo_domena`, ale `zastosuj_zestaw` nie przenosi jej do karty — sekcja 8 |
| 4. 11 trybów w `terminy_zaskarzenia` (cz. 5) | U | dane: `zestaw-p15` (etap zestawów); przeszkoda — sekcja 8 |
| 5. `ROBOCZE` (cz. 2) | W | `kod/ustawienia.py` |
| 6. `ochrona.sprawdz`, `odnotuj_karte` (cz. 7) | W | część 7; `api_szukaj` wpina je (`from . import ochrona`) |
| 7. `SUFIT_NA_PRZEDROSTEK` (cz. 4) | W | utrzymany: 40, jak w `a4ba596` |
| 8. słownik rodzajów (cz. 1, 4, 8) | W | `slownik_asystenta` zdjęty z `KOLEJNOSC` (`nanies.py`), `kod/korekty/slownik_asystenta.py` i jego test usunięte, `README.md` opisuje wycofanie `/slownik`, bramka bez `opisy_rodzajow` |
| 9. podgląd: „Filtry zaawansowane” i biała lista (cz. 7) | W | `index.html` (`#pole-wyszukiwania`), `podglad.js` (wzory pól, komunikat błędu, dopiski, zakres spraw), `serwer_podglad`: `pole` sprawdzane wobec `wzory.POLA` (zły wpis → 400), karta przez `wydawane.karta`, identyfikatory publiczne; testy w `test_serwer_podglad.py` |

**Część 7 → inni**

| pozycja | stan | dowód / uzasadnienie |
|---|---|---|
| 1., 4. negacje `.gitignore` dla plików klienta podglądu (cz. 8) | W | `!produkcja/podglad/{index.html,podglad.js,styl.css}` |
| 2. `zloz_baze.sh` bez statycznego podglądu (cz. 4) | W | skrypt buduje bazę roboczą (`$BAZA.budowa`, potem `mv -f`) i nie woła `zbuduj_podglad.py` |
| 3. `api_szukaj`: ochrona, `X-Danaco-Uzytkownik`, identyfikatory publiczne (cz. 6) | W | część 6, potwierdzone po scaleniu testami `produkcja/usluga/testy` |
| 3. `README.md` — wiersz `produkcja/podglad/` (cz. 8) | W | „warstwa kliencka podglądu na żywo …, nie zrzut statyczny” |
| 5. bramka: `sprawdz_jednostki.roznice()` (cz. 1) | W | `zarzuty_pozostalosci_jednostek` w trybie wydanie; `test_bramka_scalenie.py` |
| 6. jednostka podglądu bez zmiennych ścieżek (cz. 2) | W | wzorzec `danaco-instytucje-podglad.service.wzor` bez `Environment=` ścieżek; `serwer_podglad` bierze `ROBOCZE`/`PRODUKCJA` z ustawień |
| 7. e-kancelaria.app, danaco-lex.pl: nagłówek `X-Danaco-Uzytkownik` | U | poza repozytorium kodu — zadanie Operatora (sekcja 9) |
| R1 (poprawki zakresowe, runda 1): e-kancelaria.app — kontakty w liście wyników | U | poza repozytorium kodu — zmiana widoku e-kancelaria.app, zadanie Operatora (sekcja 9, poz. 5). `/szukaj` i `/przegladaj` nie niosą już `adres`, `telefon`, `email` (zarzut 5, pkt 58); kontakt wydaje tylko karta (`/jednostka`, `/urzad`) oraz `/wlasciwosc`. Widok `e-kancelaria-app/danaco-web/aplikacja/src/app/instytucje/page.tsx:46` wyświetla `w.adres`, `w.telefon`, `w.email` z `/przegladaj` (`przegladajJednostki` w `src/lib/instytucje.ts`), więc musi pobrać je z karty. `instytucje/wlasciwosc/page.tsx:48` działa dalej — `/wlasciwosc` zwraca `adres`, `telefon`, `email` |

**Część 8 → inni**

| pozycja | stan | dowód / uzasadnienie |
|---|---|---|
| ruff na całości | W | `ruff check kod produkcja` — „All checks passed!” (sekcja 5) |
| mypy na całości | W | `mypy` — „Success: no issues found in 139 source files” |
| pkt 23 — wpięcie modułów osieroconych | W | wedle pkt 106 (zastępuje 23): `sprawdz_swiezosc` wpięty w bieg, `przypisz_podstawy` — narzędzie ręczne, `oczysc_zrodla` — niewpięty (materiał wi.lex.pl); rozstrzygnięcie w `kod/dokumentacja/NARZEDZIA-RECZNE.md` |
| pkt 66 — dwa `word_drogi_kultura.py`, układ pakietowy | W | oba na liście C (pkt 106), nieujednolicane; układ pakietowy — sekcja 4 |
| pkt 79 — `UKLAD`, `WYSZUKIWARKA`, `ASYSTENT`, `INSTYTUCJE` | W | przepisane przez właścicieli (części 2, 6, 7); scalenie dopisało dopiski, `zakres_dane`, filtry podglądu i uruchamianie modułem |
| `zsynchronizuj_zdalne.sh` bez `git lfs push --all` (cz. 2/3) | W | wiersz usunięty |
| bramka liczb — `kod/korekty/README.md` (cz. 1) | W | plik w wykazie dokumentów bramki; znaczniki odświeżone |
| `produkcja/kopia-bezpieczenstwa/README.md` | W | opisuje cofnięcie przez `cofnij.sh` |

### 4. Kroki dla agenta scalającego

**Przepis całościowy części 8.**

- **66 — układ pakietowy.** 30 nowych `__init__.py` (`kod`, jego pakiety
  i katalogi `testy/`, `produkcja`, `produkcja/usluga`; razem 38 w repozytorium),
  `kod/zrodlo/__init__.py` przepisany na import pełną ścieżką; import pełną ścieżką
  (`from kod.x import y`), w `produkcja/usluga` względny. `sys.path.insert`:
  83 w `a4ba596`, 188 po dziewięciu scaleniach (`7a21fc5`), **0** teraz. Programy
  i skrypty wołają moduły (`python3 -m kod.aktualizacja.bramka_bazy` …), `pytest`
  ma `pythonpath = ["."]`. Wyjątki świadome: `most_instytucje.py` zostaje
  samodzielny (Operator kopiuje go poza projekt — PAKIET-PRZELACZENIA, krok 8),
  `lex_poczta.py` z LEX wczytywany po ścieżce z ustawień
  (`importlib.util.spec_from_file_location`). Podmoduły `kod.zrodlo` mające własne
  wywołanie (`buduj`, `zestaw`, `wypis_zrodla`) pakiet wczytuje leniwie —
  `python3 -W error::RuntimeWarning -m kod.zrodlo.buduj --help` przechodzi (runpy
  nie wykonuje modułu dwa razy). Jednostki w repozytorium: `WorkingDirectory` =
  katalog projektu, `ExecStart=/usr/bin/python3 -u -m produkcja.usluga.api_instytucje`
  (`…api_szukaj`, `kod.podglad.serwer_podglad`).
- **68 — pokrycie.** Konfiguracja części 8 (`[tool.coverage.*]`, `source`)
  obejmuje wszystkie moduły pakietów; układ pakietowy niczego w niej nie zmienia.
- **70 — mypy** na całości: adnotacje pustych kontenerów, `ModuleType | None`
  dla importów warunkowych, `@overload` w `api_instytucje.wiersz`, jawna obsługa
  `None`; `ignore_missing_imports` zdjęte.
- **71 — ruff** na całości, plik po pliku, **bez `--fix` na całości**; każda
  pozostawiona dyrektywa `noqa` (BLE001, PLC0415, SIM115) ma uzasadnienie
  w komentarzu. Lista C (martwy kod pkt 106) wyłączona z ruff i mypy w
  `pyproject.toml`.

**Kroki z raportów części.**

| część | krok | stan |
|---|---|---|
| 1 | scalić `bramka_bazy.py` i `test_bramka_runda1.py` | wykonane |
| 1 | pięciu plików `lex-drzewo/*.json` nie wciągać | wykonane — w żadnej rewizji scalenia ich nie ma |
| 1 | R8b — położenie TERC/SIMC | wykonane (sekcja 3) |
| 1 | R10b — nie zawężać wzoru `teryt_jednostki` do 7 cyfr | zachowane |
| 1 | pełna bramka na pierwszym kandydacie ze źródła prawdy | po zestawach — dziś bramka na kopii produkcji: sekcja 6 |
| 2 | domknąć `bieg_kwartalny.sh` po scaleniu części 3 i 4 | wykonane — kroki 0–5 z modułami części 3 i 4 |
| 2 | migracja układu na kopii, pierwsze wydanie w przedsionku | pakiet przełączenia (pkt 105) |
| 3 | bieg wydajności po załadowaniu kancelarii | po dopisaniu kart kancelarii (decyzja Operatora) |
| 3 | Z16 — `bieg_raport.sh` i drzewo wi.lex.pl | pkt 106/107: przełączyć na wykaz KPP albo usunąć z pobieraczem drzewa; dziś skrypt woła moduł i bierze `ROBOCZE` z `polozenia` |
| 4 | źródło prawdy w `dane/zrodlo-prawdy`, `ZRODLO_PRAWDY` w ustawieniach | ustawienie jest (`KATALOG_DANYCH / "zrodlo-prawdy"`); wypis w repozytorium danych — etap 3a, rewizja `c947cec`. Sprawdzenie kodem scalenia: `python3 -m kod.zrodlo.buduj --korzen dane/zrodlo-prawdy --baza <cel>` buduje bazę (kod 0), miernik trafności na niej bez zmian (sekcja 5) |
| 4 | zestawy przez `zastosuj_zestaw` | etap zestawów (sekcja 8) |
| 4 | pierwsze wydanie przez `zbuduj_baze` | pakiet przełączenia; przeszkoda w zatwierdzeniu — sekcja 8 |
| 4 | klucze budowy w manifeście | wykonane |
| 5 | odtworzyć zestawy `python3 -m kod.poprawki.uruchom` | wykonane na kopii K1 do `.dane-robocze/scalenie/czesc-5/`: walidacja K4 bez kolizji, kod 0; wszystkie 22 pliki (`zestaw-p*`, `wykaz-p*`, `dedup-p18`) **bajt w bajt** równe plikom części 5 (`cmp`) |
| 5 | wcielić `kod/poprawki/*` | wykonane (scalenie części 5, pakiet `kod.poprawki`) |
| 5 | zestawy i wykazy do części 4 / przedsionka | etap zestawów |
| 6 | pytest części 6 i miernik z `--odniesienie` po scaleniu 4 i 7 | wykonane — na kopii produkcji i na bazie zbudowanej ze źródła prawdy (sekcja 5); odniesienie nienadpisane |
| 7 | zabezpieczyć żywy podgląd przed scaleniem w katalogu głównym | decyzja Operatora przy przejściu `main` (sekcja 9) |
| 7 | pliki klienta podglądu śledzone, bez statycznego zrzutu | wykonane |
| 7 | kopia bazy do prób poza scaleniem | wykonane — `produkcja/biezaca/` w `.gitignore` |
| 8 | podział kod/dane (pkt 75), gitleaks, wypchnięcie | etapy 3 i 4 (repozytorium danych — etap 3a) |

### 5. Kontrola (katalog pracy, stan etapu 1)

| kontrola | polecenie | wynik |
|---|---|---|
| testy | `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` z kopią K1 | **899 passed, 0 skipped**, kod 0 |
| ruff | `ruff check kod produkcja` | All checks passed! |
| mypy | `mypy` (pliki i wyłączenia z `pyproject.toml`) | Success: no issues found in 139 source files |
| shellcheck | `shellcheck $(git ls-files '*.sh')` | 12 skryptów, 0 uwag |
| typos | `typos` | kod 0 (słowa polskie dopisane do `typos.toml`, strony HTML próbek wyłączone) |
| miernik trafności (kopia produkcji) | `python3 -m kod.szukaj.kontrola_trafnosci --baza produkcja/biezaca/instytucje.db --odniesienie kod/szukaj/odniesienie-trafnosci.json` | MRR 0,959 → 0,959, P@5 0,989 → 0,989, czystość 1,000, cisza 1,000; kod 0 |
| miernik trafności (baza ze źródła prawdy `c947cec`, kod scalenia) | ta sama komenda na bazie z `python3 -m kod.zrodlo.buduj` | MRR 0,959 → 0,959, P@5 0,989 → 0,989, czystość 1,000, cisza 1,000; kod 0 |
| znaczniki liczb w dokumentach | `python3 -m kod.dokumentacja.odswiez_liczby --baza produkcja/biezaca/instytucje.db --na-sucho README.md dokumentacja/WYSZUKIWARKA.md kod/korekty/README.md` | kod 0 (bez rozjazdu) |
| `sys.path.insert` | `rg -c 'sys\.path\.insert' kod produkcja` | 0 plików |

### 6. Bramka na kopii produkcji (informacyjnie)

`python3 -m kod.aktualizacja.bramka_bazy --kandydat produkcja/biezaca/instytucje.db
--biezaca produkcja/biezaca/instytucje.db --tryb bieg` — werdykt **czerwony**, 26
zarzutów, i tak ma być przed zestawami i pakietem:

- 23 zarzuty formatu pól (telefony, faksy, e-maile w kartach, komórkach,
  osobach, warstwie zastanej; 2 REGON-y o 8 cyfrach) — usuwają je zestawy części 5
  (pkt 101, 17) i kanonizacja w biegu;
- dokumentacja rozjechana z bazą — znaczniki odświeżone po tym przebiegu
  (`--na-sucho` = 0, sekcja 5);
- jednostki `danaco-instytucje-api` i `-szukaj` rozjechane z działającymi — wzorce
  w repozytorium uruchamiają moduły; zgodność przyjdzie z wdrożeniem jednostek
  w pakiecie przełączenia.

Uwagi: 145 zastanych niezgodności skrzynek e-Doręczeń oddziałów (wykaz części 5),
warta 91 pominięta w trybie bieg (R7), rejestr TERYT nieobecny w katalogu pracy
(bieg i wdrożenie pobierają go przed bramką), jednostka podglądu nieobecna
na serwerze.

### 7. Zakazy — kontrola

| sprawdzenie | wynik |
|---|---|
| `git -C /danaco/projekty/danaco-lex-instytucje rev-parse main` | `a4ba596011c505c80ddb22c6ecff8b63c9e11270` |
| `git -C /danaco/projekty/danaco-lex-instytucje status --short` | pusto |
| `sha256sum produkcja/biezaca/instytucje.db` (katalog główny) | `ea15f5342614aaf4ffeaeefa9be55f180230dc85d83c09564f2b86c929029fd1` |
| `systemctl show -p ActiveEnterTimestamp,MainPID danaco-instytucje-szukaj danaco-instytucje-api` | szukaj: Fri 2026-09-18 14:48:16 UTC, PID 2160441; api: Fri 2026-09-18 14:47:35 UTC, PID 2159397 |
| pliki w `.git/lfs/objects` | 471 |
| gałęzie `naprawa/1-…`–`naprawa/9-…` | końcówki bez zmian (`208f3ee`, `154b442`, `d37826f`, `46a5fec`, `987a27b`, `25fb4f5`, `9ff5201`, `00b8e9d`, `e86c631`) |

Bez `sudo`, bez zmian w `/etc`, bez `systemctl start/stop/restart/reload`, bez
`kill`; produkcja czytana tylko w trybie do odczytu (kopia K1). Pięć plików
`robocza/zrodla/2026-09-16-lex-drzewo/*.json` (artefakt LFS) poza rewizjami.

### 8. Otwarte — do następnych etapów

1. **Część 3 po rundach 4–5.** Scalona rewizja `88ac743`; końcówka gałęzi `d37826f`
   dokłada 9 rewizji (pobieracz radców z wykazu rejestrradcow.pl, dopasowanie po
   numerze wpisu, zestaw `kancelarie-r5b`): `pobierz_rejestry.py`,
   `przygotuj_kancelarie.py`, `kancelarie.py` i ich testy. Do dociągnięcia
   `git merge --no-ff d37826f` i powtórzenia na tych plikach przepisu 66/70/71
   (importy pełną ścieżką, ruff, mypy).
2. **Zestawy części 5 wobec `zastosuj_zestaw`.** `_lokuj` szuka wiersza wyłącznie
   po `id`, więc: `zestaw-p12` (11 wierszy `wlasciwosc`) i `zestaw-p13` (754 wiersze)
   adresują `wlasciwosc` kluczem złożonym bez `id` — zostaną odrzucone
   („nie znaleziono wiersza”); `zestaw-p13` pisze `zakres_kategorie` i `zakres`
   w `wlasciwosc` z `rodzaj_obszaru = 'zakres spraw'`, a te wiersze żyją teraz
   w `wlasciwosc_rzeczowa` (`zakres_dane`); `zestaw-p15` (terminy) to nowe wiersze,
   których `zastosuj_zestaw` nie wstawia. Do rozstrzygnięcia w etapie zestawów:
   rozszerzyć `zastosuj_zestaw` (klucz złożony dla tabel bez `id`, wstawianie)
   albo przemapować zestawy. `dedup-p18` i `wykaz-p18` przed unikatami — tamże.
3. **Zatwierdzenie pełnego złożenia.** Z `kod.zrodlo` na miejscu
   `zatwierdzenie.zbuduj_ze_zrodla_prawdy` odmawia wydania bez zestawu
   („brak zestawu zmian …”), a `wdroz_wytwor.sh --zatwierdzam` zestawu nie podaje —
   pierwsze wydanie bazy zbudowanej wprost ze źródła prawdy tą drogą nie przejdzie.
   Propozycja dla pakietu przełączenia: uznać kandydata z `metryka.rewizja_zrodla`
   równą bieżącej rewizji źródła za zgodnego (budowa z tej rewizji, bez zapisu).
4. **Migracja układu (pakiet).** Po `git mv produkcja/usluga kod/usluga` trzeba
   zmienić moduły w jednostkach (`-m kod.usluga.api_instytucje` …) i importy
   `produkcja.usluga` w testach; wskaźnik `produkcja` dopisać do `.gitignore`.
   Pierwsze wydanie w nowym schemacie przez tryb wydanie — tryb bieg zgłosi zmianę
   schematu (`zarzuty_schematu_biegu`).
5. **`zrodlo_domena`** — kolumna jest, ale nikt jej nie wypełnia: `zastosuj_zestaw`
   nie przenosi domeny z wiersza zestawu do karty (stopka źródła, pkt 102;
   obowiązkowa od 27.12.2026).
6. **`potwierdzone`** — brak pisarza pola jawnego potwierdzenia (sekcja 3, część 3).
7. **Stary układ pobrań w kodzie** (zgłoszone w `.dane-robocze/naprawa/ETAP-3a.md`
   §9.1): np. `kod/scalanie/polozenia.najnowsze_kierownictwo` szuka
   `*-kierownictwo`, `kod/poprawki/kpp.py:16`, `kod/geokodowanie/geokoduj.py:52`,
   `kod/korekty/teryt_i_dublety.py:29` wskazują `robocza/zrodla/<data>-<źródło>`;
   po przejściu na `dane/pobrania/_calosc/<źródło>/<data>/` nie znajdą plików.
8. **Martwy kod (pkt 106)** — lista C wyłączona z ruff i mypy do czasu usunięcia;
   `podglad_przedsionka.sh`, `zbuduj_podglad.py`, `bieg_raport.sh`/`raport_zmian.py`
   (Z16), `scal_bazy.main` (decyzja nr 1 części 4).
9. **Repozytorium na GitHubie** — plan i `zsynchronizuj_zdalne.sh` mówią
   `DanacoGroup/DanacoLexInstytucje`, zlecenie etapu 4 —
   `DanacoGroup/danaco-lex-instytucje`; nazwę trzeba ujednolicić przed wypchnięciem.

### 9. Decyzje Operatora

1. **Tor importu `scal_bazy.main` (decyzja nr 1 części 4) — nierozstrzygnięty.**
   Jednorazowy import z drzewa wi.lex.pl trzyma własną stałą `SCHEMAT` (karty bez
   `NOT NULL`/FK, warstwa zastana kopiowana z bazy wejściowej) i nie zna zmian
   scalenia (`telefon_dopisek`, `faks_dopisek`, `zrodlo_domena`,
   `wlasciwosc_rzeczowa`, nowe indeksy) — baza z tego toru nie odpowiada
   `schemat.sql`. Nie woła go żaden skrypt (`zloz_baze.sh` buduje przez
   `python3 -m kod.zrodlo.buduj`), tylko `kod/scalanie/testy/test_main_dymny.py`.
   Do decyzji: wycofać w pkt 106 (jeden DDL dla obu torów) czy utrzymać.
2. **Przejście `main` na wynik scalenia razem z jednostkami (pakiet przełączenia,
   pkt 105).** Kod po scaleniu jest pakietem; czynne jednostki uruchamiają pliki
   `produkcja/usluga/api_*.py` i po przejściu `main` bez wymiany jednostek usługi
   nie wstaną po restarcie. Kolejność (git jako `danaco-root`, `install`
   i `systemctl` jako root, bez `sudo`):
   ```bash
   cd /danaco/projekty/danaco-lex-instytucje
   cp -a produkcja/podglad "produkcja/podglad.zrzut-$(date +%F)"   # żywy zrzut (część 7)
   install -d -m 700 /root/jednostki-przed-scaleniem                 # droga odwrotu poza /etc
   cp -a /etc/systemd/system/danaco-instytucje-api.service \
         /etc/systemd/system/danaco-instytucje-szukaj.service /root/jednostki-przed-scaleniem/
   git merge --ff-only naprawa/scalenie
   # od razu: PAKIET-PRZELACZENIA.md krok 4 (jednostki, drop-iny, token 8773),
   # potem krok 9 (restart i sprawdzenie), na końcu:
   python3 kod/aktualizacja/systemd/sprawdz_jednostki.py          # bez różnic
   ```
   Odwrót: `git reset --keep a4ba596` w katalogu głównym, jednostki z
   `/root/jednostki-przed-scaleniem/` z powrotem do `/etc/systemd/system/`,
   `systemctl daemon-reload`, restart obu usług.
3. **Pozostałe kroki pakietu części 7** (`PAKIET-PRZELACZENIA.md`): Caddy z limitem,
   chroniony plik poświadczeń, pozostałość `danaco-instytucje-szukaj.service.przed-procesami`,
   zbłąkany Caddy na 8899, `chmod g-w produkcja/biezaca`, most e-kancelarii —
   polecenia w dokumencie, kroki 1–9.
4. **Nagłówek `X-Danaco-Uzytkownik` po stronie e-kancelaria.app i danaco-lex.pl**
   oraz przekazanie `DANACO_SZUKAJ_TOKEN` klientom 8773 — poza repozytorium.
5. **Kontakty w liście wyników e-kancelaria.app** (część 7, „Poprawki zakresowe —
   runda 1”) — poza repozytorium. Po przejściu `main` na wynik scalenia (poz. 2)
   `/szukaj` i `/przegladaj` nie niosą `adres`, `telefon` ani `email` (zarzut 5,
   pkt 58); kontakt wydaje tylko karta (`/jednostka`, `/urzad`) oraz `/wlasciwosc`.
   Widok `e-kancelaria-app/danaco-web/aplikacja/src/app/instytucje/page.tsx:46`
   wyświetla `w.adres`, `w.telefon`, `w.email` z `/przegladaj`, więc **lista wyników
   e-kancelarii straci adres, telefon i e-mail, dopóki widok nie pobierze ich
   z karty**. Na kopii K1, fraza „Krowodrzy”: kod `a4ba596` daje 22 z 22 wierszy
   z kontaktami (`/szukaj` i `/przegladaj`), kod `naprawa/scalenie` — 0 z 22. Wiersz
   listy prowadzi już do karty (`/instytucje/jednostka/${w.id}`), a
   `instytucje/wlasciwosc/page.tsx:48` działa dalej. Do decyzji: zmienić widok przed
   poz. 2 albo przyjąć przejściowy brak kontaktów w liście. Miejsce zmiany:
   ```bash
   grep -n 'w\.adres' /danaco/projekty/e-kancelaria-app/danaco-web/aplikacja/src/app/instytucje/page.tsx   # wiersz 46
   ```
6. **Progi ochrony** (budżet 300/2 000, 8/s, 600/h, 5 000/dobę) — akceptacja albo
   własne `DANACO_OCHRONA_*` w pliku środowiska usługi.
7. **Reguła `E501`** — włączyć (przełamanie ok. 200 wierszy) czy zostawić wyłączoną.
8. **Pamięć podręczna uv dla bramki (R11b części 1)**:
   ```bash
   install -d -o danaco-root -g danaco-user -m 2775 /danaco/programy/python/cache
   UV_CACHE_DIR=/danaco/programy/python/cache UV_PYTHON_INSTALL_DIR=/danaco/programy/python/wersje \
     UV_PROJECT_ENVIRONMENT=/danaco/programy/srodowiska/bramka-testy uv sync --frozen --group test
   ```
9. **Rodzina „nazwisko” w oknie wyszukiwarki** (część 6, pkt 48 wobec
   WYMAGANIA-STALE 5.2) — potwierdzenie odstępstwa.
10. **Adresy radców i adwokatów, dopisanie kart kancelarii** (część 3, pkt 38) —
    wyłącznie po zatwierdzeniu.
11. **Wykazy do weryfikacji pozycja po pozycji** (część 5) i pierwsze wydanie ze
    źródła prawdy przed zamknięciem pkt 16 (ETAP-3a, decyzja 2).
12. **`git-filter-repo` w `/danaco/programy`, prywatne repozytorium na GitHubie,
    wypchnięcie kodu** — etap 4 (polecenia w `kod/dokumentacja/PODZIAL-KOD-DANE.md`).

## Etap 1 — weryfikacja

Weryfikator etapu 1, 19.09.2026, rewizja sprawdzana `ba07b86` (gałąź `naprawa/scalenie`).
Wszystko sprawdzone własnymi poleceniami, na świeżej kopii bazy wedle K1.
**Werdykt: do poprawy.** Jest jeden zarzut: w raporcie brakuje jednej pozycji. Kod,
testy i kontrole są zgodne.

### Sprawdzone i zgodne

- **Scalenie.** `git branch --merged` wykazuje `naprawa/1`, `2`, `4`–`9`, a `git merge-base
  --is-ancestor 88ac743 naprawa/scalenie` daje 0. Końcówki gałęzi są bez zmian (część 3:
  `d37826f`, niescalona celowo). Pierwszy rodzic od `cad4a30` ma 13 rewizji zgodnych z sekcją 1.
- **Utrata treści (K3).** Porównałem każdy plik zmieniony przez gałąź N (od `a4ba596`,
  dla części 3 do `88ac743`) z `naprawa/scalenie`. Brakuje wyłącznie
  `kod/korekty/slownik_asystenta.py` i jego testu, które usunięto na żądanie części 6
  (poz. 8). Z testów części znikł tylko `test_wejscie_z_symulowanym_zrodlem_konczy_sie_kodem_0`.
  Zastępuje go `test_wejscie_ze_zrodlem_prawdy_konczy_sie_kodem_0` na prawdziwym
  `kod.zrodlo`. Pozostałe różnice wynikają z układu pakietowego, adnotacji mypy, reguł
  ruff i z uzasadnionych zmian między częściami: separator `; `, `opisy_rodzajow`,
  `ODRZUCONE_PODMIANY`, `$ROBOCZE/baza`, podgląd przez białą listę.
  `pyproject.toml` łączy `[project]` i `[dependency-groups]` części 1 z `[tool.*]` części 8.
  Lista C jest wyłączona z ruff i mypy zgodnie z przepisem części 8, krok 1.
- **`instytucje_db.py` na `schemat.sql`.** Pusta baza otwiera się bez wyjątku
  (47 tabel), także przy drugim otwarciu. `zacznij_bieg` nadaje `id` = 1. Na kopii
  produkcji `BazaInstytucji` zgłasza `BazaSerwowanaError`. `inicjuj=False` razem z
  `utworz_schemat(wymus=True)` przechodzi bez wyjątku.
- **`/wlasciwosc` (8772), Kraków.** `sady.rejonowy[0]` ma `adres` „Przy Rondzie 7,
  31-547 Kraków”, `telefon` „+48 12 619 50 86”, `email`, `faks` i `epuap`.
- **Zmiany między częściami i kroki scalającego.** Sprawdziłem je w kodzie:
  - zgodność kodu z bazą w `api_instytucje` i `api_szukaj`;
  - kroki 0–5 w `bieg_kwartalny.sh` (świeżość, kopia, TERYT `--zapewnij`,
    `przygotuj_podmiany`, `zbuduj_kandydata`, bramka z `--tryb bieg`);
  - `--podsumowanie` w `wejscie_na_produkcje`;
  - w `schemat.sql` 2026.09.19.1: dopiski, `zrodlo_domena`, 7 indeksów filtrów,
    brak `i_sciezki_inst`;
  - `kanoniczny_telefon`, który daje `+48 12 345 67 89; +48 12 345 67 80`;
  - usunięty `slownik_asystenta`;
  - negacje `.gitignore`;
  - `zloz_baze.sh` bez podglądu statycznego;
  - `bieg_wydajnosci.py` i brak heredoków z Pythonem w skryptach;
  - `KLUCZE_BUDOWY`;
  - `zsynchronizuj_zdalne.sh` bez `lfs push`;
  - w bramce: `warta_formatow`, `zarzuty_sum_i_skrzynek`,
    `zarzuty_pozostalosci_jednostek` i `kod/korekty/README.md` w bramce liczb;
  - TERYT w `wdroz_wytwor.sh`;
  - `zapisz_odrzucone` z kluczem z zestawu.

  `python3 -W error::RuntimeWarning -m kod.zrodlo.{buduj,zestaw,wypis_zrodla} --help`
  przechodzi. `git grep -c 'sys\.path\.insert' HEAD -- kod produkcja` nie znajduje nic.
- **Krok części 5.** `python3 -m kod.poprawki.uruchom produkcja/biezaca/instytucje.db
  <katalog w scratchpadzie>` na wejściach i rejestrach części 5 kończy się kodem 0.
  Wszystkie 22 pliki są bajt w bajt równe plikom `.dane-robocze/czesc-5` (`cmp`).
- **STAN-PRAC.md.** `git diff cad4a30 HEAD -- dokumentacja/STAN-PRAC.md` pokazuje
  4 zmienione wiersze sekcji S i dopisaną sekcję D. Stan z `cad4a30` jest zachowany.

### Kontrola całości (kopia K1 wykonana na nowo o 10:45)

| kontrola | wynik |
|---|---|
| `pytest -q -p no:cacheprovider -rs` | **899 passed**, 0 skipped, kod 0 (256 s) |
| `ruff check kod produkcja` | All checks passed! |
| `mypy` | Success: no issues found in 139 source files |
| `shellcheck $(git ls-files '*.sh')` | 12 skryptów, kod 0 |
| `typos` | kod 0 |
| miernik trafności na kopii K1 | MRR 0.959 → 0.959, P@5 0.989 → 0.989, czystość i cisza 1.000, kod 0 |
| `kod.zrodlo.buduj` z `dane@c947cec` i miernik na tej bazie | budowa kod 0 (13 s), miernik jak wyżej, kod 0 |
| `odswiez_liczby --na-sucho` (3 dokumenty) | kod 0 |
| `git status --short` w katalogu pracy po testach | wyłącznie 5 plików `lex-drzewo/*.json` (artefakt LFS, znany) |

### Zarzut

1. **Brak w raporcie pozycji części 7 „Zmiana wymagana u innych (e-kancelaria.app)”.**
   Pozycja stoi w `CZESC-7.md`, w sekcji „Poprawki zakresowe — runda 1”. Weryfikator
   części 7 polecił ująć ją razem z poz. 7. Treść pozycji: wykazy `/szukaj` i
   `/przegladaj` nie niosą już kontaktów, a widok
   `e-kancelaria-app/danaco-web/aplikacja/src/app/instytucje/page.tsx:46` je wyświetla
   (`w.adres`, `w.telefon`, `w.email`). Tych pól trzeba teraz szukać w karcie.
   Sprawdzenie na kodzie scalenia: `obsluz('/szukaj', {'q': 'Krowodrzy'})` zwraca
   wiersze z kluczami `etykieta, id, jednostka_nadrzedna_id, miejscowosc, nazwa,
   rodzaj, szczebel, wojewodztwo`, bez `adres`, `telefon` i `email`.
   `grep -n 'page.tsx\|przegladaj' dokumentacja/naprawa/SCALENIE.md` nie znajduje
   niczego, a w decyzjach Operatora z meldunku tej pozycji też nie ma.
   **Oczekiwane:** pozycja w sekcji 3 (tabela części 7) ze stanem U, bo leży poza
   repozytorium, oraz w sekcji 9 obok poz. 4. Tam trzeba zapisać, że po przejściu
   `main` lista wyników e-kancelarii straci adres, telefon i e-mail, dopóki widok
   nie pobierze ich z karty. Poprawka dotyczy tylko dokumentu i nie wymaga ponownych testów.

### Zakazy

| sprawdzenie | wynik |
|---|---|
| `git -C /danaco/projekty/danaco-lex-instytucje rev-parse main` | `a4ba596011c505c80ddb22c6ecff8b63c9e11270` |
| `git -C /danaco/projekty/danaco-lex-instytucje status --short` | pusto |
| `sha256sum produkcja/biezaca/instytucje.db` (katalog główny) | `ea15f5342614aaf4ffeaeefa9be55f180230dc85d83c09564f2b86c929029fd1` |
| `systemctl show -p ActiveEnterTimestamp,MainPID …` | szukaj: Fri 2026-09-18 14:48:16 UTC, PID 2160441; api: Fri 2026-09-18 14:47:35 UTC, PID 2159397 |
| pliki w `.git/lfs/objects` | 471 |
| dane w gicie kodu | `git diff --name-only --diff-filter=A cad4a30 HEAD` nie dodaje plików `.db/.jsonl/.csv/.xml/.json/.zip` z danymi |
| jednostki w `/etc/systemd/system` | czasy zmian z 15–17.09, bez zmian |

Naruszeń nie ma. Weryfikator pracował wyłącznie w katalogu pracy i w swoim scratchpadzie.
W katalogu pracy odświeżył tylko kopię K1 (`produkcja/biezaca/`, poza gitem).

## Etap 1 — poprawki, runda 1

Agent scalający, 19.09.2026, gałąź `naprawa/scalenie` od `44da2eb`. Zakres: wyłącznie
zarzut 1 weryfikacji etapu 1. Zmieniony jest tylko ten dokument; kod i testy bez zmian
(weryfikator: poprawka nie wymaga ponownych testów).

**Zarzut 1 — brak pozycji części 7 „Zmiana wymagana u innych (e-kancelaria.app)”.**

- **Co zrobiono.** Sekcja 3, tabela części 7: wiersz „R1 (poprawki zakresowe, runda 1):
  e-kancelaria.app — kontakty w liście wyników” ze stanem U (poza repozytorium kodu).
  Sekcja 9: nowa poz. 5 tuż po poz. 4 (nagłówek `X-Danaco-Uzytkownik`) — po przejściu
  `main` lista wyników e-kancelarii straci adres, telefon i e-mail, dopóki widok nie
  pobierze ich z karty; dalsze pozycje przenumerowane (dawne 5–11 → 6–12; w dokumentacji
  nie ma odwołań do ich numerów). Ta sama pozycja jest w decyzjach Operatora meldunku.
- **Polecenia i wyniki** (kod scalenia — katalog pracy; kod `main` — `git archive a4ba596
  produkcja/usluga` do scratchpadu; oba na kopii K1 `produkcja/biezaca/instytucje.db`
  katalogu pracy, `DANACO_INSTYTUCJE_TOKEN=x`):

| polecenie | wynik |
|---|---|
| `obsluz('/szukaj', {'q': 'Krowodrzy'})`, kod scalenia (`from produkcja.usluga import api_instytucje`) | 22 wiersze, klucze `etykieta, id, jednostka_nadrzedna_id, miejscowosc, nazwa, rodzaj, szczebel, wojewodztwo`; z `adres`/`telefon`/`email`: 0 |
| `obsluz('/przegladaj', {'q': 'Krowodrzy'})`, kod scalenia | 22 wiersze, te same klucze; z kontaktami: 0 |
| to samo na kodzie `a4ba596` (`import api_instytucje` w `produkcja/usluga`) | `/szukaj` i `/przegladaj`: 22 z 22 wierszy z niepustym `adres`, `telefon` albo `email` |
| `grep -n 'w\.adres' …/e-kancelaria-app/danaco-web/aplikacja/src/app/instytucje/page.tsx` | `46:` `{[w.adres, w.telefon ? … : null, w.email].filter(Boolean)…}` |
| `grep -n 'przegladaj' …/aplikacja/src/lib/instytucje.ts` | `przegladajJednostki` → `wolaj<StronaPrzegladania>("przegladaj", …)` |
| `grep -n -e 'page.tsx' -e 'przegladaj' dokumentacja/naprawa/SCALENIE.md` | trafienia w sekcji 3 (wiersz R1 części 7), w sekcji 9 (poz. 5), w zarzucie weryfikacji i w tym raporcie |

**Zakazy (po poprawce).** `main` = `a4ba596011c505c80ddb22c6ecff8b63c9e11270`;
`git status --short` w katalogu głównym pusto; sha256 bazy produkcyjnej
`ea15f5342614aaf4ffeaeefa9be55f180230dc85d83c09564f2b86c929029fd1`; szukaj: Fri
2026-09-18 14:48:16 UTC, PID 2160441; api: Fri 2026-09-18 14:47:35 UTC, PID 2159397;
`.git/lfs/objects` — 471 plików; końcówki `naprawa/1-…`–`naprawa/9-…` bez zmian.
Pięć plików `robocza/zrodla/2026-09-16-lex-drzewo/*.json` (artefakt LFS) poza rewizją.

## Tor 1 — dociągnięcie części 3

Gałąź `naprawa/tor-1` (od `naprawa/scalenie`). Rewizja scalająca `4b58cbc`
(`git merge --no-ff naprawa/3-zrodla`) dokłada rewizje części 3 od `2143951`
do `d37826f` (rundy 4–5, stan zatwierdzony).

- Konflikt tylko w `kod/zrodla_otwarte/przygotuj_kancelarie.py` (`_indeks_radcow`):
  treść części 3 (indeks po numerze wpisu, numery niejednoznaczne), z adnotacjami
  `dict`/`list` wymaganymi przez mypy gałęzi scalenia. Importy pakietowe (pkt 66)
  zachowane, `sys.path.insert` w scalonych plikach brak.
- `kod/pobieranie/testy/test_rejestry.py`: `import re` z wnętrza testu na górę
  pliku (ruff PLC0415).
- Dowody: `ruff check` na zmienionych plikach — czysto; `mypy` — „no issues found
  in 139 source files”; pełny pytest na kopii bazy — 910 passed.
## Tor 2 — martwy kod (pkt 106, brzmienie pkt 23)

**Co zrobiono.** Usunięte (`git rm`) wszystkie pozycje obu tabel pkt 106: pobieranie drzewa
wi.lex.pl (`pobierz_drzewo`, `karta_drzewa`, `scal_czesci`), jednorazowe pobieracze
(`nauka`, `pobierz_wlodarzy`, `kod/pobieranie/word_drogi_kultura`), `kod/zasilanie/*`
poza `wspolne.py` (z `przetwarzanie/` i jego README), kontrole warstwy katalogowej
(`porownaj_z_katalogiem`, `sprawdz_katalog`, `sprawdz_scalenie`), `zbuduj_podglad.py`
z testem i `podglad_przedsionka.sh`. Pozycje „do sprawdzenia” — usunięte, bo scalony
`zloz_baze.sh` ani nic innego ich nie woła. Dodatkowo usunięty `oczysc_zrodla.py`
z testem (NARZEDZIA-RECZNE: „do oceny w pkt 106”; czyścił materiał wi.lex.pl, nie
wołał go żaden krok). Zdjęte wyłączenia listy C w `pyproject.toml` (ruff, mypy);
odwołania poprawione w `README.md`, `kod/dokumentacja/NARZEDZIA-RECZNE.md`,
`kod/korekty/katalog_i_wlodarze.py` (docstring). Pkt 23 przepisany na rozstrzygnięcie
wedle pkt 106, pkt 23 i 106 odhaczone. `kod/pobieranie/pobierz_rejestry.py`
i `kod/zrodla_otwarte/*kancelari*` (tor 1) nietknięte.

**Dowody.**

| polecenie | wynik |
|---|---|
| `rg -l <nazwa>` dla każdej usuwanej nazwy (kod, `produkcja/`, `pyproject.toml`, `*.sh`, testy) | trafienia wyłącznie w dokumentach i w samym `pyproject.toml` (wyłączenia listy C); `kod.zasilanie` importowane tylko jako `kod.zasilanie.wspolne` |
| `grep` nazw w `/danaco/projekty/danaco-lex-instytucje/produkcja` i `/etc/systemd/system/*danaco*` (odczyt) | brak trafień |
| `rg` usuniętych nazw po zmianie (bez `robocza/`, `dokumentacja/naprawa/`) | tylko `PLAN-NAPRAWCZY.md` i `NARZEDZIA-RECZNE.md` (zapis usunięcia) |
| `pytest -q` (kopia bazy produkcyjnej) | 888 passed |
| `ruff check kod` | All checks passed |
| `shellcheck` | nie dotyczy — żaden skrypt nie zmieniony, jeden usunięty |
## Tor 3 — mapa Google (pkt 110), wartość filtru spoza słownika (pkt 39), postback eTeryt (pkt 29)

- **110.** `kod/szukaj/mapa.py`: pole `mapa` karty (`zapytanie` = nazwa z adresem,
  `szerokosc`, `dlugosc`), klucz ze zmiennej `GOOGLE_MAPS_EMBED_KEY` albo z pliku
  `/etc/danaco/mapy-google.env` (`DANACO_MAPY_GOOGLE_ENV` nadpisuje ścieżkę), adres ramki
  Maps Embed API w trybie miejsca i adres „Wyznacz trasę” bez klucza. `wydawane.karta`
  dokłada pole `mapa` do `/instytucja` — bez adresów Google w danych. Podgląd: znak
  `mapa_osadzenie` na karcie (bez klucza), trasa `/api/mapa?id=` wołana dopiero po
  kliknięciu „Pokaż na mapie Google”; ramka w obrębie strony, „Wyznacz trasę” w tym
  samym oknie; bez klucza przycisku mapy nie ma, trasa działa. Klucz w próbach wyłącznie
  atrapą; pliku z kluczem nie czytano. Dokumentacja: `WYSZUKIWARKA.md` § 5,
  `WYMAGANIA-STALE.md` 1.4 (zakaz dotyczy serwisów konkurencyjnych), zdjęta sprawa
  „mapa w podglądzie” z `rozbudowa/README.md`.
- **39 (uzupełnienie).** `kod/szukaj/slownik_filtrow.py`: wartość `rodzaj`, `grupa`,
  `podgrupa`, `wojewodztwo`, `powiat` spoza słownika kart daje `komunikat` („Nieznany
  rodzaj »Urzędy Skarbowe« — poprawna nazwa: »Urzędy skarbowe«.”) i `nieznane_wartosci`
  z podpowiedzią — w `/szukaj`, `/najblizej` i w `/api/szukaj` podglądu.
- **29 (uzupełnienie).** `teryt.pobierz`: strona bez `__VIEWSTATE`, odpowiedź inna niż zip
  i CSV bez kolumny `GMI`/`SYM` kończą się `RuntimeError` z przyczyną; CSV zapisywany przez
  plik tymczasowy, więc przerwane pobranie nie zostawia pliku uznawanego za rejestr.
- **Dowody.** Próby: `kod/szukaj/testy/test_mapa.py` (4), `kod/szukaj/testy/test_slownik_filtrow.py` (3),
  `produkcja/usluga/testy/test_mapa_i_slownik.py` (3), `kod/podglad/testy/test_serwer_podglad.py`
  (+3: mapa bez klucza, z atrapą klucza, rodzaj spoza słownika), `kod/zrodla_otwarte/testy/test_teryt.py`
  (+3 przypadki złej odpowiedzi eTeryt). `ruff check` na zmienionych plikach — czysto.
- **Pełny pytest** (kopia bazy w `produkcja/biezaca`, rewizja `1a3ed7f`): 915 passed in 542 s.
## Tor 4 — skrypt roota (111), weryfikacja przedsionka (109), dokumenty (108)

- **111** `kod/instalacja/przygotuj_serwer.sh` — jedno polecenie roota: katalogi bramki
  `/danaco/programy/uv{,/cache,/python}` i `/danaco/programy/srodowiska/bramka-testy`
  (danaco-root:danaco-user, 2775); klucz map → `/etc/danaco/mapy-google.env` (root:danaco-user, 640,
  plik tymczasowy usuwany po `cmp`); git-filter-repo v2.47.0 z kontrolą SHA-256 wedle
  `PODZIAL-KOD-DANE.md`; krok pakietu przełączenia przez `--z-pakietem` (woła
  `kod/aktualizacja/systemd/pakiet_przelaczenia.sh` albo `PAKIET_PRZELACZENIA`; skrypt pakietu
  jeszcze nie istnieje — dziś kroki z `PAKIET-PRZELACZENIA.md`). Tryb `--proba` wypisuje kroki.
  Nie uruchomiony. Dowód: shellcheck czysty; `pytest kod/instalacja` — 5 zaliczonych.
- **109** `dokumentacja/WERYFIKACJA-PRZEDSIONKA.md` — dowód przy zmianie, klasy, sygnały
  (w całości), próbka w klasach z rozmiarem i ziarnem, własne pobranie, werdykty, `--odrzucone`,
  raport w `dziennik/`, zatwierdzenie wyłącznie `zatwierdz_bieg.sh`. Pola dowodu i sygnały w samym
  biegu — niewykonane (otwarte).
- **108** `WYMAGANIA-STALE.md` 2.1 i 2.3, plan 75/89/96/30, `KONTRAKTY.md` K4 — dwa repozytoria
  (kod → GitHub `DanacoGroup/danaco-lex-instytucje`, prywatne; dane → `dane/`, lokalnie, blokada
  wypchnięcia), para rewizji w manifeście, cofanie w parze; wydanie niesie bazę, nie kopię danych;
  historia danych wyłącznie w `dane/`. Pkt 23 nietknięty (tor 2). `STAN-PRAC.md`: 108/109/111 `[~]`.
