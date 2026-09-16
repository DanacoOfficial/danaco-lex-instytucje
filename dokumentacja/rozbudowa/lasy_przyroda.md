# Raport — zadanie 1.4: Lasy Państwowe i ochrona przyrody

Klucz zbioru: `lasy_przyroda`.
Zbiór: `robocza/zrodla/2026-09-17-rozbudowa/lasy_przyroda.jsonl` — 516 rekordów.
Moduł wczytujący: `kod/zasilanie/wczytaj_zbiory.py`, funkcja `wczytaj(baza, sciezka_jsonl)`.

## Ile rekordów i czego

| Rodzaj | Zebrano | Zakładano w zleceniu |
| --- | ---: | ---: |
| Nadleśnictwa | 429 | 429 |
| Parki narodowe | 23 | 23 |
| Parki krajobrazowe (dyrekcje, zespoły, oddziały) | 52 | ok. 120 |
| Państwowa Straż Rybacka | 12 | 16 |
| **Razem** | **516** | ok. 480 |

## Skąd dane

1. **Katalog Podmiotów Publicznych** (dane.gov.pl, zbiór 3520, wydanie sierpień 2026,
   Centralny Ośrodek Informatyki, CC0). Trzon wszystkich 516 rekordów: nazwa, adres
   siedziby wraz z województwem, powiatem i gminą, NIP, REGON, skrytka ePUAP, adres
   do e-doręczeń, telefon. Katalog prowadzi osobny typ podmiotu „nadleśnictwa lasów
   państwowych" i miał ich dokładnie 429 — tyle, ile podaje zlecenie.
2. **Strony jednostek Lasów Państwowych** (stopka „KONTAKT:" oraz podstrona
   `/polozenie`). Stąd adres e-mail, sprawdzony adres witryny i słowny opis zasięgu
   terytorialnego nadleśnictwa. Adres witryny przyjmowaliśmy dopiero wtedy, gdy nazwa
   ze stopki zgadzała się z nazwą z katalogu — dlatego adres jest sprawdzony, a nie
   zgadnięty z nazwy jednostki.
3. **Witryny parków i komend rybackich** — adres e-mail z odsyłacza `mailto`, wyłącznie
   gdy domena adresu zgadza się z domeną witryny albo gdy skrzynka jest ogólna
   (sekretariat, biuro, kontakt). Nazwisko pracownika nie było brane.
4. **Baza produkcyjna, tylko do odczytu** — kod TERC gminy siedziby oraz brzmienie nazw
   jednostek nadrzędnych (dyrekcje regionalne, urzędy wojewódzkie, ministerstwo).

Adresy sieciowe źródeł dopisano do `kod/aktualizacja/zrodla.tsv`.

## Przynależność nadleśnictwa do dyrekcji regionalnej

Katalog Podmiotów Publicznych nie prowadzi pola jednostki nadrzędnej. Rozstrzyga
czterocyfrowy numer jednostki w adresie skrytki ePUAP (`/PGL_LP_0304/SkrytkaESP`):
jego dwie pierwsze cyfry to numer dyrekcji regionalnej. Odwzorowanie numeru na
dyrekcję nie zostało założone z góry, tylko sprawdzone na danych — dla 256 nadleśnictw,
które w katalogu mają adres witryny, zestawienie numeru z poddomeną dyrekcji dało
odwzorowanie jeden do jednego bez ani jednego wyjątku. Tam, gdzie skrytka numeru nie
zawiera, rozstrzygała poddomena witryny.

Wynik: **429 na 429 nadleśnictw ma jednostkę nadrzędną**, a nazwa dyrekcji jest
przepisana dokładnie tak, jak stoi w bazie (wraz z „we Wrocławiu"). Po wczytaniu
wszystkie 429 kart wiążą się numerem z istniejącą kartą dyrekcji.

Rozkład: Katowice 38, Szczecin 35, Wrocław 33, Białystok 31, Olsztyn 31, Szczecinek 30,
Toruń 27, Krosno 26, Poznań 25, Lublin 25, Radom 23, Piła 20, Zielona Góra 20, Łódź 19,
Kraków 16, Gdańsk 15, Warszawa 14.

## Pokrycie pól

| Pole | Nadleśnictwa (429) | Parki narodowe (23) | Parki krajobrazowe (52) | PSR (12) |
| --- | ---: | ---: | ---: | ---: |
| ulica, kod, miejscowość | 429 | 23 | 52 | 12 |
| województwo, powiat, gmina | 429 | 23 | 52 | 12 |
| telefon | 429 | 23 | 46 | 12 |
| e-mail | 342 | 3 | 12 | 1 |
| www | 387 | 22 | 40 | 6 |
| ePUAP | 429 | 23 | 30 | 12 |
| e-doręczenia | 429 | 23 | 40 | 12 |
| NIP | 429 | 23 | 31 | 12 |
| REGON | 429 | 23 | 35 | 12 |
| TERYT siedziby | 135 | 15 | 22 | 9 |
| jednostka nadrzędna | 429 | 23 | 0 | 12 |
| obszar (właściwość) | 273 | 0 | 0 | 12 |

## Przyjęte założenia

* **`grupa` i `rodzaj`.** Dyrekcje regionalne Lasów Państwowych stoją w bazie w grupie
  „Administracja" (gałąź `223_51`), więc nadleśnictwa trafiają do tej samej grupy,
  do nowej gałęzi `lasy_nadlesnictwa` o podgrupie „Lasy Państwowe" i rodzaju
  „Nadleśnictwa". Parki i straż rybacka dostają podgrupę „Ochrona przyrody"
  i gałęzie `lasy_parki_narodowe`, `lasy_parki_krajobrazowe`, `lasy_straz_rybacka`.
  **To cztery nowe gałęzie katalogu** — w bazie nie było żadnej, która by je mieściła.
  Rozważaliśmy grupę „Instytucje spoza drzewa katalogowego", gdzie stoją między innymi
  regionalne dyrekcje ochrony środowiska, ale rozdzieliłaby ona nadleśnictwo od jego
  dyrekcji regionalnej — a to jest właśnie ta hierarchia, którą zlecenie kazało domknąć.
* **`obszar`.** Zasięg nadleśnictwa nie pokrywa się z podziałem gminnym, więc jest
  zapisany słowem, tak jak stoi na stronie jednostki (zwykle: województwo, powiaty,
  wykaz gmin). Moduł wczytujący kładzie go w tablicy `wlasciwosc` z rodzajem obszaru
  „zasięg terytorialny jednostki" i **bez kodu TERYT**, bo żaden kod tego obszaru nie
  opisuje. Komendom rybackim wpisano „obszar województwa …" — to wynika wprost z ustawy
  o rybactwie śródlądowym, nie z danych teleadresowych.
* **`teryt_siedziby`.** Wypełniany wyłącznie wtedy, gdy trójka województwo-powiat-gmina
  wskazuje w bazie dokładnie jeden kod. Tam, gdzie gmina miejska i gmina wiejska noszą
  tę samą nazwę w tym samym powiecie, sam katalog nie pozwala ich rozróżnić i pole
  zostaje puste. Stąd niskie pokrycie (181 na 516) — celowe, zgodnie ze zleceniem.
* **Zapis nazw.** Katalog podaje nazwy wersalikami; przepisano je na zapis zwykły
  (słowa „w", „we", „z", „im.", „ds." małą literą). Dla nadleśnictw, których stronę
  udało się odczytać, nazwa pochodzi ze stopki witryny, czyli od samej jednostki.
* **Numery telefonów.** Katalog podaje sam ciąg cyfr; dziewięciocyfrowe przepisano na
  zapis `+48 nn nnn nn nn` (432 numery). Numery o innej długości zostawiono w brzmieniu
  źródłowym, bez prostowania — nie ma podstawy, by zgadywać, która cyfra jest zbędna.
* **Jednostki nadrzędne poza Lasami.** Parkom narodowym wpisano „Ministerstwo Klimatu
  i Środowiska" (park narodowy jest państwową osobą prawną nadzorowaną przez ministra
  właściwego do spraw środowiska), komendom rybackim — właściwy urząd wojewódzki.
  Parkom krajobrazowym **nie wpisano nikogo**: prowadzi je samorząd województwa, a nazwa
  jednostki prowadzącej nie wynika z żadnego pola katalogu i nie zgadujemy jej.
* **Jedna poprawka nazwy.** Katalog prowadzi pozycję „CHOJNOWSKI PARK NARODOWY"
  w podtypie parków krajobrazowych. Chojnowski Park Krajobrazowy parkiem narodowym nie
  jest; nazwę zapisano poprawnie, bo błąd w nazwie organu w bazie dla prawnika jest
  gorszy niż wierność cudzej literówce.

## Czego nie udało się zdobyć i dlaczego

* **E-mail 87 nadleśnictw.** Dla 354 z 429 nadleśnictw udało się odczytać stopkę
  witryny; dla reszty witryna nie odpowiedziała, stoi pod adresem nieodgadnionym
  z nazwy albo ma stopkę w innym układzie. Katalog Podmiotów Publicznych w ogóle nie
  prowadzi pola e-mail. Adresy w Lasach Państwowych układają się wprawdzie wedle wzoru
  `nazwa@dyrekcja.lasy.gov.pl`, ale **nie zostały dopisane z wzoru** — to byłby domysł.
* **E-mail większości parków i komend rybackich.** Ich witryny w większości chowają
  adres w obrazku albo w skrypcie; z 68 witryn udało się odczytać 17 adresów.
* **Parki krajobrazowe: 52 zamiast ok. 120.** W Polsce jest ok. 125 parków
  krajobrazowych, ale park krajobrazowy sam w sobie jest formą ochrony przyrody, a nie
  jednostką organizacyjną — obsługuje go wojewódzki zespół parków krajobrazowych.
  Własną tożsamość podmiotową (REGON, NIP, skrytkę) ma tylko 52 z nich i tyle prowadzi
  Katalog Podmiotów Publicznych. Zbiór obejmuje więc wszystkie wojewódzkie zespoły
  i dyrekcje oraz te parki i oddziały, które są odrębnymi podmiotami. Pozostałych nie
  dopisano, bo nie są jednostkami, do których kieruje się pismo.
* **Państwowa Straż Rybacka: 12 zamiast 16.** W czterech województwach straż rybacka
  nie jest odrębnym podmiotem — działa jako komórka urzędu wojewódzkiego i nie ma
  własnego wpisu w katalogu ani własnego REGON-u.
* **`obszar` dla 156 nadleśnictw oraz dla parków.** Podstrona `/polozenie` nie istnieje,
  jest pusta albo opisuje wyłącznie przyrodę, bez wskazania gmin i powiatów. Parki
  narodowe i krajobrazowe opisują swój obszar granicą przyrodniczą, nie administracyjną,
  więc pola nie wypełniano wcale.
* **Bank Danych o Lasach** — udostępnia wyłącznie usługi mapowe (WMS, WMTS, WFS,
  OGC API Features) z geometrią zasięgów. Nie ma tam danych teleadresowych, a rasteryzacja
  zasięgów do opisu słownego byłaby przetworzeniem, nie odczytem źródła. Nie użyto.
* **Rejestry Generalnej Dyrekcji Ochrony Środowiska** (zbiór 485 Geoserwis, 1762 dane
  RDOŚ) — prowadzą formy ochrony przyrody i dane samych RDOŚ, których baza już ma 16.
  Danych teleadresowych parków ani straży rybackiej tam nie ma. Nie użyto.

## Uwaga techniczna

Serwery `lasy.gov.pl` nie wysyłają pośredniego certyfikatu (Certum OV TLS G2 R39 CA),
więc pobieranie wymagało własnego zasobnika z dołączonym certyfikatem pośrednim.
Bez tego `curl` odrzuca połączenie jako niezweryfikowane. Dotyczy to wszystkich
poddomen Lasów Państwowych i będzie dotyczyć każdego następnego odświeżenia zbioru.
