---
name: CZESC-3
description: Raport wykonawcy części 3 — źródła otwarte i bieg aktualizacji
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport części, wiążący dla weryfikatora i agenta scalającego
---

# Część 3 — Źródła otwarte i bieg aktualizacji

Gałąź `naprawa/3-zrodla`, założona od `a4ba596`. Zakres: pozycje 103, 28, 29
(rejestr TERYT), 87, 93, 94, 95, 97, 8, 38 oraz przestawienie `bieg_raport.sh`
i `raport_zmian.py` z `wytwor/` na ROBOCZE.

Kod części 3 mieszka w nowym pakiecie `kod/zrodla_otwarte/` oraz w
`kod/aktualizacja/przygotuj_podmiany.py` (nowe wejście biegu wedle K4). Dane
wytworzone — pobrania, zestaw zmian, kancelarie — w
`/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/` (poza gitem kodu,
kontrakt K2 pkt 4).

## Testy i kontrola

- `pytest -q kod` — **341 zielonych**, `pytest -q` (całość) — **361 zielonych**
  (runda 2; pełen zestaw warstwy `kod/`; kopia bazy produkcyjnej zdjęta wedle K1
  do `produkcja/biezaca/instytucje.db`). Liczby z rundy 1 (299/306/326) już nieaktualne.
- Nowe testy części 3: `kod/zrodla_otwarte/testy/` (pola wielokrotne wprost
  tablicą z pkt 87, KPP, TERYT, dopasowanie, odrzucone, kancelarie) oraz
  `kod/aktualizacja/testy/test_przygotuj_podmiany.py` (rdzeń biegu, komórki, osoby).
- `ruff check kod produkcja` — czysto. `shellcheck kod/aktualizacja/bieg_raport.sh` — czysto.

## Stan pozycji

### 103 — dane kontaktowe i bieg na źródłach otwartych (KPP) — wykonane
`kod/zrodla_otwarte/kpp.py`: pobranie jednego pliku CSV z dane.gov.pl (zbiór 3520,
CC0), oryginał nietknięty z sumą kontrolną w `pobrania/_calosc/kpp/<data>/`,
wczytanie do pól karty w zapisie bazy, indeks po NIP i REGON. `dopasowanie.py`:
dopasowanie po NIP, po REGON, a w braku po nazwie i obszarze.
**Dowód (bieg próbny na pełnym KPP 2026-08-13 wobec kopii produkcji):** 81 160
aktywnych podmiotów, 18 088 kart dopasowanych (NIP 10 120, REGON 1 551, nazwa
6 409, nazwa+obszar 8) w rundzie 1. **Po poprawkach rundy 2** (konflikty Z3/Z4,
format bazy Z5): 17 947 kart dopasowanych, 140 kart w konfliktach, 12 159 podmian.
Zestaw i konflikty w `.dane-robocze/czesc-3/biegi/proba-2026-08-13/`.

Uwaga do terminu: zdanie z rundy 1 „bieg z zegara nie przerwie się na kroku 1"
było przedwczesne. Bieg pobiera KPP sam (automatyka zależna), więc przy dostępnej
sieci nie przerywa się na pobraniu; ale wynik ma wartość dopiero po scaleniu
części 2 (`bieg_kwartalny.sh` woła to wejście) i części 4 (źródło prawdy) — do
tego czasu bieg liczy podmiany wobec pomostu-bazy, nie wobec źródła prawdy.

### 28 — dopasowanie obejmuje karty bez zrodlo_id — wykonane (w 103)
Dopasowanie idzie po NIP/REGON/nazwie, nie po `zrodlo_id`, więc obejmuje karty
dotąd poza zasięgiem biegu; w biegu próbnym dopasowano 18 088 kart.

### 29 — rejestr TERYT — wykonane w części należącej do mnie (rejestr i kontrola)
`kod/zrodla_otwarte/teryt.py`: wczytanie TERC (trzy poziomy nazw) i SIMC z CSV
oraz `sprawdz_karte`/`sprawdz_baze` — kontrola kodu siedziby: istnienie w
rejestrze, zgodność gminy, województwa i powiatu z kartą. Funkcja gotowa do
wpięcia w bramkę (warta należy do części 1 — patrz „Zmiany wymagane u innych”).
**Pobranie pełnych plików GUS** odtwarza formularz ASP.NET eTeryt (`teryt.pobierz`,
`zapewnij_rejestr`): GET po pola ukryte, POST z `__EVENTTARGET=…BTERCUrzedowyPobierz`/
`…BSIMCUrzedowyPobierz` → zip z CSV, zapis z sumą kontrolną (Z13). Pobrano realnie
do `.dane-robocze/czesc-3/pobrania/_calosc/teryt/2026-01-01/` (TERC 205 KB, SIMC
5,5 MB); kontrola na prawdziwym TERC: 27 460 kart, 35 zarzutów.

### 87 — pola wielokrotne — wykonane
`kod/zrodla_otwarte/pola_wielokrotne.py`: liczba wartości nigdy nie maleje; nowa
wartość zastępuje najbardziej podobną niepotwierdzoną (człon przed @ albo domena/
host), w braku — najdłużej niepotwierdzoną, a gdy nie ma niepotwierdzonej —
dopisywana. Sprawdzone wprost tablicą rozstrzygającą z pkt 87. Reguła wspólna dla
biegu wobec źródła prawdy i dla `odswiez_pola.py` (dotąd dopisywał w nieskończoność).

### 93 — komórki (wydziały) w biegu — wykonane (reguła + czytnik sądów)
`przygotuj_podmiany.podmiany_komorki`: telefon, faks, e-mail, strona, adres i
przewodniczący wydziału; nazwy i numeru wydziału bieg nie rusza (decyzja 19.09).
Klucz komórki to jednoznaczny `komorki.id` (Z11). Wejście wciąga dane wydziałów
przez `--komorki-zrodlo`, które wytwarza czytnik sądów `pobierz_prezesow.py
--wydzialy` (Z10). Nieznalezione wydziały → `wykaz-<bieg>.jsonl` (Z12).

### 94 — wszystkie osoby funkcyjne w biegu — wykonane (reguła + czytnik sądów)
`przygotuj_podmiany.podmiany_osoby`: klucz `osoby.id` (Z11), podmiana imienia,
nazwiska, telefonu i e-maila — dla wszystkich funkcji, nie tylko kierownictwa.
Zakres 27.12 (decyzja): wydziały i osoby funkcyjne SĄDÓW; pozostałe rodzaje po
ustaleniu źródeł. Czytnik `pobierz_prezesow.py --wydzialy` daje przewodniczącego,
kierownika sekretariatu i pozostałe osoby wydziału; nieznalezione → wykaz.

### 95 — podmiany wobec źródła prawdy — wykonane (pomost do części 4)
`przygotuj_podmiany.py` liczy podmiany wobec stanu wczytanego przez
`kod.zrodlo.wczytaj` (część 4), a dopóki go nie ma — wobec bazy w trybie `mode=ro`
(pomost, nigdy zapis do produkcji). Zestaw zmian w formacie K4
(`id_zmiany, tabela, klucz, pole, przed, po, zrodlo_domena, dowod, ustalono, autor, uwagi`),
`zrodlo_domena` = `dane.gov.pl` dla stopki źródła (pkt 102).

### 97 — lista odrzuconych podmian — wykonane
`kod/zrodla_otwarte/odrzucone.py`: klucz (tabela, wiersz, pole, wartość „po");
bieg pomija podmiany wcześniej odrzucone. `przygotuj_podmiany` przyjmuje
`--odrzucone` i zlicza pominięte.

### 8 — liczba pominiętych kart w biegi_aktualizacji — wykonane po mojej stronie
Podsumowanie biegu podaje `pominietych_kart`. **Zapis do `biegi_aktualizacji`
robi część 2** (`wejscie_na_produkcje.ostempluj`) — patrz „Zmiany wymagane u innych”.

### 38 — adwokaci i radcowie jako kancelarie — wykonane (projekt karty i zestaw dopisania)
`kod/zrodla_otwarte/kancelarie.py` + `przygotuj_kancelarie.py`: karta kancelarii
z miejscem wykonywania zawodu; adwokaci grupowani w kancelarie **bez izby w kluczu**
(spółka spod jednego adresu łączy członków z różnych izb — Z14). Radca nie dostaje
miasta siedziby izby jako miejscowości (pola adresowe puste, nie zgadujemy — Z14);
grupowanie spółek radców tą samą regułą adresu. Wiersz dopisania w formacie K4
(id_zmiany, klucz, ustalono). Wytworzono **zestaw dopisania 71 419 kart**
(27 072 adwokackie, 44 347 radcowskie — tylko wykonujący zawód) w
`.dane-robocze/czesc-3/kancelarie/`. **Kart nie dopisano** — dopisanie wyłącznie
ręcznie po zatwierdzeniu. Wydajność: generacja pełnego zestawu w 0,75 s; z bazą
27 460 kart daje ok. 99 tys. kart. Sprawdzony brak adresu radców w wykazie KIRP —
patrz „Kroki wymagające decyzji Operatora”.

### wytwor → ROBOCZE — wykonane
`bieg_raport.sh` bierze `ROBOCZE` z `polozenia.robocze()` (kod/ustawienia.py, K4 —
nie z samej zmiennej środowiskowej, Z16) i pisze do `$ROBOCZE/raporty`.
`raport_zmian.py` bierze ścieżki wyłącznie z argumentów — nie ma w nim zaszytego
`wytwor/`. Zależność `raport_zmian` od porzuconego drzewa lex-drzewo opisana w
„Kroki dla agenta scalającego” (przełączyć na wykaz KPP albo usunąć — lista C).

## Wytworzone zestawy zmian (w `.dane-robocze/czesc-3/`)
- `pobrania/_calosc/kpp/2026-08-13/export_gov.csv` (+ `.sha256`) — oryginał KPP.
- `biegi/proba-2026-08-13/zestaw-zmian-proba20260813.jsonl` — 12 159 podmian (K4;
  runda 2), obok `konflikty-…jsonl` (140), `niedopasowane-…jsonl`, `wykaz-…jsonl`.
- `pobrania/<grupa>/…/kpp/2026-08-13/wyciag.jsonl` (+ `.zrodlo` z sumą) — 144 wyciągi
  KPP według gałęzi drzewa (Z6).
- `pobrania/_calosc/teryt/2026-01-01/` — TERC/SIMC z sumą (Z13).
- `biegi/proba-wydzialy/` — próbny odczyt wydziałów sądów (Z10).
- `kancelarie/kancelarie-adwokackie.jsonl`, `kancelarie-radcowskie.jsonl` — 71 419
  wierszy dopisania kart (pkt 38, format K4), do ręcznego zatwierdzenia.

## Zmiany wymagane u innych
1. **Część 1 (bramka).** Wpiąć wartę TERYT (pkt 29): w `bramka_bazy.py` wywołać
   `kod.zrodla_otwarte.teryt.wczytaj_terc/…` i `sprawdz_baze(karty, terc)`; każdy
   zwrócony zarzut = zarzut bramki. Rejestr czytać z `dane/…/teryt/<data>/`.
2. **Część 2 (`wejscie_na_produkcje.ostempluj`).** Zapisać liczbę pominiętych kart
   (pkt 8) do `biegi_aktualizacji` — brać `pominietych_kart` z podsumowania biegu
   (`podsumowanie-<bieg>.json`) i wstawić do kolumny `uwagi` albo dołożyć kolumnę.
3. **Część 2 (`bieg_kwartalny.sh`).** Zastąpić dotychczasowe kroki wywołaniem
   `python3 kod/aktualizacja/przygotuj_podmiany.py --bieg <nr> --wyjscie <ROBOCZE/biegi/<nr>>`
   (kontrakt K4). Kod 0 = policzono. Ustawić `ROBOCZE`/`ZRODLO_PRAWDY` w `kod/ustawienia.py`.
4. **Część 4 (`kod/zrodlo/`).** Udostępnić `wczytaj("karty")`, `wczytaj("komorki")`,
   `wczytaj("osoby")` (moduł `zrodlo` importowalny z katalogu `kod/`) oraz
   `zastosuj_zestaw` przyjmujący format K4 wytwarzany tutaj. Potwierdzenie wartości
   per pole (pkt 87/102) ma nieść źródło prawdy w polu `potwierdzone`
   = {pole: [wartości]} przy karcie; `przygotuj_podmiany` to pole odczytuje
   (`_potwierdzone_pola`), a przy jego braku bierze potwierdzenie z daty
   `potwierdzono` całej karty (pomost). Komórki i osoby niech niosą `id`.
5. **Część 2 (weryfikacja przedsionka / `odrzucone`).** Przy odrzuceniu podmiany
   wołać `kod.zrodla_otwarte.odrzucone.dopisz(polozenie_domyslne(), [wpis])` — bieg
   czyta tę listę z położenia domyślnego bez `--odrzucone` (pkt 97, Z9), więc raz
   odrzucona wartość nie wróci w następnym kwartale.

## Kroki dla agenta scalającego
- Pakiet `kod/zrodla_otwarte/` jest samodzielny (własne wstawki `sys.path`,
  bez kolizji nazw z innymi `testy/`). Po scaleniu części 2 usunąć pomost w
  `polozenia._z_ustawien` nie trzeba — sam podłączy `kod/ustawienia.py`.
- Zestawy dopisania kancelarii (pkt 38) i zestaw podmian biegu leżą w
  `.dane-robocze/czesc-3/` — stosuje je część 4 / Operator ręcznie, nie scalanie kodu.
- Po próbnym załadowaniu kancelarii uruchomić `bieg_wydajnosci.sh` (część 6) na
  ok. 99 tys. kart i sprawdzić rozmiar indeksu oraz podglądu (pkt 38).
- W worktree części 3 pliki `robocza/zrodla/2026-09-16-lex-drzewo/*.wykaz.json`
  i `katalog.json` figurują jako zmienione — to dane LFS rozwinięte przy zakładaniu
  worktree, nie moja zmiana; nie zatwierdzałem ich i nie należą do zakresu części 3.
- **lex-drzewo w `bieg_raport.sh`/`raport_zmian.py` (Z16).** Skrypt liczy raport
  „nowe/zniknięte jednostki" wobec drzewa `robocza/zrodla/<dzień>-lex-drzewo`
  pobranego z wi.lex.pl — źródła komercyjnego i porzuconego (plan lista C, pamięć
  „usuwac-artefakty-starej-koncepcji"). Rolę tego raportu przejmuje bieg KPP:
  karty niedopasowane (`niedopasowane-<bieg>.jsonl`), konflikty
  (`konflikty-<bieg>.jsonl`) i wykaz wydziałów (`wykaz-<bieg>.jsonl`). Do scalenia:
  albo przełączyć `raport_zmian.py` na wykaz KPP (format `kind`/`zrodlo_id` zastąpić
  dopasowaniem po NIP/REGON), albo usunąć `bieg_raport.sh`/`raport_zmian.py` wraz
  z martwym pobieraczem drzewa wi.lex.pl (lista C). `bieg_raport.sh` bierze już
  `ROBOCZE` z `polozenia.robocze()` (nie z samej zmiennej środowiskowej).

## Kroki wymagające decyzji Operatora
- **Adres kancelarii radców (pkt 38, Z14).** Masowy wykaz KIRP, którym dysponujemy,
  nie zawiera adresu, telefonu ani e-maila kancelarii radcy — jedynie nazwisko,
  numer wpisu, izbę i miasto siedziby izby (kolumna `strona` = „1", to znacznik, nie
  adres). Dlatego karty radcowskie mają puste pola adresowe (miasta izby nie
  wpisujemy — to byłoby zgadywanie). Odświeżenie realnego miejsca wykonywania
  wymaga wejścia na profil każdego radcy w rejestrradcow.pl (ok. 44 tys. wejść) —
  do decyzji, czy uruchomić to osobno przed dopisaniem kart.
- **Dopisanie kart kancelarii (pkt 38).** Karty adwokackie i radcowskie wchodzą
  wyłącznie ręcznie, po zatwierdzeniu (WYMAGANIA-STALE 2.1) — zestaw K4 gotowy,
  nie wprowadzam ich sam.

(Rozstrzygnięte w rundzie 2: pobieranie rejestru TERYT — postbackiem eTeryt, pkt 29
Z13; czytnik stron sądów dla wydziałów i osób — `pobierz_prezesow.py --wydzialy`,
pkt 93/94 Z10. Szczegóły w „Poprawki — runda 2".)
- **Źródła dla pozostałych rodzajów (pkt 93, 94)** — do ustalenia rodzaj po rodzaju.

## Weryfikacja — runda 1: do poprawy

Weryfikator części 3, 19.09.2026. Sprawdzona rewizja `c906750` gałęzi `naprawa/3-zrodla`
(baza `a4ba596`). **Werdykt: do poprawy.** Wszystkie liczby poniżej odtworzone własnymi
poleceniami; ścieżki danych względem `/danaco/projekty/danaco-lex-instytucje/`.

### Co sprawdzono i zgadza się

- **Zakazy K2 — bez naruszeń.** `git rev-parse main` = `a4ba596011c505c80ddb22c6ecff8b63c9e11270`,
  `git status --short` w katalogu głównym pusty; `sha256sum produkcja/biezaca/instytucje.db` =
  `ea15f534…9029fd1`; `ExecMainStartTimestamp` usług: szukaj `Fri 2026-09-18 14:48:16 UTC`,
  api `Fri 2026-09-18 14:47:35 UTC`. `git diff --name-only a4ba596..HEAD` — 22 pliki, wyłącznie
  własne części 3 wedle K3 (z testami) i raport; żadnych danych w gicie. Zmienione pliki LFS
  `robocza/zrodla/2026-09-16-lex-drzewo/*` są niezatwierdzone i występują identycznie w katalogach
  pracy części 1, 2, 4 i 5 — to skutek założenia katalogów pracy, nie wykonawcy.
- **Testy (kopia bazy wedle K1 zdjęta na nowo):** `pytest -q` w katalogu pracy — **326 passed**;
  `pytest -q kod` — **306 passed**; testy części 3 (`kod/zrodla_otwarte`,
  `test_przygotuj_podmiany.py`, `test_odswiez_pola.py`) — 71 passed, bez pominięć.
  `ruff check kod produkcja` — czysto; `shellcheck kod/aktualizacja/bieg_raport.sh` — czysto.
- **Bieg próbny odtworzony:** `przygotuj_podmiany.py --kpp …/_calosc/kpp/2026-08-13/export_gov.csv
  --baza <kopia> --bez-pobierania` → kod 0, 81 160 rekordów KPP, 18 088 kart dopasowanych,
  **20 123 podmiany — zbiór identyczny z zestawem wykonawcy**; brak pustych „po”.
  Suma `export_gov.csv` zgodna z plikiem `.sha256`. `przygotuj_kancelarie.py` odtworzony —
  pliki bajt w bajt identyczne (27 117 + 44 347).
- **Pkt 28:** z 18 008 kart bez `zrodlo_id` dopasowano 12 375 — zasięg biegu faktycznie objął
  karty dotąd pominięte.
- **Pkt 29 — kontrola:** `teryt.wczytaj_terc` + `sprawdz_baze` na prawdziwym TERC
  (stan 2026-01-01, pobranym przez weryfikatora) i kopii bazy — 27 460 kart, 35 zarzutów
  (m.in. karty 6207, 6252 z pkt 9–10). Kontrola działa na danych rzeczywistych.
- **Pkt 87 — tablica z planu** przechodzi dla kolejności wartości podanej w tablicy.
- `zrodlo_domena` wskazuje źródło instytucjonalne (dane.gov.pl, rejestradwokatow.pl,
  rejestrradcow.pl) — zgodnie z pkt 102.

### Zarzuty (każdy sprawdzalny)

**Z1. Pkt 87 — reguła pól wielokrotnych zależy od kolejności wartości na stronie i usuwa
wartość, którą strona potwierdza.**
`cd kod/zrodla_otwarte && python3 -c "from pola_wielokrotne import scal; print([w for w,_ in scal([('a@x',False),('b@x',False)], ['c@x','a@x'], 'email')[0]])"`
daje dziś `['c@x', 'b@x']` — `a` jest na stronie, a znika; `b`, którego na stronie nie ma,
zostaje. Oczekiwane: `['a@x', 'c@x']` (wiersz tablicy „a, b | a, c → a, c” nie zależy od
kolejności). Wada działa także w `odswiez_pola.zlacz_wartosci` i w telefonach
(`_scal_telefon`). Oczekiwane: najpierw potwierdzenie wszystkich wartości obecnych na stronie,
potem zastępowanie; test parametryzowany każdym wierszem tablicy we wszystkich
permutacjach wartości strony.

**Z2. Pkt 87 — „najdłużej niepotwierdzona” nie jest wykonana, a raport twierdzi inaczej.**
`grep -n potwierdzone kod/aktualizacja/przygotuj_podmiany.py` — parametr istnieje, ale
`policz()` wywołuje `podmiany_karty` bez niego, a stan „przed” nie niesie żadnej informacji
o potwierdzeniu; wybór rozstrzyga pozycja w komórce. Zdanie z „Zmian wymaganych u innych”
(„przygotuj_podmiany już czyta `potwierdzone`”) jest nieprawdziwe. Oczekiwane: odczyt
potwierdzenia (wartość, data potwierdzenia) ze stanu „przed” i przekazanie go do reguły;
dokładny format pola dla części 4 w „Zmianach wymaganych u innych”; test, w którym przy
braku podobieństwa zastępowana jest wartość najdawniej potwierdzona, a nie pierwsza.

**Z3. WYMAGANIA-STALE 2.5 — bieg przenosi identyfikator gminy (województwa) na kartę urzędu.**
`grep -cE '"klucz": "(5921|5924|5956|6402|6404|6406|6423|7078|7476|7477|7481|7483|8270|9969|10163|10220|10222|10512|10683)", "pole": "regon"' .dane-robocze/czesc-3/biegi/proba-2026-08-13/zestaw-zmian-proba20260813.jsonl`
→ **19** (np. karta 5921 „Urząd Miejski w Leśnej”: REGON urzędu `000528586` → REGON gminy
`230821434`, bo dopasowanie po NIP trafiło w rekord KPP typu „jednostki samorządu
terytorialnego”). Oczekiwane: **0**; rekord KPP innego podmiotu niż opisany kartą (gmina,
województwo wobec karty urzędu) nie daje ani identyfikatorów, ani danych kontaktowych —
trafia do wykazu konfliktów do decyzji człowieka. Test na tym przypadku.

**Z4. WYMAGANIA-STALE 1.2 — dopasowanie zgaduje podmiot: bieg proponuje dane innej instytucji.**
`grep -cE '"klucz": "(6207|7540|7653|7661|7744|8070|1069|6106|6737|7177|7923|10264)"' <zestaw jw.>`
→ **92** wiersze. Przykłady: karta 6207 (Wierzbica, lubelskie) → województwo „mazowieckie”,
powiat „radomski”, adres i telefon Wierzbicy radomskiej; 8070 (Czermin, wielkopolskie) →
„podkarpackie”; 1069 (Polska Akademia Nauk, Warszawa) → adres Biblioteki Kórnickiej
w Kórniku i REGON jednostki lokalnej. Przyczyny: (a) dopasowanie po NIP/REGON nie sprawdza
zgodności obszaru z kartą — 7 kart z innym województwem, 47 z innym powiatem; (b)
`kpp.indeksuj` bierze pierwszy rekord (`setdefault`) dla NIP-u wspólnego kilku rekordom KPP —
121 takich NIP-ów (247 rekordów), 25 kart dopasowanych na ślepo; (c) 46 rekordów KPP
dopasowano jednocześnie do 94 kart (m.in. gminy imienniczki z pkt 9). Oczekiwane: dla
dopasowań z konfliktem obszaru, niejednoznacznym identyfikatorem albo rekordem przypisanym
kilku kartom — **0 wierszy podmian**, a osobny plik `konflikty-<bieg>.jsonl` (karta, rekord
KPP, powód) do decyzji człowieka; testy dla każdego z trzech przypadków.

**Z5. WYMAGANIA-STALE 3.4, 2.6 (pkt 101) — podmiany pogarszające wartość i szum formatu.**
W zestawie próbnym:
- `ulica`: **528** wierszy zamienia pełny adres na sam numer (karta 889 „Czerwony Bór 2” → „2”)
  — KPP nie ma ulicy w miejscowościach bez ulic, a `kpp._adres` gubi nazwę miejscowości;
- `telefon`/`faks`: **157** wierszy gubi numer wewnętrzny (karta 100 „+48 63 240 11 11 wew. 154”
  → „+48 63 240 11 11”), **493** wiersze mają te same cyfry i różnią się tylko zapisem albo
  dopiskiem — to ta sama wartość („taka sama — zostaje”);
- `www`: **6 334** z 7 444 wierszy dotyczy tego samego hosta (schemat, `www.`, ukośnik,
  podstrona), **4 430** wartości „po” nie ma schematu `http(s)://` (karta 4
  „https://www.aotm.gov.pl/” → „www.aotm.gov.pl”) — drugi format zapisu pola.

Oczekiwane: wartość źródła sprowadzona do formatu bazy przed porównaniem (tak jak zrobiono
dla województwa); ta sama wartość w innym zapisie nie jest podmianą; adres bez ulicy w postaci
„<miejscowość> <numer>”; numer wewnętrzny nie ginie; w zestawie 0 wierszy z „po” będącym samym
numerem przy niepustym „przed”, 0 wierszy telefonu o tych samych cyfrach, 0 wartości `www`
bez schematu. Testy na każdym z tych przypadków.

**Z6. Pkt 89 / K4 / zlecenie — brak wyciągów według gałęzi i dowodu sprawdzalnego wierszem.**
`find .dane-robocze/czesc-3/pobrania -mindepth 1 -maxdepth 1` → wyłącznie `_calosc`.
Oczekiwane: wyciągi KPP w `pobrania/<grupa>/[<podgrupa>/]<rodzaj>/kpp/2026-08-13/`, każdy
z sumą kontrolną oryginału i numerami wierszy, z których powstał; pole `dowod` każdego wiersza
zestawu z identyfikatorem KPPID i numerem wiersza oryginału (dziś ogólne „Katalog Podmiotów
Publicznych (dane.gov.pl, zbiór 3520)”, przy `--kpp` nawet bez daty).

**Z7. Pkt 95 / K4 — wywołanie z kontraktu nie dociera do źródła prawdy.**
`przygotuj_podmiany.py` nie wstawia `kod/` do `sys.path`, więc `import zrodlo` zawodzi nawet
po powstaniu `kod/zrodlo/`. Próba weryfikatora: kopia `kod/` z `kod/zrodlo/__init__.py`
(`wczytaj` zwraca jedną kartę), `python3 kod/aktualizacja/przygotuj_podmiany.py --bieg X
--wyjscie W --kpp F --bez-pobierania` → **kod 1, „brak kart w źródle prawdy i w bazie”**;
to samo z `PYTHONPATH=kod` → kod 0. Ponadto `except Exception: pass` po cichu przełącza na bazę,
a komórki i osoby (`_stan_komorek`, `_stan_osob`) czytane są zawsze z bazy, nigdy ze źródła
prawdy. Oczekiwane: `kod/` na ścieżce; błąd wczytania źródła prawdy zgłoszony, a nie
przemilczany; komórki i osoby przez `zrodlo.wczytaj("komorki"|"osoby")` z tym samym pomostem;
test z symulowanym `kod/zrodlo/`.

**Z8. K4 / pkt 104 — bieg produkcyjny zapisuje pobrania do katalogu orkiestracji.**
`przygotuj_podmiany.py:415-416`: domyślnie `polozenia.dane_robocze_czesci()/pobrania/_calosc`,
czyli `.dane-robocze/czesc-3/…` — także po scaleniu, w biegu z zegara. Oczekiwane: domyślnie
`polozenia.katalog_pobran()/_calosc` (położenie z `kod/ustawienia.py`); katalog
`.dane-robocze/czesc-3` tylko jawnym argumentem.

**Z9. Pkt 97 — lista odrzuconych nie jest wpięta.**
Wywołanie z kontraktu (`--bieg`, `--wyjscie`) nie czyta żadnej listy — brak położenia
domyślnego; nikt nie wywołuje `odrzucone.dopisz` i raport nie wskazuje tego części 2.
Oczekiwane: położenie domyślne z `polozenia` (w katalogu danych) czytane bez argumentu; test,
w którym wywołanie bez `--odrzucone` pomija podmianę z listy domyślnej; w „Zmianach
wymaganych u innych” — część 2: odrzucenie pozycji przy weryfikacji woła `odrzucone.dopisz`
(pola, położenie).

**Z10. Pkt 93, 94 — brak odczytu wydziałów i osób ze stron sądów; to nie jest przyczyna
zewnętrzna.** Plan: „93–94 w zakresie sądów (wydziały i osoby — źródło gotowe)”, „Źródło dla
sądów: strony sądów, które bieg już czyta po prezesów”; `kod/pobieranie/*` należy do części 3
(K3). Oczekiwane: rozszerzenie `kod/pobieranie/pobierz_prezesow.py` (albo nowy czytnik
w `kod/pobieranie/`) wytwarzające pliki dla `--komorki-zrodlo` i `--osoby-zrodlo` (telefon,
faks, e-mail, adres, pokój, przewodniczący, kierownik sekretariatu, pozostałe osoby
funkcyjne); bieg próbny na sądach z liczbami w raporcie; testy na zapisanych stronach.

**Z11. Pkt 93, 94 — klucz komórki i osoby niejednoznaczny: bieg proponuje fałszywe podmiany.**
Komórki kluczowane (`instytucja_id`, `numer`): 652 komórki z pustym numerem, 144 grupy
kolizji / 517 wierszy (sąd 9807 — 16 wydziałów z numerem ''). Osoby kluczowane
(`instytucja_id`, `funkcja`): 761 grup / 1 620 osób (np. kilku wiceprezesów). Próba
weryfikatora: w bazie „Wiceprezes Sądu” Anna Nowak i Jan Kowalski, na stronie ci sami dwaj →
`policz_komorki_osoby` daje **2 podmiany** („Jan” → „Anna”, „Kowalski” → „Nowak”). Oczekiwane:
**0**; dopasowanie po tożsamości wiersza (`komorki.id`, `osoby.id`), osoby w obrębie funkcji po
imieniu i nazwisku; `klucz` w zestawie jednoznaczny dla części 4; testy na obu kolizjach.

**Z12. Pkt 93, WYMAGANIA-STALE 3.2 — wykaz nowych i nieznalezionych wydziałów i osób ginie.**
`policz_komorki_osoby` zwraca `bez_dopasowania`, a `main()` zapisuje tylko jego liczbę;
wydziały obecne w bazie, a nieobecne na stronie, w ogóle nie są liczone. Oczekiwane: plik
wykazu (np. `wykaz-<bieg>.jsonl`) z wydziałami i osobami nowymi oraz nieznalezionymi, do
decyzji człowieka; test.

**Z13. Pkt 29 — pobieranie rejestru TERYT jest wykonalne; przyczyna podana w raporcie nie jest
zewnętrzna.** Weryfikator 19.09.2026: GET strony
`eteryt.stat.gov.pl/…/pobieranie/pliki_pelne.aspx`, potem POST z polami ukrytymi formularza
i `__EVENTTARGET=ctl00$body$BTERCUrzedowyPobierz` → `application/zip`,
`TERC_Urzedowy_2026-09-19.zip` z plikiem CSV (kolumny zgodne z `wczytaj_terc`); tak samo
`BSIMCUrzedowyPobierz`. Oczekiwane: `teryt.pobierz` pobiera TERC i SIMC (Urzędowy, CSV z archiwum)
do `…/_calosc/teryt/<data>/` z sumą kontrolną; bieg pobiera rejestr, gdy go brak (automatyka
zależna, pkt 29); test na zapisanej stronie i archiwum; rejestr CSV obecny w
`.dane-robocze/czesc-3/pobrania/_calosc/teryt/<data>/`.

**Z14. Pkt 38 — karta nie jest na miejsce wykonywania zawodu i dane nie zostały odświeżone.**
- 44 347 kart radcowskich: `ulica`, `kod_pocztowy`, `telefon`, `email` puste w każdej, a
  `miejscowosc` równa siedzibie izby w 100 % (`radcowie_prawni.miejscowosc` ma 19 wartości —
  tyle, ile izb) — to nie jest miejsce wykonywania zawodu, tylko zgadywanie;
- odświeżenia z rejestrów nie było — raport pisze „dane świeże”, a docstring
  `karta_radcowska` — „adres kancelarii uzupełni odświeżenie profilu przed dopisaniem”;
- kancelarie wieloosobowe i spółki radców — niezaprojektowane (każdy radca osobną kartą);
- spółki adwokackie rozcięte po izbie (`izba` w kluczu `_klucz_kancelarii`): 43 grupy / 95
  kart o tej samej nazwie, ulicy i kodzie;
- zestaw nie ma formatu K4 (klucze: `akcja, autor, dowod, karta, tabela, zrodlo_domena` — bez
  `id_zmiany`, `klucz`, `ustalono`, `uwagi`), więc `zastosuj_zestaw` części 4 go nie przyjmie;
- pomiaru wydajności silnika, rozmiaru indeksu i podglądu przy ok. 99 tys. kart nie ma
  (wykonalny na kopii z próbnie dopisanymi kartami, obecnym silnikiem).

Oczekiwane: odświeżenie z rejestrów otwartych (rejestradwokatow.pl, rejestrradcow.pl i
wyszukiwarka KIRP) albo udokumentowany brak danych o miejscu wykonywania zawodu w rejestrze —
w żadnym razie siedziba izby jako miejscowość kancelarii; grupowanie spółek radców i adwokatów
bez izby w kluczu; wiersze zgodne z K4 (albo uzgodnione rozszerzenie K4 opisane dla części 4);
pomiar z liczbami w raporcie.

**Z15. Pkt 103 — źródło dla kart spoza katalogu i dla e-maili.** KPP nie ma kolumny e-mail,
a 9 372 karty niedopasowane (m.in. 3 578 kancelarii notarialnych, 2 736 komorników, 32 sądy)
nie mają żadnego źródła; plan: „karty spoza katalogu — strona instytucji”. Oczekiwane: w
raporcie pozycja 103 jako częściowa, z wykazem rodzaj → źródło dla kart niedopasowanych; sądy
objęte czytnikiem z Z10.

**Z16. Przestawienie `bieg_raport.sh` — ROBOCZE nie pochodzi z `kod/ustawienia.py`.**
Komentarz w pliku twierdzi, że położenie pochodzi z `kod/ustawienia.py`, a skrypt czyta
wyłącznie zmienną `DANACO_INSTYTUCJE_ROBOCZE`. Oczekiwane: położenie przez
`polozenia.robocze()` (które czyta `kod/ustawienia.py`). Skrypt nadal domyślnie czyta
`robocza/zrodla/<dzień>-lex-drzewo` (drzewo wi.lex.pl porzucone w pkt 103) — raport o
instytucjach nowych i zniknionych (WYMAGANIA-STALE 3.2) wymaga źródła otwartego (rekordy KPP bez
karty, karty bez rekordu KPP) albo jawnego wpisu w „Krokach dla agenta scalającego”.

**Z17. Raport nieprawdziwy w kilku miejscach — poprawić:**
- „299 zielonych” — faktycznie 306 (`kod`) i 326 (całość);
- „Bieg z zegara ma odtąd adres źródła — nie przerwie się na kroku 1” — nieprawda (Z7:
  wywołanie z kontraktu kończy się kodem 1);
- 103 i 38 jako „wykonane”, 29 z przyczyną „formularz eteryt” (Z13) — stan wedle zarzutów;
- „przygotuj_podmiany już czyta `potwierdzone`” (Z2);
- `kpp.pobierz` — docstring „gdy suma się zgadza — nie pobiera powtórnie”, a kod
  (`kpp.py:100-101`) sprawdza tylko istnienie plików, sumy nie liczy;
- „Zmiany wymagane u innych” uzupełnić o Z9 (część 2 — zapis odrzuconych).

### Ocena pozycji

| pozycja | ocena | zarzuty |
|---|---|---|
| 103 | częściowo | Z3, Z4, Z5, Z6, Z15 |
| 28 | zgodne (skutki dopasowania — w 103) | — |
| 29 (rejestr) | częściowo | Z13 |
| 87 | częściowo | Z1, Z2 |
| 93 | częściowo | Z10, Z11, Z12 |
| 94 | częściowo | Z10, Z11 |
| 95 | częściowo | Z7, Z8 |
| 97 | częściowo | Z9 |
| 8 | częściowo — reszta słusznie przekazana części 2 (K3) | — |
| 38 | częściowo | Z14 |
| `wytwor/` → ROBOCZE | częściowo | Z16 |

`STAN-PRAC.md` — bez zmian do czasu zatwierdzenia.

---

## Poprawki — runda 2

Usunięto każdy zarzut weryfikatora. Rewizje na gałęzi `naprawa/3-zrodla`
(210d062 pola wielokrotne; 622caaf konflikty KPP; 263f008 bieg; 297cf82 TERYT;
12f25c5 wydziały sądów; 47315a4 kancelarie; 37cff9a bieg_raport). Testy po
poprawkach: `pytest -q kod` — **341 zielonych**, `pytest -q` — **361 zielonych**;
`ruff check kod produkcja` — czysto; `shellcheck kod/aktualizacja/bieg_raport.sh` — czysto.

Bieg próbny po poprawkach (pełny KPP 2026-08-13 wobec kopii produkcji, K1):
17 947 kart dopasowanych, 140 w konfliktach, **12 159 podmian** (było 20 123).

### Z1 (87) — pola wielokrotne niezależne od kolejności strony
`pola_wielokrotne.scal` w dwóch przejściach: najpierw potwierdza wartości już
obecne (po tożsamości, w dowolnej kolejności), potem rozstrzyga genuinie nowe.
`scal([('a@x',F),('b@x',F)],['c@x','a@x'],'email')` → `['a@x','c@x']`.
Dowód: `test_z1_odwrotna_kolejnosc_nie_gubi_wartosci_ze_strony` oraz
`test_tablica_niezalezna_od_kolejnosci_strony` (każdy wiersz tablicy w każdej
permutacji wartości strony).

### Z2 (WYMAGANIA 2.5→3.5) — potwierdzenie ze stanu „przed"
`policz` przekazuje `potwierdzone` do `podmiany_karty`; `_potwierdzone_pola`
czyta pole `potwierdzone` = {pole: [wartości]} ze źródła prawdy (format część 4),
a przy jego braku bierze potwierdzenie z daty `potwierdzono` całej karty (pomost).
Wartość potwierdzona jest dopisywana obok, nie zastępowana; niepotwierdzona (i to
najdłużej) — zastępowana. Dowód: `test_potwierdzona_wartosc_www_jest_dopisywana…`,
`test_niepotwierdzona_wartosc_www_jest_zastepowana`, `test_potwierdzone_jawne_z_pola_przed`.
Fałszywe zdanie z rundy 1 („już czyta potwierdzone") usunięte z raportu.

### Z3 (WYMAGANIA 2.5) — rekord JST pod kartą urzędu → konflikt
`grep -cE '"klucz": "(5921|…|10683)", "pole": "regon"' zestaw` = **0**.
Rekord o identyfikatorze wspólnym gminie i urzędowi oraz rekord jednostki
samorządu podstawiony pod kartę urzędu trafiają do `konflikty-<bieg>.jsonl`.
Dowód: `test_nip_wspolny_kilku_rekordom_to_konflikt`, w `dopasowanie.py`
`_konflikt_jst_urzad` i zbiory `nip_wiele`/`regon_wiele` z `kpp.indeksuj`.

### Z4 (1.2) — konflikt obszaru, NIP wspólny, rekord wielu kartom
`grep -cE '"klucz": "(6207|…|10264)"' zestaw` = **0**.
Trzy reguły: dopasowanie po NIP/REGON z innego województwa/powiatu; identyfikator
wspólny kilku rekordom KPP; jeden rekord przypisany kilku kartom. Wszystkie do
`konflikty-<bieg>.jsonl`. Dowód: `test_dopasowanie_po_nip_z_innego_obszaru_to_konflikt`,
`test_rekord_przypisany_kilku_kartom_to_konflikt`. Bieg: 140 kart w konfliktach.

### Z5 (3.4, 2.6) — wartość źródła w formacie bazy przed porównaniem
W zestawie po poprawkach: ulica z samym numerem przy niepustym „przed" = **0**;
telefony gubiące „wew." = **0**; telefony różniące się tylko zapisem = **0**;
`www` bez schematu = **0**; `www` w obrębie tego samego hosta = **0**.
Mechanizm: tożsamość po hoście (`url`) i po rdzeniu numeru (`telefon`) w
`pola_wielokrotne`; `_kanoniczne_www` dokłada schemat; `_scal_telefon` chroni
numer z dopiskiem; ulica z samego numeru pomijana. Dowody: testy `test_www_*`,
`test_telefon_*`, `test_ulica_sam_numer_nie_zastepuje_adresu` w `test_przygotuj_podmiany.py`.

### Z6 (89/K4) — wyciągi KPP w układzie drzewa
`find .dane-robocze/czesc-3/pobrania -mindepth 1 -maxdepth 1` pokazuje gałęzie
(np. `transport-i-drogi/zarzady-drog-wojewodzkich/kpp/2026-08-13/wyciag.jsonl`)
obok `_calosc`. Każdy wyciąg niesie w `wyciag.jsonl.zrodlo` sumę SHA-256 oryginału
i liczbę wierszy, a wiersze — `kpp_id` i `wiersz_oryginalu`. W `dowod` każdego
wiersza zestawu jest „KPPID … , wiersz oryginału …". `kpp.wczytaj` dokłada
`wiersz_zrodla` (numer wiersza CSV). Bieg zapisał 144 wyciągi.

### Z7 (95) — źródło prawdy w sys.path, bez cichego przełączenia na bazę
`przygotuj_podmiany` wstawia `kod/` do `sys.path`; `_przez_zrodlo` łapie tylko
`ImportError` (brak modułu), nie każdy wyjątek — błąd wnętrza źródła prawdy
przerywa bieg. Komórki i osoby czytane przez `zrodlo.wczytaj`, gdy moduł jest.
Dowód: `test_wejscie_z_symulowanym_zrodlem_konczy_sie_kodem_0` (patrz niżej).

### Z8 (K4/104) — domyślne pobrania z KATALOG_POBRAN
`main` liczy `pobrania = polozenia.katalog_pobran()/_calosc`, nie ścieżkę wpisaną
na sztywno w `.dane-robocze/czesc-3`. Wyciągi idą do `katalog_pobran()`.

### Z9 (97) — lista odrzuconych z położenia domyślnego
`odrzucone.polozenie_domyslne()` = `polozenia.robocze()/odrzucone-podmian.jsonl`;
`main` czyta ją także bez `--odrzucone`. W „Zmianach wymaganych u innych" dopisano
dla części 2 wywołanie `odrzucone.dopisz` przy odrzuceniu. Dowód:
`test_odrzucona_podmiana_jest_pomijana` (K4 bez `--odrzucone` po wskazaniu położenia).

### Z10 (93/94) — czytnik stron sądów
`pobierz_prezesow.py --wydzialy` czyta wydziały (telefon, faks, e-mail, adres,
pokój, przewodniczący, kierownik sekretariatu) i zapisuje pliki dla
`--komorki-zrodlo` i `--osoby-zrodlo` z jednoznacznym `id`. Bieg próbny na sądach
(Sąd Okręgowy w Katowicach, Sąd Rejonowy dla m.st. Warszawy): 13 wydziałów
dopasowanych, 1 do wykazu. Testy na zapisanej stronie:
`kod/pobieranie/testy/test_wydzialy_sadow.py` (+ fixture `strony/sad-wydzialy.html`)
— wyłuskanie pól, dopasowanie do bazy po numerze, wydział/osoba spoza bazy do wykazu.
Ograniczenie: strony sądów o nietypowym albo skryptowym układzie dają sam spis
wydziałów (do wykazu), nie pola kontaktowe — pole puste nie nadpisuje (3.4).

### Z11 (93/94) — klucze komórek i osób po `id`
Klucz podmiany komórki to `komorki.id`, osoby to `osoby.id`, nie para
instytucja/numer|funkcja. Dowód: `test_dwaj_wiceprezesi_bez_zmian_zero_podmian`
(0 podmian, było 2), `test_komorki_z_pustym_numerem_sie_nie_zlewaja`.

### Z12 (93, 3.2) — wykaz nowych i nieznalezionych
Bieg zapisuje `wykaz-<bieg>.jsonl` (komórki i osoby nieznalezione w bazie),
a czytnik sądów `wykaz-wydzialow.jsonl`. Dowód: `zapisz` w `przygotuj_podmiany`
i `rekordy_wydzialow`/`test_dopasowanie_do_bazy_daje_id_i_wykaz`.

### Z13 (29) — pobieranie TERYT postbackiem eTeryt
`teryt.pobierz` odtwarza formularz ASP.NET: GET po `__VIEWSTATE` itd., POST z
`__EVENTTARGET=ctl00$body$BTERCUrzedowyPobierz`/`BSIMCUrzedowyPobierz` → zip z CSV,
zapis do `_calosc/teryt/<data>/` z sumą SHA-256. `zapewnij_rejestr` pobiera, gdy
brak. Pobrano realnie do `.dane-robocze/czesc-3/pobrania/_calosc/teryt/2026-01-01/`
(TERC 205 KB, SIMC 5,5 MB, stan 2026-01-01); kontrola na prawdziwym TERC: 27 460
kart, 35 zarzutów. Dowód: `test_pobierz_postbackiem_zapisuje_csv_i_sume`,
`test_zapewnij_rejestr_pobiera_gdy_brak_i_nie_pobiera_gdy_jest`.

### Z14 (38) — kancelarie
Izba poza kluczem grupowania — spółka spod jednego adresu łączy członków z różnych
izb (`test_spolka_laczy_adwokatow_z_roznych_izb`). Radca nie dostaje miasta
siedziby izby jako miejscowości — pola adresowe puste
(`test_radca_wykonujacy_daje_karte_bez_miasta_izby`); w zestawie 44 347 kart
radcowskich, **0 z niepustą miejscowością**. Grupowanie spółek radców tą samą
regułą adresu (`test_spolka_radcow_grupuje_po_adresie`). Wiersz dopisania w
formacie K4 (id_zmiany, klucz, ustalono — `test_zestaw_ma_format_k4`).
Wydajność: `przygotuj_kancelarie` na pełnej bazie — 71 419 kart (27 072 adwokackie,
44 347 radcowskie) w **0,75 s**; z 27 460 kartami bazy daje ok. 99 tys. kart, przy
których generacja jest sub-sekundowa. Sprawdzony brak danych o miejscu wykonywania
radców udokumentowany w „Kroki wymagające decyzji Operatora".

### Z15 (103) — źródła rodzaj po rodzaju w raporcie
Karty niedopasowane (9 373 w biegu) i wszystkie e-maile idą ze **strony instytucji**
(KPP nie wydaje pola e-mail podmiotu — `POLA_KPP_WIELOKROTNE` nie obejmuje e-mail).
Rodzaje i ich źródła: urzędy, JST i większość rodzajów — Katalog Podmiotów
Publicznych (dane.gov.pl); sądy (wydziały, osoby) — strony sądów, czytnik z Z10;
adwokaci/radcowie — rejestry KRA i KIRP (pkt 38). Karty spoza katalogu KPP oraz
pola, których KPP nie niesie (e-mail podmiotu) — strona instytucji.

### Z16 — bieg_raport.sh i lex-drzewo
`bieg_raport.sh` bierze `ROBOCZE` z `polozenia.robocze()` (komentarz zgodny z kodem).
Zależność od porzuconego drzewa lex-drzewo opisana w „Kroki dla agenta scalającego"
z drogą przełączenia na wykaz KPP albo usunięcia skryptu (lista C).

### Z17 — raport
Liczby testów poprawione (341 kod / 361 całość). Zdanie o „kroku 1" sprostowane.
Zdanie „już czyta potwierdzone" usunięte. Stany 103, 29, 38 opisane zgodnie z
zarzutami (konflikty, TERYT postbackiem, kancelarie bez zgadywania). Docstring
`kpp.pobierz` zgodny z kodem: liczy i zapisuje sumę po pobraniu, nie przelicza
sumy istniejącego pliku.
