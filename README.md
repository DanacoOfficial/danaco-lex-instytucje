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
| `kod/podglad/` | budowa podglądu do klikania | tak |
| `kod/szukaj/` | indeks słowny i silnik wyszukiwarki | tak |
| `kod/scalanie/` | scalenie warstwy katalogowej z zastaną, mapa rodzajów, złożenie bazy | tak |
| `kod/kontrola/` | kontrola wytworu — indeks, pokrycie, scalenie | tak |
| `kod/korekty/` | jednorazowe korekty nanoszone po scaleniu | tak |
| `kod/aktualizacja/` | bieg kwartalny, bramka testu, wejście na produkcję, cofanie | tak |
| `dokumentacja/` | układ projektu, opis wyszukiwarki, stan zleceń, weryfikacja, audyt licencji | tak |
| `robocza/zrodla/` | materiał źródłowy, katalog na dzień pobrania | tak (Git LFS) |
| `kod/aktualizacja/zrodla.tsv` | wykaz zbiorów wydawców do kontroli świeżości | tak |
| `wytwor/szukaj/` | warstwa katalogowa, wykazy TSV, raporty kontrolne | nie — odtwarzalne |
| `wytwor/scalona/` | baza scalona i kontrola scalenia | nie — odtwarzalna |
| `wytwor/raporty/` | raport zmian wykazu i kontrola dubletów | nie — odtwarzalne |
| `wytwor/podglad/` | podgląd zbudowany przez `zloz_baze.sh`, przed przeniesieniem na produkcję | nie — odtwarzalny |
| `produkcja/podglad/` | zbudowany podgląd, który wydaje brama | nie — odtwarzalny |
| `produkcja/usluga/` | `api_szukaj.py`, `api_instytucje.py`, most e-kancelarii, schemat, jednostki | tak |
| `produkcja/przedsionek/` | baza kandydująca i wynik testu, przed wejściem | nie — stan |
| `produkcja/biezaca/` | `instytucje.db` serwowana przez usługę | nie — stan |
| `produkcja/aktualizacje/` | źródła aktualizacji przyjętych i cofniętych, dziennik | nie — stan |
| `produkcja/kopia-bezpieczenstwa/` | kopia gotowego produktu do cofnięcia | nie — stan |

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
Podgląd wydaje cały zasób scalony. Indeks pełnotekstowy bez znaków diakrytycznych.

Liczby powyżej pochodzą wprost z bazy — odświeża je
`kod/dokumentacja/odswiez_liczby.py`, a bramka wdrożeniowa sprawdza je biegiem
`--na-sucho`. Wpisywane ręcznie rozjeżdżały się po każdej korekcie i trzy
kolejne audyty zgłaszały ten sam zarzut.

Pokrycie pól: `wytwor/szukaj/KONTROLA-POKRYCIA.md`.

### Warstwa katalogowa i wyszukiwarka

Jedna baza, dwie warstwy w jednym pliku. Warstwa zastana (`jednostki`, `urzedy`,
`wydzialy`, …) zostaje nietknięta — API repozytorium na porcie 8772 pracuje na niej
jak dotąd. Warstwa scalona (`karty`, `komorki`, `osoby`, `wlasciwosc`, `katalog`)
układa instytucje wedle drzewa katalogowego (10 grup głównych, 119 rodzajów, plus
grupa na rodzaje spoza drzewa) i dokłada wszystko, co niesie warstwa zastana:
identyfikatory, właściwość miejscową, wydziały, osoby funkcyjne, jednostkę
nadrzędną i wydział odwoławczy.

Nad warstwą scaloną stoi **osobny silnik wyszukiwania** — własny indeks słowny
i własna usługa na porcie 8773. Każde słowo zapytania jest osobnym kluczem:
*sądy* zwraca wykaz sądów, *wrocław* wszystkie instytucje z Wrocławia.

Opis warstwy: `dokumentacja/WYSZUKIWARKA.md`.

Warstwa dla asystenta rozmawiającego z użytkownikiem stoi na platformie
docelowej, ale kontrakt, z którego korzysta, leży tutaj: trasy `/narzedzia`,
`/slownik` i `/otwarcia`, tablica `opisy_rodzajow` (188 rodzajów opisanych
sprawami i nazwami potocznymi) oraz wyjaśnienie pustego wyniku w odpowiedzi
`/szukaj`. Opis: `dokumentacja/ASYSTENT.md`.

**Przejmujesz projekt? Zacznij od `dokumentacja/PRZEKAZANIE-SESJI.md`** — pełny
stan na dzień przekazania: co zbudowano, czym jest broniony, jakie ma wady i co
zostaje do zrobienia.

Trzy dokumenty opisują stan zasobu wobec zleceń i wobec prawa:
`dokumentacja/ZLECENIA-STAN.md` — co wykonano i co zostaje otwarte wraz
z powodem; `dokumentacja/WERYFIKACJA-KONCOWA.md` — sprawdzenie spójności,
silnika wyszukiwania i silnika aktualizacji; `dokumentacja/AUDYT-LICENCJI.md`
— licencje 91 źródeł i jedyne obciążenie zasobu.

```
python3 kod/pobieranie/pobierz_drzewo.py --wyjscie robocza/zrodla/<dzień>-lex-drzewo
kod/scalanie/zloz_baze.sh robocza/zrodla/<dzień>-lex-drzewo
```

## Jak odtworzyć wytwór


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

**Bieg odświeża wyłącznie treść pól**: adres, telefon, faks, pocztę elektroniczną,
stronę, skrytkę ePUAP, adres do e-Doręczeń oraz obsadę stanowisk kierowniczych.
**Nie zakłada kart i nie kasuje kart** — jednostki dodaje i wykreśla człowiek.
Kandydat powstaje z kopii bazy serwowanej, nie z pustego miejsca, więc bieg nie
może zgubić niczego, czego nie dotknął. Pola wielokrotne (poczta, strony, skrytki)
są łączone, nie nadpisywane.

Łańcuch: pobranie źródeł → odczyt kierownictwa → kopia bazy do przedsionka →
odświeżenie pól → przebudowa indeksu → wejście przez przedsionek → powiadomienie.

### Raport zmian w wykazie

`danaco-instytucje-raport.timer` — ta sama ostatnia niedziela kwartału, 06:00.
Osobny bieg, który **niczego nie zapisuje do bazy**: zestawia wykaz wydawcy
z kartami i wypisuje, co u wydawcy przybyło, czego już nie ma i komu zmieniono
nazwę. Wynik w `wytwor/raporty/RAPORT-ZMIAN-<dzień>.md` — materiał do decyzji
człowieka o założeniu albo wykreśleniu karty.

**Wyłącznik awaryjny:** plik `produkcja/STOP` wstrzymuje bieg przed pobraniem.

### Wejście przez przedsionek

`kod/aktualizacja/wejscie_na_produkcje.py` — kolejność twarda i w środku
nieodwracalna:

1. kandydat do `produkcja/przedsionek/`, produkcja jeszcze nietknięta;
2. `test_bazy.py` — werdykt **zielony**, **pusty** albo **czerwony**;
3. kopia bezpieczeństwa — **tylko przy zielonym**, tuż przed podmianą;
4. podmiana bazy pod zatrzymaną usługą;
5. potwierdzenie na bazie już serwowanej; niepowodzenie cofa z kopii;
6. źródło do `aktualizacje/dodane/<bieg>` albo `cofniete/<bieg>` i wiersz
   w `aktualizacje/dziennik.jsonl`.

Bieg, który nic nie wniósł, nie robi kopii i nie rusza produkcji.

### Co sprawdza test

| Grupa | Co |
|---|---|
| sprawność | `integrity_check`, komplet tabel i widoków, których żąda API |
| poprawność wpięcia | zero bytów osieroconych, zero rekordów bez źródła, spadek liczebności poniżej 2 % |
| wyświetlanie i wyszukiwanie | pięć zapytań odpowiadających trasom API oraz indeks pełnotekstowy bez znaków diakrytycznych, każde w czasie poniżej 1,5 s |

### Kopia bezpieczeństwa

`kod/aktualizacja/kopia_bezpieczenstwa.py` — jedna kopia, nadpisywana, z datą
i liczbami w manifeście. Sprawdzenie odtworzeniem jest częścią biegu: kopia,
której nikt nie otworzył, nie jest kopią, tylko plikiem tej samej wielkości.

## Zdalna synchronizacja

Repozytorium ma ustawione zdalne `git@github.com:DanacoGroup/DanacoLexInstytucje.git`
i jest gotowe do wypchnięcia: `kod/aktualizacja/zsynchronizuj_zdalne.sh`.

**Brakuje jednego kroku po stronie GitHuba** — repozytorium tam jeszcze nie
istnieje. Klucz SSH `~/.ssh/id_ed25519_github` uwierzytelnia się jako
`DanacoGroup` i wystarcza do wypchnięcia, ale samo SSH nie zakłada repozytoriów,
a `gh` (`/danaco/programy/narzedzia/gh`) nie jest zalogowany i nie ma tokenu API. Po
założeniu pustego repozytorium (bez README i bez `.gitignore`) jedno uruchomienie
skryptu domyka sprawę.

Uwaga techniczna: `git-lfs` leży w `/danaco/programy/narzedzia`, poza domyślną
ścieżką. Filtry LFS mają w konfiguracji repozytorium ścieżkę bezwzględną, a hooki
dokładają katalog do `PATH` — bez tego wypchnięcie przerwałoby się na braku programu.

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
