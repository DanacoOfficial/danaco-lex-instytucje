# Podział kod / dane — procedura i próba (pkt 75, 78)

> **Uwaga po przeprowadzce katalogów (10.2026):** na danaco-server katalogu programów nie ma (programy Danaco są w `/danaco-nexus/danaco-programs` na danaco-nexus);
> programy narzędziowe (git-filter-repo, git-lfs, gitleaks) nie są instalowane na danaco-server —
> uruchamia się je na danaco-nexus (`ssh danaco-nexus …` albo MCP `danaco-programy`). Polecenia
> niżej są zapisem procedury z 09.2026, nie instrukcją do powtórzenia na tym serwerze.

Cel (Operator 19.09.2026, `WYMAGANIA-STALE.md` 2.3, `[[kod-i-dane-osobno]]`,
pkt 75): repozytorium na GitHubie jest **wyłącznie prywatną kopią kodu**, bez
żadnych danych instytucji. Dane, kopie i punkty cofnięcia zostają na serwerze,
w osobnym **repozytorium danych** `dane/` z własną historią, bez zdalnego, z
blokadą wypchnięcia. Podział wyłącznie środkami gita, wszystko wewnątrz katalogu
projektu.

**Procedura przećwiczona w całości na klonie** w
`/danaco-server/danaco-projects/danaco-lex-instytucje/.dane-robocze/czesc-8/proba2/` — nie na
głównym repozytorium. Wyniki w sekcji „Dowód z próby". Sam podział głównego
repozytorium (`main` po scaleniu ośmiu gałęzi) wykonuje **agent scalający**;
wypchnięcia na GitHub nie wykonuje część 8.

## Stan procedury na 21.09.2026 — przeczytaj przed użyciem

Procedurę spisano przed sprzątaniem z 19–21.09.2026 i **część jej konkretów już
nie istnieje**; kroki trzeba przed użyciem przeliczyć na stan bieżący:

- katalog próby `.dane-robocze/czesc-8/proba2/` — zniesiony; próbę trzeba
  odtworzyć w katalogu tymczasowym sesji;
- `robocza/zrodla/**` (w tym drzewo `…-lex-drzewo`) — zniesione razem z porzuconym
  źródłem komercyjnym; kroki normalizacji do LFS dotyczą ścieżek, których nie ma;
- reguły Git LFS zdjęte z obu `.gitattributes` (21.09.2026) — w drzewie roboczym
  nie ma dziś ani jednego wskaźnika LFS, choć **dawne rewizje wciąż się do nich
  odwołują** i dlatego `.git/lfs` waży 364 MB w kodzie i 394 MB w danych;
- układ wydań zmieniony (`przedsionek/` → `produkcja/` → `wydania/`); wszystkie
  trzy katalogi są poza gitem kodu, tak samo jak przedtem.

Kształt samego podziału (filter-repo, kolejność, zakazy) pozostaje w mocy.

## Zakazy

- Żadnego przepisywania historii `main`, żadnego `push`, żadnego `git lfs prune`
  ani `gc --prune` **przed** potwierdzeniem, że repozytorium danych ma pełną
  historię i wszystkie obiekty LFS.
- Kolejność obowiązkowa: (1) repozytorium danych przejmuje pełną historię danych
  z **wszystkimi** obiektami LFS i to jest sprawdzone liczbą i sumami; (2) dopiero
  potem przepisanie historii kodu; (3) `prune`/`gc --prune` dopiero po kroku 1
  i tylko w repozytorium danych, i tylko gdy istnieje kopia obiektów poza
  serwerem (`sprzatanie.sh --repo dane/ --rozumiem-ryzyko-kopia-jest`, pkt 82).

## Narzędzie: git-filter-repo

Wymagane `git-filter-repo` — **pojedynczy skrypt Pythona bez zależności**.
Wersja w próbie: v2.47.0. SHA-256 pobranego pliku:
`67447413e273fc76809289111748870b6f6072f08b17efe94863a92d810b7d94`.

**Instalacja do `/danaco-nexus/danaco-programs` — dla Operatora, z konta root.** Katalog jest
własnością `root`. Konto `danaco-root` ma wprawdzie `sudo NOPASSWD`, ale polityka
serwera **celowo blokuje** m.in. `chmod`, `chown`, `cp`, `mv`, `install`
(`[[sudo-polityka-serwera]]`) — dlatego instalacji **nie da się** wykonać spod
`sudo` z tego konta i **nie używa się `sudo chmod`**. Skrypt jest wywoływany
przez `python3`, więc **bit wykonywalny nie jest potrzebny** (żaden `chmod`).
Polecenia do wykonania z **konta root** (prawdziwy root, nie `sudo` danaco-root):

```
install -d -o danaco-root -g danaco-users -m 2775 /danaco-nexus/danaco-programs/git-filter-repo
curl -fsSL -o /danaco-nexus/danaco-programs/git-filter-repo/git-filter-repo \
  https://raw.githubusercontent.com/newren/git-filter-repo/v2.47.0/git-filter-repo
sha256sum /danaco-nexus/danaco-programs/git-filter-repo/git-filter-repo
#  ma dać: 67447413e273fc76809289111748870b6f6072f08b17efe94863a92d810b7d94
```

Wywołanie (bez bitu +x): `python3 /danaco-nexus/danaco-programs/git-filter-repo/git-filter-repo …`.

Wpis do `/context/rejestr` (np. `analiza-kodu.yaml` albo osobny plik):

```yaml
git-filter-repo:
  polecenie: "python3 /danaco-nexus/danaco-programs/git-filter-repo/git-filter-repo"
  wersja: "v2.47.0"
  sha256: "67447413e273fc76809289111748870b6f6072f08b17efe94863a92d810b7d94"
  do_czego: "przepisanie historii repozytorium — podział kod/dane (pkt 75)"
  uwaga: "skrypt Pythona bez zależności; wołać przez python3, bez bitu +x"
```

Na czas próby skrypt leży w `.dane-robocze/czesc-8/narzedzia/git-filter-repo`.
`git lfs` (3.8.0) i `git` (2.53) są na serwerze; `git lfs` woła się z
`/danaco-nexus/danaco-programs/narzedzia` na `PATH`.

## Procedura

Oznaczenia: `KORZEN` = główny katalog projektu. Praca w katalogu roboczym poza
gitem kodu, np. `KORZEN/.dane-robocze/czesc-8/proba2/`.

### Krok 1 — repozytorium danych: pełna historia, wszystkie obiekty LFS

Klon musi mieć **drzewo robocze** (krok 2 wykona w nim `git add --renormalize`
i `git commit`), więc **nie** `--mirror` — klon lustrzany jest gołym
repozytorium i te polecenia padają z „fatal: this operation must be run in a
work tree". Klonuje się zwykłym `git clone`; przy scalaniu, gdy w grę wchodzi
kilka gałęzi, pobiera się je **jako lokalne** (`git fetch origin
'+refs/heads/*:refs/heads/*'`), żeby migracja i `filter-repo` objęły całą
historię, nie tylko `main`.

```
git clone --branch main --single-branch file://KORZEN  dane   # zwykły klon z drzewem roboczym
cd dane
git lfs fetch --all                                            # KOMPLET obiektów LFS
```

Sprawdzenie kompletu (obowiązkowe przed krokiem 2):

```
# liczba obiektów LFS
find .git/lfs/objects -type f | wc -l                         # main: 467

# treść każdego obiektu zgodna z jego nazwą (OID = SHA-256 treści)
for f in $(find .git/lfs/objects -type f); do
  [ "$(basename "$f")" = "$(sha256sum "$f" | cut -d' ' -f1)" ] || echo "ROZJAZD $f"
done                                                          # brak wypisu = zgoda

# zbiór OID na dysku == zbiór OID wskazywanych w całej historii
comm -3 <(find .git/lfs/objects -type f -exec basename {} \; | sort -u) \
        <(git lfs ls-files --all --long | awk '{print $1}' | sed 's/^sha256://' | sort -u)
git lfs fsck
```

### Krok 2 — pięć plików JSON i XML historii do LFS (pkt 78)

`robocza/zrodla/2026-09-16-lex-drzewo/{113gs_59.wykaz.json, 317_41.wykaz.json,
katalog.json, rk_7.wykaz.json, ug_29.wykaz.json}` są w gicie zwykłymi blobami,
choć `.gitattributes` obejmuje je regułą LFS. Wraz z nimi 28 MB surowego XML
w historii (`SIMC_…xml` 28 588 307 B, `TERC_…xml` 960 750 B, pkt 78).

```
git add --renormalize robocza/zrodla/2026-09-16-lex-drzewo/*.json
git commit -m "Normalizacja plików robocza/zrodla do LFS"
git lfs migrate import --everything \
  --include="robocza/zrodla/2026-09-16-lex-drzewo/*.json,robocza/zrodla/**/*.xml"
git lfs fsck
```

Brak utraty treści: SHA-256 treści pliku **przed** migracją równa się OID
wskaźnika LFS **po** migracji (OID to z definicji SHA-256 treści) — sprawdzane
dla 5 plików JSON i obu XML.

### Krok 3 — repozytorium danych zawiera wyłącznie dane, w układzie drzewa (pkt 89)

Najpierw usunięcie kodu z historii danych (zostają wyłącznie ścieżki danych,
z pełnymi obiektami LFS), potem ułożenie pobrań w drzewo do klikania.

```
python3 <git-filter-repo> --path robocza --path dane          # zostają tylko dane
```

**Reguły LFS na docelowe ścieżki — przed przeniesieniem.** `.gitattributes`
źródła obejmuje LFS tylko `robocza/zrodla/**`; przeniesienie poza tę ścieżkę
zdjęłoby filtr i `git mv` zapisałby treść **surowo** (próba to potwierdziła).
Dlatego najpierw reguła na wszystkie dane, potem dopiero przenoszenie:

```
cat > .gitattributes <<'GA'
**/*.jsonl filter=lfs diff=lfs merge=lfs -text
**/*.json  filter=lfs diff=lfs merge=lfs -text
**/*.xml   filter=lfs diff=lfs merge=lfs -text
**/*.csv   filter=lfs diff=lfs merge=lfs -text
**/*.tsv   filter=lfs diff=lfs merge=lfs -text
**/*.pdf   filter=lfs diff=lfs merge=lfs -text
**/*.zip   filter=lfs diff=lfs merge=lfs -text
GA
git add .gitattributes && git commit -m "Reguły LFS repozytorium danych"
```

Układ drzewa (pkt 89, `WYMAGANIA-STALE.md` rozdz. 7): pobrania z płaskiego
`robocza/zrodla/<data>-<źródło>/` do
`dane/pobrania/<grupa>/[<podgrupa>/]<rodzaj>/<źródło>/<data>/`. Rodzaj i grupę
bierze się z `katalog.json` (tree → grupa, rodzaj). Plik ogólnokrajowy albo
indeks, którego nie da się przypisać do gałęzi, idzie do
`dane/pobrania/_calosc/<źródło>/<data>/` (oryginał nietknięty). Rejestr TERYT
i Katalog Podmiotów Publicznych mają własne katalogi `dane/teryt/`, `dane/kpp/`
(dziś oba wykluczone z gita — wchodzą przy pierwszym pobraniu, pkt 29, 103).
Nazwy katalogów bez polskich znaków i spacji.

Migracja do układu drzewa (wykonana 19.09.2026; skrypt zdjęty) brała mapę tree→(grupa, rodzaj) z **zwykłego** blobu
`katalog.json` w repozytorium **źródłowym** (`KORZEN`, ref sprzed migracji LFS —
tu `main`; w repozytorium danych po kroku 2 `katalog.json` jest już wskaźnikiem
LFS i `json.loads` padłby na `JSONDecodeError`). Sygnatura zgodna z kodem:
**wypisuje pary** `<źródło>\t<cel>` (TSV) — `git mv` wykonuje pętla:

```
cd dane
while IFS="$(printf '\t')" read -r src dst; do
  mkdir -p "$(dirname "$dst")"
  git mv "$src" "$dst"
done < /tmp/uklad.tsv
git commit -m "Układ drzewa pobrań (pkt 89)"
```

Pliki spoza drzewa wi.lex.pl (kierownictwo→`strony-sadow`, eli→`eli-akty`,
geokodowanie→`prg-gugik`, wlodarze→`pkw-wybory`, rozbudowa→`rozbudowa-zbiory`)
to zbiory ogólnokrajowe — trafiają do `pobrania/_calosc/<źródło>/<data>/`, a nie
pod `pobrania/<źródło>/…`.

Sprawdzenie:

```
# repozytorium danych niesie wyłącznie dane (poza samym .gitattributes z regułą LFS)
git ls-files | grep -vE '^(pobrania|zrodlo-prawdy|teryt|kpp)/|^\.gitattributes$' | wc -l   # 0

# źródła pomocnicze nie stoją jako pierwszy człon po pobrania/
git ls-files | grep -cE '^pobrania/(strony-sadow|eli-akty|prg-gugik|pkw-wybory|rozbudowa-zbiory)/'   # 0

# slug nie gubi „ł" (brak „suzby"/„gowny")
git ls-files | grep -cE 'suzby|gowny'                                      # 0

# dostarczane dane (drzewo HEAD): każdy plik danych >0 B jest wskaźnikiem LFS.
# Pusty plik (0 B) pomijamy — LFS pustego pliku nie owija (tu 2 puste .jsonl).
git ls-tree -r -l HEAD \
 | awk '$4>0 && $5 ~ /\.(jsonl?|xml|csv|tsv|pdf)$/ {print $3, $5}' \
 | while read -r oid path; do
     git cat-file -p "$oid" | grep -q '^version https://git-lfs' || echo "SUROWY $path";
   done | wc -l                                                             # 0

# cel pkt 78 (5 plików lex-drzewo *.json + XML) nie ma surowej kopii w historii
git rev-list --objects --all \
 | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' \
 | awk '$1=="blob" && $3>0 && ($4 ~ /lex-drzewo\/.*\.json$/ || $4 ~ /\.xml$/) {print $2, $4}' \
 | while read -r oid path; do
     git cat-file -p "$oid" | grep -q '^version https://git-lfs' || echo "SUROWY $path";
   done | sort -u | wc -l                                                   # 0
```

Uwaga: skan **całej** historii wszystkich rozszerzeń JSON dałby trafienia spoza
celu — drobne, nigdy nieobjęte regułą LFS pliki z zarzuconych katalogów
(`robocza/zaniechane/**`, `robocza/zrodla/2026-09-14-dane-zrodlowe/**`), które nie
wchodzą do drzewa HEAD dostarczanych danych. Sprawdzenie dotyczy więc treści
dostarczanej (HEAD) oraz konkretnego celu pkt 78 w historii, nie martwych blobów
zarzuconych katalogów (te znikają wraz z porządkowaniem `robocza/zaniechane`,
`[[usuwac-artefakty-starej-koncepcji]]`).

### Krok 4 — repozytorium kodu bez danych

Osobny klon, przepisanie historii z usunięciem wszystkich ścieżek danych:

```
git clone --branch main --single-branch file://KORZEN  kod
cd kod
python3 <git-filter-repo> --invert-paths --path robocza --path dane
```

Sprawdzenie:

```
git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(rest)' \
  | awk '$1=="blob" && ($2 ~ /^robocza\// || $2 ~ /^dane\//)' | wc -l       # 0
git lfs ls-files --all | wc -l                                             # 0
/danaco-nexus/danaco-programs/bezpieczenstwo/gitleaks git . --no-banner                 # no leaks found
```

Po przepisaniu: z `.gitattributes` repozytorium kodu zdjąć martwe reguły LFS
`robocza/…`; upewnić się, że `.gitignore` wyklucza `dane/`, `robocze/`,
`wydania/` (`git check-ignore dane/x robocze/x wydania/x` — wszystkie trzy).
Numery rewizji kodu się zmieniają; pełna dawna historia danych zostaje w `dane/`.

### Krok 5 — docelowe ułożenie i blokada wypchnięcia danych

Repozytorium danych staje się `KORZEN/dane` (z drzewem roboczym), repozytorium
kodu wchodzi w miejsce `KORZEN/.git` (przy nim katalogi pracy `.galezie/*` i,
docelowo, `robocze/`, `wydania/`). Repozytorium danych **nie ma zdalnego** i ma
blokadę wypchnięcia:

```
cd KORZEN/dane
git remote remove origin                       # dane nigdy nie mają zdalnego
cat > .git/hooks/pre-push <<'HOOK'
#!/bin/sh
echo "Repozytorium danych nie jest wypychane (pkt 75)." >&2
exit 1
HOOK
chmod +x .git/hooks/pre-push
```

**Uwaga o `zsynchronizuj_zdalne.sh` (zmiana u innych).** Główne repozytorium ma
dziś `origin = git@github.com:DanacoGroup/DanacoLexInstytucje.git`, a
`kod/aktualizacja/zsynchronizuj_zdalne.sh` wykonuje `git lfs push --all origin`
oraz `git push -u origin main`. **Po podziale to wypchnęłoby wszystkie dane.**
Skrypt musi:
- działać wyłącznie na **repozytorium kodu** (bez danych, bez LFS),
- **usunąć** `git lfs push --all origin` (w repozytorium kodu nie ma obiektów LFS),
- zostawić `git push origin main` (kod).

Plik `kod/aktualizacja/zsynchronizuj_zdalne.sh` należy do części 2/3 (K3) — to
zmiana dla właściciela albo agenta scalającego; część 8 jej nie wykonuje.

## Dowód z próby (2026-09-19, proba3, na klonie main a4ba596)

Próba w `.dane-robocze/czesc-8/proba3/` wykonana **dokładnie tą procedurą**
(skrypt kroków; skrypt migracji do układu drzewa zdjęty po wykonaniu).

- **Krok 1 — komplet LFS:** zwykły klon `main` z drzewem roboczym, `git lfs
  fetch --all` → **467 obiektów** w `.git/lfs/objects`. Treść każdego obiektu
  zgodna z jego nazwą (OID = SHA-256): **0 rozjazdów**. Zbiór OID na dysku ==
  zbiór OID wskazywanych w historii (`git lfs ls-files --all --long`): 467 = 467,
  różnica pusta. `git lfs fsck` OK.
- **Krok 2 — pięć plików i XML do LFS:** OID wskaźnika po migracji równy SHA-256
  treści sprzed: `113gs_59.wykaz.json`/`317_41.wykaz.json` `4f53cda1…` (identyczna
  treść), `katalog.json` `fc9ff4a2…`, `rk_7.wykaz.json` `fe7694fe…`,
  `ug_29.wykaz.json` `ba9bb2d8…`. XML (pkt 78): `SIMC` OID `6e4e9aee…`,
  `TERC` OID `84d4419a…`. `git lfs fsck` OK. (To te same cztery OID-y JSON, które
  na tej gałęzi zapisała przypadkowo rewizja `a0a6c98` — patrz raport.)
- **Krok 3 — dane tylko danymi, układ drzewa:** po `filter-repo --path robocza
  --path dane` i przeniesieniu **196 plików** (skryptem migracji, dziś zdjętym
  → 196 par TSV, `git mv` w pętli): **123 pliki gałęzi drzewa wi.lex.pl** do
  `pobrania/<grupa>/<rodzaj>/wi-lex-drzewo/2026-09-16/`, **72 pliki źródeł
  pomocniczych** (kierownictwo, ELI, geokodowanie, włodarze, rozbudowa) do
  `pobrania/_calosc/<źródło>/<data>/`, **1 indeks** `katalog.json` do
  `pobrania/_calosc/wi-lex-drzewo/…`. Sprawdzenia: `git ls-files` poza
  `(pobrania|zrodlo-prawdy|teryt|kpp)/` i `.gitattributes` = **0**; źródło
  pomocnicze jako pierwszy człon po `pobrania/`
  (`strony-sadow|eli-akty|prg-gugik|pkw-wybory|rozbudowa-zbiory`) = **0**;
  `suzby`/`gowny` w ścieżkach = **0** (slug zachowuje „ł" → `sluzby-mundurowe`,
  `glowny-inspektorat-pracy`); surowe bloby danych w drzewie HEAD = **0** (2 puste
  `.jsonl` 0 B pominięte — LFS pustego pliku nie owija); cel pkt 78 (5 plików
  `lex-drzewo/*.json` + XML) bez surowej kopii w historii = **0**. `teryt/` i
  `kpp/` dziś nie są śledzone (wykluczone, wchodzą przy pobraniu, pkt 29, 103).
- **Krok 4 — repozytorium kodu:** po `filter-repo --invert-paths --path robocza
  --path dane` — **0** blobów danych w całej historii, **0** wskaźników LFS,
  `gitleaks git .` „no leaks found". Drzewa `kod/`, `kod/usluga`,
  `dokumentacja` mają identyczne skróty jak `a4ba596` (kod nietknięty). `.git`
  z 380 MB → **1,2 MB**.
- **Krok 5 — blokada danych:** z repozytorium danych zdjęty `origin` (0 zdalnych),
  założony hook `pre-push` odmawiający wypchnięcia.

## Stan i kroki dla Operatora / scalającego

- Repozytorium `DanacoGroup/DanacoLexInstytucje` założyć jako **prywatne**
  (klucz SSH i token w `/etc/danaco/secrets/server/github.env` działają, pkt 75).
- Zainstalować `git-filter-repo` do `/danaco-nexus/danaco-programs` z konta root (polecenia
  wyżej, bez `sudo chmod`), wpis do `/context/rejestr`.
- Podział `main` po scaleniu: kroki 1–5. Wypchnięcie **samego kodu** na GitHub
  po podziale — po poprawieniu `zsynchronizuj_zdalne.sh`; część 8 nie wypycha.
