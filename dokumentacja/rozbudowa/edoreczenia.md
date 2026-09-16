# 1.3 — adresy do doręczeń elektronicznych: wynik i korekta błędu

## Wynik końcowy

| | |
|---|---|
| kart bez ADE przed pracą | 13 084 |
| uzupełnionych | 133 |
| naprawionych adresów uciętych w pobraniu | 4 |
| kart z ADE po pracy | 10 949 |

Drogi dopasowania: nazwa urzędowa 124, REGON 5, NIP 1, gmina i powiat dla kart
będących urzędem gminy 3, naprawa 4.

## Błąd, który popełniłem i cofnąłem

Pierwsze podejście dopasowywało także po parze gmina + powiat dla wszystkich
kart, których rodzaj zawierał słowo „gmina". Dało to 366 uzupełnień zamiast
137 — i było **błędne**. Kontrola pokazała, że 174 z tych dopasowań przypisało
adres doręczeń **urzędu gminy** strażom gminnym i miejskim. Straż gminna jest
odrębną jednostką organizacyjną: pismo wysłane pod adres gminy trafia do gminy,
a nie do straży. Jeden adres trafił nawet na dwie różne straże naraz
(Lubliniec i Lędziny) przez zbieżność nazw powiatów.

Wszystkie 370 zmian cofnięto, zbiór złożono ponownie z dopasowań, w których
adres należy do samej jednostki. Zasada, która z tego wynika i którą wpisałem
do modułu: **adres jednostki nadrzędnej nie jest adresem jednostki podległej.**

## Dlaczego tylko 137, a nie 13 tysięcy

Źródłem jest wykaz podmiotów publicznych (87 674 pozycje, 45 885 z adresem
ADE). Rozpoznanie pokazało rzecz, której nie było widać przed pracą: **wykaz
nie obejmuje rodzajów jednostek, których w tej bazie jest najwięcej.**

| kart | rodzaj | powód |
|---:|---|---|
| 3 578 | kancelarie notarialne | osoby fizyczne, adres zastrzeżony |
| 2 731 | komornicy sądowi | jak wyżej |
| 2 255 | urzędy stanu cywilnego | są w wykazie, ale **żaden nie ma ADE** — USC nie jest odrębnym podmiotem doręczeniowym |
| 611 | ZUS — jednostki terytorialne | brak w wykazie |
| 548 | Policja — komendy i komisariaty | brak w wykazie |
| 359 | prokuratury rejonowe | w wykazie bez ADE |
| 308 | sądy rejonowe | w wykazie bez ADE |

Na 797 sądów i prokuratur w wykazie ADE ma dziesięć — obowiązek jest dla nich
odroczony. Wpisanie USC adresu jego gminy byłoby powtórzeniem tego samego
błędu, który właśnie cofnąłem.

Drugie ograniczenie jest po naszej stronie: z 13 084 kart bez ADE tylko **585
ma NIP**, a 587 REGON. Dopasowanie po identyfikatorze — jedyne w pełni pewne —
nie ma się o co oprzeć. Uzupełnienie identyfikatorów musi poprzedzać
e-Doręczenia, nie odwrotnie.

## Czego nie zrobiłem

Pozostaje droga przez wyszukiwarkę bazy adresów elektronicznych, odpytywaną po
jednym podmiocie: 12 700 zapytań na bieg, co kwartał. Obciąża cudzą usługę,
wymaga sprawdzenia regulaminu i trwale podnosi koszt utrzymania. To decyzja
właściciela.

Warto natomiast wiedzieć, że wykaz podmiotów publicznych jest odświeżany
w każdy dzień roboczy i pobiera się jednym żądaniem — przy następnym biegu
kwartalnym część dzisiejszych luk może się sama domknąć.
