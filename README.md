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

## Układ

| Katalog | Zawartość | W repozytorium |
|---|---|---|
| `kod/pobieranie/` | pobranie drzewa katalogowego i kart jednostek | tak |
| `kod/podglad/` | podgląd Operatora na żywo (usługa 8774) i różnice względem produkcji (pkt 49) | tak |
| `kod/szukaj/` | indeks słowny i silnik wyszukiwarki | tak |
| `kod/scalanie/` | scalenie warstwy katalogowej z zastaną, mapa rodzajów, złożenie bazy | tak |
| `kod/kontrola/` | kontrola wytworu — indeks, pokrycie, scalenie | tak |
| `kod/korekty/` | jednorazowe korekty nanoszone po scaleniu (<!--liczba:moduly-korekt-->29<!--/liczba--> modułów; kontrakt: `kod/korekty/README.md`) | tak |
| `kod/rodzaje/` | rejestr rodzajów — grupa, typ w Katalogu Podmiotów Publicznych, kod gałęzi | tak |
| `kod/aktualizacja/` | bieg kwartalny, bramka testu, wejście na produkcję, cofanie | tak |
| `dokumentacja/` | wymagania stałe, plan naprawczy, układ projektu, opis wyszukiwarki, stan prac | tak |
| `dane/` | repozytorium danych (własny `.git`, tylko serwer): pobrania, źródło prawdy, rejestry — po podziale kod/dane (pkt 75) | nie — osobne repozytorium |
| `kod/aktualizacja/zrodla.tsv` | wykaz zbiorów wydawców do kontroli świeżości | tak |
| `robocze/` | warstwa robocza — tu powstaje nowe wydanie; to pokazuje podgląd (pkt 104) | nie — stan |
| `wydania/<data>-<nr>/` | nienaruszalne wydanie: kod, baza, podgląd, `MANIFEST.json`, dziennik (pkt 104) | nie — stan |
| `produkcja/usluga/` | `api_szukaj.py`, `api_instytucje.py`, most e-kancelarii, schemat — pakiet `produkcja.usluga` (pkt 66) | tak |
| `produkcja/podglad/` | warstwa kliencka podglądu na żywo (`index.html`, `podglad.js`, `styl.css`), nie zrzut statyczny | tak — tylko pliki klienta |
| `kod/aktualizacja/systemd/` | wzorce jednostek systemd i warta zgodności z `/etc` (pkt 61) | tak |
| `przedsionek`, `produkcja` | wskaźniki na wydania (pkt 104) | nie — stan |

Katalog `wytwor/` został usunięty w całości jako nieaktualny; jego rolę przejmuje
`robocze/` (Operator 19.09.2026, pkt 104). Docelowy układ — nienaruszalne wydania
ze wskaźnikami `przedsionek`/`produkcja` wzorem Vercela — jest w przebudowie:
`dokumentacja/UKLAD.md` i `dokumentacja/PLAN-NAPRAWCZY.md` (pkt 104).

## Stan

**Baza scalona: <!--liczba:karty-->27 460<!--/liczba--> kart w <!--liczba:rodzaje-->189<!--/liczba--> rodzajach katalogowych**,
<!--liczba:komorki-->2 637<!--/liczba--> komórek organizacyjnych,
<!--liczba:osoby-->10 001<!--/liczba--> osób funkcyjnych
(<!--liczba:z-kierownictwem-->8 535<!--/liczba--> jednostek ze wskazanym kierownictwem),
<!--liczba:z-nadrzedna-->18 981<!--/liczba--> jednostek ze wskazaną jednostką nadrzędną,
<!--liczba:wlasciwosc-->32 179<!--/liczba--> obszarów właściwości,
<!--liczba:powiazania-->136 394<!--/liczba--> powiązań, 0 zerwanych.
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

Pokrycie pól liczy `kod/kontrola/` przy składaniu bazy do `robocze/`.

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
wymagania Operatora, nadrzędne wobec każdego innego dokumentu — **i od
`dokumentacja/PLAN-NAPRAWCZY.md`**, jedynego źródła zakresu prac.

Stan prac planu naprawczego — co wykonane, co nie: `dokumentacja/STAN-PRAC.md`. Licencja
każdego źródła stoi w kolumnie `licencja` wykazu `kod/aktualizacja/zrodla.tsv`.

Narzędzia uruchamiane ręcznie, poza potokiem (pobrania, geokodowanie, kontrola
dubletów), oraz moduły czekające na wpięcie: `kod/dokumentacja/NARZEDZIA-RECZNE.md`.

Baza jest zawsze budowana **ze źródła prawdy** (`dane/zrodlo-prawdy/…`) do
warstwy roboczej `robocze/`, a wydanie powstaje z niej (pkt 89–91, 104). Nic nie
jest cofnięciem w czasie: przebudowa daje dzisiejszy stan źródła prawdy.

```
kod/scalanie/zloz_baze.sh          # buduje robocze/ ze źródła prawdy (pkt 90)
```

*Stan dotychczasowy — do zdjęcia po założeniu źródła prawdy (pkt 89):* pierwsze
złożenie bazy powstało z drzewa wi.lex.pl (`pobierz_drzewo.py`); to źródło jest
komercyjne i **porzucone** (Operator 19.09.2026, pkt 103 — Katalog Podmiotów
Publicznych i strony instytucji w jego miejsce). `pobierz_drzewo.py` i pokrewne
to martwy kod do usunięcia po scaleniu (`NARZEDZIA-RECZNE.md`, lista C).

## Produkcja i automatyka

Usługa `danaco-instytucje-api.service` czyta `produkcja/biezaca/instytucje.db`
(127.0.0.1:8772, token w `/etc/danaco/instytucje-api.env`). Klienci: most
e-kancelarii i sekcja repozytorium instytucji na danaco-lex.pl. Kopia jednostki
leży w `produkcja/usluga/danaco-instytucje-api.service`.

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
nazwę. Wynik w `robocze/raporty/RAPORT-ZMIAN-<dzień>.md` — materiał do decyzji
człowieka o założeniu albo wykreśleniu karty (`wytwor/` usunięty, pkt 104).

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
kandydata w przedsionku z werdyktem **pomarańczowym**, przy czerwonym zapisuje
wydanie odrzucone (manifest i dziennik na zawsze), a przy „bez zmian” niczego nie
buduje. Produkcję przestawia wyłącznie `zatwierdz_bieg.sh`; kopią jest poprzednie
wydanie, sprawdzane wobec manifestu przed podmianą. Układ wydań: `dokumentacja/UKLAD.md`.

### Co sprawdza test

| Grupa | Co |
|---|---|
| sprawność | `integrity_check`, komplet tabel i widoków, których żąda API |
| poprawność wpięcia | zero bytów osieroconych, zero rekordów bez źródła, spadek liczebności poniżej 2 % |
| wyświetlanie i wyszukiwanie | pięć zapytań odpowiadających trasom API oraz indeks pełnotekstowy bez znaków diakrytycznych, każde w czasie poniżej 1,5 s |

### Kopia bezpieczeństwa

W układzie wzorem Vercela (pkt 104) kopią bezpieczeństwa jest **poprzednie
wydanie**: trzy ostatnie sprawne wydania stoją gotowe do natychmiastowej
podmiany wskaźnika, a cofnięcie przestawia `produkcja` na poprzednie wydanie —
kod i baza razem, bez kopiowania. Osobny byt kopii (`kopia_bezpieczenstwa.py`)
znika wraz z `wytwor/`; szczegóły w `dokumentacja/UKLAD.md` (część 2 planu).

## Kod i dane osobno, zdalna synchronizacja

Wymaganie stałe (Operator 19.09.2026, pkt 75): **repozytorium na GitHubie jest
wyłącznie prywatną kopią kodu** — kod, jednostki systemd, dokumentacja i pliki
konfiguracyjne, **bez żadnych danych instytucji**. Dane, kopie i punkty
cofnięcia zostają na tym serwerze (docelowo także na drugim), w osobnym
repozytorium danych `dane/` z własną historią, wykluczonym z repozytorium kodu
przez `.gitignore`.

**Podział jeszcze nie wykonany.** Dopóki dane nie są oddzielone, **nic nie jest
wypychane** — pierwszy `git clone` dawałby dziś komplet bazy i omijał ochronę
przed pobieraniem. Kolejność podziału i jej próba na klonie: procedura
`kod/dokumentacja/PODZIAL-KOD-DANE.md` (pkt 75). Repozytorium
`DanacoGroup/DanacoLexInstytucje` należy założyć jako **prywatne**; wypchnięcie
kodu wykonuje agent scalający po podziale, nie wcześniej.

Uwaga techniczna: `git-lfs` leży w `/danaco/programy/narzedzia`, poza domyślną
ścieżką. Filtry LFS mają w konfiguracji repozytorium ścieżkę bezwzględną, a warta
`kod/warty/pre-commit` dokłada katalog do `PATH` — bez tego commit zapisałby duży
plik surowo zamiast wskaźnika LFS.

## Kontrola

Przed uznaniem zmiany za gotową uruchom komplet bramek. Testy potrzebują kopii
bazy wg K1 (`dokumentacja/naprawa/KONTRAKTY.md`).

| Bramka | Polecenie | Oczekiwane |
|---|---|---|
| testy | `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` | zielono, bez pominięć |
| kontrola kodu | `ruff check kod produkcja` | brak trafień reguł włączonych |
| typy | `mypy` | konfiguracja bierze cel z `[tool.mypy] files` |
| literówki | `typos` | 0 |
| sekrety | `gitleaks dir .` | „no leaks found" |
| skrypty powłoki | `shellcheck kod/warty/*.sh kod/warty/pre-commit` | 0 |

Reguły `ruff` i `mypy` są w `pyproject.toml`; obowiązują całe repozytorium.
Reguła `E501` (długość wiersza) jest świadomie wyłączona — decyzja o włączeniu
należy do Operatora (`dokumentacja/naprawa/CZESC-8.md`, „Kroki wymagające decyzji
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
