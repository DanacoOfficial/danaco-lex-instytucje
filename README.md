<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.png">
  <img src=".github/assets/banner.png" alt="Danaco LEX Institutions" width="100%">
</picture>
</p>

> **About.** Danaco LEX Institutions: database of Polish public institutions — sources, assembly, search and production service (code only). Part of [Danaco Official](https://github.com/DanacoOfficial), owned by Danaco Holding Group sp. z o.o. The documentation below is written in Polish.

---
name: DANACO-LEX-INSTYTUCJE
description: Baza instytucji publicznych Danaco — źródła, składanie, podgląd do klikania, baza odpytywana i usługa produkcyjna z przedsionkiem
product: Danaco LEX — instytucje
version: 1.0.0
date: 15.09.2026
mark: projekt samodzielny, obok danaco-lex
---

# Danaco LEX — instytucje

Projekt samodzielny, stojący obok `danaco-lex`. Baza prawa korzysta z instytucji
przez usługę, ale nic z tego projektu nie leży w katalogu tamtego i nic tam nie
jest wysyłane.

## Układ monorepo (P11, 14.10.2026)

Repozytorium projektu: `danaco-lex-instytucje/repository` (dawniej `repositories/kod`). Pakiet `kod` leży w
`services/instytucje/kod/` z dotychczasowym układem wewnętrznym (import `kod.*`, KORZEN skryptów = `services/instytucje`);
w opisach niżej `kod/…` znaczy `services/instytucje/kod/…`. Dokumentacja: `docs/instytucje/`. Przepis wydania: `deploy/`
(usługi API 8772, wyszukiwarka 8773, podgląd 8774 z `environments/production/current`; biegi kwartalne z drzewa
repozytorium, bo piszą w katalogu projektu). Dane: `environments/production/data/instytucje/{produkcja,kandydat,wydania}`,
dzienniki `environments/production/logs/instytucje`, przedsionek `environments/staging/data/instytucje/przedsionek`,
ścieżki w `environments/production/config/paths.env`. Źródło prawdy: repozytorium `repositories/data` (dawniej `dane`) —
scalenie do `databases/instytucje/seeds` (O36a A) wstrzymane hakiem pre-commit „warta” (pliki >5 MB poza LFS), do decyzji.

## Układ

| Katalog | Zawartość | W repozytorium |
|---|---|---|
| `kod/pobieranie/` | pobieracze rejestrów zawodowych i kierownictwa sądów | tak |
| `kod/podglad/` | podgląd Operatora na żywo (usługa 8774) i różnice względem produkcji (pkt 49) | tak |
| `kod/szukaj/` | indeks słowny i silnik wyszukiwarki | tak |
| `kod/scalanie/` | scalenie warstwy katalogowej z zastaną, mapa rodzajów, złożenie bazy | tak |
| `kod/kontrola/` | wskazanie par kart o tym samym podmiocie (`dublety.py`) | tak |
| `kod/korekty/` | jednorazowe korekty nanoszone po scaleniu (<!--liczba:moduly-korekt-->28<!--/liczba--> modułów; kontrakt: `kod/korekty/README.md`) | tak |
| `kod/rodzaje/` | rejestr rodzajów — grupa, typ w Katalogu Podmiotów Publicznych, kod gałęzi | tak |
| `kod/aktualizacja/` | bieg kwartalny, bramka testu, wejście na produkcję, cofanie | tak |
| `dokumentacja/` | wymagania stałe, układ projektu, opis wyszukiwarki i asystenta, procedura weryfikacji przedsionka, katalog rozbudów. Zawartość zarządzana przez git (repozytorium projektu). | tak |
| `dane/` | repozytorium danych (własny `.git`, tylko serwer): **źródło prawdy** — 19 grup katalogowych, 189 gałęzi, 12 tabel wspólnych (pkt 75, 89) | nie — osobne repozytorium |
| `kod/aktualizacja/zrodla.tsv` | wykaz zbiorów wydawców do kontroli świeżości | tak |
| `kandydat/` | warstwa robocza biegu — pobrania, wyliczone podmiany, złożona baza; materiał przejściowy. Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | nie — stan |
| `kod/usluga/` | `api_szukaj.py`, `api_instytucje.py`, most e-kancelarii, schemat — pakiet `kod.usluga` (pkt 66) | tak |
| `kod/podglad/statyczne/` | warstwa kliencka podglądu na żywo (`index.html`, `podglad.js`, `styl.css`), nie zrzut statyczny | tak — tylko pliki klienta |
| `kod/aktualizacja/systemd/` | wzorce jednostek systemd i warta zgodności z `/etc` (pkt 61) | tak |
| `kod/zrodlo/` | źródło prawdy: odczyt, budowa bazy, zestawy zmian, kandydat (pkt 89, 90, 96) | tak |
| `kod/zrodla_otwarte/` | Katalog Podmiotów Publicznych, TERYT, rejestry zawodowe — źródła biegu (pkt 103) | tak |
| `kod/poprawki/` | zapis zestawu zmian, walidatory, formaty kanoniczne, generator skrytek wobec rejestru | tak |
| `kod/podstawy/` | warstwa podstaw prawnych (ELI) — narzędzie ręczne | tak |
| `kod/geokodowanie/` | współrzędne kart po adresie (PRG GUGiK) — narzędzie ręczne | tak |
| `kod/eksport/`, `kod/zasilanie/` | postacie eksportu i biblioteka wspólna ładowania | tak |
| `kod/instalacja/`, `kod/warty/` | przygotowanie serwera, pre-commit, sprzątanie (niewpięte, pkt 82) | tak |
| `kod/dokumentacja/` | rejestr narzędzi ręcznych i zdjętych modułów, podział kod/dane | tak |
| `dzienniki/` | dziennik biegów międzywydaniowy (`biegi.jsonl`). Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | nie — stan |
| `przedsionek/` | bazy w weryfikacji; tu składa bieg aktualizacji (pkt 104). Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | nie — stan |
| `produkcja/` | katalog wydania bieżącego — baza najnowsza, ta serwowana. Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | nie — stan |
| `wydania/` | bazy zastąpione na produkcji; trzy ostatnie jako droga cofnięcia. Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | nie — stan |

Każdy katalog wydania — w przedsionku, na produkcji i w wydaniach — ma to samo
wnętrze: `kod/`, `baza/instytucje.db`, `podglad/`, `MANIFEST.json`, `dziennik/`.


Katalog `wytwor/` został usunięty w całości jako nieaktualny; jego rolę przejęła
warstwa robocza biegu (Operator 19.09.2026, pkt 104). Baza wędruje przez trzy
katalogi i tylko w jedną stronę (układ zadany przez Operatora 21.09.2026):
`przedsionek/<nr>` → `produkcja/` → `wydania/<nr>`. Bieg aktualizacji składa swoją
bazę w przedsionku i do katalogu wydań nie zagląda; do `wydania/` trafia wyłącznie
baza zastąpiona na produkcji. Szczegóły: `dokumentacja/UKLAD.md` (pkt 104).

## Stan

**Baza scalona: <!--liczba:karty-->27 460<!--/liczba--> kart w <!--liczba:rodzaje-->189<!--/liczba--> rodzajach katalogowych**,
<!--liczba:komorki-->2 637<!--/liczba--> komórek organizacyjnych,
<!--liczba:osoby-->10 001<!--/liczba--> osób funkcyjnych
(<!--liczba:z-kierownictwem-->8 535<!--/liczba--> jednostek ze wskazanym kierownictwem),
<!--liczba:z-nadrzedna-->18 981<!--/liczba--> jednostek ze wskazaną jednostką nadrzędną,
<!--liczba:wlasciwosc-->31 802<!--/liczba--> obszarów właściwości,
<!--liczba:powiazania-->136 363<!--/liczba--> powiązań, 0 zerwanych.
Indeks słowny: <!--liczba:slowa-->482 041<!--/liczba--> wpisów.
Warstwa zastana w tej samej bazie bez zmian: 22 329 instytucji w 81 rodzajach.
Podgląd jest **oknem Operatora na pracę w toku** — pokazuje stan roboczy bazy na
żywo, kartę po karcie, wyłącznie Operatorowi; nie wydaje zrzutu całości (Operator
19.09.2026, `WYMAGANIA-STALE.md` 5.5 i 6, pkt 49, 58). Indeks pełnotekstowy bez
znaków diakrytycznych.

Liczby powyżej pochodzą wprost z bazy — odświeża je
`kod/dokumentacja/odswiez_liczby.py`, a bramka wdrożeniowa sprawdza je biegiem
`--na-sucho`. Wpisywane ręcznie rozjeżdżały się po każdej korekcie i trzy
kolejne audyty zgłaszały ten sam zarzut.

Pokrycie pól liczy `kod/kontrola/` przy składaniu bazy w warstwie roboczej.

### Warstwa katalogowa i wyszukiwarka

Jedna baza, dwie warstwy w jednym pliku. Warstwa scalona (`karty`, `komorki`,
`osoby`, `wlasciwosc`, `katalog`) układa instytucje wedle drzewa katalogowego
(10 grup głównych, 119 rodzajów, plus grupa na rodzaje spoza drzewa) i niesie
identyfikatory, właściwość miejscową, wydziały, osoby funkcyjne, jednostkę
nadrzędną i wydział odwoławczy.

*Stan dotychczasowy — do zmiany wg `WYMAGANIA-STALE.md` 2.2 i pkt 90:* dziś API
repozytorium na porcie 8772 czyta warstwę zastaną (`jednostki`, `urzedy`,
`wydzialy`, …) **niezależnie** od warstwy scalonej, więc te same instytucje są
opisane w bazie dwa razy. Docelowo obie usługi są pochodną **tych samych wierszy
źródła prawdy** — żadna tabela nie jest niezależną kopią danych innej (pkt 89–91).

Nad warstwą scaloną stoi **osobny silnik wyszukiwania** — własny indeks słowny
i własna usługa na porcie 8773. Okno bez filtrów szuka **wyłącznie po nazwie**
instytucji; każde słowo musi pasować do nazwy, a słowo niepasujące daje „brak
pozycji w bazie" (Operator 19.09.2026, `WYMAGANIA-STALE.md` 5.2). Miejsce
wskazuje filtr obszaru, nie okno — *Wrocław* w oknie daje instytucje z Wrocławiem
w nazwie, wszystkie instytucje miasta zwraca filtr obszaru.

Opis warstwy: `dokumentacja/WYSZUKIWARKA.md`.

Warstwa dla asystenta rozmawiającego z użytkownikiem stoi na platformie
docelowej, ale kontrakt, z którego korzysta, leży tutaj: trasy `/narzedzia`
i `/otwarcia` oraz wyjaśnienie pustego wyniku w odpowiedzi `/szukaj`. Słownik
nazw potocznych i trasa `/slownik` zostały wycofane (Operator 19.09.2026,
pkt 42): model na platformie rozumie polszczyznę sam, a fakty bierze wyłącznie
z bazy. Opis: `dokumentacja/ASYSTENT.md`.

**Przejmujesz projekt? Zacznij od `dokumentacja/WYMAGANIA-STALE.md`** — wiążące
wymagania Operatora, nadrzędne wobec każdego innego dokumentu i jedyny dokument
zakresu.

Licencja
każdego źródła stoi w kolumnie `licencja` wykazu `kod/aktualizacja/zrodla.tsv`.

Narzędzia uruchamiane ręcznie, poza potokiem (pobrania, geokodowanie, kontrola
dubletów), oraz moduły czekające na wpięcie: `kod/dokumentacja/NARZEDZIA-RECZNE.md`.

Baza jest zawsze budowana **ze źródła prawdy** (`dane/zrodlo-prawdy/…`) w warstwie
roboczej, a wydanie powstaje z niej i staje w przedsionku (pkt 89–91, 104). Nic nie
jest cofnięciem w czasie: przebudowa daje dzisiejszy stan źródła prawdy.

```
kod/scalanie/zloz_baze.sh              # składa bazę w warstwie roboczej ze źródła prawdy (pkt 90)
python3 -m kod.aktualizacja.stan       # co leży w przedsionku, na produkcji i w wydaniach
```

Pierwsze złożenie bazy powstało z drzewa wi.lex.pl; to źródło jest komercyjne
i **porzucone** (Operator 19.09.2026, pkt 103 — Katalog Podmiotów Publicznych
i strony instytucji w jego miejsce). Kod tamtej koncepcji usunięto (pkt 106);
historię zachowuje git.

## Produkcja i automatyka

Usługa `danaco-instytucje-api.service` czyta `produkcja/biezaca/instytucje.db`
(127.0.0.1:8772, token w `/etc/danaco/instytucje-api.env`). Klienci: most
e-kancelarii i sekcja repozytorium instytucji na danaco-lex.pl. Kopia jednostki
leży w `kod/usluga/danaco-instytucje-api.service`.

| Trasy | Tabela |
|---|---|
| `/szukaj`, `/przegladaj`, `/jednostka`, `/wydzialy`, `/wlasciwosc`, `/komornicy` | `jednostki` — sądy, prokuratury, kancelarie komornicze |
| `/urzedy`, `/urzad`, `/wlasciwosc_urzedow` | `urzedy` — 19 023 urzędów w 78 rodzajach |
| `/stan`, `/slowniki`, `/zdrowie` | obie |

Most e-kancelarii (`ekancelaria-most-instytucje`, projekt `e-kancelaria-app`) przepuszcza
wyłącznie czynności z białej listy; trasy urzędów wymagają dopisania tam trzech wierszy.

### Bieg kwartalny

`danaco-instytucje-aktualizacja.timer` — **ostatnia niedziela marca, czerwca,
września i grudnia, 04:00**, `Persistent=true`, więc bieg pominięty przy wyłączonym
serwerze wykonuje się po starcie. Okno nocne jest wspólne z bazą prawa, dlatego
instytucje stoją w jego drugiej połowie.

**Bieg odświeża wyłącznie dane kontaktowe, adresowe i identyfikacyjne** instytucji
i wydziałów oraz wszystkie osoby funkcyjne: adres, telefon, faks, pocztę
elektroniczną, stronę, skrytkę ePUAP, adres do e-Doręczeń, **NIP i REGON**
(Operator 19.09.2026, `WYMAGANIA-STALE.md` 3.3) oraz obsadę stanowisk. Nie nazwy,
nie strukturę, nie warstwy prawne. **Nie zakłada kart i nie kasuje kart** —
jednostki dodaje i wykreśla człowiek.

**Pola wielokrotne** (kilka e-maili, telefonów, stron, skrytek): liczba wartości
nigdy nie maleje; nowa wartość ze strony instytucji najpierw **zastępuje** wartość
przez stronę niepotwierdzoną (najbardziej podobną), a dopiero gdy takiej nie ma —
jest **dopisywana** (`WYMAGANIA-STALE.md` 3.5, pkt 87). Nieaktualny adres nie
zostaje obok nowego na zawsze.

Bieg liczy podmiany **wobec źródła prawdy**, nie wobec kopii produkcji (pkt 95).
Łańcuch: pobranie źródeł → odczyt → liczenie podmian wobec źródła prawdy →
kandydat w przedsionku (werdykt pomarańczowy) → ręczna weryfikacja → zatwierdzenie
zapisuje do źródła prawdy i wydaje bazę na produkcję (pkt 83–84, 95–97).

### Raport zmian w wykazie

`danaco-instytucje-raport.timer` — ta sama ostatnia niedziela kwartału, 06:00.
Osobny bieg, który **niczego nie zapisuje do bazy**: zestawia wykaz wydawcy
z kartami i wypisuje, co u wydawcy przybyło, czego już nie ma i komu zmieniono
nazwę. Wynik w `<warstwa robocza>/raporty/RAPORT-ZMIAN-<dzień>.md` — materiał
do decyzji człowieka o założeniu albo wykreśleniu karty (pkt 104).

**Wyłącznik awaryjny:** plik `produkcja/STOP` wstrzymuje bieg przed pobraniem.

### Wejście przez przedsionek

Docelowo (`WYMAGANIA-STALE.md` 3.6 i 4.2, pkt 83–84): **bieg z zegara kończy się
najwyżej werdyktem pomarańczowym** — kandydat czeka w przedsionku, produkcja bez
zmian. Werdykt zielony i wydanie na produkcję nadaje **wyłącznie człowiek**,
ręcznie, po weryfikacji pozycja po pozycji (`zatwierdz_bieg.sh <nr>`). Automat
nie przestawia produkcji nigdy.

Po scaleniu części 1 i 2 (pkt 72, 83–84) wejście do przedsionka woła bramkę
`python3 -m kod.aktualizacja.bramka_bazy --kandydat <baza> --biezaca <baza>
--tryb bieg|wydanie --wynik <json>` (`--tryb` obowiązkowy, K4). Bramka daje werdykt
**zielony**, **bez zmian** albo **czerwony**; przy zielonym automat stawia
kandydata w przedsionku z werdyktem **pomarańczowym**, przy czerwonym zostawia go
tam jako wydanie odrzucone (manifest i dziennik na zawsze), a przy „bez zmian”
niczego nie buduje. Na produkcję wprowadza wyłącznie `zatwierdz_bieg.sh`; kopią
jest wydanie zastąpione, sprawdzane wobec manifestu przed podmianą. Układ wydań: `dokumentacja/UKLAD.md`.

### Co sprawdza test

| Grupa | Co |
|---|---|
| sprawność | `integrity_check`, komplet tabel i widoków, których żąda API |
| poprawność wpięcia | zero bytów osieroconych, zero rekordów bez źródła, spadek liczebności poniżej 2 % |
| wyświetlanie i wyszukiwanie | pięć zapytań odpowiadających trasom API oraz indeks pełnotekstowy bez znaków diakrytycznych, każde w czasie poniżej 1,5 s |

### Kopia bezpieczeństwa

W układzie wzorem Vercela (pkt 104) kopią bezpieczeństwa jest **wydanie
zastąpione**: w `wydania/` stoją trzy ostatnie bazy, które zeszły z produkcji,
gotowe do natychmiastowego cofnięcia. Cofnięcie przenosi taką bazę z powrotem pod
nazwę `produkcja` — kod i baza razem, bez kopiowania. Osobny byt kopii (`kopia_bezpieczenstwa.py`)
znika wraz z osobną kopią; szczegóły w `dokumentacja/UKLAD.md` (część 2 planu).

## Kod i dane osobno, zdalna synchronizacja

Wymaganie stałe (Operator 19.09.2026, pkt 75): **repozytorium na GitHubie jest
wyłącznie prywatną kopią kodu** — kod, jednostki systemd, dokumentacja i pliki
konfiguracyjne, **bez żadnych danych instytucji**. Dane, kopie i punkty
cofnięcia zostają na tym serwerze (docelowo także na drugim), w osobnym
repozytorium danych `dane/` z własną historią, wykluczonym z repozytorium kodu
przez `.gitignore`.

**Podział wykonany, repozytorium zsynchronizowane (G7, 14.10.2026).** Origin:
`git@github.com:DanacoGroup/danaco-lex-instytucje.git` (prywatne), push kluczem wdrożeniowym
`/etc/danaco/secrets/servers/server-danaco-agent-danaco-lex-instytucje` (`core.sshCommand`, `IdentitiesOnly=yes`)
wyłącznie przez `sudo danaco-git-push <katalog-repozytorium> origin main` (hook `pre-push`: bez nadpisania
historii, gitleaks). Dawna blokada `remote.origin.pushurl` (O36/C-25: historia lokalna niosła dane) jest zdjęta,
bo `main` zawiera już tylko kod: commit G7 na wierzchu historii GitHuba (379ee6f) z drzewem monorepo P11, bez
przepisywania historii GitHuba. Pełna dawna historia lokalna z danymi (`robocza/zrodla`, `robocza/zaniechane`
i inne) zostaje lokalnie w gałęzi `archiwum-dane-lokalne` — **nigdy nie jest wypychana**. Repozytorium danych
`repositories/data` (źródło prawdy) jest osobnym gitem **bez origin** i zostaje na serwerze. `.gitignore`
wyklucza dane na stałe (sekcja „Dane instytucji na stałe poza repozytorium kodu”).

Uwaga techniczna: po przeprowadzce katalogów (10.2026) na danaco-server nie ma
`git-lfs` ani `gitleaks` — programy narzędziowe stoją wyłącznie na danaco-nexus.
Warta `kod/warty/pre-commit` dokłada do `PATH` katalog
`/danaco-server/danaco-services/narzedzia-programistyczne/app/bin` (ruff, shellcheck, typos)
i przy braku `git-lfs`/`gitleaks` ostrzega zamiast przerywać. `.gitattributes`
nie kieruje dziś żadnego pliku do LFS.

## Kontrola

Przed uznaniem zmiany za gotową uruchom komplet bramek. Testy potrzebują kopii
bazy — nigdy dowiązanie, nigdy zapis do produkcji.

| Bramka | Polecenie | Oczekiwane |
|---|---|---|
| testy | `kod/aktualizacja/testy_zdalne.sh danaco-nexus kod -q` (na danaco-server nie ma pytest ani uv; skrypt uruchamia `uv run --frozen --group test pytest` na danaco-nexus — tak samo robi bramka) | zielono; pominięte tylko próby wymagające kopii produkcji |
| kontrola kodu | `ruff check kod produkcja` | brak trafień reguł włączonych |
| typy | `mypy` | konfiguracja bierze cel z `[tool.mypy] files` |
| literówki | `typos` | 0 |
| sekrety | `gitleaks dir .` | „no leaks found" |
| skrypty powłoki | `shellcheck kod/warty/*.sh kod/warty/pre-commit` | 0 |

Reguły `ruff` i `mypy` są w `pyproject.toml`; obowiązują całe repozytorium.
Reguła `E501` (długość wiersza) jest świadomie wyłączona — decyzja o włączeniu
należy do Operatora (raporty części usunięte 21.09.2026 — treść w historii gita; „Kroki wymagające decyzji
Operatora").

## Czego brakuje

- **Zakres aktualizacji** — bieg odświeża 3 rodzaje z 81 (sądy, prokuratury,
  komornicy). Dla pozostałych 78 bieg tylko sprawdza świeżość:
  `kod/aktualizacja/sprawdz_swiezosc.py` pyta dane.gov.pl o najnowszy zasób każdego
  z 14 zbiorów w `zrodla.tsv` i wpisuje do listu te, które są nowsze niż baza.
  Pobieranie i przekształcanie tych zbiorów w `urzedy.tsv` nie ma programu w tym
  projekcie — komplet wykazów z 14.09.2026 powstał jednorazowo.
- **Poczta** — `msmtp` nie jest zainstalowany, a `lex_poczta` wskazuje na
  nieistniejącą ścieżkę `/srv/danaco`. Powiadomienie powstaje mimo to i ląduje
  w `produkcja/aktualizacje/poczta-<bieg>.txt`; brakuje samej wysyłki.
- **Most e-kancelarii** — biała lista czynności w `e-kancelaria-app` nie zna tras
  `/urzedy`, `/urzad`, `/wlasciwosc_urzedow`; API je udostępnia, most jeszcze nie.
- **Sieroty w warstwach urzędów** — jeden obszar właściwości (`urzad_id` 104420) i dwa
  rachunki Podlaskiego Urzędu Skarbowego (pusty `urzad_id`) nie wskazują na istniejący urząd.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group

## Cel
Projekt bazy instytucji publicznych Danaco: źródła, składanie bazy, podgląd Operatora i usługa produkcyjna z przedsionkiem. Szczegółowy układ katalogów kodu i stanu — rozdział „Układ” wyżej.

## Kto korzysta
Usługi `danaco-instytucje-api`, `danaco-instytucje-szukaj`, `danaco-instytucje-podglad`, timery `danaco-instytucje-aktualizacja` i `danaco-instytucje-raport`, most e-kancelarii `ekancelaria-most-instytucje`; Operator przy zatwierdzaniu wydań.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis | agenci projektu | tak |
| `.git/` | repozytorium kodu projektu. Zawartość zarządzana przez git. | agenci projektu | tak |
| `.gitignore`, `.gitattributes`, `.gitleaksignore` | wykluczenia repozytorium, atrybuty plików, wyjątki skanera sekretów | agenci projektu | tak |
| `.ruff_cache/` | pamięć podręczna lintera ruff. Zawartość zarządzana przez ruff. | ruff | nie |
| `pyproject.toml`, `uv.lock`, `typos.toml` | pakiet Pythona projektu, zamrożone zależności (uv) i słownik kontroli pisowni | agenci projektu | tak |
| `kod/` | kod projektu (pobieranie, scalanie, aktualizacja, usługa, podgląd, kontrola); rozbicie w rozdziale „Układ”. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `dokumentacja/` | wymagania stałe, układ, wyszukiwarka i asystent, procedura weryfikacji przedsionka. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `dane/` | repozytorium danych (źródło prawdy). Zawartość zarządzana przez git (osobne repozytorium). | agenci projektu | tak |
| `baza-instytucji/` | baza i opisy pakietu instytucji (`instytucje.db`, `schemat.sql`, `INSTYTUCJE.md`, `INSTYTUCJE-PAKIET.md`, `dane-zrodlowe/`, `wykazy/`). Zawartość zarządzana przez kod składania bazy (kod/scalanie, kod/zrodlo). | agenci projektu | tak |
| `kandydat/` | warstwa robocza biegu aktualizacji: pobrania, podmiany, złożona baza (materiał przejściowy). Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | bieg aktualizacji | nie |
| `dzienniki/` | dziennik biegów międzywydaniowy (`biegi.jsonl`). Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | bieg aktualizacji | tak |
| `przedsionek/` | kandydaci w weryfikacji z manifestem i werdyktem; manifesty i dzienniki zostają na zawsze, bazy odrzuconych zdejmuje `sprzataj_przedsionek`. Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | bieg aktualizacji | tak |
| `produkcja/` | wydanie bieżące serwowane przez usługi. Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | zatwierdzenie wydania | tak |
| `wydania/` | bazy zastąpione na produkcji; trzy ostatnie jako droga cofnięcia. Zawartość zarządzana przez kod aktualizacji (kod/aktualizacja). | zatwierdzenie wydania | tak |

## Sprzątanie
Bazy w przedsionku i wydaniach przycina kod aktualizacji (`kod/aktualizacja/wydania.py`); manifestów i dzienników nie usuwa się. `kandydat/` zastępuje każdy bieg.
