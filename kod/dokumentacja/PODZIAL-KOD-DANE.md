# Podział kod / dane — procedura i próba (pkt 75)

Cel (Operator 19.09.2026, `WYMAGANIA-STALE.md` 2.3, pkt 75): repozytorium na
GitHubie jest **wyłącznie prywatną kopią kodu**, bez żadnych danych instytucji.
Dane, kopie i punkty cofnięcia zostają na serwerze, w osobnym repozytorium
danych `dane/` z własną historią. Podział wyłącznie środkami gita, wszystko
wewnątrz katalogu projektu.

**Ta procedura była w całości przećwiczona na klonie** w
`/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-8/proba/` — nie na
głównym repozytorium. Wyniki próby są w sekcji „Dowód z próby". Sam podział
głównego repozytorium **wykonuje agent scalający** po scaleniu ośmiu gałęzi;
wypchnięcia na GitHub nie wykonuje część 8.

## Zakazy (KONTRAKTY K2)

- Żadnego przepisywania historii `main`, żadnego `push`, żadnego `git lfs prune`
  ani `gc --prune` **przed** potwierdzeniem, że repozytorium danych ma pełną
  historię i wszystkie obiekty LFS.
- Kolejność obowiązkowa: (1) repozytorium danych przejmuje pełną historię z
  **wszystkimi** obiektami LFS i to jest sprawdzone liczbą i sumami; (2) dopiero
  potem przepisanie historii kodu; (3) `prune`/`gc --prune` dopiero po kroku 1
  i tylko w repozytorium danych, i tylko gdy istnieje kopia obiektów poza
  serwerem.

## Narzędzie: git-filter-repo

Wymagane `git-filter-repo` (pojedynczy skrypt Pythona, bez zależności). Wersja
użyta w próbie: **v2.47.0**.

**Instalacja do `/danaco/programy` wymaga uprawnień administratora** — katalog
jest własnością `root`, a część 8 nie ma prawa zapisu i nie wolno jej użyć
`sudo` (K2). To krok dla Operatora:

```
sudo mkdir -p /danaco/programy/git-filter-repo
sudo curl -sSL -o /danaco/programy/git-filter-repo/git-filter-repo \
  https://raw.githubusercontent.com/newren/git-filter-repo/v2.47.0/git-filter-repo
sudo chmod +x /danaco/programy/git-filter-repo/git-filter-repo
# wpis do /context/rejestr: git-filter-repo, wersja v2.47.0, do przepisania historii
```

Na czas próby skrypt leży w `.dane-robocze/czesc-8/narzedzia/git-filter-repo`.
`git lfs` (3.8.0) i `git` (2.53) są na serwerze; `git lfs` woła się z
`/danaco/programy/narzedzia` na `PATH`.

## Procedura

Oznaczenia: `KORZEN` = główny katalog projektu. Praca w katalogu roboczym poza
gitem kodu, np. `KORZEN/.dane-robocze/czesc-8/proba/`.

### Krok 1 — repozytorium danych z pełną historią i wszystkimi obiektami LFS

Klon musi objąć **wszystkie gałęzie** (na czas orkiestracji także `naprawa/*`),
więc klonuje się lustrzanie, żeby żadna gałąź nie została z historią pierwotną,
a stare obiekty nie zostały przypięte przez zdalne referencje:

```
git clone --mirror file://KORZEN  dane.git      # albo zwykły klon + fetch wszystkich gałęzi lokalnie
cd dane.git
git lfs fetch --all                              # pobiera KOMPLET obiektów LFS
```

Sprawdzenie kompletu (obowiązkowe przed krokiem 2):

```
# liczba obiektów LFS w źródle i w klonie musi być równa
find KORZEN/.git/lfs/objects -type f | wc -l
find dane.git/lfs/objects -type f | wc -l
# zbiory nazw obiektów (nazwa = suma SHA-256 treści) muszą być identyczne
comm -3 <(find KORZEN/.git/lfs/objects -type f -exec basename {} \; | sort) \
        <(find dane.git/lfs/objects -type f -exec basename {} \; | sort)   # pusto = zgoda
git lfs fsck
```

### Krok 2 — pięć plików w gicie jako zwykłe, wbrew regule LFS

`robocza/zrodla/2026-09-16-lex-drzewo/{113gs_59.wykaz.json, 317_41.wykaz.json,
katalog.json, rk_7.wykaz.json, ug_29.wykaz.json}` są w historii zwykłymi blobami,
choć `.gitattributes` obejmuje je regułą LFS (`git lfs fsck` zgłasza
„should have been a pointer"). Wraz z nimi 28 MB surowego XML w historii
(`robocza/zrodla/2026-09-17-teryt/SIMC_…xml`, `TERC_…xml`, pkt 78). W repozytorium
danych sprowadza się je do LFS:

```
git add --renormalize robocza/zrodla/2026-09-16-lex-drzewo/*.json
git commit -m "Normalizacja plików robocza/zrodla do LFS"
git lfs migrate import --everything \
  --include="robocza/zrodla/2026-09-16-lex-drzewo/*.json,robocza/zrodla/**/*.xml"
git lfs fsck        # ma być OK
```

Sprawdzenie braku utraty treści: suma SHA-256 treści pliku **przed** migracją
równa się identyfikatorowi OID wskaźnika LFS **po** migracji (OID to z definicji
SHA-256 treści). Dla XML tak samo, w commitach historii.

### Krok 3 — repozytorium kodu bez danych

Osobny klon, przepisanie historii z usunięciem wszystkich ścieżek danych:

```
git clone file://KORZEN  kod
cd kod
python3 <git-filter-repo> --invert-paths --path robocza --path dane
```

Sprawdzenie:

```
git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(rest)' \
  | awk '$1=="blob" && ($2 ~ /^robocza\// || $2 ~ /^dane\//)' | wc -l   # ma być 0
git lfs ls-files --all | wc -l                                          # ma być 0
gitleaks git . --no-banner                                              # 0 trafień
```

Po przepisaniu z repozytorium kodu należy zdjąć reguły LFS `robocza/…`
z `.gitattributes` (są martwe) oraz upewnić się, że `.gitignore` wyklucza `dane/`.
Numery rewizji kodu się zmieniają — pełna dawna historia zostaje w repozytorium
danych.

### Krok 4 — dopiero teraz sprzątanie (opcjonalne, tylko repo danych)

Gdy krok 1 potwierdzony i istnieje kopia obiektów poza serwerem:
`kod/warty/sprzatanie.sh --rozumiem-ryzyko-kopia-jest` w repozytorium danych.
Nigdy na `main`, nigdy przed potwierdzeniem kopii (pkt 82).

## Dowód z próby (2026-09-19, na klonie)

Próba wykonana w `.dane-robocze/czesc-8/proba/` na rewizji `a4ba596`.

- **Obiekty LFS**: źródło 471, klon danych 471; zbiory nazw (sum SHA-256)
  identyczne, różnica pusta. `git lfs fsck` OK.
- **Pięć plików**: przed migracją zwykłe bloby (`fsck`: „should have been a
  pointer"); po `add --renormalize` + `migrate import` są wskaźnikami LFS, a ich
  OID równa się sumie SHA-256 treści sprzed migracji (np. `katalog.json`
  `fc9ff4a2…`, `rk_7.wykaz.json` `fe7694fe…`). `git lfs fsck` OK.
- **XML (pkt 78)**: `SIMC` 28 588 307 B → OID `6e4e9aee…`, `TERC` 960 750 B →
  OID `84d4419a…`; oba obiekty obecne w `.git/lfs/objects`, OID = suma treści
  sprzed migracji. Uwaga: w klonie z referencjami `refs/remotes/origin/*`
  migracja obejmuje tylko gałęzie lokalne — stąd w kroku 1 klon **lustrzany**
  albo pobranie wszystkich gałęzi jako lokalnych.
- **Repozytorium kodu**: po `git filter-repo --invert-paths --path robocza
  --path dane` — 0 blobów danych w całej historii, 0 wskaźników LFS,
  `gitleaks` 143 commity, 0 trafień. `.git` z 377 MB (pełne) do 1,4 MB.
- **Kod nietknięty**: drzewa `kod/`, `produkcja/usluga`, `dokumentacja`,
  `pyproject.toml` mają po podziale identyczne skróty jak w `origin/main`.

## Stan i kroki dla Operatora

- Repozytorium `DanacoGroup/DanacoLexInstytucje` założyć jako **prywatne**
  (klucz SSH i token w `/etc/danaco/github.env` działają, pkt 75).
- Zainstalować `git-filter-repo` do `/danaco/programy` (krok wymagający root),
  wpis do `/context/rejestr`.
- Wypchnięcie kodu na GitHub wykonuje agent scalający po podziale, nie część 8.
