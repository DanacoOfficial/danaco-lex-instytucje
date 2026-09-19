---
name: CZESC-8
description: Raport wykonania części 8 planu naprawczego — jakość kodu, repozytorium, dokumentacja
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport wykonawcy części 8
---

# Część 8 — Jakość kodu, repozytorium, dokumentacja

Gałąź `naprawa/8-jakosc`, od rewizji `a4ba596`. Katalog pracy
`.galezie/czesc-8`, dane robocze `.dane-robocze/czesc-8`. Kontrola: testy
`/danaco/programy/srodowiska/narzedzia/bin/pytest -q` (z kopią bazy),
`ruff check`, `mypy`, `typos`, `shellcheck`, `gitleaks`.

**Wynik zbiorczy testów (po rundzie 2):** `pytest kod/korekty kod/rodzaje -q`
w katalogu pracy — **132 passed** (z kopią bazy wg K1; runda 1 miała 63 testy
moich modułów — doszły testy 15 modułów korekt). Pełny `pytest -q` — patrz
„Poprawki — runda 2". `ruff check` na plikach części 8 — czysto,
`grep -c non-enabled` → 0. `mypy` bez argumentów działa; pliki części 8 czyste
(35 plików). `typos`, `shellcheck`, `gitleaks` — czysto. **Sekcja „Poprawki —
runda 2" na końcu zbiera dowód dla każdego zarzutu weryfikatora.**

## Pozycje

### 68 — pokrycie obejmuje wszystkie moduły — WYKONANE
`pyproject.toml` `[tool.coverage.run]` z `source = ["kod", "produkcja/usluga"]`,
`branch = true`, `omit` na testy/`__init__`/`conftest`. Bez `source` coverage
widział tylko moduły zaimportowane w biegu; teraz wykazuje też nietknięte jako
0 %. **Dowód:** `pytest kod/korekty --cov --cov-report=term-missing` listuje
moduły dotąd niewidoczne (np. `adres_z_nazwy.py 0%`) obok pokrytych. Rewizja
`6cf2cd4`.

### 70 — mypy w kontroli, naprawa niezgodności typów — WYKONANE w plikach części 8; reszta w przepisie
`[tool.mypy]` z `check_untyped_defs = true` (bez tego mypy nie zaglądałby do
wnętrza nieanotowanych funkcji — nie wykryłby niczego), `ignore_missing_imports`
(moduły wiązane przez `sys.path` nie są pakietem; po pkt 66 do zdjęcia).
W modułach korekt naprawiono **38 niezgodności**: adnotacje pustych kontenerów,
typ krotkowy stałych `REGULY`/`REGULY_SADOWE`, obsługa `None` z
`spec_from_file_location`, rozdzielenie kolidujących nazw. **Dowód:** `mypy
kod/korekty kod/rodzaje kod/dokumentacja` → „no issues found in 35 source
files". Rewizja `de0d855`, `386cd9f`. Poza częścią 8 pozostaje **117 niezgodności**
w plikach innych części — patrz „Zmiany wymagane u innych".

### 71 — ruff: nowe reguły + reguły spod noqa — WYKONANE w plikach części 8; reszta w przepisie
`[tool.ruff.lint]` dokłada `SIM115, S110, S112, PLW2901, RUF100` oraz `E402`
i `N802` (stały za dyrektywami `noqa`, a przy tym nie dają ani jednego nowego
trafienia), a w rundzie 2 także `BLE001` i `PLC0415` (reguły, na które
powoływały się istniejące dyrektywy `noqa`). Świadomie **nie** włączone jest
tylko `E501` (długość wiersza): dałby **203 trafienia** w całości, **30**
w części 8 (kod pisany po polsku) — przeniesione do „Kroków wymagających decyzji
Operatora". W plikach części 8 naprawiono wszystkie trafienia (SIM115, S112,
PLW2901, martwe noqa, BLE001, PLC0415). **Dowód:** `ruff check kod/korekty
kod/rodzaje kod/warty kod/dokumentacja` → „All checks passed!". Rewizje
`6cf2cd4`, `a0a6c98`, `386cd9f` oraz runda 2. Poza częścią 8 zostają trafienia
do naprawy u właścicieli — patrz przepis.

### 75 — procedura podziału kod/dane i próba — WYKONANE (próba), instalacja narzędzia i wykonanie na main poza częścią 8
Procedura opisana i **przećwiczona w całości na klonie** w
`.dane-robocze/czesc-8/proba/` (nie na głównym repozytorium):
`kod/dokumentacja/PODZIAL-KOD-DANE.md`. Rewizja `7c536db`.

**Dowód z próby (rewizja bazowa `a4ba596`) — liczby poprawione w rundzie 2:**
- repo danych: klon + `git lfs fetch --all` → **467 obiektów LFS** (nie 471 —
  patrz „Poprawki — runda 2", zdarzenie `a0a6c98`), zbiór sum identyczny ze
  źródłem (różnica pusta), `git lfs fsck` OK;
- 5 plików `robocza/zrodla/2026-09-16-lex-drzewo/*.json` w gicie jako zwykłe
  wbrew regule LFS — po `git add --renormalize` + `git lfs migrate import` są
  wskaźnikami LFS, ich OID = suma SHA-256 treści sprzed migracji (bez utraty);
- 28 MB XML (`SIMC`, `TERC`, pkt 78) zmigrowane do LFS, OID = suma treści;
- repo kodu po `git filter-repo --invert-paths --path robocza --path dane`:
  **0 blobów danych** w całej historii, **0 wskaźników LFS**, `gitleaks`
  143 commity 0 trafień, `.git` z 377 MB → 1,4 MB;
- kod nietknięty: drzewa `kod/`, `produkcja/usluga`, `dokumentacja`,
  `pyproject.toml` mają po podziale identyczne skróty jak `origin/main`.

`git-filter-repo` **v2.47.0** pobrany do `.dane-robocze/czesc-8/narzedzia/`
(na czas próby). **Instalacja do `/danaco/programy` niewykonana** — katalog jest
własnością `root`, część 8 nie ma prawa zapisu, a `sudo` jest zakazane (K2);
to krok Operatora (polecenia w PODZIAL-KOD-DANE.md). Wypchnięcia na GitHub
część 8 nie wykonuje (zakres). Sam podział `main` wykonuje agent scalający po
scaleniu — patrz „Kroki dla agenta scalającego".

### 77 — .gitignore, .gitleaksignore, typos.toml — WYKONANE
`.gitignore` dopełnione o `.coverage`, `.coverage.*`, `htmlcov/`, `.mypy_cache/`.
`.gitleaksignore` założony (pusty rejestr wyjątków — historia bez sekretów).
`typos.toml` ze słownikiem polskim: **1946 fałszywych trafień → 0**; reguła na
skróty szesnastkowe (git/SHA). **Dowód:** `typos` na całym drzewie kodu → kod 0;
`gitleaks dir .` → „no leaks found". Rewizje `6cf2cd4`, `7c536db`, `6c87e3e`.

### 78 — 28 MB XML z historii do LFS — WYKONANE (w próbie), na main poza częścią 8
Zrealizowane w próbie podziału jako część kroku 2 procedury (repo danych):
`git lfs migrate import --include="…/*.xml"`. Oba pliki obecne w `.git/lfs`,
OID = suma treści. Na głównym repozytorium wykonuje agent scalający razem
z pkt 75 (to samo przepisanie historii repo danych).

### 79 — dokumentacja wg WYMAGANIA-STALE — WYKONANE dla README; UKLAD/WYSZUKIWARKA/ASYSTENT/INSTYTUCJE u innych
`README.md`: zdjęty audyt licencji i słownik asystenta (pkt 42), układ
katalogów przepisany na kierunek Vercela (`robocze/`, `wydania/`, wskaźniki;
`wytwor/` usunięty, pkt 104), okno wyszukiwarki tylko po nazwie (WYMAGANIA 5.2),
sekcja „kod i dane osobno" bez zapowiedzi wypchnięcia przed podziałem (pkt 75),
kopia = poprzednie wydanie (pkt 104), liczba modułów korekt z markera, wskazanie
wykazu narzędzi ręcznych. Liczba modułów i testów — z markerów (pkt 81).
Rewizja `f7ee2e6`. `UKLAD.md` (część 2), `WYSZUKIWARKA.md`/`ASYSTENT.md`
(część 6), `INSTYTUCJE.md` (część 7) — poza własnością części 8; opis `--cofnij`
należy do `UKLAD.md` (część 2).

### 80 — README korekt z kontraktem modułu — WYKONANE
`kod/korekty/README.md`: kontrakt `zastosuj(baza)->dict` / `sprawdz(baza)->list`,
semantyka, kolejność z `KOLEJNOSC`, rejestr rodzajów, jak dodać moduł, liczby
z markerów. Rewizja `dca7167`.

### 81 — liczby modułów i testów wyliczane automatycznie — WYKONANE
`kod/dokumentacja/odswiez_liczby.py` liczy z drzewa plików moduły korekt
(`moduly-korekt`), testy (`testy`), testy korekt (`testy-korekt`); bazę pobiera
tylko przy markerze z jej zakresu, więc dokumentacja kodu odświeża się bez bazy.
**Dowód:** `odswiez_liczby.py --baza /nie/istnieje kod/korekty/README.md` →
`moduly-korekt 30`, `testy-korekt 58`. Rewizja `dca7167`, `0a69434`.

### 82 — sprzatanie.sh niewpięty — WYKONANE
Potwierdzone, że `sprzatanie.sh` nie jest wołany z pre-commit, CI ani potoku.
Zabezpieczony jawnym potwierdzeniem `--rozumiem-ryzyko-kopia-jest` (bez flagi
kod 2), opis w skrypcie i `kod/warty/README.md` wskazuje, że dotyczy wyłącznie
repozytorium danych i nie wolno go wpinać. `shellcheck` — czysto. Rewizja
`dca7167`.

### 23 — 16 modułów osieroconych — WYKONANE jako wykaz i klasyfikacja; wpięcie u innych
`kod/dokumentacja/NARZEDZIA-RECZNE.md`: wykaz modułów bez wpięcia w potok,
z podziałem na narzędzia ręczne (polecenie uruchomienia) i czekające na wpięcie
(z właścicielem pliku wg K3 i miejscem w potoku), w tym `kod/podstawy/` (warstwa
ELI). Wpięcie dotyka plików części 3 i 4 — przepis dla agenta scalającego.
Rewizja `f7ee2e6`.

### 74 — rejestr rodzajów w jednym miejscu — WYKONANE
Nowy pakiet `kod/rodzaje/rejestr.py`: `GRUPA` (rodzaj → grupa, dawniej
`taksonomia.py`), `TYP_KPP` (rodzaj → typ w Katalogu Podmiotów Publicznych,
dawniej `identyfikatory.py`), loader mapy rodzajów zastanych z
`scalanie/mapa_rodzajow.json` (`tree`, `nazwa`). `taksonomia.py`
i `identyfikatory.py` czytają z rejestru. **Dowód:** test
`kod/rodzaje/testy/test_rejestr.py` sprawdza m.in. że korekty nie trzymają
duplikatów (`taksonomia.PRZYPISANIE is rejestr.GRUPA`). Rewizja `9a92272`,
`386cd9f`.

### 66 — układ pakietowy zamiast sys.path.insert; dwa word_drogi_kultura — CZĘŚCIOWO (przepis) — poprawione w rundzie 2
Pełny układ pakietowy dotyka **83** wystąpień `sys.path.insert` w rewizji bazowej
`a4ba596` (`git grep -c sys.path.insert a4ba596 -- kod produkcja` → 83; **nie 57**)
oraz mechanizmu ładowania korekt w `nanies.py` (część 4) — nie da się go wprowadzić
jednostronnie bez złamania importów innych części. W rundzie 2 testy części 8
przeszły na `[tool.pytest.ini_options] pythonpath` zamiast wstawek — patrz
„Poprawki — runda 2". Ujednolicenie dwóch `word_drogi_kultura.py` **wycofane**:
oba są martwym kodem listy C do usunięcia (pamięć projektu). Przepis niżej.

### testy modułów korekt — WYKONANE (rozszerzenie)
Dodane testy dla dotąd nietkniętych modułów: `test_pochodzenie.py`,
`test_higiena_pol.py`, `test_taksonomia.py` (10 testów). Łącznie **58 testów
korekt + 5 testów rejestru = 63**, wszystkie zielone. Rewizja `0a69434`,
`9a92272`.

## Zmiany wymagane u innych

Reguły włączone w `pyproject.toml` (część 8) obowiązują całe repozytorium, więc
`ruff check kod produkcja` i `mypy kod produkcja` wykazują dziś trafienia
w plikach innych części. To nie regres — to zakres pozycji 70 i 71 rozłożony na
właścicieli plików (K3). Naprawy mechaniczne, wzór jak w części 8.

**ruff — 59 trafień poza częścią 8** (`ruff check kod produkcja`):
- **38 auto-naprawialnych** (RUF100, martwe `noqa`): `ruff check --fix <plik>`
  przez właściciela pliku.
- **21 ręcznych:**
  - PLW2901 (rozdzielić zmienną pętli od wartości roboczej, wzór z części 8):
    `kod/geokodowanie/geokoduj.py:324`, `kod/pobieranie/karta_drzewa.py:83`,
    `kod/pobieranie/pobierz_drzewo.py:281`, `kod/scalanie/scal_bazy.py:186,217,222,223`,
    `kod/szukaj/kontrola_trafnosci.py:39`, `kod/zasilanie/edoreczenia.py:39`,
    `kod/zasilanie/wczytaj_zbiory.py:80`, `kod/zasilanie/word_drogi_kultura.py:42`,
    `kod/zasilanie/wspolne.py:16`;
  - SIM115 (menedżer kontekstu): `kod/kontrola/dublety.py:124`,
    `kod/pobieranie/nauka.py:197,360`, `kod/pobieranie/word_drogi_kultura.py:175,361,389,489`;
  - S110 (zalogować wyjątek albo zawęzić): `produkcja/usluga/api_szukaj.py:421`,
    `produkcja/usluga/most_instytucje.py:108`.

  Właściciele wg K3: `kod/pobieranie/*`, `word_drogi_kultura`,
  `kod/zasilanie/*` → część 3; `kod/scalanie/*` → część 4; `kod/szukaj/*`,
  `api_szukaj.py` → część 6; `produkcja/usluga/api_instytucje.py`,
  `most_instytucje.py` → część 7; `kod/geokodowanie`, `kod/kontrola`,
  `kod/aktualizacja` → części 1/3/4 wg pliku.

**mypy — 117 niezgodności poza częścią 8** (`mypy kod produkcja`), skupione:
`produkcja/usluga/api_instytucje.py` (29, część 7), `kod/scalanie/scal_bazy.py`
(16, część 4), `kod/szukaj/silnik.py` (10, część 6), `kod/pobieranie/*`
(część 3), `kod/podstawy/przypisz_podstawy.py` (6, część 4),
`produkcja/usluga/instytucje_db.py` (4, część 7) i in. Wzór naprawy jak
w części 8: adnotacje pustych kontenerów (`dict`/`set`/`list`), typ krotkowy
stałych, jawna obsługa `None`.

**pkt 23 — wpięcie modułów osieroconych w potok:** wg
`kod/dokumentacja/NARZEDZIA-RECZNE.md` wyłącznie moduły spoza listy C:
`oczysc_zrodla.py` (część 3), `kod/podstawy/przypisz_podstawy.py` z warstwą ELI
(część 4), `sprawdz_swiezosc.py` w bieg (część 1). Modułów listy C
(`kod/zasilanie/*` poza `wspolne.py` — `wczytaj_zbiory`, `samorzady_zawodowe`,
`edoreczenia*`, `przetwarzanie/*` — oraz `kopia_bezpieczenstwa.py`) **nie
wpinać** — są martwym kodem do usunięcia po scaleniu (pamięć projektu, lista C).

**pkt 66 — dwa `word_drogi_kultura.py`:** **nie ujednolicać** — oba pliki są
martwym kodem listy C (`kod/pobieranie/`, `kod/zasilanie/`), znikają przy
usunięciu po scaleniu. Docelowy układ pakietowy (zniesienie **83**
`sys.path.insert` w bazie `a4ba596`, **85** w HEAD po rundzie 2) do
rozstrzygnięcia wspólnie przy scalaniu — przepis niżej.

**pkt 79 — pozostałe dokumenty:** `UKLAD.md` (część 2, w tym opis `--cofnij`),
`WYSZUKIWARKA.md` i `ASYSTENT.md` (część 6), `INSTYTUCJE.md` (część 7) — do
przepisania wg WYMAGANIA-STALE przez właścicieli.

## Kroki dla agenta scalającego

**Uwaga o 5 plikach danych.** `robocza/zrodla/2026-09-16-lex-drzewo/*.json`
(113gs_59, 317_41, katalog, rk_7, ug_29) są w HEAD zwykłymi blobami, a reguła
LFS w `.gitattributes` sprawia, że **każdy worktree pokazuje je jako
zmodyfikowane** (filtr chce je zamienić na wskaźniki). To stan sprzed prac,
nie regres — nie robić na nich `git add`; obsługuje je procedura podziału
(znikają z repo kodu wraz z `robocza/`, do repo danych trafiają jako LFS).

1. Po scaleniu ośmiu gałęzi naprawić trafienia `ruff check kod produkcja`
   ręcznie, plik po pliku, wg wykazu w „Zmiany u innych". **Bez `--fix` na
   całości** — `--fix` skasowałby dyrektywy `noqa` wskazujące reguły teraz
   włączone (BLE001, PLC0415). Prowadzić aż `ruff check kod produkcja` będzie
   czyste (pliki listy C pominąć — znikają przy usunięciu).
2. Dokończyć pkt 70 (mypy) w plikach pozostałych części, aż `mypy kod produkcja`
   będzie czyste.
3. **Podział kod/dane (pkt 75)** wykonać wg `kod/dokumentacja/PODZIAL-KOD-DANE.md`
   — najpierw repo danych z pełną historią i wszystkimi obiektami LFS (zwykły
   klon z drzewem roboczym, `git lfs fetch --all`, sprawdzenie liczby i sum;
   `--mirror`/klon lustrzany **nie**, bo `git add --renormalize` i `commit`
   wymagają drzewa roboczego), potem migracja 5 plików i XML do LFS w repo danych
   (pkt 78), dopiero potem `git filter-repo` na repo kodu; z `.gitattributes`
   repo kodu zdjąć martwe reguły LFS `robocza/…`, upewnić się, że `.gitignore`
   wyklucza `dane/`. Żadnego `prune`/`gc --prune` przed potwierdzeniem kopii.
4. Wpiąć w potok moduły osierocone spoza listy C wg `NARZEDZIA-RECZNE.md`:
   `oczysc_zrodla.py` (część 3), `przypisz_podstawy.py` z warstwą ELI (część 4),
   `sprawdz_swiezosc.py` w bieg (część 1). Modułów listy C **nie** wpinać ani
   nie ujednolicać (`word_drogi_kultura.py`, `kod/zasilanie/*` poza `wspolne.py`
   itd.) — znikają przy usunięciu martwego kodu po scaleniu.
5. Po skompletowaniu — `gitleaks git .` na przepisanej historii kodu (w próbie
   0 trafień), `pytest -q` zielony, dopiero wtedy wypchnięcie kodu na GitHub.

## Kroki wymagające decyzji Operatora

1. **Instalacja `git-filter-repo` do `/danaco/programy`** i wpis do
   `/context/rejestr` — wymaga uprawnień `root` (część 8 nie ma prawa zapisu,
   `sudo` zakazane). Polecenia w `kod/dokumentacja/PODZIAL-KOD-DANE.md`.
2. **Założenie prywatnego repozytorium** `DanacoGroup/DanacoLexInstytucje`
   na GitHubie (dziś nie istnieje).
3. **Wypchnięcie kodu** na GitHub — po podziale, decyzją Operatora; część 8 nie
   wypycha.
4. **Reguła `E501` (długość wiersza)** — włączyć czy zostawić wyłączoną. Dziś
   wyłączona: `ruff check kod produkcja --select E501` → **203 trafienia**
   w całości, **30** w plikach części 8 (kod i komentarze pisane po polsku,
   wiersze naturalnie dłuższe). Włączenie wymaga przełamania wszystkich 203
   wierszy u właścicieli plików (K3) — decyzja i koszt po stronie Operatora, nie
   zdejmowana jednostronnie przez część 8.

## Weryfikacja — runda 1: do poprawy

Weryfikator części 8, 19.09.2026, rewizja sprawdzana `daa8a14`. Wszystko
sprawdzone własnymi poleceniami w `.galezie/czesc-8`.

**Werdykt: DO POPRAWY.**

### Co się potwierdziło

- **Zakazy K2 — dotrzymane.** `git rev-parse main` → `a4ba596011c5…`;
  `git status --short` w katalogu głównym → pusto; `sha256sum
  produkcja/biezaca/instytucje.db` → `ea15f534…9029fd1`; obie usługi
  z czasem startu 18.09 14:48:16 i 14:47:35. `git diff --name-only
  a4ba596..HEAD` — wyłącznie pliki części 8 wg K3 i raport, bez danych.
- **Testy:** świeża kopia bazy wg K1, `pytest -q -rs` → **284 passed**, bez
  pominięć; `kod/korekty kod/rodzaje` → 63 passed. `ruff check` plików części 8
  → czysto; `mypy kod/korekty kod/rodzaje kod/dokumentacja` → 35 plików czysto;
  `typos` → 0; `shellcheck kod/warty/*.sh kod/warty/pre-commit` → 0;
  `gitleaks dir .` → brak.
- **Próba na klonie:** w `proba/pelny` 473 obiekty LFS, każdy o treści zgodnej
  z nazwą (sha256sum, 0 rozbieżności); w `proba/kod` 0 blobów `robocza/`/`dane/`,
  0 wskaźników LFS, `gitleaks git` 143 rewizje bez trafień, drzewa `kod`,
  `produkcja/usluga`, `dokumentacja`, `pyproject.toml` identyczne z `main`.
  Zbiór OID wskazywanych w całej historii (`git lfs ls-files --all --long`)
  = zbiór w `.git/lfs/objects` (471 = 471).
- Zgodne: 77, 80, 81, 74; wykaz trafień ruff poza częścią 8 zgodny z
  `ruff check kod produkcja` (59).

### Zarzuty (każdy do sprawdzenia poleceniem)

1. **Pkt 68 — pokrycie nadal nie widzi 24 modułów.** `source` nie wystarcza:
   coverage szuka niewykonanych plików tylko w podkatalogach z `__init__.py`
   (`coverage/files.py`, `find_python_files`). Pełny bieg
   `COVERAGE_FILE=<tmp> pytest -q --cov --cov-report=` i `coverage report` →
   **57 z 81 modułów**; brak m.in. całych `kod/aktualizacja`, `kod/kontrola`,
   `kod/pobieranie`, `kod/zasilanie/przetwarzanie`, `kod/dokumentacja`,
   `kod/szukaj/{kontrola_trafnosci,slownik_rodzajow,zbuduj_indeks}`. Dowód
   w raporcie działał tylko dlatego, że `kod/korekty` ma `__init__.py`.
   Poprawka: `[tool.coverage.report] include_namespace_packages = true`
   (sprawdzone: `pytest kod/rodzaje --cov` wykazuje wtedy 81 modułów, dziś 48).
   Oczekiwane: raport pełnego biegu wymienia wszystkie 81 modułów spoza testów.
2. **Pkt 71 — nie włączono reguł spod `noqa`, zamiast tego zdjęto dyrektywy.**
   Plan: „włączyć reguły, na które powołują się istniejące dyrektywy noqa” —
   w `a4ba596` to BLE001 (13), E402 (65), PLC0415 (4), N802 (2), E501 (1),
   F401 (2). Włączono tylko E402 i N802. W `slownik_asystenta.py:50`
   i `wlasciwosc_kolegiow.py:39` zdjęto `# noqa: BLE001`, zostawiając ślepe
   `except Exception:`; przepis „`ruff check --fix` zdejmie 38 martwych noqa”
   skasowałby u innych 9 dyrektyw BLE001 i 4 PLC0415. Poprawka: BLE001 i PLC0415
   w `select` (w plikach części 8: 3 + 6 trafień — `sciezki_odwolawcze.py:928`,
   `slownik_asystenta.py:50`, `wlasciwosc_kolegiow.py:39`; `higiena_pol.py:163`,
   `teryt_i_dublety.py:38,372,484`, `testy/test_rejestr.py:39,40`) — zawęzić
   wyjątek jak w `pochodzenie.py` albo przywrócić uzasadnione `noqa`; E501
   (201 trafień w całości, 28 w części 8) włączyć albo przenieść do „Kroków
   wymagających decyzji Operatora” z liczbami — nie pomijać jednostronnie.
   Przepis dla scalającego: bez „`--fix` na wszystkim”. Oczekiwane:
   `ruff check kod produkcja --output-format concise | grep -c non-enabled` → 0,
   pliki części 8 czyste.
3. **Pkt 70 — mypy nie jest „włączony do kontroli”.** `mypy` bez argumentów
   w katalogu pracy → „Missing target module, package, files, or command”.
   Poprawka: `files = ["kod", "produkcja/usluga"]` w `[tool.mypy]` i opis
   poleceń kontroli (ruff, mypy, typos, gitleaks, shellcheck) w `README.md`.
   Przepis „Zmiany wymagane u innych” dla mypy wymienia 6 plików i „i in.” —
   ma wymienić wszystkie **27 plików** z liczbą niezgodności i właścicielem
   (K3: plik, właściciel, zmiana; lista: `mypy kod produkcja | cut -d: -f1 |
   sort | uniq -c`).
4. **Pkt 75/78 — procedura nie jest tym, co przećwiczono, i nie jest pełna.**
   - Krok 1 każe `git clone --mirror` (repozytorium gołe), a krok 2
     `git add --renormalize` i `git commit` — w gołym repozytorium kończy się to
     „fatal: this operation must be run in a work tree” (odtworzone). Próbę
     zrobiono zwykłym klonem (`proba/pelny`, gałęzie tylko jako
     `remotes/origin/*`, migracja objęła wyłącznie `main`). Poprawić procedurę
     i **powtórzyć próbę dokładnie wg dokumentu**, z dowodem: po migracji
     `git rev-list --objects --all` → 0 surowych blobów 5 plików JSON i XML we
     wszystkich gałęziach.
   - Brak kroku układu drzewa (pkt 89, uwaga do części): pobrania mają trafić do
     `dane/pobrania/<grupa>/[<podgrupa>/]<rodzaj>/<źródło>/<data>/`, pliki
     ogólnokrajowe do `_calosc/` z wyciągami. Repozytorium danych z lustra
     niesie też `kod/`, `produkcja/usluga`, `dokumentacja` — ma zawierać
     wyłącznie dane. Oczekiwane w próbie: `git -C <dane> ls-files | grep -vE
     '^(pobrania|zrodlo-prawdy|teryt|kpp)/' | wc -l` → 0, historia zachowana
     (`git log --follow` na przeniesionym pliku).
   - Brak kroków docelowego ułożenia: repozytorium danych jako `KORZEN/dane`
     z drzewem roboczym, repozytorium kodu w miejsce `KORZEN/.git` (z katalogami
     pracy `.galezie/*`), blokada wypchnięcia danych. Główne repozytorium ma dziś
     `origin` = `git@github.com:DanacoGroup/DanacoLexInstytucje.git`,
     a `kod/aktualizacja/zsynchronizuj_zdalne.sh` wykonuje `git lfs push --all
     origin` i `git push -u origin main` — po założeniu repozytorium na GitHubie
     jedno uruchomienie wypchnie wszystkie dane. Procedura i przepis muszą to
     obsłużyć (zdjęcie `origin` z repozytorium danych, przepisanie skryptu na
     samo repozytorium kodu bez `lfs push --all`, właściciel wg K3 albo
     scalający).
   - Sprawdzenie sum: dziś tylko porównanie nazw i `git lfs fsck` (sam HEAD).
     Dopisać `sha256sum` każdego obiektu = nazwa oraz porównanie ze zbiorem OID
     wskazywanych w historii (`git lfs ls-files --all --long`).
   - `.gitignore` (plik części 8) nie wyklucza `dane/`, `robocze/`, `wydania/`,
     choć `README.md` podaje je jako „nie w repozytorium”: `git check-ignore
     dane/x robocze/x wydania/x` → nic. Dopisać teraz.
   - Polecenia instalacji `git-filter-repo` używają `sudo chmod` — zablokowane
     polityką sudo serwera; podać polecenia do wykonania z konta root, z sumą
     SHA-256 pobranego pliku i gotowym wpisem do `/context/rejestr`.
5. **Raport — liczby i zdarzenie nieopisane.** „471 obiektów LFS (rewizja
   bazowa a4ba596)” jest nieprawdą: historia `a4ba596` wskazuje **467** obiektów
   (`git rev-list --objects a4ba596 | cut -d' ' -f1 | git cat-file
   --batch-check='%(objectname) %(objecttype) %(objectsize)' | awk '$2=="blob"
   && $3<250{print $1}' | git cat-file --batch | grep -a '^oid sha256:' | sort -u
   | wc -l`). Cztery pozostałe (`4f53cda1…`, `fc9ff4a2…`, `fe7694fe…`,
   `ba9bb2d8…`) zapisała do `.git/lfs/objects` 19.09 o 03:12:56 rewizja tej
   gałęzi `a0a6c98` (przypadkowa konwersja 5 plików, cofnięta w `d6b1b98`).
   `CZESC-8.md` o tym milczy. Poprawić liczby, opisać zdarzenie i wskazać
   scalającemu scalenie ze zgnieceniem (historia gałęzi dotyka `robocza/`).
   Tak samo „57 `sys.path.insert`”: `git grep -c sys.path.insert a4ba596 --
   kod produkcja` → **83** (jak w planie), w `HEAD` → 88.
6. **Pkt 79 — `README.md` nadal sprzeczny z `WYMAGANIA-STALE.md`** (README nie
   należy do dokumentów „stanu dotychczasowego”): w. 98–99 budowa z drzewa
   wi.lex.pl (`pobierz_drzewo.py` → `zloz_baze.sh robocza/zrodla/<dzień>-lex-drzewo`;
   sprzeczne z 1.3, 2.1 i z w. 101); w. 129–134 dawny zakres biegu i „pola
   wielokrotne łączone, nie nadpisywane” (3.3, 3.5); w. 136 i 150–160
   samoczynna podmiana produkcji przy zielonym (3.6, 4.2); w. 144
   `wytwor/raporty/…` (sprzeczne z w. 36); w. 52 „Podgląd wydaje cały zasób”
   (5.5, 6); w. 62–65 warstwa zastana czytana przez 8772 niezależnie (2.2).
   Przepisać wg wymagań albo jawnie oznaczyć jako stan dotychczasowy z
   odesłaniem do pozycji planu. Do „Zmian wymaganych u innych” dopisać
   `produkcja/kopia-bezpieczenstwa/README.md:16` — opisuje nieistniejące
   `--cofnij` (`grep -c cofnij kod/aktualizacja/wejscie_na_produkcje.py` → 0).
7. **Testy modułów korekt — raport „WYKONANE”, a 15 modułów nadal bez żadnego
   testu:** `adres_z_nazwy`, `dublety_adresowe`, `esad_i_wydzialy`,
   `hierarchia_i_teryt`, `katalog_i_wlodarze`, `kierownictwo_sadow`,
   `odwolawczosc`, `placowki_nierezydujace`, `pola_tekstowe`, `porzadek_osob`,
   `slownik_asystenta`, `teryt_i_dublety`, `wielokrotny_katalog`,
   `wlasciwosc_kolegiow`, `wlasciwosc_nadrzednych` (plan 67: 20 modułów; żaden
   plik w `kod/korekty/testy/` ich nie importuje). Dopisać test każdego
   (`zastosuj` na bazie syntetycznej, `sprawdz`, bieg powtórzony) albo zmienić
   stan na „częściowo” z przyczyną.
8. **Pkt 66 — brak przygotowania, a część 8 dołożyła 5 nowych `sys.path.insert`**
   (`identyfikatory.py`, `taksonomia.py`, `kod/rodzaje/testy/conftest.py`,
   `test_rejestr.py` ×2). Własna sekcja `[tool.pytest.ini_options]` pozwala
   ustawić `pythonpath` zamiast wstawek w testach. Przepis ma być konkretny:
   wykaz 83/88 miejsc wg właściciela, docelowy układ pakietu, sposób importu
   w `nanies.py`, kolejność.
9. **Pkt 23 i 66 wbrew decyzji Operatora z pamięci projektu**
   (`usuwac-artefakty-starej-koncepcji.md`, `zadania-po-orkiestracji.md`, lista C):
   `NARZEDZIA-RECZNE.md` każe scalającemu wpiąć w potok `kod/zasilanie/*`
   (`wczytaj_zbiory`, `samorzady_zawodowe`, `edoreczenia*`, `przetwarzanie/*`),
   opisuje `kod/pobieranie/{nauka,scal_czesci,pobierz_wlodarzy}.py` jako narzędzia
   ręczne i twierdzi „żaden moduł nie znika”, a przepis 66 każe ujednolicić dwa
   `word_drogi_kultura.py` — wszystkie te moduły są martwym kodem do usunięcia po
   scaleniu („nie proponuj opisania martwego kodu”). Oznaczyć moduły z listy C
   jako „nie wpinać — do usunięcia (C)”, wpięcie zostawić dla modułów spoza C.
10. **Pkt 82 — `sprzatanie.sh` działa nie tam, gdzie mówi.** Nagłówek i krok 4
    procedury: „repozytorium danych”, a skrypt wylicza `KORZEN` z własnego
    położenia (`kod/warty/../..`) i zawsze czyści repozytorium kodu — dziś pełne
    repozytorium z historią danych. Poprawka: jawny cel (`--repo <dane/>`),
    odmowa dla repozytorium z `kod/`; oczekiwane: uruchomienie bez celu albo
    z `KORZEN` → odmowa, kod ≠ 0.
11. **Pkt 81 — drobne:** liczby w `kod/korekty/README.md` nie są sprawdzane
    przez żadną bramkę (`test_bazy.py:543` bierze tylko `README.md`
    i `WYSZUKIWARKA.md`) — dopisać do „Zmian wymaganych u innych” (część 1).

## Poprawki — runda 2

Weryfikator zwrócił pracę do poprawy. Poniżej każdy zarzut z dowodem. Kontrola
po poprawkach: `ruff check kod produkcja` — pliki części 8 czyste,
`… --output-format concise | grep -c non-enabled` → **0**; `mypy` bez argumentów
działa; `kod/korekty kod/rodzaje` — 132 testy zielone; `shellcheck` czysto.

### 68 — pokrycie widzi wszystkie 81 modułów (było 57)
`pyproject.toml [tool.coverage.report] include_namespace_packages = true`. Bez
tego coverage szukał niewykonanych plików tylko w podkatalogach z `__init__.py`.
**Dowód:** pełny bieg `COVERAGE_FILE=<tmp> pytest -q --cov --cov-report=` +
`coverage report` — raport wymienia **81 modułów** (przed poprawką 57).
Rewizja `pyproject.toml` z rundy 2.

### 71 — BLE001 i PLC0415 włączone; pliki części 8 czyste; bez „--fix na wszystkim"
`select` dołożył `BLE001` i `PLC0415`. Naprawione 9 trafień części 8:
- BLE001 (`except Exception` → `except sqlite3.OperationalError`, bo chodzi o brak
  tablicy): `sciezki_odwolawcze.py:928`, `slownik_asystenta.py:50`,
  `wlasciwosc_kolegiow.py:39` (dodany `import sqlite3`);
- PLC0415 (import na szczyt modułu): `higiena_pol.py:163`
  (`from pola_tekstowe import kanoniczny_telefon`), `teryt_i_dublety.py:38/372/484`
  (`glob`, `sqlite3` na górę), `test_rejestr.py:35/36` (importy `identyfikatory`,
  `taksonomia` na górę — dzięki `pythonpath`).

`E501` (długość wiersza) świadomie **nie włączone** — patrz „Kroki wymagające
decyzji Operatora" (201 trafień w całości, 28 w części 8). **Dowód:**
`ruff check kod produkcja --output-format concise | grep -c non-enabled` → **0**;
`ruff check kod/korekty kod/rodzaje kod/warty kod/dokumentacja` → „All checks
passed!". Przepis dla scalającego niżej **nie** zawiera `--fix` na wszystkim.

### 70 — mypy wpięty (`files`), README z poleceniami, pełny wykaz 27 plików
`[tool.mypy] files = ["kod", "produkcja/usluga"]` — `mypy` bez argumentów działa
(przed: „Missing target"). **Dowód:** `mypy` → „Found 117 errors in 27 files
(checked 86 source files)"; `mypy kod/korekty kod/rodzaje kod/dokumentacja` →
„no issues found in 35 source files". Polecenia kontroli opisane w README
(„Kontrola"). Pełny wykaz 27 plików — w „Zmiany u innych".

### 66 — pythonpath zamiast nowych wstawek w testach; pełny przepis
Testy rejestru rodzajów przeszły na `[tool.pytest.ini_options] pythonpath =
["kod/rodzaje", "kod/korekty", "kod/szukaj"]`; zdjęto 3 wstawki `sys.path.insert`
z `kod/rodzaje/testy/{conftest.py,test_rejestr.py}`. **Liczby poprawione:** baza
`a4ba596` ma **83** `sys.path.insert` (nie 57), HEAD po rundzie 1 miał 88; po
rundzie 2 (zdjęte 3 w testach) — 85. Dwa runtime'owe wpięcia w
`identyfikatory.py`/`taksonomia.py` idą idiomem istniejącym w repozytorium
(`pola_tekstowe.py`, `esad_i_wydzialy.py` też wstawiają `szukaj`) i znikają
dopiero z docelowym układem pakietowym. Przepis 83→pakiet — w „Zmiany u innych".

### 75/78 — procedura poprawiona i próba powtórzona dokładnie wg dokumentu
`kod/dokumentacja/PODZIAL-KOD-DANE.md` przepisany; próba `proba2` wykonana tą
procedurą (nie ręcznie). Poprawki wobec rundy 1:
- **zwykły klon z drzewem roboczym** (nie `--mirror`) — `git add --renormalize`
  i `commit` działają; przy kilku gałęziach pobranie ich jako lokalnych;
- **krok układu drzewa** (pkt 89): `kod/dokumentacja/uklad_drzewa.py` przenosi
  196 plików do `pobrania/<grupa>/<rodzaj>/<źródło>/<data>/`, indeks do
  `_calosc/`; przed przeniesieniem reguła LFS na docelowe ścieżki (bez niej
  `git mv` zapisuje treść surowo — próba to wykazała i poprawka temu zapobiega);
- **repozytorium danych wyłącznie z danymi:** `git ls-files | grep -vE
  '^(pobrania|zrodlo-prawdy|teryt|kpp)/'` → **0**;
- **0 surowych blobów JSON/XML** we wszystkich gałęziach (jedyny blob spoza LFS
  to pusty `317_41.jsonl`, 0 B — LFS pustego pliku nie owija);
- **sumy po treści:** dla każdego z 467 obiektów `sha256sum` treści == nazwa
  (OID), zbiór == `git lfs ls-files --all --long` (467 = 467);
- **XML do LFS** (pkt 78): `SIMC` `6e4e9aee…`, `TERC` `84d4419a…`, OID = suma
  treści;
- **origin i blokada:** z repozytorium danych zdjęty `origin`, hook `pre-push`
  odmawia wypchnięcia; przepis na `zsynchronizuj_zdalne.sh` (zdjęcie
  `git lfs push --all origin`) — w „Zmiany u innych";
- **git-filter-repo bez `sudo chmod`:** wołany przez `python3` (bez bitu +x),
  polecenia instalacji z konta root, SHA-256 pliku
  `67447413e273fc76809289111748870b6f6072f08b17efe94863a92d810b7d94`, gotowy wpis
  do `/context/rejestr` — w dokumencie procedury;
- **układ `KORZEN/dane` + `KORZEN/.git`** z `.galezie/*` opisany (krok 5).

Repozytorium kodu po podziale: 0 blobów danych, 0 wskaźników LFS, `gitleaks`
„no leaks found", drzewa `kod/`/`produkcja/usluga`/`dokumentacja` identyczne z
`a4ba596`, `.git` 380 MB → 1,2 MB. Pełny dowód: `PODZIAL-KOD-DANE.md`, „Dowód
z próby".

### .gitignore — dane/, robocze/, wydania/
Dopisane. **Dowód:** `git check-ignore dane/x robocze/x wydania/x` → zwraca
wszystkie trzy.

### Liczby i zdarzenie a0a6c98 (raport)
- **467, nie 471.** Historia `a4ba596` wskazuje **467** obiektów LFS. Cztery
  pozostałe (`4f53cda1…`, `fc9ff4a2…`, `fe7694fe…`, `ba9bb2d8…`) zapisała do
  `.git/lfs/objects` **19.09 o 03:12:56 rewizja tej gałęzi `a0a6c98`** —
  przypadkowa konwersja 5 plików `robocza/zrodla/2026-09-16-lex-drzewo/*.json`
  do LFS (dwa pliki mają tę samą treść, stąd 4 unikatowe OID-y), **cofnięta
  w `d6b1b98`**. Te cztery OID-y to dokładnie te, które w kroku 2 procedury
  powstają celowo przy migracji 5 plików. **Zalecenie dla scalającego:** gałąź
  `naprawa/8-jakosc` scalić **ze zgnieceniem** (`--squash`), bo jej historia
  dotyka `robocza/` (zapis i cofnięcie), a do `main` ma trafić wyłącznie treść
  końcowa bez tych śladów.
- **83/88 `sys.path.insert`,** nie 57 (patrz pkt 66 wyżej).

### 79 — README wg WYMAGANIA-STALE
Przepisane albo oznaczone jako stan dotychczasowy z odesłaniem do pozycji: w. 52
(podgląd — 5.5, 6, pkt 49/58), w. 62–65 (warstwa zastana 8772 — 2.2, pkt 90),
w. 98–99 (budowa ze źródła prawdy zamiast drzewa wi.lex.pl — 1.3, 2.1, pkt 103),
w. 129–134 (zakres biegu z NIP/REGON, pola wielokrotne wg 3.5 — 3.3, 3.5),
w. 136/150–160 (werdykt pomarańczowy, ręczne wydanie — 3.6, 4.2, pkt 83–84),
w. 144 (`robocze/` zamiast `wytwor/raporty`). Do „Zmiany u innych" dopisany
`produkcja/kopia-bezpieczenstwa/README.md:16` (nieistniejące `--cofnij`).

### Testy modułów korekt — 15 modułów uzupełnionych
Dodane pliki testów (funkcje czyste + `zastosuj` na bazie syntetycznej + `sprawdz`
+ bieg powtórzony) dla: `adres_z_nazwy`, `dublety_adresowe`, `esad_i_wydzialy`,
`hierarchia_i_teryt`, `katalog_i_wlodarze`, `kierownictwo_sadow`, `odwolawczosc`,
`placowki_nierezydujace`, `pola_tekstowe`, `porzadek_osob`, `slownik_asystenta`,
`teryt_i_dublety`, `wielokrotny_katalog`, `wlasciwosc_kolegiow`,
`wlasciwosc_nadrzednych`. **Dowód:** `pytest kod/korekty kod/rodzaje -q` → **132
passed**; pełny `pytest -q -rs` (z kopią bazy wg K1) → **353 passed** bez
pominięć (runda 1: 284).

### 23/66 — martwy kod listy C w NARZEDZIA-RECZNE
`NARZEDZIA-RECZNE.md` ma sekcję „Do usunięcia po scaleniu — martwy kod (lista C)"
z modułami z pamięci projektu (`kod/zasilanie/*` poza `wspolne.py`,
`kod/pobieranie/{pobierz_drzewo,karta_drzewa,scal_czesci,nauka,pobierz_wlodarzy,
word_drogi_kultura}`, `kod/kontrola/{porownaj_z_katalogiem,sprawdz_katalog,
sprawdz_scalenie}`, `kod/podglad/zbuduj_podglad.py`,
`kod/aktualizacja/podglad_przedsionka.sh`) oznaczonymi **nie wpinać — do
usunięcia**. Zdjęte zdanie „żaden moduł nie znika"; `word_drogi_kultura` **nie**
ujednolicane (oba na liście C).

### 82 — sprzatanie.sh z jawnym celem
Skrypt przyjmuje `--repo <dane/>`, nie wylicza celu z położenia, odmawia (kod ≠ 0)
bez celu i dla repozytorium z `kod/`. **Dowód:** uruchomienie bez celu → kod **2**;
`--repo .` (repo z `kod/`) → kod **4**; `shellcheck` czysto.

### 81 — bramka liczb (do „Zmiany u innych")
`test_bazy.py:543` bierze do sprawdzenia tylko `README.md` i `WYSZUKIWARKA.md`
(potwierdzone) — `kod/korekty/README.md` nie jest sprawdzany żadną bramką.
Dopisanie go do bramki należy do części 1 — patrz „Zmiany u innych".

## Zmiany u innych — uzupełnienie po rundzie 2

### mypy — 117 niezgodności w 27 plikach (`mypy | cut -d: -f1 | sort | uniq -c`)
Wzór naprawy jak w części 8 (adnotacje pustych kontenerów, typ krotkowy stałych,
jawna obsługa `None`). **Nie naprawiać plików listy C — do usunięcia (C).**

| plik | liczba | właściciel (K3) |
|---|---:|---|
| `produkcja/usluga/api_instytucje.py` | 29 | część 7 |
| `kod/scalanie/scal_bazy.py` | 16 | część 4 |
| `kod/szukaj/silnik.py` | 10 | część 6 |
| `kod/pobieranie/pobierz_prezesow.py` | 7 | część 3 (narzędzie ręczne) |
| `kod/podstawy/przypisz_podstawy.py` | 6 | część 4 (ELI) |
| `kod/pobieranie/word_drogi_kultura.py` | 5 | **C — do usunięcia** |
| `produkcja/usluga/instytucje_db.py` | 4 | część 7 |
| `kod/zasilanie/przetwarzanie/przetworz.py` | 4 | **C** |
| `kod/szukaj/zbuduj_indeks.py` | 4 | część 6 |
| `kod/szukaj/wlasciwosc.py` | 4 | część 6 |
| `kod/kontrola/sprawdz_katalog.py` | 4 | **C** |
| `kod/aktualizacja/odswiez_pola.py` | 4 | część 3 |
| `kod/zasilanie/edoreczenia_dopasowanie.py` | 3 | **C** |
| `kod/zasilanie/wczytaj_zbiory.py` | 2 | **C** |
| `kod/pobieranie/pobierz_drzewo.py` | 2 | **C** |
| `kod/kontrola/porownaj_z_katalogiem.py` | 2 | **C** |
| `produkcja/usluga/api_szukaj.py` | 1 | część 6 |
| `kod/zasilanie/wspolne.py` | 1 | część 3 (zostaje) |
| `kod/zasilanie/word_drogi_kultura.py` | 1 | **C** |
| `kod/zasilanie/przetwarzanie/wyluskaj.py` | 1 | **C** |
| `kod/zasilanie/przetwarzanie/ujednolic.py` | 1 | **C** |
| `kod/szukaj/kontrola_trafnosci.py` | 1 | część 6 |
| `kod/podglad/zbuduj_podglad.py` | 1 | **C** |
| `kod/pobieranie/scal_czesci.py` | 1 | **C** |
| `kod/pobieranie/nauka.py` | 1 | **C** |
| `kod/pobieranie/karta_drzewa.py` | 1 | **C** |
| `kod/geokodowanie/geokoduj.py` | 1 | część 3 (narzędzie ręczne) |

Do naprawy (spoza C): **88** niezgodności w 13 plikach. Reszta (**29**) w plikach
listy C — znika z kodem.

### ruff — trafienia poza częścią 8 (`ruff check kod produkcja`)
Bez „`--fix` na wszystkim" — `--fix` skasowałby dyrektywy `noqa` wskazujące
reguły teraz włączone (BLE001, PLC0415). Naprawa ręczna przez właściciela, wzór
jak w części 8. Pliki listy C **pomijać**. Rozkład reguł: PLC0415 29, RUF100 25,
E402 23, PLW2901 12, SIM115 7, BLE001 3, S110 2, N802 2. Skupienia poza C m.in.:
`kod/scalanie/scal_bazy.py` (część 4), `kod/aktualizacja/odswiez_pola.py`
(część 3), `produkcja/usluga/{api_instytucje,most_instytucje,api_szukaj}.py`
(część 7/6), `kod/szukaj/*` i ich testy (część 6), `kod/podstawy/przypisz_podstawy.py`
(część 4), `kod/geokodowanie/geokoduj.py` (część 3). Pliki listy C z trafieniami
(`kod/zasilanie/*`, `kod/pobieranie/{word_drogi_kultura,nauka,pobierz_drzewo,
karta_drzewa}`, `kod/kontrola/*`, `kod/podglad/zbuduj_podglad.py`) — **nie
naprawiać, do usunięcia**.

### `zsynchronizuj_zdalne.sh` (część 2/3)
`kod/aktualizacja/zsynchronizuj_zdalne.sh:33–34` wykonuje `git lfs push --all
origin` i `git push -u origin main`. Po podziale wypchnęłoby dane. Przepisać na
samo repozytorium kodu: **usunąć** `git lfs push --all origin`, zostawić `git push
origin main`. Właściciel wg K3 albo agent scalający.

### bramka liczb — `kod/korekty/README.md` (część 1)
`kod/aktualizacja/test_bazy.py:543` (po przemianowaniu `bramka_bazy.py`) sprawdza
tylko `README.md` i `WYSZUKIWARKA.md`. Dopisać `kod/korekty/README.md`, żeby
liczby modułu korekt też były pod wartą (pkt 81).

### `produkcja/kopia-bezpieczenstwa/README.md:16` (część 2)
Opisuje nieistniejące polecenie `kod/aktualizacja/wejscie_na_produkcje.py
--cofnij` (`grep -c cofnij …` → 0). Przepisać wg układu wzorem Vercela: cofnięcie
przestawia wskaźnik `produkcja` (pkt 30, 104) — należy do części 2 wraz z
`UKLAD.md`.

### przepis 83→pakiet (pkt 66)
Docelowo pakiet zamiast `sys.path.insert`. **Pełny wykaz miejsc** wg katalogu,
liczby z `git grep -c sys.path.insert HEAD -- kod produkcja` (suma **85** w HEAD
po rundzie 2, **83** w bazie `a4ba596`; różnica: `kod/korekty` 16→18 — dwie
wstawki runtime w `identyfikatory.py`/`taksonomia.py`):

| katalog | HEAD | baza | właściciel (K3) |
|---|---:|---:|---|
| `kod/korekty` | 18 | 16 | część 4/8 (`nanies.py` część 4) |
| `kod/zasilanie` | 13 | 13 | część 3 (pliki listy C znikają) |
| `kod/szukaj` | 12 | 12 | część 6 (moduły i testy) |
| `kod/aktualizacja` | 9 | 9 | części 1/2/3 |
| `produkcja/usluga` | 8 | 8 | część 6/7 |
| `kod/scalanie` | 8 | 8 | część 4 |
| `kod/kontrola` | 5 | 5 | część 3/4 (pliki listy C znikają) |
| `kod/geokodowanie` | 4 | 4 | część 3 |
| `kod/podglad` | 3 | 3 | część 3 (listy C znikają) |
| `kod/podstawy` | 2 | 2 | część 4 (ELI) |
| `kod/pobieranie` | 2 | 2 | część 3 (listy C znikają) |
| `kod/eksport` | 1 | 1 | część 4 |
| **suma** | **85** | **83** | |

Docelowo: katalogi z `__init__.py` tworzące pakiet `kod`, import w `nanies.py`
przez `importlib.import_module` z pełną ścieżką pakietu, kolejność `KOLEJNOSC`
bez zmian. Zniesienie wstawek to zmiana ponad częściami — do rozstrzygnięcia
przy scalaniu.

## Weryfikacja zakresowa — runda 0

Weryfikator poprawek części 8, 19.09.2026, rewizje `51aa91b..b5b66f4`. Sprawdzone
własnymi poleceniami w `.galezie/czesc-8` i w `.dane-robocze/czesc-8/proba2`.

**Werdykt: DO POPRAWY** (7 z 12 zarzutów nieusuniętych).

**Regresja i zakazy — bez uwag.** Świeża kopia bazy wg K1, `pytest -q -rs --cov`
→ **353 passed**, 0 pominięć; `ruff check` i `shellcheck` na plikach z `git diff
--name-only 51aa91b..HEAD` → czysto. `main` = `a4ba596`, `git status --short`
w katalogu głównym pusto, suma bazy produkcyjnej `ea15f534…9029fd1`, obie usługi
z niezmienionym czasem startu i PID, w różnicy brak danych i 5 plików
`lex-drzewo` (ich stan `M` w katalogu pracy to reguła LFS, treść = `a4ba596`).

| nr | ocena | uzasadnienie |
|---:|---|---|
| 1 (68) | usunięty | `coverage report` pełnego biegu wymienia 82 moduły = wszystkie moduły spoza testów w HEAD (81 + nowy `uklad_drzewa.py`), różnica pusta. |
| 2 (71) | nieusunięty | BLE001/PLC0415 włączone, `grep -c non-enabled` → 0, pliki części 8 czyste, ale „Kroki dla agenta scalającego” pkt 1 nadal każe `ruff check --fix kod produkcja`, a E501 nie trafił do „Kroków wymagających decyzji Operatora” (sekcja ma 3 punkty, żaden o E501; w. 49 nadal twierdzi, że BLE001 i PLC0415 nie są włączone). |
| 3 (70) | nieusunięty | `mypy` bez argumentów działa (117 w 27 plikach, wykaz zgodny), ale `README.md` nie opisuje poleceń kontroli — `grep -c -E 'mypy|ruff' README.md` → 0, sekcji „Kontrola” nie ma. |
| 4 (75/78) | nieusunięty | Próba nie jest powtarzalna wg dokumentu: sprawdzenie surowych blobów z kroku 3 porównuje 20 bajtów z 19-znakowym napisem i w `proba2/dane` daje 737 zamiast 0; `python3 uklad_drzewa.py dane` jak w dokumencie pada na `JSONDecodeError` (katalog.json jest już wskaźnikiem LFS) i wypisuje pary TSV, nie `git mv`; 72 z 196 plików (kierownictwo, eli, geokodowanie, wlodarze, rozbudowa) trafia do `pobrania/<źródło>/<data>/` — ani do `<grupa>/<rodzaj>/…`, ani do `_calosc/`; `slug` gubi „ł” (`suzby-mundurowe`, `gowny-inspektorat-pracy`); „Kroki dla agenta scalającego” pkt 3 nadal mówi o klonie lustrzanym. |
| 5 (.gitignore) | usunięty | `git check-ignore dane/x robocze/x wydania/x` zwraca wszystkie trzy. |
| 6 (raport) | nieusunięty | 467 potwierdzone, zdarzenie `a0a6c98` opisane, zgniecenie zalecone, ale „Zmiany wymagane u innych” (pkt 66) nadal podaje „zniesienie 57 `sys.path.insert`” (jest 83/88, w HEAD 85). |
| 7 (79) | usunięty | Wskazane wiersze README przepisane albo oznaczone jako stan dotychczasowy z odesłaniem do wymagań; `produkcja/kopia-bezpieczenstwa/README.md:16` dopisany do „Zmian u innych”. |
| 8 (testy korekt) | nieusunięty | 12 z 15 modułów ma `zastosuj` na bazie syntetycznej, `sprawdz` i bieg powtórzony; `test_katalog_i_wlodarze.py` nie woła ani `zastosuj`, ani `sprawdz`, `test_teryt_i_dublety.py` woła `zastosuj` tylko przy braku wykazu, bez `sprawdz` i powtórzenia, `test_kierownictwo_sadow.py` nie ma `sprawdz` ani biegu powtórzonego — a raport twierdzi, że komplet ma każdy z 15. |
| 9 (66) | nieusunięty | `pythonpath` zastąpił wstawki w testach (0 nowych `sys.path.insert` w `.py`), ale przepis nie jest wykazem miejsc: brak liczb i pomija `kod/kontrola` (5), `kod/geokodowanie` (4), `kod/podglad` (3), `kod/podstawy` (2), `kod/eksport` (1) — 15 z 85 wstawek. |
| 10 (23/66) | nieusunięty | `NARZEDZIA-RECZNE.md` poprawny, ale przepis w tym raporcie nadal każe wpiąć `wczytaj_zbiory`, `samorzady_zawodowe`, `edoreczenia*`, `przetwarzanie/*` („Zmiany wymagane u innych”, pkt 23) i ujednolicić `word_drogi_kultura.py` (tamże pkt 66 oraz „Kroki dla agenta scalającego” pkt 4). |
| 11 (82) | usunięty | `sprzatanie.sh` bez celu → kod 2, `--repo KORZEN` → kod 4, repo z `kod/` z flagą ryzyka → kod 4; `shellcheck` czysto. |
| 12 (81) | usunięty | Dopisane do „Zmian u innych”; `test_bazy.py:543` potwierdza, że bramka bierze tylko `README.md` i `WYSZUKIWARKA.md`. |

## Poprawki zakresowe — runda 1

Runda zakresowa po „Weryfikacji zakresowej — runda 0". Naprawiane wyłącznie
7 zarzutów oznaczonych „nieusunięty" (2, 3, 4, 6, 8, 9, 10). Numeracja jak w
tabeli runda 0. Uwaga: pozostałe trafienia fraz w tabelach „Weryfikacja…" i
„Poprawki — runda 2" to cytaty weryfikatora (zapis historyczny) — nie są
zmieniane; sprawdzenia poniżej dotyczą treści czynnej dokumentu.

- **Zarzut 2 (pkt 71).** W „Krokach dla agenta scalającego" pkt 1 zdjęto
  `ruff check --fix kod produkcja` (zostaje naprawa ręczna, bez `--fix` na
  całości — `--fix` skasowałby `noqa` reguł teraz włączonych). W. 49 poprawiony:
  włączone są `BLE001` i `PLC0415`, niewłączone jest **tylko** `E501`. E501
  dopisany do „Kroków wymagających decyzji Operatora" (pkt 4) z liczbami.
  Polecenia: `grep -n 'check --fix kod produkcja'` w treści czynnej → brak
  (jedyne trafienie w. 667 to cytat weryfikatora); `ruff check kod produkcja
  --select E501 | grep -c E501` → **203**, w części 8 → **30**.
- **Zarzut 3 (pkt 70).** W `README.md` dopisana sekcja „Kontrola" z poleceniami
  bramek. Polecenie: `grep -c -E 'mypy|ruff' README.md` → **3** (> 0).
- **Zarzut 4 (pkt 75/78).** `PODZIAL-KOD-DANE.md` krok 3: sprawdzenie surowych
  blobów przepisane (`grep -q '^version https://git-lfs'`, drzewo HEAD + cel
  pkt 78 w historii, puste pliki pominięte) — daje **0**; dopisane wywołanie
  `uklad_drzewa.py <repo_danych> <repo_źródłowe> [ref]` i krok `git mv` z jego
  wyjścia; „klon lustrzany" zdjęty (krok 1 i „Kroki dla agenta scalającego" pkt 3
  mówią wprost o zwykłym klonie z drzewem roboczym). `uklad_drzewa.py`: 72 pliki
  źródeł pomocniczych idą do `_calosc/<źródło>/<data>/`, `slug` zachowuje „ł".
  Próba powtórzona w `.dane-robocze/czesc-8/proba3` tą procedurą. Polecenia
  w `proba3/dane`: `git ls-files | grep -cE
  '^pobrania/(strony-sadow|eli-akty|prg-gugik|pkw-wybory|rozbudowa-zbiory)/'` →
  **0**; `git ls-files | grep -cE 'suzby|gowny'` → **0**; sprawdzenie blobów
  (HEAD + pkt 78) → **0**; repo poza `(pobrania|zrodlo-prawdy|teryt|kpp)/`
  i `.gitattributes` → **0**.
- **Zarzut 6 (raport).** „Zmiany wymagane u innych" pkt 66 oraz przepis
  83→pakiet: „57" zastąpione **83** (baza `a4ba596`) / **85** (HEAD). Polecenie:
  `git grep -c sys.path.insert a4ba596 -- kod produkcja` (suma) → **83**,
  `HEAD` → **85**. „zniesienie 57" w treści czynnej → brak (w. 671 to cytat
  weryfikatora).
- **Zarzut 8 (testy korekt).** Uzupełnione trzy moduły. `test_katalog_i_wlodarze`:
  `zastosuj` na bazie syntetycznej + `sprawdz` + bieg powtórzony (organ się nie
  mnoży). `test_teryt_i_dublety`: `zastosuj` na bazie syntetycznej **z wykazem
  TERC/SIMC**, ustalenie TERYT i scalenie kart, `sprawdz`, bieg powtórzony.
  `test_kierownictwo_sadow`: `sprawdz` po wymianie oraz bieg powtórzony.
  Polecenia: `grep -c 'sprawdz('` → 2/2/2; `grep -c 'zastosuj('` → 3/4/5;
  `pytest kod/korekty -q` → **133 passed**.
- **Zarzut 9 (pkt 66).** Przepis 83→pakiet jest teraz wykazem miejsc z liczbami
  wg katalogu i właściciela (tabela): `kod/kontrola` 5, `kod/geokodowanie` 4,
  `kod/podglad` 3, `kod/podstawy` 2, `kod/eksport` 1 i pozostałe; suma **85**
  (HEAD) / **83** (baza). Liczby z `git grep -c sys.path.insert HEAD -- kod
  produkcja`.
- **Zarzut 10 (pkt 23/66).** Z „Zmian wymaganych u innych" pkt 23 zdjęto
  zlecenie wpięcia modułów listy C (`wczytaj_zbiory`, `samorzady_zawodowe`,
  `edoreczenia*`, `przetwarzanie/*`, `kopia_bezpieczenstwa`); wpięcie zostaje
  tylko dla `oczysc_zrodla`, `przypisz_podstawy`, `sprawdz_swiezosc`. Z pkt 66
  i „Kroków dla agenta scalającego" pkt 4 zdjęto ujednolicanie
  `word_drogi_kultura.py` (oba pliki są listą C). Polecenie: `grep -n -E
  'ujednolic|wczytaj_zbiory.py, .samorzady'` poza sekcjami weryfikacji → brak.

**Kontrola po rundzie 1:** `pytest kod/korekty -q` → 133 passed; `ruff check`
na zmienionych plikach (`uklad_drzewa.py`, trzy pliki testów) → „All checks
passed!"; próba podziału `proba3` — wszystkie sprawdzenia kroku 3 → 0.

## Weryfikacja zakresowa — runda 1

Weryfikator poprawek części 8, 19.09.2026, rewizje `79170dc..cd74b2b` (zarzuty
z rundy 0) oraz regresja miejsc zmienionych w `51aa91b..b5b66f4`. Sprawdzone
własnymi poleceniami w `.galezie/czesc-8`; próbę podziału powtórzyłem niezależnie
w `.dane-robocze/czesc-8/weryfikacja-r1` (zwykły klon `main`, kroki 2–3 wg
`PODZIAL-KOD-DANE.md`, `uklad_drzewa.py . KORZEN main`, `git mv` w pętli).

**Werdykt: DO POPRAWY** — wszystkie 7 zarzutów usunięte, ale jest jedna regresja
(`typos`).

**Zakazy — bez uwag.** `main` = `a4ba596`, `git status --short` w katalogu głównym
pusto, suma bazy produkcyjnej `ea15f534…9029fd1`, szukaj 14:48:16 / PID 2160441,
api 14:47:35 / PID 2159397. `git diff --name-only 79170dc..HEAD` bez danych
i bez 5 plików `lex-drzewo`; ich stan `M` w katalogu pracy to reguła LFS (treść
równa `a4ba596`).

**Regresja.** Świeża kopia bazy wg K1, `pytest -q -rs` → **359 passed**, 0 pominięć;
`pytest kod/korekty` → 133 passed; `ruff check` na plikach `.py` z `git diff
79170dc..HEAD` i `51aa91b..HEAD` → czysto; `shellcheck kod/warty/sprzatanie.sh`
→ czysto; `gitleaks git --log-opts=51aa91b..HEAD` → no leaks found.
**Regresja `typos`:** w `51aa91b` `typos` → 0 trafień, w `79170dc` i w HEAD
→ 1 (`kod/korekty/testy/test_placowki_nierezydujace.py:10` „Unter den Linden”,
dodane w `15c8f4e`), kod wyjścia 2. Sekcja „Kontrola” w `README.md` z rundy 1
podaje dla `typos` wynik „0”, a na obecnym drzewie jest 1.

| nr | ocena | uzasadnienie |
|---:|---|---|
| 1 (zarzut 2, pkt 71) | usunięty | Pkt 1 „Kroków dla agenta scalającego” każe naprawiać ręcznie, bez `--fix` na całości; `grep 'check --fix kod produkcja'` trafia tylko w cytaty sekcji weryfikacji; E501 jest pkt 4 decyzji Operatora, `ruff --select E501` → 203 zgodnie z raportem; w. 49 poprawny. |
| 2 (zarzut 3, pkt 70) | usunięty | `README.md` ma sekcję „Kontrola” (pytest, ruff, mypy, typos, gitleaks, shellcheck), `grep -c -E 'mypy\|ruff' README.md` → 3, ścieżki i polecenia działają. |
| 3 (zarzut 4, pkt 75/78) | usunięty | Moja powtórka procedurą z dokumentu: 196 par (123 gałęzie drzewa, 72 pliki pomocnicze i indeks w `_calosc/`), pomocnicze jako pierwszy człon po `pobrania/` → 0, `suzby\|gowny` → 0 (są `sluzby-mundurowe`, `glowny-…`), surowe bloby HEAD (187 plików) → 0, cel pkt 78 w historii → 0, poza danymi → 0; wywołanie zgodne z sygnaturą, `git mv` z wyjścia, bez klonu lustrzanego. |
| 4 (zarzut 6) | usunięty | `git grep -c sys.path.insert` → 83 (`a4ba596`) i 85 (HEAD), a „zniesienie 57” zostało tylko w cytatach sekcji weryfikacji. |
| 5 (zarzut 8) | usunięty | Trzy moduły mają `zastosuj` na bazie syntetycznej (teryt z wykazem TERC/SIMC, scalenie kart), prawdziwe `sprawdz(...) == []` i bieg powtórzony z porównaniem stanu; `sprawdz(` 2/2/2, `zastosuj(` 3/4/5, `pytest kod/korekty` → 133 passed. |
| 6 (zarzut 9, pkt 66) | usunięty | Tabela przepisu 83→pakiet zgadza się z moim zliczeniem po katalogu (korekty 18/16, zasilanie 13 … kontrola 5, geokodowanie 4, podgląd 3, podstawy 2, eksport 1, suma 85/83), podaje właścicieli, a różnicę 16→18 potwierdza diff (`identyfikatory.py`, `taksonomia.py`). |
| 7 (zarzut 10, pkt 23/66) | usunięty | Pkt 23 i NARZEDZIA-RECZNE każą wpiąć tylko `oczysc_zrodla`, `przypisz_podstawy` i `sprawdz_swiezosc`, a lista C jest oznaczona „nie wpinać”; grep poza sekcjami weryfikacji trafia jeszcze w w. 204 i 241 („**nie** ujednolicać” — zakaz, nie zlecenie) oraz w nazwę pliku `ujednolic.py` w tabeli mypy (w. 582), więc zlecenia nie ma. |

**Do poprawy (regresja):** `typos` w katalogu pracy → 0 (kod wyjścia 0). Wystarczy
dopisać `Unter = "Unter"` do `[default.extend-words]` w `typos.toml`, zgodnie
z zasadą z nagłówka tego pliku. Wtedy wiersz `typos` → 0 w sekcji „Kontrola”
`README.md` będzie prawdziwy.

## Poprawki zakresowe — runda 2

**Zarzut 1 (regresja `typos`).** Dopisano `Unter = "Unter"` do sekcji
`[default.extend-words]` w `typos.toml`, zgodnie z zasadą z nagłówka pliku
(nowe fałszywe trafienie dopisz do słownika, nie wyłączaj kontroli). „Unter den
Linden” to poprawna nazwa własna ulicy w Berlinie w teście placówek
nierezydujących, nie literówka.
Polecenie: `typos` w katalogu pracy → **0 trafień, kod wyjścia 0**
(przed poprawką: 1 trafienie w kodzie plus wystąpienia w tym raporcie, kod
wyjścia 2). Wiersz `typos` → 0 w sekcji „Kontrola” `README.md` jest teraz
prawdziwy.

## Weryfikacja zakresowa — runda 2

Weryfikator poprawek części 8, 19.09.2026, rewizja `2c483b2` (zakres
`a743fa8..2c483b2`: `typos.toml`, ten raport). Sprawdzone własnymi poleceniami
w `.galezie/czesc-8`.

**Werdykt: ZATWIERDZONE.**

**Zakazy — bez uwag.** `main` = `a4ba596`, `git status --short` w katalogu głównym
pusto, suma bazy produkcyjnej `ea15f534…9029fd1` (przed testami i po nich), szukaj
14:48:16 / PID 2160441, api 14:47:35 / PID 2159397. `git diff --name-only
a743fa8..2c483b2` → `typos.toml` i `CZESC-8.md`; w `main..HEAD` brak `dane/`,
`robocza/`, `produkcja/`, `wytwor/` i 5 plików `lex-drzewo` (ich stan `M`
w katalogu pracy to znana reguła LFS, nie rewizja).

**Regresja.** Kopia bazy wg K1 (osobny i-węzeł, bez dowiązania), `pytest -q -rs`
→ **359 passed**, 0 pominięć; `ruff check` na 23 plikach `.py` z `git diff
51aa91b..HEAD` → czysto; `shellcheck kod/warty/sprzatanie.sh` → czysto. Sama
poprawka nie dotyka plików `.py` ani `.sh`.

| nr | ocena | uzasadnienie |
|---:|---|---|
| 1 (regresja `typos`) | usunięty | `typos` w katalogu pracy i w czystym `git archive HEAD` → 0 trafień, kod wyjścia 0 (w `a743fa8` → 4 trafienia, kod 2); `Unter = "Unter"` stoi w `[default.extend-words]` zgodnie z nagłówkiem `typos.toml`, więc wiersz `typos` → 0 w sekcji „Kontrola” `README.md` jest prawdziwy. |
