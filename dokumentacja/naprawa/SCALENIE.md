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
## Etap 3a

Treść raportu `.dane-robocze/naprawa/ETAP-3a.md` przeniesiona bez zmian:

## Etap 3a: repozytorium danych `dane/`

Repozytorium danych stoi w `/danaco/projekty/danaco-lex-instytucje/dane`. Ma własny `.git`,
zdalnego nie ma, a wypchnięcie blokuje hook `pre-push`. HEAD to `c947cec` (drzewo
`fa151520…`), w historii jest 37 rewizji. W drzewie roboczym leży wyłącznie stan bieżący:
`.gitattributes`, `pobrania/` (358 plików) i `zrodlo-prawdy/` (203 pliki). Obiektów LFS jest
617 i każdy jest samodzielną kopią (liczba dowiązań 1), więc żaden nie dzieli pliku
z `.git/lfs/objects` repozytorium kodu. Wszystkie 471 obiektów głównego repozytorium są
w `dane/`, a ich sumy SHA-256 się zgadzają. Warta 91: baza zbudowana ze źródła prawdy
ma 47 tabel. 34 z nich mają odcisk treści równy produkcji. Pozostałe 13 to świadome zmiany
i cienie FTS, każda sprawdzona osobno. Nieoczekiwanych różnic: 0.

Katalogów `.galezie/scalenie`, `main` ani głównego katalogu roboczego ten etap nie zmieniał.
Kod projektu (część 4) uruchamiano tylko z `.galezie/czesc-4`, z ustawieniami
`PYTHONDONTWRITEBYTECODE=1` i `DANACO_INSTYTUCJE_DANE=/danaco/projekty/danaco-lex-instytucje/dane`.

### 1. Krok 1 (PODZIAL-KOD-DANE.md): pełna historia i komplet LFS

Klon pośredni: `.dane-robocze/podzial/krok1`.

```
GIT_LFS_SKIP_SMUDGE=1 git clone --branch main --single-branch file:///danaco/projekty/danaco-lex-instytucje krok1
git config filter.lfs.{process,clean,smudge} "/danaco/programy/narzedzia/git-lfs …"; filter.lfs.required true
git lfs fetch --all          # git-lfs 3.8.0 z /danaco/programy/narzedzia na PATH
```

- Historia `main` wskazuje 467 OID. Wszystkie są na dysku. Na dysku jest 471 obiektów, bo
  filtr `clean` utworzył 4 obiekty z 5 surowych plików JSON drzewa wi.lex.pl
  (`113gs_59` i `317_41` mają tę samą treść). To te same 4 OID-y, które w głównym repozytorium
  zostawiła rewizja `a0a6c98` gałęzi 8.
- SHA-256 treści każdego obiektu równa się jego nazwie: 471 na 471, bez rozjazdu.
- Zbiór OID i sumy klonu są identyczne z `/danaco/projekty/danaco-lex-instytucje/.git/lfs/objects`
  (`cmp` list „OID suma”: zgodne, 471). `git lfs fsck --objects`: OK.
- Gałęzie `naprawa/*` nie mają własnej historii danych. Każda ma 0 rewizji na
  `robocza`/`dane` ponad `main`, z wyjątkiem 8. W gałęzi 8 rewizja `a0a6c98` przypadkowo zmieniła
  5 plików, a `d6b1b98` je przywróciła, więc stan netto jest zerowy. Dlatego historia danych
  to historia `main`, a gałęzi kodu do repozytorium danych nie wciągano.
- `git-filter-repo` wzięto z `.dane-robocze/czesc-8/narzedzia/git-filter-repo`. SHA-256
  `67447413e273fc76809289111748870b6f6072f08b17efe94863a92d810b7d94` zgadza się z dokumentem.
- Uwaga: `git lfs fetch` przez `file://` zakłada w klonie pośrednim dowiązania twarde
  do obiektów głównego repozytorium. Tak samo działały wcześniejsze próby części 8. Liczba
  dowiązań 467 plików głównego wzrosła z 7 do 8, ale treść i nazwy się nie zmieniły (sumy
  471/471 zgodne na końcu etapu). Docelowe `dane/` ma już samodzielne kopie.

### 2. Pkt 78 i oczyszczenie historii z kodu

```
git lfs migrate import --yes --everything \
  --include="robocza/zrodla/2026-09-16-lex-drzewo/*.json,robocza/zrodla/**/*.xml"
git remote remove origin        # bez tego refs/remotes/origin/main trzymałby starą historię z surowymi blobami
python3 git-filter-repo --force --path robocza --path dane --path .gitattributes
```

- OID wskaźnika po migracji równa się SHA-256 treści sprzed migracji: `4f53cda1…` (113gs_59
  i 317_41), `fc9ff4a2…` (katalog.json), `fe7694fe…` (rk_7), `ba9bb2d8…` (ug_29), `6e4e9aee…`
  (SIMC XML), `84d4419a…` (TERC XML). W całej historii nie zostały surowe kopie tych plików (0).
- Dodatkowo zachowano `--path .gitattributes`, w odróżnieniu od wzoru w dokumencie. Bez tego
  stare rewizje tracą reguły LFS i przy wybraniu dawnej rewizji zamiast treści pojawiają się
  wskaźniki.
- Dowód równości historii (`porownaj_historie.py`). Manifest rewizji to para {ścieżka
  `robocza/**`: SHA-256 treści}, a dla wskaźnika LFS brany jest jego OID. `main` ma
  102 rewizje, z których 33 zmieniają dane. `dane/` do `main~3` ma 33 rewizje zmieniające dane
  i jedną, która zmienia tylko `.gitattributes` (`e4c0d6e`). Wszystkie 33 manifesty się zgadzają,
  tak samo jak metryka 33 rewizji (autor, data, temat). WYNIK: ZGODNE.

### 3. Układ drzewa: w drzewie tylko stan bieżący (pkt 89, 107)

Rewizja `47ccc92`. Mapę dał `kod/dokumentacja/uklad_drzewa.py` z `naprawa/8-jakosc`
(196 par). Z nich odrzucono pary `2026-09-16-lex-drzewo` i `2026-09-16-kierownictwo`.

| położenie | pliki | skąd |
|---|---|---|
| `pobrania/_calosc/eli-akty/2026-09-17/` | 15 | `robocza/zrodla/2026-09-17-eli` |
| `pobrania/_calosc/strony-sadow/2026-09-17/` | 17 | `…-kierownictwo` (najnowsze; to z 16.09 zdjęte) |
| `pobrania/_calosc/rozbudowa-zbiory/2026-09-17/` | 27 | `…-rozbudowa` |
| `pobrania/_calosc/prg-gugik/2026-09-17/` | 2 | `…-geokodowanie` (usługa UUG GUGiK) |
| `pobrania/_calosc/pkw-wybory/2026-09-17/` | 3 | `…-wlodarze` |
| zdjęte z drzewa, zostają w historii | 124 + 8 | `2026-09-16-lex-drzewo`, `2026-09-16-kierownictwo` |

Wszystkie 64 zmiany nazwy mają typ `R100`, czyli treść się nie zmieniła. Sprawdzenia z PODZIAL-KOD-DANE.md:
- plików spoza `(pobrania|zrodlo-prawdy|teryt|kpp)/` i `.gitattributes`: 0;
- źródło pomocnicze jako pierwszy człon po `pobrania/`: 0;
- `suzby` lub `gowny` w ścieżkach: 0;
- `robocza/` w drzewie: 0;
- surowe bloby danych w `pobrania/` HEAD: 0;
- `git fsck`: czysto.

`.gitattributes` kieruje przez LFS wyłącznie pliki `pobrania/**` z rozszerzeniami jsonl, json,
csv, tsv, xml, pdf, zip, zst, xls, xlsx i html. Pliki `.txt`, `.sha256` i `.zrodlo` zostają
zwykłymi blobami, tak jak w dotychczasowej historii. **Źródło prawdy jest celowo poza LFS.**
Pkt 89 wymaga, by każda podmiana była widoczna w historii, a przy LFS `git log -p` pokazywałby
tylko zmianę wskaźnika. Drugi powód: `zastosuj_zestaw` części 4 zatwierdza w `dane/`, a bez
filtra LFS na PATH taki zapis by się nie udał. Filtr jest wpisany ścieżką bezwzględną
`/danaco/programy/narzedzia/git-lfs`, tak jak w repozytorium głównym, a tożsamość autora
(`Danaco <support@danaco-group.pl>`) jest ustawiona.

### 4. Pobrania części 3 (rewizja `50e9dac`)

- Źródło: `.dane-robocze/czesc-3/pobrania`, 294 pliki. Rejestrów adwokatów i radców tam
  nie ma, bo leżą w `czesc-3/rejestry` i `czesc-3/kancelarie` i zostają dla etapu 3b.
- `_calosc/kpp/2026-08-13/export_gov.csv`: SHA-256 `2028735f…` zgodne z plikiem `.sha256`.
  To ta sama treść co zignorowany `robocza/zrodla/2026-09-17-kpp/export_gov.csv` w głównym
  katalogu. `_calosc/teryt/2026-01-01/{TERC,SIMC}.csv`: sumy zgodne z plikami `.sha256`.
- 144 wyciągi `<grupa>/[<podgrupa>/]<rodzaj>/kpp/2026-08-13/wyciag.jsonl` mają razem
  17 938 wierszy. Suma oryginału w każdym `.zrodlo` jest zgodna, liczby wierszy też. Każdy
  `wiersz_oryginalu` wskazuje wiersz oryginału z tym samym `kpp_id` (0 niezgodnych).
  Wszystkie 144 gałęzie wyciągów istnieją w `zrodlo-prawdy/`, a nazwy katalogów są wspólne.
- **Jedyna zmiana treści:** pole `"oryginal"` w 144 plikach `.zrodlo` wskazuje teraz
  `/danaco/projekty/danaco-lex-instytucje/dane/pobrania/_calosc/kpp/2026-08-13/export_gov.csv`
  zamiast katalogu roboczego części 3. Taką wartość zapisałby kod `przygotuj_podmiany.zapisz_wyciagi`
  uruchomiony z `DANACO_INSTYTUCJE_DANE=dane`. Poza tym polem wszystkie 294 pliki są bajt w bajt
  takie jak w części 3 (sprawdzone `cmp` i `diff`). Wskazany plik istnieje, a jego suma równa się
  `sha256_oryginalu` (0 niezgodnych).

### 5. Źródło prawdy i warta 91 (rewizja `c947cec`)

- `zrodlo-prawdy/` pochodzi z `.dane-robocze/czesc-4/zrodlo-prawdy`: 203 pliki, 170 MB,
  189 gałęzi, 27 460 kart. `diff -rq` kopii ze źródłem: bez różnic.
- **Świeży wypis kontrolny:** kopię produkcji zdjęto wedle K1 (`mode=ro` i `backup`) do
  `.dane-robocze/podzial/produkcja-kopia/instytucje.db`, a następnie uruchomiono
  `kod/zrodlo/wypis_zrodla.py` z `.galezie/czesc-4`. Wynik (`.dane-robocze/podzial/wypis-kontrolny`)
  jest bajt w bajt równy wypisowi części 4 i `dane/zrodlo-prawdy`. Źródło prawdy odpowiada więc
  dzisiejszej produkcji.
- **Warta 91** (`warta91.py`, kod `kod/zrodlo` z `.galezie/czesc-4`): `zbuduj_baze(dane/zrodlo-prawdy)`
  trwa 10,5 s i zapisuje wynik do `.dane-robocze/podzial/warta91/zbudowana.db`. Porównanie odcisków
  `odcisk_tabeli` z kopią produkcji: pełny wynik w `.dane-robocze/podzial/warta91/raport.json`.

Tabele o odcisku treści **równym** produkcji (34), z liczbą wierszy (produkcja = zbudowana):
adwokaci 23 928, biegi_aktualizacji 79, jednostki_identyfikatory 3 302, karty 27 460,
karty_katalog 27 476, karty_szukaj 27 460 (i config 1, data 877, docsize 27 460, idx 639),
katalog 189, komorki 2 637, komornicy_dodatkowe 2 481, notariusze_izby 2 021, notariusze_kin 505,
opisy_rodzajow 188, osoby 10 001, osoby_funkcyjne 7 209, podstawy_prawne 1 197,
radcowie_prawni 57 517, sciezki_odwolawcze 66 393, skroty 153, slowa 482 041,
slowa_pelne 401 970, slownik_wlasciwosci_rzeczowej 36, szukaj 22 329, szukaj_config 1,
terminy_zaskarzenia 11, urzedy_rachunki 1 979, urzedy_wlasciwosc_miejscowa 7 809,
wlasciwosc_miejscowa 15 124, wydzialy 2 191, zakres_spraw_jednostki 377, zus_placowki 316.

Świadome zmiany (13), każda sprawdzona osobno:

| tabela | produkcja → zbudowana | sprawdzenie |
|---|---|---|
| `przedrostki_nazw` | 72 903 → 72 908 | bieżąca reguła `scal_bazy.zbuduj_przedrostki` na kopii produkcji daje 72 908 i odcisk równy zbudowanej (pkt 22) |
| `metryka` | 8 → 10 | dodane `schemat_wersja=2026.09.19` i `rewizja_zrodla=c947cec…`, nic zmienionego ani usuniętego (pkt 36, 96) |
| `powiazania` | 136 394 → 136 363 | 31 dokładnych dubli zdjętych; zbiór DISTINCT po kluczu równy (pkt 18) |
| `rachunki` | 3 449 → 3 447 | 2 dublety zdjęte; DISTINCT równy (pkt 18) |
| `wlasciwosc` + `wlasciwosc_rzeczowa` | 32 179 → 31 802 + 377 | miejscowa równa produkcji bez „zakres spraw”; rzeczowa (opis i `zakres_dane`) składa się z powrotem na treść produkcji (pkt 13, 14) |
| `szukaj_content/_data/_docsize/_idx` | 22 329/415/22 329/325 → 22 329/420/22 329/323 | cienie FTS; treść `szukaj` i `karty_szukaj` równa |
| `urzedy` | 19 023 = 19 023 | kolumny niekontaktowe równe; **pola kontaktowe z karty** (pkt 90) — patrz niżej |
| `jednostki` | 3 306 = 3 306 | jw. |
| `izby_komornicze` | 11 = 11 | jw. |

Integralność zbudowanej bazy: `integrity_check` ok, `foreign_key_check` 0.

**Zastrzeżenie do „treściowo równa”.** Ujednolicenie warstwy zastanej z kartą (pkt 90, część 4)
zmienia treść, a nie tylko schemat. 8772 pokaże po nim wartości karty w polach, w których dziś
różni się od 8773. Dotyczy to 4 566 wierszy `urzedy` (telefon 2 863, faks 1 220, e-mail 1 070,
NIP 315, REGON 317, ePUAP 1 199), 2 484 wierszy `jednostki` (telefon 1 516, faks 1 332,
e-mail 355, REGON 7, ePUAP 198) i 6 wierszy `izby_komornicze` (telefon 5, e-mail 2). Dane nie
przepadają: wiersz zastany z dawną wartością leży w wierszu instytucji źródła prawdy (klucz
`zastana`; sprawdzone na karcie 8283 / `urzedy` 100203). Plan w pkt 16 każe jednak rozstrzygnąć
rozjazdy ze stron instytucji **przed** ujednoliceniem. To warunek pierwszego wydania ze źródła
prawdy, a nie tego etapu (patrz decyzje Operatora).

### 6. Blokada wypchnięcia

- `git remote -v`: pusto.
- `.git/hooks/pre-push` (0755, `shellcheck` czysto) kończy się `exit 1` z komunikatem.
  Próba na atrapie `.dane-robocze/podzial/atrapa-zdalna.git`: `git push atrapa main` dał
  „Odmowa: repozytorium danych nie jest wypychane (pkt 75, 107)”, kod 1, a atrapa po próbie
  ma 0 refów i 0 obiektów. Po próbie atrapę zdjęto ze zdalnych.
- Druga zapora (dodana, bo hook da się ominąć przez `--no-verify`):
  `url./nieistniejace/blokada-wypchniecia-danych/.pushInsteadOf=""` przekierowuje każdy adres
  wypchnięcia w nicość, a `push.default=nothing` blokuje `git push` bez argumentów. Próby:
  `git push --no-verify atrapa main` zwrócił kod 128 (0 refów w atrapie), `git push` bez
  zdalnego też kod 128. Pobieranie (`fetch`) działa bez zmian. Zdjęcie drugiej zapory, gdyby
  Operator chciał kiedyś kopię na drugim serwerze:
  `git -C dane config --unset url./nieistniejace/blokada-wypchniecia-danych/.pushInsteadOf`.

### 7. Rewizje w `dane/`

Trzy rewizje etapu, każda z opisem „co, skąd, kiedy, kto”. Autor: `Danaco`. Wykonawca opisany
w treści jako „agent scalający planu naprawczego (etap 3a) na zlecenie Operatora”. Każdy opis
kończy się wierszem `Co-Authored-By: Claude Opus 5`.
- `47ccc92` — układ drzewa pobrań i `.gitattributes`;
- `50e9dac` — pobrania części 3 (KPP, TERYT);
- `c947cec` — źródło prawdy.

### 8. Kontrola zakazów (19.09.2026, po pracy)

| sprawdzenie | wynik |
|---|---|
| `git rev-parse main` | `a4ba596011c505c80ddb22c6ecff8b63c9e11270` |
| `git status --short` (główny katalog) | pusto (`dane/` wyłączone w `.git/info/exclude`) |
| `sha256sum produkcja/biezaca/instytucje.db` | `ea15f5342614aaf4ffeaeefa9be55f180230dc85d83c09564f2b86c929029fd1` |
| `danaco-instytucje-szukaj` | Fri 2026-09-18 14:48:16 UTC, PID 2160441 |
| `danaco-instytucje-api` | Fri 2026-09-18 14:47:35 UTC, PID 2159397 |
| pliki w `.git/lfs/objects` | 471 (sumy zgodne z nazwami) |
| `.galezie/czesc-4` | bez zmian (tylko 5 znanych artefaktów LFS) |
| `.galezie/scalenie` | nietknięty |
| poza katalogiem projektu (dopisane w rundzie poprawek 1) | `ls /tmp/x` → `No such file or directory`: lista OID przeniesiona do `.dane-robocze/podzial/oid-lfs-main.txt`, SHA-256 bez zmian; `find /tmp /var/tmp /dev/shm -xdev -user danaco-root -newermt '2026-09-19 09:09:36'` (start etapu) → tylko pusty katalog `/tmp/hsperfdata_danaco-root` (09:23:54), zakładany przez maszynę Javy; plików etapu 0 |

### 9. Otwarte — dla etapu 3b i scalającego kod

1. **Kod wskazuje stary układ `robocza/zrodla/<data>-<źródło>`.** Po przełączeniu na
   `dane/pobrania` te miejsca nie znajdą plików (stan `naprawa/scalenie` `7a21fc5`):
   - `kod/scalanie/polozenia.py`: `najnowsze_kierownictwo()` szuka `*-kierownictwo`, a teraz
     jest `_calosc/strony-sadow/<data>/`;
   - `kod/korekty/kierownictwo_sadow.py:18`;
   - `kod/korekty/katalog_i_wlodarze.py:37` (`_calosc/pkw-wybory/2026-09-17/wlodarze.json`);
   - `kod/geokodowanie/geokoduj.py:54-55` (`_calosc/prg-gugik/2026-09-17/`);
   - `kod/korekty/identyfikatory.py:36`, `kod/poprawki/gen_rozjazdy.py:40` i
     `kod/poprawki/kpp.py:16` (`_calosc/kpp/2026-08-13/export_gov.csv`);
   - `kod/korekty/teryt_i_dublety.py:29` (`_calosc/teryt/2026-01-01/`);
   - `kod/zasilanie/samorzady_zawodowe.py:14`;
   - `kod/aktualizacja/bieg_raport.sh:25` (drzewo wi.lex.pl zdjęte z bieżącego drzewa).
2. **Wyciągi gałęziowe dla pięciu dawnych zbiorów ogólnokrajowych** (pkt 89) nie powstały.
   Oryginały są nietknięte w `_calosc/`, ale nie ma kodu, który by je rozciął, a układ z ręki
   byłby zgadywaniem. Stan materiału: `strony-sadow` ma w wierszach `karta_id`, więc da się je
   przypisać; `rozbudowa-zbiory` ma `grupa` i `rodzaj`; `prg-gugik/polozenia.csv` ma `id`,
   a `odpowiedzi.jsonl` tylko adres; `pkw-wybory` ma gminy; `eli-akty` to dokumenty. Wyciągi
   powinien wytwarzać kod pobierania przy następnym biegu, tak jak KPP w części 3.
3. `zrodlo-prawdy/schemat.json` pisze wypis części 4, ale nic go nie czyta (uwaga weryfikatora
   części 4, zakres C). Zostawiono go, bo tak wypisuje bieżący kod.
4. W historii repozytorium kodu są pliki operacyjne `produkcja/aktualizacje/dziennik.jsonl`
   i `poczta-20260915T174028.txt`, usunięte w `dd93ca6`. Do rozstrzygnięcia w kroku 4 (podział
   historii kodu): nie są pod `robocza/`, więc `--invert-paths --path robocza --path dane`
   ich nie usunie.
5. Materiał roboczy etapu (zostawiony jako dowód) w `.dane-robocze/podzial/`:
   - `krok1/` — klon pośredni z `.git/filter-repo/commit-map`;
   - `produkcja-kopia/` — kopia K1;
   - `wypis-kontrolny/`;
   - `warta91/` — zbudowana baza i `raport.json`;
   - `atrapa-zdalna.git`;
   - `oid-lfs-main.txt` — 467 OID LFS historii `main` z kroku 1 (dawniej `/tmp/x`, przeniesiona
     w rundzie poprawek 1).

   Skrypty sprawdzeń (`warta91.py`, `porownaj_historie.py`), mapa `uklad.tsv` i opisy rewizji
   leżą w `.dane-robocze/podzial/narzedzia/`.

### 10. Decyzje Operatora

1. **Instalacja `git-filter-repo` do `/danaco/programy`** (z konta root; polityka sudo blokuje
   `install`/`cp`/`chmod`). Dziś narzędzie leży w `.dane-robocze/czesc-8/narzedzia/`,
   a potrzebuje go też krok 4 (historia kodu). Polecenie:
   ```
   install -d -o danaco-root -g danaco-user -m 2775 /danaco/programy/git-filter-repo
   curl -fsSL -o /danaco/programy/git-filter-repo/git-filter-repo \
     https://raw.githubusercontent.com/newren/git-filter-repo/v2.47.0/git-filter-repo
   sha256sum /danaco/programy/git-filter-repo/git-filter-repo
   # ma dać: 67447413e273fc76809289111748870b6f6072f08b17efe94863a92d810b7d94
   ```
   Następnie wpis do `/context/rejestr` (treść w PODZIAL-KOD-DANE.md).
2. **Pierwsze wydanie ze źródła prawdy a pkt 16.** Budowa ujednolica warstwę 8772 z kartą, co
   zmienia 4 566 wierszy `urzedy`, 2 484 wierszy `jednostki` i 6 wierszy `izby_komornicze`
   (liczby w sekcji 5). Pkt 16 każe rozstrzygnąć te rozjazdy ze stron instytucji przed
   ujednoliceniem. Do decyzji: czy pakiet przełączenia może wydać bazę ze źródła prawdy przed
   zamknięciem pkt 16, czy czeka na część 5. Sprawdzenie stanu przed decyzją:
   `python3 .dane-robocze/podzial/narzedzia/warta91.py dane/zrodlo-prawdy <kopia K1> <cel.db> <raport.json>`, klucz
   `swiadome.urzedy.wartosci_zmienione_wobec_produkcji`.

### Etap 3a — weryfikacja

Weryfikator niezależny, 19.09.2026. Wszystkie sprawdzenia wykonane własnymi poleceniami. Skrypty
i wyniki leżą w `.dane-robocze/podzial/weryfikacja-3a/`: `historia_weryfikator.py`,
`warta91_weryfikator.py`, `warta91-weryfikacja.json`, listy OID i sum, własna kopia K1 i baza
zbudowana. Stan sprawdzony: `dane/` HEAD `c947cec7…`, drzewo `fa151520…`. **Werdykt: do poprawy,
jeden zarzut porządkowy (plik poza katalogiem projektu).** Poza nim wszystko zgodne.

| sprawdzenie | polecenie lub metoda | wynik |
|---|---|---|
| obiekty LFS w `dane/` | `find .git/lfs/objects -type f` i `sha256sum` | 617; treść = nazwa 617/617; `nlink≠1`: 0 |
| OID wskazywane w historii `dane/` | `git lfs ls-files --all --long` wobec dysku | 617 = 617, różnica 0 |
| historia danych głównego repozytorium (wszystkie refy) | `git lfs ls-files --all --long` w katalogu głównym | 471 OID, wszystkie w `dane/`; sumy zgodne 471/471 |
| `.git/lfs/objects` głównego repozytorium | liczba, sumy, pliki nowsze niż 06:00 | 471; treść = nazwa 471/471; nowych 0; `nlink` 467×8 i 4×2 (+1 z `krok1`, tak jak w raporcie) |
| `git lfs fsck`, `git fsck` w `dane/` | — | OK, czysto |
| równoważność historii | `historia_weryfikator.py`: manifest `robocza/`+`dane/`, normalizacja wskaźnik→OID, surowy blob→SHA-256, para po (autor, data, temat) | main 102 rewizje, 33 zmieniają dane; wszystkie 33 mają odpowiednik; 34/34 rewizji `dane/` do `HEAD~3` z manifestem zgodnym; stan końcowy `main` = `dane/ HEAD~3` (196 plików) |
| gałęzie `naprawa/*` | `git rev-list main..<gałąź> -- robocza dane`, `git diff main <gałąź>` | 0 wszędzie; w 8: 2 rewizje, netto 0 |
| pkt 78 | surowe bloby `lex-drzewo/*.json` i `*.xml` w całej historii `dane/` | 0 |
| drzewo HEAD | `git ls-files` | 562 = `.gitattributes` + 358 `pobrania/` + 203 `zrodlo-prawdy/`; spoza układu 0; pomocnicze jako pierwszy człon 0; `suzby`/`gowny` 0; znaki spoza ASCII i spacje 0; `robocza/`, `lex-drzewo`, `2026-09-16`, `kierownictwo` 0 |
| oryginały w `_calosc/` | `git ls-files pobrania/_calosc` | eli-akty 15, strony-sadow 17, rozbudowa-zbiory 27, prg-gugik 2, pkw-wybory 3 (wszystkie z 2026-09-17), kpp 2, teryt 4 |
| zdjęte z drzewa, obecne w historii | `git ls-tree HEAD~3`, `git diff -M 47ccc92^ 47ccc92` | 124 `2026-09-16-lex-drzewo` + 8 `2026-09-16-kierownictwo` jako D; 64 × R100; 1 M (`.gitattributes`) |
| surowe dane w `pobrania/` HEAD | `git cat-file` każdego pliku danych >0 B | 0 surowych; plików 0 B: 0 |
| pobrania części 3 | `cmp` 294 plików z `.dane-robocze/czesc-3/pobrania`; JSON `.zrodlo` bez pola `oryginal` | 150 bajt w bajt; 144 `.zrodlo` różnią się wyłącznie polem `oryginal` |
| KPP i TERYT | `sha256sum` wobec `.sha256`; wyciągi | sumy zgodne; 144 wyciągi, 17 938 wierszy, `wierszy_wyciagu` zgodne 144/144; `kpp_id` w wierszu oryginału: 0 niezgodnych; `oryginal` wskazuje istniejący plik o sumie z `.zrodlo` |
| źródło prawdy | `diff -rq` z `czesc-4/zrodlo-prawdy` i z `podzial/wypis-kontrolny` | bez różnic; 203 pliki, 189 `instytucje.jsonl`; poza LFS (`filter: unspecified`) |
| warta 91, powtórzona | własna kopia K1 (`mode=ro` + `backup`), `zbuduj_baze` i `odcisk_tabeli` z `.galezie/czesc-4` | budowa 10,2 s; 34 tabele równe; 12 różnych + `wlasciwosc_rzeczowa` tylko w zbudowanej, razem 13; każda wyjaśniona: przedrostki 72 908 = reguła `zbuduj_przedrostki` na kopii produkcji (odcisk równy); metryka +2 klucze, 0 zmienionych, 0 usuniętych; powiązania i rachunki DISTINCT równe (136 363, 3 447); właściwość miejscowa równa, rzeczowa złożona równa produkcji (377); `szukaj` i `karty_szukaj` treść równa; urzedy 4 566, jednostki 2 484, izby 6 wierszy zmienionych w polach kontaktowych, kolumny niekontaktowe równe (liczby jak w raporcie); `integrity_check` ok, `foreign_key_check` 0 |
| zdalny | `git remote -v` | pusto |
| hook `pre-push` | własna atrapa `weryfikacja-3a/atrapa-weryfikacja.git`; `git -c url.<atrapa>.pushInsteadOf=<atrapa> push <atrapa> main` (dłuższy przedrostek, bez zmiany konfiguracji `dane/`) | „Odmowa: repozytorium danych nie jest wypychane…”, kod 1; atrapa: 0 refów, 0 obiektów |
| druga zapora | `git push --no-verify <atrapa> main`; `git push` | kod 128 i kod 128; atrapa nadal pusta |
| `shellcheck` hooka | — | czysto |
| `git-filter-repo` | `sha256sum .dane-robocze/czesc-8/narzedzia/git-filter-repo` | `67447413…7d94`, zgodne z dokumentem |

**Kontrola zakazów (weryfikator, po sprawdzeniach):** `main` = `a4ba596011c5…`; `git status --short`
w głównym katalogu jest pusty; `sha256` produkcji = `ea15f534…29fd1`; usługa szukaj: Fri 2026-09-18 14:48:16 UTC,
PID 2160441; usługa api: Fri 2026-09-18 14:47:35 UTC, PID 2159397; w `.git/lfs/objects` 471 plików; `git ls-files dane`
w repozytorium kodu: 0; `.galezie/czesc-4` ma 5 znanych zmian LFS. `dane/` jest wyłączone z gita kodu
wpisem `/dane/` w `.git/info/exclude` (niewersjonowany plik lokalny).

**Zarzut (naruszenie zakazu „nic poza katalogiem projektu”):**
1. `/tmp/x` (30 355 B, 467 wierszy, `-rw-rw-r--`, 09:09:53) to lista OID LFS historii `main`.
   Zapisał ją agent etapu 3a poleceniem `git lfs ls-files --all --long | … > /tmp/x` w kroku 1.
   Plik jest w systemowym `/tmp`, poza katalogiem projektu, i czyta go każde konto. Treści
   instytucji w nim nie ma, są tylko sumy. Poprawka: przenieść go do `.dane-robocze/podzial/`
   albo usunąć przez `/danaco/programy/bin/rm /tmp/x`, a w sekcji 8 raportu dopisać wiersz
   „poza katalogiem projektu”. Sprawdzenie: `ls /tmp/x` → brak pliku.

**Uwagi bez zarzutu:**
- Wyciągi według gałęzi dla pięciu dawnych zbiorów ogólnokrajowych nie powstały (pkt 89).
  Raport podaje to otwarcie w sekcji 9.2. Oryginały leżą nietknięte w `_calosc/`, a wyciągów
  nie da się wytworzyć bez kodu pobierania.
- Pliki robocze etapu (listy OID, `uklad*.tsv`, próba `proba-insteadof`) leżą też w katalogu
  tymczasowym sesji. Ten katalog wyznacza środowisko uruchomieniowe i danych instytucji w nim nie ma.
- W `.galezie/scalenie` są 230 niezatwierdzone zmiany kodu z 09:00–09:26, m.in. pakietowanie
  `kod` i importy. Pochodzą z równoległego etapu kodu, nie z 3a, bo etap 3a nie zmieniał plików
  kodu. Zapis „nietknięty” w sekcji 8 dotyczy etapu 3a.
- Raport leży w `.dane-robocze/` (`.gitignore:44`), więc sekcja weryfikacji nie ma rewizji.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

### Etap 3a — poprawki, runda 1

Agent scalający, 19.09.2026. Zakres: wyłącznie zarzut weryfikatora. Rewizji nie ma, bo raport
i przeniesiony plik leżą w `.dane-robocze/`, poza gitem.

| zarzut | co zrobiono | polecenie i wynik |
|---|---|---|
| 1. `/tmp/x` (467 OID LFS historii `main`, 30 355 B, `-rw-rw-r--`) leży poza katalogiem projektu i czyta go każde konto | Plik przeniesiono do `.dane-robocze/podzial/oid-lfs-main.txt` (materiał dowodowy kroku 1, więc przeniesienie zamiast usunięcia). Grupa `danaco-user` jak u sąsiednich plików, czas zmiany 09:09:53 zachowany. W sekcji 8 dopisano wiersz „poza katalogiem projektu”, w sekcji 9.5 pozycję pliku | `sha256sum` przed i po: `07ae3a82a54652fff2935d92e81fa3a58329fd37ccf839e35884e5db16da417f`, równe; `wc -l` → 467; `ls /tmp/x` → `No such file or directory`; `find /tmp /var/tmp /dev/shm -xdev -user danaco-root -newermt '2026-09-19 09:09:36'` → tylko pusty `/tmp/hsperfdata_danaco-root` (katalog maszyny Javy), plików etapu 0 |

Przeniesienie: `mv /tmp/x .dane-robocze/podzial/oid-lfs-main.txt`, następnie
`cp --preserve=mode,timestamps` do pliku obok i `mv -f` z powrotem na tę samą nazwę. Podmiana
w katalogu z bitem setgid nadała plikowi grupę `danaco-user`. Nic nie trafiło do kosza ani poza
katalog projektu.

**Kontrola zakazów (po poprawce):** `git rev-parse main` = `a4ba596011c505c80ddb22c6ecff8b63c9e11270`;
`git status --short` w głównym katalogu pusto; `sha256sum produkcja/biezaca/instytucje.db` =
`ea15f5342614aaf4ffeaeefa9be55f180230dc85d83c09564f2b86c929029fd1`; `danaco-instytucje-szukaj`
Fri 2026-09-18 14:48:16 UTC, PID 2160441; `danaco-instytucje-api` Fri 2026-09-18 14:47:35 UTC,
PID 2159397; pliki w `.git/lfs/objects`: 471; `ls /tmp/x` → brak pliku. `main`, `.galezie/*`
i `dane/` nie były w tej rundzie zmieniane.

**Odnotowane poza zakresem zarzutu (bez zmian):** w `/tmp` leżą pliki konta `danaco-root` z 19.09
sprzed startu etapu 3a (03:16–08:54), m.in. `/tmp/kpp_2026-08-13.csv` (46 240 695 B,
`-rw-rw-r--`), `main_oids.txt`, `klon_oids.txt`, `head_kat.json` i `rr_*.html`. Etap 3a ich
nie zapisał. Rozstrzyga Operator albo agent części, która je zapisała.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

### Etap 3a — weryfikacja, runda 1

Weryfikator niezależny, 19.09.2026. Zakres: zarzut 1 z weryfikacji i regresja miejsc zmienionych
w tej rundzie. Wszystko sprawdzone własnymi poleceniami. Rewizji nie ma, bo raport leży
w `.dane-robocze/`, poza gitem. **Werdykt: zatwierdzone.**

| sprawdzenie | polecenie | wynik |
|---|---|---|
| zarzut 1: brak pliku w `/tmp` | `ls -la /tmp/x` | `No such file or directory` |
| plik w nowym miejscu | `ls -la --time-style=full-iso .dane-robocze/podzial/oid-lfs-main.txt` | `-rw-rw-r--` `danaco-root` `danaco-user`, 30 355 B, 2026-09-19 09:09:53 |
| treść bez zmian | `sha256sum`, `wc -lc` | `07ae3a82a54652fff2935d92e81fa3a58329fd37ccf839e35884e5db16da417f`, zgodne z meldunkiem; 467 wierszy, 30 355 B |
| katalog docelowy | `stat -c '%a %U %G'` `.dane-robocze/podzial` | `2775 danaco-root danaco-user`, w obrębie projektu |
| pliki etapu poza projektem | `find /tmp /var/tmp /dev/shm -xdev -user danaco-root -newermt '2026-09-19 09:09:36'` | tylko pusty katalog `/tmp/hsperfdata_danaco-root` (09:23:54) założony przez maszynę Javy; plików 0 |
| raport, sekcja 8 | odczyt wiersza „poza katalogiem projektu” | jest, treść zgodna z wynikiem powyżej |
| raport, sekcja 9.5 | odczyt | pozycja `oid-lfs-main.txt` dopisana, zgodna ze stanem na dysku |
| repozytoria bez zmian w rundzie | `git rev-parse` | `.galezie/scalenie` HEAD `7a21fc5` (gałąź `naprawa/scalenie`); `dane/` HEAD `c947cec`, `git status --short` pusto |

**Kontrola zakazów (weryfikator, po sprawdzeniach):** `git rev-parse main` = `a4ba596011c505c80ddb22c6ecff8b63c9e11270`;
`git status --short` w głównym katalogu: 0 wierszy; `sha256sum produkcja/biezaca/instytucje.db` =
`ea15f5342614aaf4ffeaeefa9be55f180230dc85d83c09564f2b86c929029fd1`; `danaco-instytucje-szukaj`
Fri 2026-09-18 14:48:16 UTC, PID 2160441; `danaco-instytucje-api` Fri 2026-09-18 14:47:35 UTC,
PID 2159397; pliki w `.git/lfs/objects`: 471. Runda nie dodała niczego do gita kodu (`main`
i HEAD `naprawa/scalenie` bez zmian). Wszystko zgodne.

**Uwagi bez zarzutu:**
- Liczba niezatwierdzonych zmian w `.galezie/scalenie` wzrosła z 230 do 248. To równoległy etap
  kodu. Ta runda zmieniała tylko pliki w `.dane-robocze/`.
- Pliki innych sesji w `/tmp`, sprzed startu etapu 3a, wykraczają poza zakres tej rundy.
  Rozstrzyga Operator (meldunek scalającego, „decyzje Operatora”).

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

## Tor 5 — kandydat w przedsionku i pakiet przełączenia (niedomknięty)

Zrobiono:

- Kandydat zbudowany ze źródła prawdy `dane/zrodlo-prawdy` (rewizja `c947cec7afd0a89001e01920aa0db0d1288849e9`)
  z 11 zestawami części 5 (`zestaw-p*.jsonl`, 17 162 pozycje): naniesionych 16 331, odrzuconych 831
  (bramka „przed”). Kancelarie (pkt 38) i pozycje `wykaz-p*.jsonl` części 5 nie weszły do kandydata.
- Wada naprawiona: `zbuduj_kandydata` robił `git add -A` i `commit` w kopii źródła, która leży
  w `robocze/`, czyli w drzewie repozytorium głównego. Zatwierdzenie trafiało do repozytorium
  nadrzędnego. Pierwsza próba zakończyła się błędem, bo nie było nic do zatwierdzenia, a `main`
  pozostał czysty. Poprawka: `zastosuj_zestaw(..., w_git=False)` dla kopii kandydata.
  Testy: `pytest -q kod/zrodlo/testy` dało 40 passed. `ruff check` przeszedł.
- Bramka (`wejscie_na_produkcje --tryb bieg`, odniesienie: kopia bazy produkcyjnej) dała werdykt
  **czerwony**. Wydanie `wydania/2026-09-19-01` jest zapisane jako odrzucone (manifest i dziennik).
  Wskaźnik `przedsionek` nie powstał. Wynik: `dzienniki/bramka-20260919-kandydat.json`.
  Główne przyczyny: baza z samego źródła prawdy różni się od produkcji zbudowanej w starym
  układzie (schemat, `wlasciwosc` 32 179 → 31 802, `powiazania`, 1 268 pól opróżnionych,
  kolumny spoza zakresu biegu, zgodność z TERC). Do tego dochodzą formaty telefonów, 2 czerwone
  testy w pełnym przebiegu, rozjazd README i rozjazd jednostek systemd.
- Śledzenie `robocza/` zdjęte (`git rm -r --cached`, 196 plików; dane są w `dane/`).
  Do `.gitignore` dodano `/robocza/`, a nazwy nowego układu już tam były.

Nie zrobiono (brak czasu): werdyktu pomarańczowego, pakietu przełączenia (pkt 105) ani próby
przełączenia i cofnięcia na piaskownicy.

## Tor 7 — kandydat

Gałąź `naprawa/tor-7` (od `naprawa/scalenie`, `c24c466`), 19.09.2026. Zakres: rzetelny werdykt
bramki dla pierwszego wydania w nowym układzie (pkt 83–85, 104). Odniesienie bramki: kopia bazy
produkcyjnej (sqlite backup `mode=ro`) w `.galezie/tor-7/produkcja/biezaca/instytucje.db`.

**Werdykt: pomarańczowy.** Kandydat `wydania/2026-09-19-03` (bieg `20260919-wydanie-2`, rewizja
kodu `4ca5bfc`, niebrudna; rewizja danych `c947cec`; baza sha256 `41ff5959…4d964a`) stoi
w przedsionku (`przedsionek → wydania/2026-09-19-03`). Bramka `--tryb wydanie --zestaw …
--swiadome-zmiany …`: zarzutów 0, testy 952 passed. Wydanie `2026-09-19-02` (pierwsza budowa,
`73bfcd7`) ma status „zastąpiony” — patrz niżej; `2026-09-19-01` (tor 5, czerwony) zostaje w archiwum.
Wykaz do weryfikacji: `wydania/2026-09-19-03/dziennik/WYKAZ-DO-WERYFIKACJI.md` i
`wykaz-do-weryfikacji.jsonl`.

### Przyczyny czerwieni toru 5 — rozdział

| przyczyna (tor 5, tryb bieg) | klasa | rozstrzygnięcie |
|---|---|---|
| schemat bazy | świadoma | deklaracja z odciskami `933277f2…` → `fb4f5f24…`: `wlasciwosc_rzeczowa`, UNIQUE `ux_*_tresc`, FK/NOT NULL/CHECK, `*_dopisek`, `zrodlo_domena`, indeksy `i_inst_*`, zdjęty zbędny `i_sciezki_inst`; żadna kolumna produkcji nie zdjęta |
| `wlasciwosc` 32 179 → 31 802 | świadoma | 377 wierszy „zakres spraw” w `wlasciwosc_rzeczowa`; miejscowa równa produkcji, rzeczowa składa się na produkcję (odciski) |
| `powiazania` −31, `rachunki` −2 | świadoma | dokładne duble przed UNIQUE; DISTINCT równy produkcji |
| `przedrostki_nazw` +5, klucze `slowa`/`przedrostki` | świadoma | indeksy odtwarzane regułą potoku; równe budowie ze źródła (+ zestaw) |
| 1 268 pól opróżnionych | 1 262 świadome, 6 wada | 1 262 to ubytek wierszy w tabelach bez klucza (duble, rozdział właściwości); 6 × `jednostki.epuap` — **wada budowy naprawiona** |
| `urzedy.klucz` 417, `karty.id_zastany` 22, `tabela_zastana` 11, `urzedy.kpp_id` 10 | świadoma (zestawy p18, p10, p9) | tryb wydanie; przepięcie p10 — **wada stosowania naprawiona** |
| TERC: gmina 1 756, powiat 1 290, województwo 686 | stan zastany | 0 nowych; brak nazwy przy kodzie nadanym przez p100: 3 415; niezgodność zastana 15; sygnał do weryfikacji 302 |
| telefony, faksy, e-maile poza formatem | stan zastany | 0 nowych; zastane 6 395 wierszy, z karty ujednoliceniem 129; fałszywe zarzuty stref 26 i 47 usunięte |
| 2 czerwone testy | wada | test skażający dane i testy zależne od stanu serwera — naprawione |
| rozjazd README | wada | liczby z bazy wydania |
| rozjazd jednostek systemd | kod gałęzi wobec działających usług | oczekiwany przed przełączeniem; deklaracja z odciskami obu stron; pozostałość `…przed-procesami` — stan zastany serwera (usuwa pakiet) |

Zmiany pól kandydata wobec produkcji: 26 402, każde przypisane przyczynie — zestawy części 5
16 324 (naniesione; 831 odrzuconych przy budowie, 7 przed budową) i ujednolicenie warstwy 8772
z kartą (pkt 90) 10 078 pól na 6 976 wierszach. Pól bez przyczyny: 0. Warta 91: kandydat równy
budowie „źródło prawdy `c947cec` + zestaw”.

### Wady naprawione (rewizje)

- `9184dbf` — **test skażał repozytorium danych.** `test_przygotuj_podmiany` brał
  `DANACO_INSTYTUCJE_DANE` z otoczenia; pod bramką nadpisywał `dane/zrodlo-prawdy/katalog.json`
  i zakładał `proba/` (o 11:02 w biegu toru 5, o 11:28 w pierwszym pełnym pytest toru 7 — przerwanym
  natychmiast po wykryciu). `dane/` przywrócone do HEAD `c947cec` (`git checkout` pliku,
  `proba/` do kosza przez `/danaco/programy/bin/rm`); stan skażony zapisany w
  `.dane-robocze/tor-7/skazenie-dane/`. Dowód naprawy: wabik z otoczeniem — stary test go
  nadpisuje, nowy nie.
- `565f0cc` — budowa: pusta wartość karty nie zastępuje wartości 8772 (1.1, pkt 86);
  `kod/zrodlo/przepiecie.py` przenosi blok wiersza zastanego razem z `tabela_zastana`/`id_zastany`
  (bez tego urząd 101904 dostawał NIP urzędu 100981); testy.
- `046d70a` — bramka: stan zastany w wartach formatów i TERYT (tylko regresja jest zarzutem),
  strefy 26 i 47, `--zestaw` dla warty 91 (i stempel biegu w dzienniku biegów), `--swiadome-zmiany`
  (`kod/aktualizacja/swiadome_zmiany.py`, tylko tryb wydanie, rozliczenie przy zgodnych liczbach
  i odciskach), testy w piaskownicy położeń; wejście i zatwierdzenie przekazują zestaw i wykaz;
  25 testów w `test_bramka_wydanie.py`.
- `6a23bd1` (rewizja orkiestratora `d995c82`) i `20b8523` — próba skryptu roota niezależna od tego,
  czy git-filter-repo jest już zainstalowany.
- `73bfcd7` — README z liczbami bazy wydania.
- `4ca5bfc` — wejście bez `--podglad` nie gubi podglądu.

### Wydanie 2026-09-19-02 — zastąpione

Pierwsza budowa (`73bfcd7`) postawiła `2026-09-19-02` w przedsionku bez podglądu (wejście bez
`--podglad`). Podgląd dołożono z rewizji wydania (wpis w `dziennik/dziennik.jsonl`). Potem analiza
przyczyn wykazała 7 pozycji p16 sprzecznych z p9/p10 tego samego wydania (telefon z KPP dopasowany po
NIP innej gminy o tej samej nazwie; karty 6207, 6737, 7177, 7540, 7661, 7744, 8070). Reguła
`.dane-robocze/tor-7/narzedzia/odrzuc_sprzeczne.py` odrzuca je przed budową (zestawy części 5
nietknięte); kandydat bez nich to `2026-09-19-03`, a `2026-09-19-02` dostało status „zastąpiony”
(pkt 84) z wpisem w dzienniku.

### Otwarte

1. **Decyzja Operatora o ujednoliceniu pkt 90** (etap 3a, pkt 10.2): 4 863 zmiany rzeczywiste
   wartości w 8772, 7 345 bez źródła zewnętrznego, 125 numerów kanonicznych zastąpionych
   niekanonicznymi, 351 z kierunkowym spoza województwa. Szczegóły: sekcja 4 wykazu.
2. **`przy_produkcji` = „produkcja”** — po migracji zatwierdzenie odmówi; kandydata trzeba zbudować
   ponownie tymi samymi poleceniami (pakiet przełączenia).
3. Dane do poprawy ze źródła (część 5): NIP karty 7744 i kontakty kart przepiętych p10, 3 415 nazw
   TERYT, zestawy p12/p13/p15 do przepisania na nowy układ, wykazy `wykaz-p*.jsonl`.
4. Kancelarie `kancelarie-r5b` — niestosowane, osobne wydanie.

### Kontrola (19.09.2026, po pracy)

| sprawdzenie | wynik |
|---|---|
| `git rev-parse main` | `a4ba596011c505c80ddb22c6ecff8b63c9e11270` |
| `git status --short` (główny katalog) | pusto |
| `sha256sum produkcja/biezaca/instytucje.db` | `ea15f5342614aaf4ffeaeefa9be55f180230dc85d83c09564f2b86c929029fd1` |
| `dane/` | HEAD `c947cec`, `git status` pusto (po przywróceniu skażenia opisanego wyżej) |
| usługi | szukaj Fri 2026-09-18 14:48:16 UTC (PID 2160441), api 14:47:35 UTC (PID 2159397) — bez zmian |
| pełny pytest `naprawa/tor-7` (piaskownica położeń, kopia bazy) | 952 passed; `ruff` i `shellcheck` na zmienionych plikach czysto |
| `robocze/` | `kandydat-1` toru 5 usunęło samo wejście (`wydania.sprzataj_robocze` — trzy najnowsze zostają); jego baza leży w `wydania/2026-09-19-01/baza`, zestaw w dzienniku tego wydania, a raport odrzuceń jest odtwarzalny (te same 831 pozycji) |

### Polecenia

```
# kandydat: zestaw = zestawy części 5 bez pozycji sprzecznych
python3 .dane-robocze/tor-7/narzedzia/odrzuc_sprzeczne.py .dane-robocze/czesc-5 \
  robocze/kandydat-4/zestaw-zmian.jsonl robocze/kandydat-4/odrzucone-sprzeczne.jsonl
python3 -m kod.zrodlo.zbuduj_kandydata --zestaw …/zestaw-zmian.jsonl --cel …/instytucje.db
# wejście (otoczenie DANACO_INSTYTUCJE_* na katalogi projektu, PRODUKCJA = piaskownica toru 7)
python3 -m kod.aktualizacja.wejscie_na_produkcje --kandydat …/instytucje.db --bieg 20260919-wydanie-2 \
  --tryb wydanie --zestaw …/zestaw-zmian.jsonl --swiadome-zmiany …/swiadome-zmiany.json
# wykaz
python3 .dane-robocze/tor-7/narzedzia/wykaz_weryfikacji.py --wydanie wydania/2026-09-19-03 …
python3 .dane-robocze/tor-7/narzedzia/wykaz_md.py wydania/2026-09-19-03 .dane-robocze/tor-7/wykaz-dodatki.json
```

## Tor 8 — ujednolicenie pkt 90 po poprawkach

Gałąź `naprawa/tor-8` (od `naprawa/scalenie`, `6796fb7`), 19.09.2026. **Decyzja Operatora (19.09.2026):**
ujednolicenie tabel API 8772 z kartą (pkt 90) zostaje, ale przed przełączeniem produkcji trzeba usunąć
pogorszenia, które wnosi, i zbudować nowego kandydata. Reguła budowy (`kod/zrodlo/buduj.py`) bez zmian —
poprawiane są wyłącznie karty, z których ujednolicenie bierze pola 8772. Odniesienie bramki: kopia bazy
produkcyjnej (sqlite backup `mode=ro`) w `.galezie/tor-8/produkcja/biezaca/instytucje.db`.

**Werdykt: pomarańczowy.** Kandydat `wydania/2026-09-19-04` (bieg `20260919-wydanie-3`, rewizja kodu `6796fb7`,
niebrudna; rewizja danych `9de3ee2`, drzewo `zrodlo-prawdy` `e5cbab7` — to samo co przy budowie -03; baza sha256
`c76aab9c…954497`) stoi w przedsionku (`przedsionek → wydania/2026-09-19-04`). Bramka `--tryb wydanie --zestaw …
--swiadome-zmiany …`: zarzutów 0, 19 deklaracji rozliczonych, warta TERYT przebiegła, testy 963 passed. Wydanie
`2026-09-19-03` ma status „zastąpiony” (manifest, dziennik i baza zostają). Wykaz do weryfikacji:
`wydania/2026-09-19-04/dziennik/WYKAZ-DO-WERYFIKACJI.md` (sekcja 4 — ujednolicenie po poprawkach i decyzja
Operatora) i `wykaz-do-weryfikacji.jsonl`.

### Zestaw poprawek kart p90

`.dane-robocze/tor-8/zestaw-p90.jsonl` (K4, autor `tor-8`, 180 pozycji tylko w `karty`; kopia w dzienniku
wydania), dopisany za zestawem -03 w `dziennik/zestaw-zmian.jsonl` wydania (sha256 `a09c4df7…be66eb`, 17 335
pozycji; przy budowie naniesione 16 504, odrzucone regułami 831 — te same co w -03).

| reguła | pozycji | wartość |
|---|---|---|
| (a) ten sam numer (te same cyfry albo te same 7 cyfr abonenta) zapisany w karcie niekanonicznie | 83 | zapis kanoniczny K4 równy wartości 8772 (81 telefonów, 2 faksy) |
| (a) pełna treść źródłowa pola do dopisku | 82 | `telefon_dopisek` 81, `faks_dopisek` 1 — zapis karty bez zmian |
| (d) NIP i REGON innego podmiotu, karta 7744 | 2 | identyfikatory urzędu z BIP podmiotu i KPP (wartości w wykazie) |
| (d) NIP i REGON właściwego podmiotu, karta 6412 (puste) | 2 | para zdjęta z karty 7744 — BIP podmiotu i KPP |
| (d) ten sam wzór: skrytka ePUAP innego podmiotu na kartach p10 | 10 | skrytka podmiotu wg KPP (obca zdjęta) |
| (d) ten sam wzór: faks innego podmiotu, karta 8232 | 1 | faks podmiotu z KPP |

Dowody: pobrania BIP z sumą i metryką w `.dane-robocze/tor-8/pobrania/`, KPP (`export_gov.csv` 2026-08-13,
sha256 `2028735f…`) i TERYT z historii `dane/` w `.dane-robocze/tor-8/rejestry/`; dosłowny fragment, adres, data
i suma w polu `dowod` każdej pozycji (d).

### Pogorszenia 8772 — przed i po

| | -03 | -04 | zostało — dlaczego |
|---|---|---|---|
| (a) numer kanoniczny 8772 → niekanoniczny zapis karty | 125 | 42 | inne cyfry niż w 8772 — nie zgadujemy; `wykaz-p90` z obiema wartościami |
| (b) kierunkowy spoza województwa | 351 | 350 | bez zmian w danych (decyzja); 332 to infolinia KAS w kartach urzędów skarbowych, 18 do sprawdzenia |
| (c) wartość karty bez źródła zewnętrznego | 7 345 | 7 252 | bez zmian w danych (decyzja); grupy i potwierdzenie w KPP w wykazie |
| (d) NIP/REGON innego podmiotu | 2 | 0 | — |
| (d) skrytka ePUAP innego podmiotu (wg KPP) | 24 | 15 | poza kartami p10; sygnał 4 w wykazie |
| (d) faks innego podmiotu na karcie p10 | 2 | 1 | 7540 — KPP i BIP bez faksu, nieustalony |
| pola 8772 zmienione ujednoliceniem | 10 078 | 9 986 | 92 pola wróciły do wartości produkcji |

NIP i REGON wszystkich 22 kart p10 oraz wszystkie 641 zmian NIP/REGON z ujednolicenia porównano z KPP — poza
parą Łagowa innego podmiotu nie ma. Sygnał 4 procedury (identyfikator innego podmiotu wg KPP) liczy teraz wykaz.

### Próba pakietu przełączenia

- `bash K/.galezie/tor-8/kod/aktualizacja/systemd/pakiet_przelaczenia.sh --wydanie 2026-09-19-04 --zatwierdzajacy
  Operator --zatwierdzam --proba --galaz naprawa/tor-8` — **kod 0**, nic nie zmieniono
  (`.dane-robocze/tor-8/proba-pakietu.log`).
- Klon `K/dane` (`.dane-robocze/tor-8/proba-dane`, user.name/email jak w `K/dane`, zdalne zdjęte):
  `zastosuj_zestaw(zestaw -04, w_git=True)` — 16 504 naniesione, 831 odrzucone, zatwierdzenie `c5b9608` w klonie;
  `zbuduj_baze` — baza równa bazie -04 we wszystkich 34 tabelach treści (poza `metryka` i `biegi_aktualizacji`),
  `szukaj` i `karty_szukaj` też równe (`.dane-robocze/tor-8/proba-klon.log`). Klon do kosza.

### Wady i uwagi

- **Warta TERYT pomijana.** Po zdjęciu pobrań z `dane/` (`9de3ee2`) bramka nie znajdowała TERC/SIMC i pomijała
  wartę pkt 29 (uwaga, nie zarzut). Rejestr położony na czas biegu w `K/robocze/pobrania/_calosc/teryt/2026-01-01`
  (z historii `dane/`, sumy zgodne) — warta przebiegła bez regresji. Ręczne biegi wydania muszą kłaść rejestr tak
  samo; bieg kwartalny pobiera go sam.
- **Deklaracje świadomych zmian** — odciski jednostek repozytorium po przeniesieniu kodu usług do `kod/usluga`
  (`ae9bc9eb…`, `16c90563…`; działające bez zmian) i liczby pól zaktualizowane.
- **Wydanie -03 oznaczone „zastąpiony” przed wejściem -04** — inaczej sprzątanie ciężkich baz zdjęłoby jego bazę
  (werdykt pomarańczowy poza przedsionkiem nie jest chroniony).

### Otwarte

1. Weryfikacja przedsionka (agent wedle `dokumentacja/WERYFIKACJA-PRZEDSIONKA.md`) i decyzje Operatora z sekcji
   4.7 wykazu: (a) 42 numery, (b) grupa KAS 332 + 18, (c) 7 252 pola, (d) faks 7540 i 15 skrytek z sygnałem 4.
2. Po nich pakiet przełączenia (Operator, root) — polecenie jak w próbie, bez `--proba`.
3. Pozostałe z toru 7: 3 415 nazw TERYT (pkt 100), zestawy p12/p13/p15 na nowy układ, wykazy części 5, kancelarie.

### Kontrola (19.09.2026, po pracy)

| sprawdzenie | wynik |
|---|---|
| `git rev-parse main` | `a4ba596011c505c80ddb22c6ecff8b63c9e11270` |
| `git status --short` (główny katalog) | pusto |
| `sha256sum produkcja/biezaca/instytucje.db` | `ea15f5342614aaf4ffeaeefa9be55f180230dc85d83c09564f2b86c929029fd1` |
| `dane/` | HEAD `9de3ee2`, `git status` pusto (przed i po każdym pytest i biegu bramki) |
| pełny pytest `naprawa/tor-8` (piaskownica położeń, kopia bazy) | 963 passed; `ruff check` czysto |

### Polecenia

```
# zestaw p90 i wykaz p90
python3 .dane-robocze/tor-8/narzedzia/zestaw_p90.py --wykaz-03 wydania/2026-09-19-03/dziennik/wykaz-do-weryfikacji.jsonl \
  --baza-03 wydania/2026-09-19-03/baza/instytucje.db --kpp .dane-robocze/tor-8/rejestry/kpp/2026-08-13 \
  --pobrania .dane-robocze/tor-8/pobrania --wyjscie .dane-robocze/tor-8
# kandydat: zestaw -03 + zestaw p90
cat wydania/2026-09-19-03/dziennik/zestaw-zmian.jsonl .dane-robocze/tor-8/zestaw-p90.jsonl > robocze/kandydat-5/zestaw-zmian.jsonl
python3 -m kod.zrodlo.zbuduj_kandydata --zestaw …/zestaw-zmian.jsonl --cel robocze/kandydat-5/instytucje.db
# wejście (otoczenie DANACO_INSTYTUCJE_* na katalogi projektu, PRODUKCJA = piaskownica toru 8; TERYT w robocze/pobrania)
python3 -m kod.aktualizacja.wejscie_na_produkcje --kandydat …/instytucje.db --bieg 20260919-wydanie-3 \
  --tryb wydanie --zestaw …/zestaw-zmian.jsonl --swiadome-zmiany …/swiadome-zmiany.json
# wykaz
python3 .dane-robocze/tor-8/narzedzia/wykaz_weryfikacji.py --wydanie wydania/2026-09-19-04 … \
  --wykaz-p90 … --zestaw-p90 … --wykaz-poprzedni wydania/2026-09-19-03/dziennik/wykaz-do-weryfikacji.jsonl
python3 .dane-robocze/tor-8/narzedzia/wykaz_md.py wydania/2026-09-19-04 .dane-robocze/tor-8/wykaz-dodatki.json
```

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>
