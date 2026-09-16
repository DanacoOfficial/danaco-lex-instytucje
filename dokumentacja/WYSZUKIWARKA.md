---
name: WYSZUKIWARKA
description: Repozytorium katalogowe instytucji i osobny silnik wyszukiwania — układ grup, indeks słowny, usługa, podgląd
product: Danaco LEX — instytucje
version: 1.0.0
date: 16.09.2026
mark: silnik odrębny od API repozytorium
---

# Repozytorium katalogowe i wyszukiwarka instytucji

Druga warstwa projektu, obok bazy odpytywanej z `produkcja/biezaca/instytucje.db`.
Porządkuje instytucje wedle drzewa katalogowego (grupa → podgrupa → rodzaj) i daje
im **własny silnik wyszukiwania**: własną bazę, własny indeks i własną usługę na
porcie 8773. Nic z tego nie dotyka bazy prawa `danaco-lex` ani API na porcie 8772.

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

Każda jednostka niesie: nazwę, rodzaj katalogowy wraz z grupą i podgrupą, adres
(ulica, kod pocztowy, miejscowość), telefon, faks, adres poczty elektronicznej,
adresy stron, skrytkę ePUAP, rachunki bankowe, uwagi, adres karty źródłowej oraz
— gdy źródło je podaje — województwo i powiat wyłuskane z dopisku nazwy.
Osobno zapisane są **komórki organizacyjne** (wydziały sądów, wydziały urzędów)
z własnym adresem i łącznością oraz **powiązania** między jednostkami (na przykład
sąd odwoławczy właściwy dla danego sądu).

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

### Tabele bazy `instytucje-szukaj.db`

| Tabela | Zawartość |
|---|---|
| `katalog` | drzewo katalogowe: grupa, podgrupa, rodzaj, kolejność, liczba kart |
| `instytucje` | karty jednostek wraz z polami rozebranymi i treścią karty |
| `komorki` | komórki organizacyjne przypisane do jednostki |
| `powiazania` | odesłania między jednostkami |
| `slowa` | indeks słowny: klucz, jednostka, waga |
| `slowa_pelne` | pełne słowa nazw, miejscowości i rodzajów — podpowiedzi |
| `szukaj` | indeks pełnotekstowy FTS5 |

## Usługa

`danaco-instytucje-szukaj.service`, port 8773, nasłuch domyślnie na 127.0.0.1.
Token w nagłówku `X-Danaco-Szukaj-Token` (zmienna `DANACO_SZUKAJ_TOKEN`); pusty
token dopuszczalny wyłącznie przy nasłuchu na pętli zwrotnej.

| Trasa | Zwraca |
|---|---|
| `/zdrowie` | stan procesu, bez dotykania bazy |
| `/stan` | liczby kart, rodzajów, wpisów indeksu, rozkład grup |
| `/katalog` | drzewo katalogowe z liczbą kart w rodzaju |
| `/szukaj` | wyniki wraz z fasetami: `q`, `tree`, `grupa`, `miejscowosc`, `limit`, `offset` |
| `/podpowiedz` | podpowiedzi nazw do pola wyszukiwania |
| `/instytucja` | karta wraz z komórkami i powiązaniami |

## Jak odtworzyć

```
cd /danaco/projekty/danaco-lex-instytucje
python3 kod/pobieranie/pobierz_drzewo.py --wyjscie robocza/zrodla/<dzień>-lex-drzewo
kod/szukaj/zbuduj_wszystko.sh robocza/zrodla/<dzień>-lex-drzewo
```

Pobranie jest wznawialne: liść z plikiem `<tree>.jsonl.gotowe` pomija się przy
kolejnym uruchomieniu. `zbuduj_wszystko.sh` składa bazę indeksu, wykazy TSV,
podgląd do klikania oraz dwa raporty kontrolne — pokrycia wobec bazy zastanej
i sprawności samego indeksu.

## Podgląd

`wytwor/podglad-katalog/index.html` — drzewo katalogowe po lewej, wykaz i karty
po prawej, wyszukiwarka działająca bez serwera (ta sama zasada kluczy słownych,
policzona po stronie przeglądarki). Podgląd indeksuje nazwę, miejscowość, rodzaj
i grupę — bez pozostałej treści karty, dlatego bywa nieco węższy od usługi.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group
