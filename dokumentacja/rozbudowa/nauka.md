# Raport zadania — uczelnie publiczne, instytuty, komisje egzaminacyjne

Klucz zbioru: `nauka`
Zbiór: `robocza/zrodla/2026-09-17-rozbudowa/nauka.jsonl`
Moduł zbierający: `kod/pobieranie/nauka.py`
Pobrania źródłowe: `robocza/zrodla/2026-09-17-rozbudowa/nauka-pobrania/`
Data zebrania: 2026-09-17

## 1. Ile zebrano

Zbiór ma **305 rekordów**, wszystkie jako karty jednostek — żaden z tych podmiotów
nie jest komórką innego urzędu, każdy ma odrębną osobowość prawną i własny REGON.

| Rodzaj | Kart |
| --- | ---: |
| Uczelnie publiczne | 136 |
| Instytuty badawcze | 94 |
| Instytuty Polskiej Akademii Nauk | 67 |
| Okręgowe komisje egzaminacyjne | 8 |

Zlecenie zakładało około 320 kart. Różnica bierze się z tego, że wykaz urzędowy
zna dziś mniej instytutów badawczych, niż zakładano (94 zamiast około 100), a więcej
uczelni publicznych (136 zamiast około 130). Żadnego rekordu nie dołożono ani nie
usunięto, żeby zbliżyć się do liczby z zlecenia.

Wewnątrz rodzaju „Instytuty badawcze” mieszczą się trzy urzędowe kategorie POL-on:
70 instytutów badawczych, 23 instytuty Sieci Badawczej Łukasiewicz (jeden — Centrum
Łukasiewicz — pominięty jako już obecny w bazie) oraz 1 międzynarodowy instytut
naukowy. Wszystkie trzy są państwowymi osobami prawnymi prowadzącymi badania na
zlecenie organu nadzorującego; rozdzielanie ich na trzy rodzaje rozdrobniłoby katalog
bez pożytku dla korzystającego. Podział jest odtwarzalny z pola `jednostka_nadrzedna`:
instytuty Łukasiewicza mają w nim „Centrum Łukasiewicz”, pozostałe — ministerstwo.

Uczelnie publiczne to 104 uczelnie akademickie i 32 zawodowe (w tym państwowe akademie
nauk stosowanych). Akademie wojskowe i uczelnie służb państwowych POL-on liczy do
uczelni publicznych i tak też trafiły do zbioru — nie ma dla nich osobnej kategorii
urzędowej, więc nie tworzono jej sztucznie.

## 2. Nowe gałęzie katalogu

Zapytanie do tabeli `katalog` pokazało, że **żaden z czterech rodzajów nie istnieje
dziś w bazie**. Zapytanie do tabeli `karty` potwierdziło, że nauka jest w repozytorium
niemal nieobecna: „Uniwersytet” daje 4 trafienia, wszystkie poboczne (3 komisje
bioetyczne przy uczelniach, 1 muzeum uniwersyteckie), „Politechnika” — zero,
„Akademia” — jedno trafienie, sama Polska Akademia Nauk.

Proponowane nazwy rodzajów, wszystkie w **nowej grupie „Nauka i szkolnictwo wyższe”**:

- `Uczelnie publiczne`
- `Instytuty Polskiej Akademii Nauk`
- `Instytuty badawcze`
- `Okręgowe komisje egzaminacyjne`

Grupa jest nowa, bo w katalogu nie było dla nauki żadnej gałęzi, a worek „Instytucje
spoza drzewa katalogowego” został właśnie rozdzielony na grupy dziedzinowe. Uczelnia
publiczna i instytut badawczy to osobna dziedzina prawa (ustawa — Prawo o szkolnictwie
wyższym i nauce, ustawa o instytutach badawczych), więc trafiają do własnej grupy,
a nie do cudzej.

Nazwy idą za brzmieniem ustawowym, nie za skrótem potocznym, i za wzorem nazw już
w katalogu obecnych (liczba mnoga, bez przymiotnika „państwowe”, który w tej grupie
nie odróżnia niczego).

## 3. Skąd wzięte

**Wykaz instytucji POL-on** udostępniany otwarcie przez RAD-on jest jedynym źródłem,
które kwalifikuje podmiot urzędowo: mówi, czy uczelnia jest publiczna, niepubliczna
czy kościelna, i czy instytut jest instytutem PAN, instytutem badawczym, instytutem
Sieci Łukasiewicz czy międzynarodowym instytutem naukowym. Bez niego rozdzielenie
instytutów PAN od instytutów badawczych nie byłoby możliwe: Katalog Podmiotów
Publicznych wrzuca 60 instytutów z członem „Polskiej Akademii Nauk” w nazwie do typu
„instytuty badawcze”, a siedem innych do typu „instytucje naukowe”. POL-on podaje też
nazwę w brzmieniu z aktu powołującego — nie trzeba jej odtwarzać z wersalików —
oraz adres poczty elektronicznej, którego Katalog w ogóle nie ma.

Pobrano wszystkie **837 instytucji** wykazu, stronami po 50, i zapisano je w katalogu
`nauka-pobrania/strony/`. Punkt RAD-on bywa milknie w trakcie odpowiedzi, więc
pobieranie jest wznawialne, a każda strona ląduje na dysku osobno.

**Katalog Podmiotów Publicznych** (plik `robocza/zrodla/2026-09-17-kpp/export_gov.csv`)
dokłada to, czego POL-on nie prowadzi: powiat i gminę siedziby oraz adres do
e-doręczeń. Dowiązanie idzie **wyłącznie po numerze REGON** — jedynym identyfikatorze
wspólnym obu wykazom. Dowiązania po nazwie świadomie nie ma: nazwy w Katalogu bywają
skrócone i zapisane wersalikami, a fałszywe dowiązanie wstawiłoby do karty cudzy adres.
Dowiązanie powiodło się dla **295 z 297** rekordów pochodzących z POL-on.

**Okręgowe komisje egzaminacyjne** nie należą do systemu szkolnictwa wyższego i nauki,
więc w POL-on ich nie ma. Pochodzą w całości z Katalogu Podmiotów Publicznych, gdzie
typ „komisje egzaminacyjne” liczy dokładnie 8 czynnych pozycji — wszystkie osiem to
komisje okręgowe i wszystkie osiem weszło do zbioru.

## 4. Pokrycie pól

Liczby dotyczą 305 rekordów.

| Pole | Wypełnione | Uwaga |
| --- | ---: | --- |
| nazwa, rodzaj, grupa | 305 | |
| ulica, kod pocztowy, miejscowość, województwo | 305 | |
| powiat, gmina | 303 | brak dla 2 instytutów bez dowiązania do Katalogu |
| telefon | 303 | |
| www | 303 | |
| nip | 303 | |
| epuap | 301 | |
| regon | 304 | brak dla 1 instytutu — POL-on nie podaje |
| jednostka_nadrzedna | 299 | punkt 5 |
| email | 295 | brak dla 8 komisji i 2 instytutów — punkt 5 |
| edoreczenia | 295 | 10 podmiotów nie ma adresu ADE w żadnym z wykazów |
| zrodlo | 305 | |
| **teryt_siedziby** | **0** | żadne z dwóch źródeł nie podaje kodu TERYT |
| obszar | 305 | właściwość opisowa rodzaju — punkt 5 |

Rozkład wedle rodzaju (kolumny: powiat / telefon / email / www / ePUAP / e-doręczenia
/ NIP / REGON / jednostka nadrzędna):

| Rodzaj | Kart | Pokrycie |
| --- | ---: | --- |
| Uczelnie publiczne | 136 | 136 / 136 / 136 / 136 / 135 / 135 / 136 / 136 / 136 |
| Instytuty PAN | 67 | komplet we wszystkich dziewięciu polach |
| Instytuty badawcze | 94 | 92 / 92 / 92 / 92 / 91 / 85 / 92 / 93 / 88 |
| Okręgowe komisje egzaminacyjne | 8 | 8 / 8 / **0** / 8 / 8 / 8 / 8 / 8 / 8 |

## 5. Czego nie udało się zdobyć i dlaczego

**Kod TERYT siedziby — brak dla wszystkich 305 kart.** Ani POL-on, ani Katalog
Podmiotów Publicznych nie podają kodu TERYT. Dałoby się go wyprowadzić z pary
województwo–gmina przez porównanie z kartami gmin w bazie, ale Katalog wpisuje
w pole gminy nazwę dzielnicy dla miast na prawach powiatu („Mokotów”, „Wrocław-Krzyki”,
„Kraków-Nowa Huta”), a dzielnica nie jest gminą. Dopasowanie po nazwie dałoby
w tych przypadkach kod cudzej jednostki. Pole zostało puste.

**Pole `obszar` — właściwość opisowa, nie miejscowa.** Uczelnia publiczna i instytut
nie mają właściwości miejscowej: działają w całym kraju. Pole mówi więc, czym jednostka
się zajmuje („szkolnictwo wyższe — kształcenie, sprawy studenckie, stopnie naukowe”,
„badania naukowe i prace rozwojowe na rzecz organu nadzorującego”), co jest zgodne
z opisem pola w zleceniu. Zasięgu terytorialnego okręgowych komisji egzaminacyjnych
żadne z dwóch źródeł nie podaje, a wyliczanie go z pamięci byłoby zgadywaniem —
w tych ośmiu kartach pole odsyła do rozporządzenia w sprawie obszarów właściwości
komisji. Do uzupełnienia osobnym przebiegiem z treści rozporządzenia.

**Poczta elektroniczna komisji egzaminacyjnych — brak dla wszystkich 8.** Katalog
Podmiotów Publicznych nie ma kolumny z adresem poczty, a komisji nie ma w POL-on.
Odczyt stron podmiotowych ośmiu komisji dał jednoznaczny adres instytucjonalny tylko
dla trzech (Jaworzno, Łomża, Łódź), dla jednej dwa równorzędne adresy (Warszawa),
a dla czterech żadnego — strony podają formularz zamiast adresu. Pole zostawiono
puste **dla wszystkich ośmiu**, zamiast wypełniać połowę z odczytu strony, a połowę
zostawiać pustą: zbiór połowicznie uzupełniony z innego źródła niż pozostałe
297 rekordów byłby dla korzystającego mylący.

**Jednostka nadrzędna — brak dla 6 instytutów badawczych.** POL-on wskazuje przy nich
organ, który dziś nie istnieje: „Minister Energii” (4 instytuty) i „Minister
Gospodarki” (2). Dział administracji rządowej został od tego czasu przeniesiony,
ale wykaz tego nie odnotował. Zgadywanie następcy prawnego byłoby przypisaniem
instytutu do ministerstwa na podstawie domysłu, więc pole zostało puste. Dotyczy to
kart: „Poltegor-Instytut” Instytut Górnictwa Odkrywkowego, Główny Instytut Górnictwa —
Państwowy Instytut Badawczy, Instytut Fizyki Plazmy i Laserowej Mikrosyntezy, Instytut
Technologii Paliw i Energii, Centralny Ośrodek Badawczo-Rozwojowy Przemysłu Izolacji
Budowlanej, Ośrodek Badawczo-Rozwojowy Budowy Urządzeń Chemicznych CEBEA.

**REGON — brak dla 1 instytutu** (Ośrodek Badawczo-Rozwojowy Budowy Urządzeń
Chemicznych CEBEA): POL-on go nie podaje, a bez REGON-u nie ma czym dowiązać wpisu
do Katalogu. Ten sam rekord i Centralny Ośrodek Badawczo-Rozwojowy Przemysłu Izolacji
Budowlanej to jedyne dwa, dla których nie ma powiatu i gminy.

## 6. Uczelnie niepubliczne — ile pominięto

Zgodnie ze zleceniem uczelnie niepubliczne zostały poza zbiorem. Pominięto:

- **192 czynne uczelnie niepubliczne**,
- **17 czynnych uczelni kościelnych**,

czyli **209 czynnych uczelni niepublicznych łącznie**. Licząc wszystkie wpisy wykazu
bez względu na stan działalności (także zlikwidowane i przekształcone), POL-on prowadzi
ich 398.

Poza zbiorem zostały ponadto, jako niemieszczące się w zakresie zadania:

- **60 podmiotów kwalifikowanych w POL-on jako „inna instytucja naukowa”** — to worek,
  w którym leżą muzea, biblioteki i szpitale prowadzące badania. Część z nich ma już
  w bazie własne rodzaje (muzea rejestrowe, instytucje kultury);
- **3 federacje podmiotów systemu szkolnictwa wyższego i nauki**;
- **Polska Akademia Umiejętności** — odrębna kategoria urzędowa, ani uczelnia,
  ani instytut;
- **54 podmioty nieczynne** w rodzajach objętych zbiorem: 37 przekształconych,
  9 wykreślonych z wykazu, 8 zlikwidowanych.

## 7. Powtórzenia z bazą produkcyjną

Przed zapisem każdy rekord porównano z nazwami kart w bazie produkcyjnej (porównanie
po nazwie sprowadzonej do samych liter i cyfr, bez znaków diakrytycznych). Wykryto
i pominięto **2 powtórzenia**:

- **Centrum Łukasiewicz** — jest już w bazie jako karta rodzaju „Urzędy centralne”;
- **Muzeum i Instytut Zoologii Polskiej Akademii Nauk** — jest już w bazie jako karta
  rodzaju „Muzea wpisane do Państwowego Rejestru Muzeów”, choć jest zarazem instytutem
  PAN. Karta pozostaje tam, gdzie jest; przy wczytaniu warto rozważyć dopisanie jej
  drugiego klucza `tree`, bo tabela `karty_katalog` na to pozwala.

**Centralna Komisja Egzaminacyjna nie weszła do zbioru** — jest w bazie od dawna jako
„Centralna Komisja Egzaminacyjna w Warszawie”, rodzaj „Urzędy centralne”. Ośmiu
komisjom okręgowym wpisano ją jako `jednostka_nadrzedna`, dokładnie w tym brzmieniu.

## 8. Przyjęte założenia

1. **Rodzaj podmiotu bierze się z kwalifikacji urzędowej, nie z nazwy.** O tym, że
   dany instytut jest instytutem PAN, rozstrzyga pole `siTypeName` wykazu POL-on,
   a nie człon „Polskiej Akademii Nauk” w nazwie. Odwrotnie też: jednostki pomocnicze
   PAN, które ten człon w nazwie mają (zakłady doświadczalne, dom zjazdów, dom seniora),
   instytutami nie są i do zbioru nie weszły.
2. **Do zbioru wchodzi tylko podmiot o stanie „Działająca”.** Przekształcony,
   zlikwidowany i wykreślony z wykazu — nie.
3. **Jednostka nadrzędna to nazwa karty urzędu, nie nazwa organu.** POL-on podaje
   organ („Minister Zdrowia”); pole trzyma nazwę karty, jaka jest w bazie
   („Ministerstwo Zdrowia”). Dla instytutów PAN wpisano dokładnie „Polska Akademia
   Nauk” — takie brzmienie ma karta o identyfikatorze 1069. Dla instytutów Sieci
   Badawczej Łukasiewicz — „Centrum Łukasiewicz”, karta 13564.
4. **Adres strony sprowadzono do postaci `https://` z nazwą hosta małymi literami.**
   Oba wykazy zapisują adres różnie: raz wersalikami (`WWW.OKE.KRAKOW.PL`), raz ze
   schematem `http`, raz bez schematu. Nazwa hosta jest nieczuła na wielkość liter,
   a schemat nie zmienia adresu, tylko sposób połączenia.
5. **Numer telefonu odczytujemy w całości, a gdy się nie składa — po częściach.**
   Fragment, który nie tworzy poprawnego numeru dziewięciocyfrowego, przepada. Jeden
   wpis POL-on (Instytut Matki i Dziecka, `22, 3277305, 332`) nie dał się odczytać
   wcale; numer wzięto wtedy z Katalogu Podmiotów Publicznych.
6. **Adres do e-doręczeń przyjęto tylko w kształcie `AE:PL-xxxxx-xxxxx-XXXXX-nn`.**
   Wartość o innym kształcie zostaje pustym polem.
7. **Przedrostek „ul.” usunięto z nazwy ulicy**, człony „Plac” i „Aleja” zostawiono
   i sprowadzono do postaci pełnej — są częścią nazwy własnej.

## 9. Jak powtórzyć

```
cd kod/pobieranie
python3 nauka.py \
  --polon   ../../robocza/zrodla/2026-09-17-rozbudowa/nauka-pobrania/polon_institutions.json \
  --katalog ../../robocza/zrodla/2026-09-17-kpp/export_gov.csv \
  --baza    ../../produkcja/biezaca/instytucje.db \
  --wynik   ../../robocza/zrodla/2026-09-17-rozbudowa/nauka.jsonl
```

Baza otwierana jest wyłącznie do odczytu (`mode=ro`). Moduł nie zapisuje niczego
poza wskazanym plikiem zbioru.
