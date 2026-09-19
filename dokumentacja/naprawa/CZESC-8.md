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

**Wynik zbiorczy testów:** `pytest -q` w katalogu pracy — **284 passed w 131 s**
(z kopią bazy zdjętą wg K1). Moje moduły: **63 testy** (korekty + rejestr).
`ruff check` na plikach części 8 — czysto. `mypy` na plikach części 8 — czysto
(35 plików). `typos` na całym `kod/produkcja/dokumentacja` — czysto.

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
trafienia). `E501`, `BLE001`, `PLC0415` świadomie **nie** włączone: `E501`
zalałby 200 trafieniami długości wiersza (kod pisany po polsku), a `BLE001`
i `PLC0415` dołożyłyby trafienia bez pokrycia; ich martwe `noqa` zdejmuje
RUF100. W plikach części 8 naprawiono wszystkie trafienia (SIM115, S112,
PLW2901, martwe noqa). **Dowód:** `ruff check kod/korekty kod/rodzaje kod/warty
kod/dokumentacja` → „All checks passed!". Rewizje `6cf2cd4`, `a0a6c98`,
`386cd9f`. Poza częścią 8 zostaje **59 trafień** — patrz przepis.

### 75 — procedura podziału kod/dane i próba — WYKONANE (próba), instalacja narzędzia i wykonanie na main poza częścią 8
Procedura opisana i **przećwiczona w całości na klonie** w
`.dane-robocze/czesc-8/proba/` (nie na głównym repozytorium):
`kod/dokumentacja/PODZIAL-KOD-DANE.md`. Rewizja `7c536db`.

**Dowód z próby (rewizja bazowa `a4ba596`):**
- repo danych: klon + `git lfs fetch --all` → **471 obiektów LFS**, zbiór sum
  identyczny ze źródłem (różnica pusta), `git lfs fsck` OK;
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

### 66 — układ pakietowy zamiast sys.path.insert; dwa word_drogi_kultura — CZĘŚCIOWO (przepis)
Pełny układ pakietowy dotyka 57 wystąpień `sys.path.insert` we wszystkich
częściach i mechanizmu ładowania korekt w `nanies.py` (część 4) — nie da się go
wprowadzić jednostronnie bez złamania importów innych części. W plikach części 8
wpięcie rejestru rodzajów zrobiono zgodnie z istniejącym idiomem (bez dokładania
martwych `noqa`). Ujednolicenie dwóch `word_drogi_kultura.py`
(`kod/pobieranie/` i `kod/zasilanie/`) dotyka plików części 3. Przepis niżej.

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
`kod/dokumentacja/NARZEDZIA-RECZNE.md` — `oczysc_zrodla.py`, `wczytaj_zbiory.py`,
`samorzady_zawodowe.py`, `edoreczenia*.py`, `przetwarzanie/*` (część 3),
`kod/podstawy/przypisz_podstawy.py` z warstwą ELI (część 4),
`sprawdz_swiezosc.py` w bieg (część 1). `kopia_bezpieczenstwa.py` — usuwa
część 2 wraz z `wytwor/` (pkt 104).

**pkt 66 — dwa `word_drogi_kultura.py`:** ujednolicić do jednego modułu (jedno
miejsce definicji), drugie miejsce importuje. Oba pliki należą do części 3
(`kod/pobieranie/`, `kod/zasilanie/`). Docelowy układ pakietowy (zniesienie 57
`sys.path.insert`) do rozstrzygnięcia wspólnie przy scalaniu.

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

1. Po scaleniu ośmiu gałęzi uruchomić `ruff check --fix kod produkcja` (zdejmie
   38 martwych `noqa`), potem ręczne 21 trafień wg wykazu wyżej, aż
   `ruff check kod produkcja` będzie czyste.
2. Dokończyć pkt 70 (mypy) w plikach pozostałych części, aż `mypy kod produkcja`
   będzie czyste.
3. **Podział kod/dane (pkt 75)** wykonać wg `kod/dokumentacja/PODZIAL-KOD-DANE.md`
   — najpierw repo danych z pełną historią i wszystkimi obiektami LFS (klon
   lustrzany, `git lfs fetch --all`, sprawdzenie liczby i sum), potem migracja
   5 plików i XML do LFS w repo danych (pkt 78), dopiero potem `git filter-repo`
   na repo kodu; z `.gitattributes` repo kodu zdjąć martwe reguły LFS `robocza/…`,
   upewnić się, że `.gitignore` wyklucza `dane/`. Żadnego `prune`/`gc --prune`
   przed potwierdzeniem kopii.
4. Wpiąć moduły osierocone wg `NARZEDZIA-RECZNE.md`, ujednolicić
   `word_drogi_kultura.py` (pkt 66).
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
