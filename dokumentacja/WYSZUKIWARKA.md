---
name: WYSZUKIWARKA
description: Repozytorium katalogowe instytucji i osobny silnik wyszukiwania — układ grup, indeks słowny, usługa, podgląd
product: Danaco LEX — instytucje
version: 1.0.0
date: 16.09.2026
mark: jedna baza, dwie warstwy, osobny silnik wyszukiwania
---

# Repozytorium katalogowe i wyszukiwarka instytucji

Projekt prowadzi **jedną bazę** — `produkcja/biezaca/instytucje.db` — o dwóch
warstwach w jednym pliku:

| Warstwa | Tabele | Kto czyta |
|---|---|---|
| zastana | `jednostki`, `urzedy`, `wydzialy`, `osoby_funkcyjne`, `wlasciwosc_miejscowa`, `urzedy_*`, `szukaj` | API repozytorium na porcie 8772 (bez zmian) |
| scalona | `katalog`, `karty`, `komorki`, `osoby`, `wlasciwosc`, `rachunki`, `powiazania`, `slowa`, `karty_szukaj` | wyszukiwarka na porcie 8773 |

Warstwa scalona łączy karty drzewa katalogowego z rekordami warstwy zastanej:
**<!--liczba:karty-->27 462<!--/liczba--> kart**, z czego
<!--liczba:zlozone-->22 322<!--/liczba--> powstało ze złożenia obu źródeł,
a <!--liczba:z-drzewa-->5 140<!--/liczba--> pochodzi wyłącznie z drzewa
katalogowego. Rodzaje bazy
zastanej bez gałęzi w drzewie (kancelarie notarialne, USC, ośrodki pomocy
społecznej, jednostki Policji i dalsze) tworzą grupę „Instytucje spoza drzewa
katalogowego”. Przyporządkowanie prowadzi `kod/scalanie/mapa_rodzajow.json`.

Silnik wyszukiwania pozostaje odrębny: własny indeks, własne trasy, własny port.
Nic z tego nie dotyka bazy prawa `danaco-lex`.

## Układ katalogu

Dziesięć grup głównych, 119 rodzajów katalogowych:

| Grupa | Rodzajów |
|---|---:|
| Sądy i komornicy | 16 |
| Prokuratury | 4 |
| Krajowa administracja skarbowa | 5 |
| Administracja | 25 |
| Instytucje działalności gospodarczej | 20 |
| Organy prawniczych korporacji zawodowych | 13 |
| Służby mundurowe | 11 |
| Instytucje finansowe | 13 |
| Instytucje związane z ochroną zdrowia | 5 |
| Instytucje europejskie | 7 |

Dwa rodzaje — Wojewódzkie Sztaby Wojskowe i Graniczne Stacje
Sanitarno-Epidemiologiczne — są u źródła puste; pozostają w katalogu jako gałąź
bez kart.

Podgrupy (np. „Państwowa Inspekcja Sanitarna”, „Nadzór budowlany”, „Służba
więzienna”, „Urzędy Pracy”) zachowują pośredni szczebel drzewa.

## Zakres karty

| Grupa pól | Zawartość |
|---|---|
| tożsamość | nazwa, nazwa skrócona, rodzaj katalogowy, grupa, podgrupa, rodzaj i szczebel warstwy zastanej |
| adres i łączność | ulica, kod pocztowy, miejscowość, telefon, faks, poczta elektroniczna, strony, ePUAP |
| identyfikatory | NIP, REGON, TERYT siedziby |
| położenie | województwo, powiat, gmina |
| pieniądze | rachunek bieżący i rachunki szczegółowe (1 977 rachunków urzędów skarbowych) |
| ludzie | osoby funkcyjne, z wyróżnieniem kierującego jednostką — prokuratora rejonowego, naczelnika, starosty, dziekana rady |
| struktura | komórki organizacyjne z własnym adresem, łącznością, rodzajem spraw i przewodniczącym |
| zależności | jednostka nadrzędna, jednostki podległe, jednostka odwoławcza |
| właściwość | obszar właściwości miejscowej wraz z kodem TERYT, zakres spraw |
| pochodzenie | wykaz źródeł karty i adres karty źródłowej |

**Odwołania wedle wydziału.** Dla wydziału sądu rejonowego wskazany jest nie tylko
sąd okręgowy, lecz właściwy **wydział odwoławczy** tego sądu: sprawy cywilne
i rodzinne — wydział cywilny odwoławczy, karne — karny odwoławczy, z zakresu pracy
— wydział pracy i ubezpieczeń społecznych. Wskazania nie stawia się dla wydziałów
zamiejscowych i e-Sądu, gdzie reguła ogólna nie rozstrzyga. Wskazanych wydziałów
odwoławczych: 1 828.

## Silnik wyszukiwania

Zasada: **każde słowo zapytania jest osobnym kluczem**. Słowo sprowadzamy do
postaci bez znaków diakrytycznych, obcinamy jedną polską końcówkę fleksyjną
i skracamy do sześciu znaków; klucze kojarzymy przedrostkowo. Dzięki temu:

- „sądy”, „sąd”, „sądowi” trafiają w ten sam wpis — zapytanie *sądy* zwraca wykaz sądów;
- „wrocław”, „Wrocławiu”, „WROCŁAW” dają wszystkie instytucje z Wrocławia;
- słowa zapytania łączy koniunkcja — *urząd skarbowy Kraków* zawęża wynik do jednej pozycji.

Trafność liczy się wagą pola: nazwa 8, miejscowość 6, rodzaj 5, grupa 3, adres 2,
pozostała treść karty 1. Wagi trafionych słów sumują się, przy remisie wygrywa
nazwa krótsza. Obok indeksu słownego baza ma indeks pełnotekstowy FTS5 bez znaków
diakrytycznych — do wyszukiwania frazy.

### Tabele warstwy scalonej

| Tabela | Zawartość |
|---|---|
| `katalog` | drzewo katalogowe: grupa, podgrupa, rodzaj, kolejność, liczba kart, źródło gałęzi |
| `karty` | karty jednostek — pola rozebrane, identyfikatory, wskazanie jednostki nadrzędnej |
| `komorki` | komórki organizacyjne wraz ze wskazaniem jednostki i wydziału odwoławczego |
| `osoby` | osoby funkcyjne, znacznik `kieruje` dla kierującego jednostką |
| `wlasciwosc` | obszary właściwości miejscowej i zakres spraw |
| `rachunki` | rachunki bankowe jednostki |
| `powiazania` | odesłania między jednostkami wraz z rolą |
| `slowa` | indeks słowny: klucz, jednostka, waga |
| `slowa_pelne` | pełne słowa nazw, miejscowości, rodzajów i nazwisk — podpowiedzi |
| `karty_szukaj` | indeks pełnotekstowy FTS5 |

## Usługa

`danaco-instytucje-szukaj.service`, port 8773, nasłuch domyślnie na 127.0.0.1,
baza `produkcja/biezaca/instytucje.db` — ta sama, którą czyta API repozytorium.
Token w nagłówku `X-Danaco-Szukaj-Token` (zmienna `DANACO_SZUKAJ_TOKEN`); pusty
token dopuszczalny wyłącznie przy nasłuchu na pętli zwrotnej.

| Trasa | Zwraca |
|---|---|
| `/zdrowie` | stan procesu, bez dotykania bazy |
| `/stan` | liczby kart, rodzajów, wpisów indeksu, rozkład grup |
| `/katalog` | drzewo katalogowe z liczbą kart w rodzaju |
| `/szukaj` | wyniki wraz z fasetami: `q`, `tree`, `grupa`, `miejscowosc`, `limit`, `offset` |
| `/podpowiedz` | podpowiedzi nazw do pola wyszukiwania |
| `/instytucja` | pełna karta: komórki, osoby, kierownictwo, nadrzędna, podległe, właściwość, rachunki |
| `/wlasciwe` | komplet organów właściwych dla miejsca: `teryt`, `gmina` albo `kod` |
| `/najblizej` | karty wedle odległości: `szer` i `dl` albo `teryt` gminy, `rodzaj`, `ile` |

`/wlasciwe` odpowiada słownikiem „rodzaj organu → wykaz kart", a przy każdej
karcie podaje podstawę przypisania (`właściwość miejscowa`, `powiązanie`,
`zgodność TERYT`) i pewność (`wysoka`, `średnia`, `niska`). Rodzaje, dla
których baza nie ma podstawy, wracają w `brak_danych` wraz z przyczyną —
zgadywania po najbliższej siedzibie tu nie ma. Nazwa gminy i kod pocztowy
bywają rozpięte na kilka gmin; odpowiedź ma wtedy `niejednoznaczne: true`
i sam wykaz kandydatów, bez wyboru jednego z nich.

## Odległość

Karty niosą współrzędne (`szerokosc`, `dlugosc`) wzięte z punktów adresowych
Państwowego Rejestru Granic, a przy każdej stoi `dokladnosc_polozenia`:
`punkt adresowy`, `ulica`, `miejscowosc` albo `nieustalona`. Współrzędnej
zgadywanej nie ma — karta bez rozpoznanego adresu zostaje z pustym polem.

`/najblizej` przyjmuje punkt wprost (`szer`, `dl`) albo kod TERYT gminy;
w drugim razie punktem odniesienia jest siedziba urzędu tej gminy, nie środek
obszaru — środka granic w bazie nie ma. `/szukaj` z parametrami `szer` i `dl`
dokłada do każdego wyniku `odleglosc_km`, a `porzadek=odleglosc` układa wyniki
od najbliższego.

Odległość nie rozstrzyga właściwości. Dla ZUS-u, KRUS-u, ARiMR-u, urzędów
pracy i jednostek Policji właściwość bywa faktyczna i „najbliższy" jest
odpowiedzią właściwą; dla sądów, prokuratur i urzędów skarbowych wynika
z rozporządzenia i rozstrzyga ją `/wlasciwe`. Odpowiedź `/najblizej` niesie
to zastrzeżenie w treści.

Bieg geokodowania: `python3 kod/geokodowanie/geokoduj.py --baza <baza>`.
Odpowiedzi usługi zostają w `robocza/zrodla/<dzień>-geokodowanie/`, więc bieg
powtórny — po przebudowie bazy — nie dotyka sieci.

## Jak odtworzyć

```
cd /danaco/projekty/danaco-lex-instytucje
python3 kod/pobieranie/pobierz_drzewo.py --wyjscie robocza/zrodla/<dzień>-lex-drzewo
kod/scalanie/zloz_baze.sh robocza/zrodla/<dzień>-lex-drzewo
```

Pobranie jest wznawialne: liść z plikiem `<tree>.jsonl.gotowe` pomija się przy
kolejnym uruchomieniu, a wykaz pozycji liścia zostaje w `<tree>.wykaz.json`.
Duży liść wolno pobrać równolegle — `--udzial 2/6` bierze co szóstą pozycję,
`scal_czesci.py` składa części w jeden plik.

`zloz_baze.sh` przechodzi całą drogę: warstwa katalogowa → kontrola indeksu →
kontrola pokrycia → scalenie z warstwą zastaną → kontrola scalenia → podgląd.
Całość zajmuje około 25 sekund. Scalenie jest powtarzalne: czyta z bazy wejściowej
wyłącznie tabele warstwy zastanej, więc wolno je puścić na bazie już scalonej.

## Podgląd

`wytwor/podglad-katalog/index.html` — drzewo katalogowe po lewej, wykaz i karty
po prawej, wyszukiwarka działająca bez serwera (ta sama zasada kluczy słownych,
policzona po stronie przeglądarki). Podgląd indeksuje nazwę, miejscowość, rodzaj
i grupę — bez pozostałej treści karty, dlatego bywa nieco węższy od usługi.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group
