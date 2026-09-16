# Raport — zadanie 2.2, ścieżka odwoławcza dla karty (klucz `odwolania`)

## Co zbudowane

Moduł korekty `kod/korekty/sciezki_odwolawcze.py` (interfejs jak w pozostałych:
`zastosuj(baza)` → słownik liczb, `sprawdz(baza)` → wykaz zastrzeżeń), wpięty na
końcu `KOLEJNOSC` w `kod/korekty/nanies.py`. Testy: `kod/korekty/testy/`
(conftest z bazą syntetyczną + 11 testów, zielone). `ruff check --select F,E9,B`
czysty.

Moduł zakłada dwie tablice:

**`terminy_zaskarzenia`** — słownik środków zaskarżenia. Kolumny: `tryb`,
`nazwa`, `termin`, `liczony_od`, `podstawa_prawna`, `uwaga`. Jedenaście pozycji
(odwołanie i zażalenie k.p.a., odwołanie i zażalenie z Ordynacji, skarga do WSA,
skarga kasacyjna do NSA, apelacja cywilna i karna, skarga kasacyjna i kasacja do
SN, plus pozycja `brak` dla wierszy nieustalonych). Przy każdym terminie przepis;
`liczony_od` jest osobno, bo o utracie terminu rozstrzyga zdarzenie, od którego
termin biegnie, a nie sama długość.

**`sciezki_odwolawcze`** — wiersz na (karta, wariant, krok). Kolumny:
`instytucja_id`, `wariant`, `krok`, `warunek`, `tryb`, `organ_id`,
`organ_nazwa`, `podstawa_prawna`, `pewnosc`, `uwaga`. Krok 1 to organ drugiej
instancji, kroki dalsze to droga sądowa (WSA → NSA albo apelacja → SN).

## Wynik na kopii produkcji

Kopia robocza: `.danaco/robocze/proba-odwolania-pelna.db`. Produkcji nie tknięto.

```
wierszy                      46 860
kart ze ścieżką               9 859   (z 23 899 kart w bazie)
kart nieustalonych              179
przypisań „z przepisu"       19 996
przypisań „zależne od sprawy" 25 944
kolegiów wskazanych imiennie     49   (wszystkie SKO w kraju)
powiatów bez kolegium             1   (0265 — Wałbrzych, opis niżej)
```

Rozkład pewności na kroku pierwszym: 6 670 „z przepisu", 9 152 „zależne od
rodzaju sprawy", 179 „nieustalona".

Objęte rodzaje (24): urzędy gmin, urzędy miast na prawach powiatu, urzędy
dzielnic, starostwa, urzędy stanu cywilnego, OPS / MOPS / MOPR / CUS, PCPR,
PINB, WINB, PSSE, graniczne SSE, WSSE, urzędy skarbowe (w tym wojewódzkie),
urzędy celno-skarbowe, izby administracji skarbowej, PUP i filie, sądy rejonowe,
okręgowe, apelacyjne, wojskowe garnizonowe.

## Na czym to stoi

Każdy przepis sprawdzony w tekście jednolitym pobranym z API ELI Sejmu, nie
z pamięci. Wykaz podstaw i tekstów, w których je sprawdzono:

| reguła | podstawa | tekst |
|---|---|---|
| organ jst → SKO | art. 17 pkt 1 k.p.a.; art. 1 ust. 1 u. o SKO | Dz.U. 2025 poz. 1691; Dz.U. 2018 poz. 570 |
| podatki lokalne → SKO | art. 13 § 1 pkt 3 Ordynacji | Dz.U. 2026 poz. 622 |
| starosta, sprawy arch.-budowlane → wojewoda | art. 82 ust. 3 Pr. bud. | Dz.U. 2026 poz. 524 |
| prezydent miasta na pr. powiatu — j.w. | + art. 92 ust. 1 pkt 2 i ust. 2 u.s.p. | Dz.U. 2025 poz. 1684 |
| USC → wojewoda | art. 11 ust. 2 p.a.s.c. | Dz.U. 2026 poz. 393 |
| OPS → SKO | art. 110 ust. 7 u.p.s. + art. 17 pkt 1 k.p.a. | Dz.U. 2026 poz. 639 |
| CUS → SKO | art. 110 ust. 8a u.p.s. + art. 26 u. o CUS | Dz.U. 2026 poz. 639 |
| PCPR → SKO | art. 112 ust. 5 u.p.s. + art. 17 pkt 1 k.p.a. | Dz.U. 2026 poz. 639 |
| PINB → WINB | art. 83 ust. 2 Pr. bud. | Dz.U. 2026 poz. 524 |
| WINB → GINB | art. 17 pkt 3 k.p.a. + art. 88 ust. 1 Pr. bud. | j.w. |
| PSSE i graniczny → WSSE | art. 12 ust. 2 pkt 1 u. o PIS | Dz.U. 2024 poz. 416 |
| WSSE → GIS | art. 12 ust. 2 pkt 2 u. o PIS | j.w. |
| naczelnik US / UCS → dyrektor IAS | art. 13 § 1 pkt 2 lit. a Ordynacji | Dz.U. 2026 poz. 622 |
| dyrektor IAS → ten sam organ | art. 13 § 1 pkt 2 lit. c Ordynacji | j.w. |
| PUP → wojewoda | art. 31 pkt 2 u. o rynku pracy i służbach zatrudnienia | Dz.U. 2025 poz. 620 |
| skarga do WSA / skarga kasacyjna do NSA | art. 3 § 2 pkt 1, art. 13 § 2, art. 173 § 1 p.p.s.a. | Dz.U. 2026 poz. 143 |
| sąd rejonowy → okręgowy | art. 367 § 2 k.p.c.; art. 25 § 3 k.p.k. | Dz.U. 2026 poz. 468; Dz.U. 2026 poz. 490 |
| sąd okręgowy (I inst.) → apelacyjny | art. 367 § 2 k.p.c.; art. 26 k.p.k. | j.w. |
| → Sąd Najwyższy | art. 398[1] § 1 k.p.c.; art. 519 k.p.k. | j.w. |
| wojskowy garnizonowy → wojskowy okręgowy | art. 654 § 3 k.p.k. | Dz.U. 2026 poz. 490 |

Terminy: art. 129 § 2 i art. 141 § 2 k.p.a., art. 223 § 2 i art. 236 § 2
Ordynacji, art. 53 § 1 i art. 177 § 1 p.p.s.a., art. 369 § 1 k.p.c., art. 445 § 1
k.p.k., art. 398[5] § 1 k.p.c., art. 524 § 1 k.p.k. — wszystkie odczytane
z powyższych tekstów.

**Wskazanie konkretnego SKO.** Obszary właściwości 49 kolegiów przepisane wprost
z rozporządzenia Prezesa Rady Ministrów z 17 listopada 2003 r. (Dz.U. nr 198
poz. 1925, status „obowiązujący", brak aktów zmieniających). Tablica
`SKO_OBSZARY` jest kluczowana kodem powiatu siedziby kolegium, wartością są
nazwy powiatów w brzmieniu przepisu. Moduł tłumaczy te nazwy na kody TERYT przy
użyciu kolumn `powiat` i `teryt_*` kart — wszystkie 380 kodów powiatów w bazie
rozwiązało się bez rozbieżności (licznik `nietrafione_nazwy_powiatow` = 0).
Organy wojewódzkie (wojewoda, WSA, WINB, WSSE, IAS) rozstrzygane są przez wpis
w tablicy `wlasciwosc` o rodzaju obszaru „województwo" — każdy z tych pięciu
rodzajów ma dokładnie 16 takich wpisów, po jednym na województwo, bez dubletów.
Świadomie nie użyto adresu siedziby: kilka rodzajów ma w bazie karty delegatur
i karty zapasowe w tym samym mieście.

## Założenia i granice poprawności

1. **„Zależne od rodzaju sprawy" to większość przypisań, nie margines.** Dla
   organu jst ustawa wskazuje SKO z zastrzeżeniem „chyba że ustawy szczególne
   stanowią inaczej". Nie da się z bazy odczytać, która sprawa wpada
   w zastrzeżenie, więc karta gminy, miasta i starostwa dostaje kilka wariantów
   z opisem w `warunek`, a nie jedno rozstrzygnięcie. Wariant trzeci przy gminie
   („przepis szczególny wskazuje wojewodę") jest jawnym ostrzeżeniem, nie
   wskazaniem — jego `uwaga` mówi wprost, że rozstrzyga pouczenie w decyzji.
2. **Ścieżka sądów dotyczy orzeczeń wydanych w pierwszej instancji.** Zapisano
   to w `uwaga` każdego wiersza sądowego. Od orzeczenia sądu okręgowego jako
   sądu drugiej instancji apelacja nie służy.
3. **Kierunek instancyjny sądów brany jest z powiązań roli „jednostka
   odwoławcza"**, a nie budowany drugi raz — żeby ten moduł i `odwolawczosc` nie
   rozjechały się ze sobą.
4. **Skarga kasacyjna i kasacja to środki nadzwyczajne.** Wpisano je jako krok 2,
   z uwagą o ustawowych wyłączeniach. Wiersz nie znaczy „zawsze przysługuje".
5. Moduł jest odtwarzalny: `zastosuj` czyści obie tablice i buduje je od zera,
   więc dwukrotne naniesienie nie mnoży wierszy (jest na to test).

## Czego świadomie nie zrobiono

- **Wałbrzych (powiat 0265) — jedyna luka w mapie SKO.** Rozporządzenie z 2003 r.
  wymienia przy SKO w Wałbrzychu powiat wałbrzyski, ale nie miasto Wałbrzych:
  w chwili wydania rozporządzenia Wałbrzych nie był miastem na prawach powiatu
  (status odzyskał 1 stycznia 2013 r.), a rozporządzenia nie znowelizowano.
  Faktycznie właściwe jest SKO w Wałbrzychu, ale z przepisu to nie wynika, więc
  karty w Wałbrzychu **nie dostają przypisania** — `sprawdz` zgłasza to jako
  jedyne zastrzeżenie. To świadomy wybór: lepiej luka niż wskazanie oparte na
  domyśle. Do rozstrzygnięcia przez prawnika, czy uzupełnić ręcznie.
- **Geodezja (starosta → wojewódzki inspektor nadzoru geodezyjnego)** —
  pominięta. Przepis istnieje, ale w bazie nie ma odrębnych kart wojewódzkich
  inspektorów; rodzaj „Inspekcja geodezyjna i kartograficzna" (15 kart) nie
  pokrywa się z organem z ustawy i wskazanie byłoby zgadywaniem.
- **Powiatowe zespoły do spraw orzekania o niepełnosprawności (322 karty)** —
  organem drugiej instancji jest wojewódzki zespół, którego w bazie po prostu
  nie ma jako rodzaju kart. Wymóg imiennego wskazania jednostki nie dałby się
  spełnić, więc reguły nie wprowadzono.
- **Prokuratury, Policja, straże, ZUS, KRUS, NFZ, Wody Polskie, weterynaria,
  inspekcja handlowa, ochrona środowiska i pozostałe inspekcje** — nie objęte.
  Każda ma własną ustawę ustrojową; nie sprawdzono ich tekstów, a reguła bez
  sprawdzonego przepisu nie wchodzi. To naturalny zakres następnej tury.
- **Krajowa Informacja Skarbowa** — od interpretacji indywidualnej nie służy
  odwołanie, lecz skarga wprost do WSA. Osobny wzorzec, nie wpisano.
- **Delegatury urzędów celno-skarbowych (42 karty)** — delegatura nie jest
  odrębnym organem; wskazanie prowadziłoby na manowce.

## 179 kart „nieustalona" — to nie luka reguł, to luka danych

Wszystkie 179 to karty rodzajów objętych regułą, którym brakuje TERYT,
województwa **i** jednostki nadrzędnej — nie ma po czym rozstrzygnąć
właściwości miejscowej. Rozkład: filie PUP 137, WSSE 16 (to karty zapasowe bez
adresu, dublujące 16 kart właściwych), MOPS/MOPR 14, PCPR 5, PUP 3, starostwa 3,
urząd gminy 1. Każda z nich ma w tablicy jeden wiersz z `pewnosc = 'nieustalona'`
i uwagą wskazującą, czego brakuje. Uzupełnienie TERYT na tych kartach zamyka
sprawę bez zmiany w module.

## Dwie rzeczy zauważone po drodze, poza zakresem zadania

1. **`odwolawczosc` zrywa powiązania sądów wojskowych z Sądem Najwyższym.**
   Tablica `SZCZEBLE` w tym module stawia sądy wojskowe na osobnej drabinie niż
   Sąd Najwyższy, więc powiązanie „wojskowy sąd okręgowy → Sąd Najwyższy" (2
   karty) jest kasowane jako kierunek wsteczny. Tymczasem art. 655 § 1 pkt 1
   k.p.k. wprost powierza SN środki odwoławcze od orzeczeń wojskowego sądu
   okręgowego wydanych w pierwszej instancji. W efekcie dwa wojskowe sądy
   okręgowe zostają bez ścieżki. Nie ruszałem cudzego modułu; do poprawienia
   przez opiekuna `odwolawczosc` (dopisanie Sądu Najwyższego do drabiny
   „wojskowe" jako stopnia 3).
2. **`katalog_i_wlodarze` wywraca cały łańcuch korekt.** Pełny przebieg
   `nanies.py` na świeżej kopii produkcji kończy się wyjątkiem
   `TypeError: list indices must be integers or slices, not str`
   w `katalog_i_wlodarze.py:120` — plik źródłowy gmin ma postać listy, a moduł
   czyta go jak słownik z kluczem `gminy`. Zastane, niezwiązane z tym zadaniem;
   mój moduł przebiega poprawnie uruchomiony osobno
   (`--tylko sciezki_odwolawcze`).

## Jak to sprawdzić

```
pytest kod/korekty/testy -q
python3 kod/korekty/nanies.py --baza .danaco/robocze/proba-odwolania-pelna.db \
        --tylko sciezki_odwolawcze
```
