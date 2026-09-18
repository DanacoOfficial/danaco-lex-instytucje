---
name: ASYSTENT
description: Kontrakt dla asystenta na platformie docelowej — manifest narzędzi, słownik spraw, otwarcia rozmowy i zasada gruntowania odpowiedzi
product: Danaco LEX — instytucje
version: 1.0.0
date: 17.09.2026
mark: obowiązujący
---

# Asystent nad repozytorium instytucji — kontrakt

## Podział pracy: co jest tutaj, a co na platformie

Asystent rozmawiający z człowiekiem stoi **na platformie** (e-kancelaria,
danaco-lex.pl). Tam jest okno czatu, historia rozmowy, klucz do modelu,
uwierzytelnienie użytkownika, rozliczanie zużycia i obowiązki wobec danych
osobowych. Tego wszystkiego w bazie nie ma i mieć nie powinna: są to rzeczy
sesyjne i zmienne, a baza jest aktywem zbywalnym, którego nie wolno związać
z jedną platformą ani z jednym dostawcą modelu.

W bazie leży **kontrakt**, z którego asystent korzysta:

| co | gdzie | po co |
|---|---|---|
| manifest narzędzi | `GET /narzedzia` | definicje funkcji do podania modelowi |
| słownik spraw | `GET /slownik`, tablica `opisy_rodzajow` | 188 rodzajów opisanych tym, co się w nich załatwia, wraz z nazwami potocznymi |
| otwarcia rozmowy | `GET /otwarcia` | powitanie i propozycje, zanim użytkownik cokolwiek napisze |
| wyjaśnienie pustki | pola `przyczyna`, `podpowiedzi`, `bliskie_nazwy` w odpowiedzi `/szukaj` | dlaczego nie ma wyniku i czym zapytać dalej |

## Zasada nadrzędna: model nie odpowiada z siebie

Model **woła narzędzia i streszcza to, co zwróciła baza**. Nie uzupełnia
odpowiedzi własną wiedzą o polskiej administracji i nie zgaduje adresów ani
właściwości. Przy każdej wskazanej instytucji podaje `id` karty — po to, żeby
człowiek mógł sprawdzić źródło, a platforma zbudować odnośnik.

Druga zasada: **nie wkładaj zdania w parametr `q`**. Wyszukiwarka pracuje na
słowach nazwy, miejscowości i rodzaju. Pytanie „gdzie wyrobię dowód osobisty
w Poznaniu" rozkłada się na `slownik_rodzajow(q="dowód")` → `Urzędy gmin`,
a potem `szukaj_instytucji(rodzaj="Urzędy gmin", miejscowosc="Poznań")`.
Gdy model tego nie zrobi, baza mu to powie w polu `przyczyna`.

## Wzorzec rozmowy

```
1.  otwarcie             GET /otwarcia
                         → powitanie + 5 propozycji, każda z gotowym wywołaniem

2.  użytkownik opisuje sprawę, nie instytucję
                         GET /slownik?q=<słowa ze sprawy>
                         → rodzaje wraz z „sprawy" i nazwami potocznymi

3.  wyszukanie           GET /szukaj?rodzaj=…&miejscowosc=…
                         → karty skrócone + fasety do zawężenia
                         → przy zerze: przyczyna + podpowiedzi + bliskie_nazwy

4.  karta                GET /instytucja?id=…
                         → adres, kontakt, kierownictwo, właściwość,
                           podstawy prawne, sciezka_odwolawcza

5.  pytanie o miejsce    GET /wlasciwe?kod=… albo ?gmina=… albo ?teryt=…
                         → komplet organów właściwych dla adresu

6.  do pisma             GET /eksport?postac=blok&id=…
                         → blok adresowy gotowy do wklejenia
```

## Ścieżka odwoławcza — najmocniejsza odpowiedź, jaką baza daje

Karta niesie pole `sciezka_odwolawcza`: warianty, a w każdym kroki. Każdy krok
ma organ (piastuna, nie urząd obsługujący), tryb, podstawę prawną i stopień
pewności. Asystent **cytuje to wprost** i nie dopowiada terminów ani skutków —
termin zaskarżenia jest w tablicy `terminy_zaskarzenia`, a nie w głowie modelu.

Pole `pewnosc` mówi, jak mocne jest wskazanie:

| wartość | znaczenie dla odpowiedzi |
|---|---|
| `z przepisu` | droga wynika wprost z ustawy — można podać stanowczo |
| `zależne od rodzaju sprawy` | trzeba zastrzec, że zależy od tego, czego dotyczy rozstrzygnięcie |
| `nieustalona` | organu nie ustalono — powiedz o tym wprost, nie zgaduj |

## Czego asystent nie robi

* nie udziela porady prawnej — podaje organ, drogę i podstawę, nie ocenę sprawy;
* nie wymyśla instytucji, adresów ani osób;
* nie wyszukuje po nazwisku osoby jako funkcji — wyszukiwanie prowadzi się po
  danych instytucji (decyzja Operatora);
* nie obiecuje kompletności tam, gdzie jej nie ma: ścieżkę odwoławczą ma 77,8 %
  kart, właściwość miejscową 53,4 %, podstawę prawną ELI 4,4 %. Gdy karta ich
  nie ma, asystent mówi „baza tego nie zawiera", a nie uzupełnia z siebie.

## Wersjonowanie

`GET /narzedzia` zwraca pole `wersja` (dziś `1.1.0`). Platforma pobiera manifest
na starcie sesji i porównuje wersję; zmiana wersji znaczy, że zestaw narzędzi
się zmienił i trzeba przeładować definicje funkcji. Trasa dołożona bez wpisu
w manifeście jest dla asystenta niewidoczna — pilnuje tego test
`kod/szukaj/testy/test_asystent.py::test_manifest_zgadza_sie_z_trasami_uslugi`.

## Dostęp

Usługa nasłuchuje na `127.0.0.1:8773` i **dziś pracuje bez tokenu** — broni jej
wyłącznie nasłuch na pętli zwrotnej. Przed wystawieniem platformie trzeba
ustawić `DANACO_SZUKAJ_TOKEN` w jednostce systemowej: wtedy usługa wymaga
nagłówka `X-Danaco-Szukaj-Token`. Ruch z platformy prowadzi się przez bramę,
nie wprost — tak samo jak przy usłudze 8772.

## Liczby, które asystent musi znać

Manifest niesie je w polach `sufity`, `bledy` i `stronicowanie`: `q` do 200
znaków i 12 członów, `limit` do 200, `offset` do 10 000, `ile` do 100.
Stronicowanie: `offset += limit`, dopóki `offset + limit < liczba`.

Uwaga o liczbie rodzajów: słownik ma **188** rodzajów, a `/stan` podaje
**189 gałęzi** drzewa — „Izby komornicze" stoją w dwóch gałęziach naraz
(pod sądami i pod korporacjami zawodowymi). To nie jest sprzeczność: jedno
liczy rodzaje, drugie gałęzie.

## Co zostaje do zrobienia po stronie platformy

1. okno czatu zamiast pola wyszukiwania, z propozycjami z `/otwarcia`;
2. pętla wywołań narzędzi wokół modelu (definicje funkcji z `/narzedzia`);
3. wyświetlanie kart z odnośnikiem po `id` i przyciskiem eksportu do pisma;
4. dziennik rozmów i zgody użytkownika — po stronie platformy, nie bazy;
5. dobór modelu i limit zużycia.

Baza nie narzuca żadnego z tych wyborów i nie zawiera ani jednego odwołania do
dostawcy modelu.
