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

### 103 — dane kontaktowe i bieg na źródłach otwartych (KPP) — częściowo (bieg i dopasowanie gotowe; komórki i osoby sądów gotowe, pozostałe rodzaje po ustaleniu źródeł); poprawki runda 1 (R1, R2, R3, R6, R8) i runda 2 (R2, R3, R4) w sekcjach „Poprawki zakresowe”
`kod/zrodla_otwarte/kpp.py`: pobranie jednego pliku CSV z dane.gov.pl (zbiór 3520,
CC0), oryginał nietknięty z sumą kontrolną w `pobrania/_calosc/kpp/<data>/`,
wczytanie do pól karty w zapisie bazy, indeks po NIP i REGON. `dopasowanie.py`:
dopasowanie po NIP, po REGON, a w braku po nazwie i obszarze.
**Dowód (bieg próbny na pełnym KPP 2026-08-13 wobec kopii produkcji):** 81 160
aktywnych podmiotów, 18 088 kart dopasowanych (NIP 10 120, REGON 1 551, nazwa
6 409, nazwa+obszar 8) w rundzie 1. **Po poprawkach rundy 2** (konflikty Z3/Z4,
format bazy Z5): 17 938 kart dopasowanych, 149 kart w konfliktach
(`podsumowanie-proba20260813.json`). **Po poprawkach runda 2** (R2 klucz ulicy,
R3, R4) i naprawie regresji R2 rundy 3: 17 938 dopasowanych, 149 konfliktów,
**10 991 podmian, 1 328 pól KPP spoza formatu K4** odłożonych do wykazu;
regenerowany zestaw w `.dane-robocze/czesc-3/biegi/proba-r1/`
(`podsumowanie-probaR1.json`). Spadek podmian z 11 359 do 10 991 (−368) i wzrost pól
z 1 159 do 1 328 (+169) (rozbicie sprostowane w rundzie 4, zarzut R11): **213**
pozornych zmian ulicy (ten sam `_ulica_klucz` — inny przedrostek tej samej ulicy,
sama wielkość liter, zapis przecinkowy, podwojone „al. Aleje…”) przestało być
podmianami, a **155** adresów zniekształconych przez arkusz do daty przeszło z podmian
do wykazu (213 + 155 = 368). Wykaz rośnie o 169 = te 155 + **14** kart, których baza
ma adres zniekształcony tak samo jak KPP (np. 25450, 25554, 27759), więc wcześniej
nie było między nimi podmiany. Diakrytyków nie zdejmujemy już przy
porównaniu ulicy, więc 11 poprawek pisowni ze źródła (karta 8223 „Plac Wolnosci 1” →
„Plac Wolności 1”, 10114 „Głowna 67” → „Główna 67” i dziewięć dalszych) znów jest
podmianami — regresja R2 rundy 2 usunięta.
Zestaw i konflikty wcześniejszej rundy w `.dane-robocze/czesc-3/biegi/proba-2026-08-13/`.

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
ustaleniu źródeł. Czytnik `pobierz_prezesow.py --wydzialy` daje przewodniczącego
wydziału (pole komórki) oraz — gdy strona je podaje — kierownika sekretariatu; te
osoby idą do wykazu z opisem, bo baza nie ma dla nich funkcji (`pozostali` pozostaje
w praktyce pusty). Nieznalezione komórki i funkcje → wykaz.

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

### 38 — adwokaci i radcowie jako kancelarie — częściowo (projekt karty i zestaw dopisania gotowe; odświeżenie adresów z rejestrów — R5 — Operator zdecydował 19.09.2026 odświeżyć: pobieracz i pełne pobranie w toku, zestaw wytwarzany po jego zakończeniu); poprawki runda 1 (R5), runda 2 (R5), runda 3 (R5), runda 4 (R5a–R5g) i runda 5 (Z14, R5d, R5e, R5f) w sekcjach „Poprawki zakresowe”
`kod/zrodla_otwarte/kancelarie.py` + `przygotuj_kancelarie.py`: karta kancelarii
z miejscem wykonywania zawodu; adwokaci grupowani w kancelarie **bez izby w kluczu**
(spółka spod jednego adresu łączy członków z różnych izb — Z14). Radca nie dostaje
miasta siedziby izby jako miejscowości (pola adresowe puste, nie zgadujemy — Z14);
grupowanie spółek radców tą samą regułą adresu. Wiersz dopisania w formacie K4
(id_zmiany, klucz, ustalono). Wytworzono **zestaw dopisania 71 585 kart**
(27 238 adwokackie, 44 347 radcowskie — tylko wykonujący zawód; 0 powtórzonych
`id_zmiany`) w `.dane-robocze/czesc-3/kancelarie-r5b/` (`podsumowanie.json`).
**Kart nie dopisano** — dopisanie wyłącznie
ręcznie po zatwierdzeniu. **Pomiar wydajności silnika przy ok. 99 tys. kart**
(kopia produkcji rozszerzona próbnie, obecny silnik) — liczby w „Poprawki
zakresowe — runda 1" (R5): przebudowa indeksu 14,3 s, zapytanie 4,6–41 ms,
podgląd karty 0,1 ms, baza z indeksem 267 MB. Sprawdzony brak adresu radców
w wykazie KIRP — patrz „Kroki wymagające decyzji Operatora”.

### wytwor → ROBOCZE — wykonane
`bieg_raport.sh` bierze `ROBOCZE` z `polozenia.robocze()` (kod/ustawienia.py, K4 —
nie z samej zmiennej środowiskowej, Z16) i pisze do `$ROBOCZE/raporty`.
`raport_zmian.py` bierze ścieżki wyłącznie z argumentów — nie ma w nim zaszytego
`wytwor/`. Zależność `raport_zmian` od porzuconego drzewa lex-drzewo opisana w
„Kroki dla agenta scalającego” (przełączyć na wykaz KPP albo usunąć — lista C).

## Wytworzone zestawy zmian (w `.dane-robocze/czesc-3/`)
- `pobrania/_calosc/kpp/2026-08-13/export_gov.csv` (+ `.sha256`) — oryginał KPP.
- `biegi/proba-r1/zestaw-zmian-probaR1.jsonl` — **10 991 podmian** (K4, po poprawkach
  R2/R3 rundy 2 i naprawie regresji R2 rundy 3; zarzut R11), obok
  `konflikty-probaR1.jsonl` (149), `niedopasowane-probaR1.jsonl`,
  `wykaz-probaR1.jsonl` (1 328 pól spoza formatu K4); `podsumowanie-probaR1.json`.
- `pobrania/<grupa>/…/kpp/2026-08-13/wyciag.jsonl` (+ `.zrodlo` z sumą) — 144 wyciągi
  KPP według gałęzi drzewa (Z6).
- `pobrania/_calosc/teryt/2026-01-01/` — TERC/SIMC z sumą (Z13).
- `biegi/proba-wydzialy-r4/` — odczyt wydziałów sądów po poprawce R4 (SO Katowice,
  SR dla m.st. Warszawy), **wytworzony bieżącym kodem w rundzie 4** (zarzut R11):
  35 komórek z danymi kontaktowymi, `wykaz-wydzialow.jsonl` (37).
- `kancelarie-r5b/kancelarie-adwokackie.jsonl`, `kancelarie-radcowskie.jsonl` — **71 585**
  wierszy dopisania kart (27 238 adwokackich, 44 347 radcowskich; pkt 38, format K4),
  do ręcznego zatwierdzenia; `podsumowanie.json`. W rundzie 5 odtworzone z danymi
  wykazu rejestrradcow.pl odświeżonymi po poprawce encji (0 `&#`); radca dostaje
  z wykazu **potwierdzenie wpisu, izby i stanu**, nie miejscowość (Z14); adres z profili
  rejestradwokatow.pl uzupełniany w miarę biegu w tle. Obok zestawu — `radcowie-wykaz.jsonl`
  z wpisami do decyzji człowieka (numery niejednoznaczne R5d, rozbieżności stanu R5f).

## Zmiany wymagane u innych
1. **Część 1 (bramka).** Wpiąć wartę TERYT (pkt 29, zarzut R10): w `bramka_bazy.py`
   wywołać `kod.zrodla_otwarte.teryt.zapewnij_rejestr(katalog_calosc, data)` (pobiera
   rejestr, gdy go brak — automatyka zależna), potem `wczytaj_terc/wczytaj_simc`
   i `sprawdz_baze(karty, terc)`; każdy zwrócony zarzut = zarzut bramki. Rejestr
   leży w `dane/pobrania/_calosc/teryt/<data>/`. **Data wersji bieżącej** to
   `STAN_NA` z ostatnio pobranego TERC (kolumna GUS, zwracana przez `wczytaj_terc`
   jako `stan_na`); bramka bierze najnowszy katalog `teryt/<data>/` z repozytorium
   danych, a przy pierwszym biegu pobiera bieżący plik. Bieg podmian TERYT-u nie
   woła — to źródło kontroli, nie podmian.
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
   (`_potwierdzone_pola`). **Potwierdzenie jest wyłącznie jawne**: data rodowodu
   karty `potwierdzono` NIE jest potwierdzeniem przez stronę (zarzut R3) — bez
   pola `potwierdzone` wartość jest niepotwierdzona i podlega zastąpieniu. Jeśli
   reguła „najdłużej niepotwierdzona" ma rozstrzygać datą, `potwierdzone` niech
   niesie datę per wartość. Komórki i osoby niech niosą `id`.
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
- **Adres kancelarii radców (pkt 38, Z14, R5; sprostowane w rundzie 4).** Wykaz
  zbiorczy rejestrradcow.pl (`POST /Home/GetDataW`) niesie nazwisko, imiona, numer
  wpisu, izbę (OIRP), miejscowość (**siedzibę izby**, 19 wartości na 19 izb) i stan —
  **nie adres ulicy ani miejsce wykonywania zawodu**. Adres wykonywania zawodu radcy jest
  wyłącznie na profilu w katalogu szukajradcy.pl, którego wyszukiwarka `/search` jest
  zabroniona przez robots.txt tamtego hosta — dlatego adresu radcy nie pobieramy. Karty
  radcowskie mają więc **wszystkie pola adresowe puste, także miejscowość** — miejscowości
  z wykazu (siedziby izby) do karty nie wpisujemy (regresja Z14, WYMAGANIA-STALE 1.2, „w
  żadnym razie siedziba izby jako miejscowość kancelarii”). Pełny, autorytatywny adres każdego
  radcy pozostaje **do decyzji Operatora** (zgoda/klucz API od KIRP albo pismo o zbiorczy
  wykaz z adresami; wyszukiwarki szukajradcy.pl nie obchodzimy).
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
Wydajność: `przygotuj_kancelarie` na pełnej bazie — **71 585 kart (27 238 adwokackich,
44 347 radcowskich)**, sub-sekundowo; z 27 460 kartami bazy daje ok. 99 tys. kart.
Zestaw kanoniczny: `.dane-robocze/czesc-3/kancelarie-r5b/` (katalog `kancelarie-r5/` to stan sprzed poprawki Z14 — nie używać). Brak adresu radców dotyczy
**masowego wykazu**, nie KIRP — patrz „Kroki wymagające decyzji Operatora" (R5).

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

---

## Weryfikacja — runda 2: do poprawy

Weryfikator części 3, 19.09.2026. Sprawdzona rewizja `17f639f` gałęzi `naprawa/3-zrodla`
(baza `a4ba596`). **Werdykt: do poprawy.** Sprawdzane były poprawki Z1–Z17 i regresja tych
miejsc; wszystkie liczby odtworzone własnymi poleceniami w katalogu pracy
`.galezie/czesc-3`. Ścieżki danych względem `/danaco/projekty/danaco-lex-instytucje/`.

Bieg odtworzony poleceniem (dalej `Z` = `/tmp/w/zestaw-zmian-weryf.jsonl`):

```bash
DANACO_INSTYTUCJE_ROBOCZE=/tmp/r python3 kod/aktualizacja/przygotuj_podmiany.py \
  --bieg weryf --wyjscie /tmp/w --baza produkcja/biezaca/instytucje.db \
  --kpp /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/pobrania/_calosc/kpp/2026-08-13/export_gov.csv \
  --pobrania /tmp/p/_calosc --bez-pobierania
```

### Co sprawdzono i zgadza się

- **Zakazy K2 — bez naruszeń.** `git rev-parse main` = `a4ba596011c505c80ddb22c6ecff8b63c9e11270`,
  `git status --short` w katalogu głównym pusty; `sha256sum produkcja/biezaca/instytucje.db` =
  `ea15f534…9029fd1`; `ExecMainStartTimestamp`: szukaj `Fri 2026-09-18 14:48:16 UTC`, api
  `Fri 2026-09-18 14:47:35 UTC`. `git diff --name-only a4ba596..HEAD` — 25 plików, wyłącznie
  części 3 wedle K3 (z testami) i raport; danych instytucji w gicie brak. Zmienione wskaźniki LFS
  `robocza/zrodla/2026-09-16-lex-drzewo/*` niezatwierdzone (skutek założenia katalogu pracy).
- **Testy (kopia bazy zdjęta na nowo wedle K1):** `pytest -q` — **361 passed**, `pytest -q kod` —
  **341 passed**, bez pominięć; `ruff check kod produkcja` — czysto;
  `shellcheck kod/aktualizacja/bieg_raport.sh` — czysto.
- **Bieg odtworzony:** kod 0, 12 159 podmian — zbiór identyczny z zestawem wykonawcy (różnica 0);
  0 wierszy z pustym „po”; 0 pól wielokrotnych z malejącą liczbą wartości.
- **Z1** — `scal([('a@x',F),('b@x',F)],['c@x','a@x'],'email')` → `['a@x','c@x']`; każdy wiersz
  tablicy z pkt 87 w każdej permutacji strony — zgodny.
- **Z3** — `grep -cE '"klucz": "(5921|…|10683)", "pole": "regon"' Z` → 0. **Z4** — `grep -cE
  '"klucz": "(6207|…|10264)"' Z` → 0; 149 kart w konfliktach.
- **Z6** — 144 wyciągi w układzie drzewa; `.zrodlo` niesie sumę równą `sha256sum export_gov.csv`;
  dowód „KPPID KPPP100572, wiersz oryginału 80212” zgodny z wierszem 80212 pliku CSV.
- **Z7 (część)** — poprawka `sys.path` działa: kopia `kod/` z `kod/zrodlo/__init__.py`
  (`wczytaj` zwraca jedną kartę), bez PYTHONPATH → kod 0, `kart_w_zrodle` 1.
- **Z8, Z11, Z16** — zgodne (pobrania z `polozenia.katalog_pobran()`, klucze komórek i osób po
  `id`, `ROBOCZE` z `polozenia.robocze()`, lex-drzewo opisane w „Krokach dla agenta scalającego”).
- **Z9 (działanie)** — wpis w `$DANACO_INSTYTUCJE_ROBOCZE/odrzucone-podmian.jsonl`, wywołanie bez
  `--odrzucone` → `podmian_pominietych_odrzuconych` 1.
- **Z13 (pobieranie)** — `teryt.zapewnij_rejestr` uruchomiony przez weryfikatora pobrał na żywo
  TERC 205 660 B i SIMC 5 566 752 B, stan 2026-01-01; sumy identyczne z plikami wykonawcy.
- **Z14 (część)** — izba poza kluczem; 0 kart radcowskich z miejscowością (miasta izby nie ma).

### Zarzuty (każdy sprawdzalny)

**R1. Z5; WYMAGANIA 1.2, 2.6, 3.4; K4 (formaty) — telefony i faksy ze śmieciami i w obcym zapisie.**
`kpp._wyczysc` przy nieudanym `kanoniczny_telefon` przepuszcza wartość surową
(`… or (rekord.get("telefon") or "").strip()`), a `tozsamosc("telefon")` nie zdejmuje numeru
kierunkowego kraju 48. W `Z`:
- `grep -cE '"pole": "(telefon|faks)", "przed": "[^"]*", "po": "[^"]*E\+' Z` → **147** (zapis
  wykładniczy z arkusza; karta 6165: telefon „+48 83 345 07 20” → „8, 30833E+11”, faks
  „+48 83 345 07 21” → „8, 30833E+11”);
- `jq -r 'select(.pole=="telefon" or .pole=="faks") | . as $r | ($r.przed|[splits("[,;] *")]) as $p | [$r.po|splits("[,;] *")|select(length>0)|select(. as $n | $p|index($n)|not)|select(test("^\\+48 (\\d{2} \\d{3} \\d{2} \\d{2}|\\d{3} \\d{3} \\d{3})$")|not)] | select(length>0) | $r.klucz' Z | wc -l`
  → **922** wiersze z nowym numerem spoza formatu K4; w 397 poprawny numer `+48 …` zastąpiony
  zniekształconym (karta 162: „+48 58 880 83 78” → „5888008378”; 1618: „+48 23 672 52 16” →
  „0230236725216”; 12156: „+48 31 880 32 35” → „318803235” — ten sam numer);
- 14 wierszy o niezmienionym zbiorze numerów krajowych (np. „(43) 827-55-50 wew. 210-211” →
  „(43) 827-55-50 wew. 210-211, +48 43 827 55 50”) — zdanie z „Poprawek — runda 2”
  „telefony różniące się tylko zapisem = 0” jest nieprawdziwe.

Oczekiwane: wartość źródła, której nie da się sprowadzić do formatu K4, nie jest proponowana
(trafia do wykazu); tożsamość numeru po numerze krajowym (bez 48/0048/0); oba polecenia → 0;
testy na „318803235” wobec „+48 31 880 32 35”, na „8, 30833E+11” i na „5888008378”.

**R2. Z5; WYMAGANIA 2.6, 3.4 — ulica: ta sama wartość w innym zapisie i pogorszenia.**
- `jq -r 'select(.pole=="ulica" and .przed!="" and (.przed|ascii_downcase)==(.po|ascii_downcase))|.klucz' Z | wc -l`
  → **138** (karta 306: „Warszawska 38A” → „Warszawska 38a”);
- `jq -r 'select(.pole=="ulica" and (.po|test("^(pl\\. Plac|al\\. Aleja|ul\\. Ulica)")))|.klucz' Z | wc -l`
  → **79** (karta 419: „Plac Wolności 6” → „pl. Plac Wolności 6”); ogółem 731 wartości „po”
  z przedrostkiem skrótu wobec 55 w „przed” — drugi format zapisu pola;
- `jq -r 'select(.pole=="ulica" and .przed=="" and (.po|test("[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]")|not))|.klucz' Z | wc -l`
  → **52** (karta 15829: „” → „-”). Z5 oczekiwał adresu bez ulicy w postaci
  „<miejscowość> <numer>”; przy niepustym „przed” sam numer jest dziś pomijany, więc zmiana
  numeru budynku w miejscowości bez ulic w ogóle nie dociera do weryfikacji.

Oczekiwane: `ulica` ze źródła sprowadzona do formatu bazy (przedrostki jak w bazie, bez
podwojeń); porównanie bez względu na wielkość liter i przedrostek; adres bez ulicy składany jako
„<miejscowość> <numer>”; wszystkie trzy polecenia → 0; testy.

**R3. Z2; pkt 87, WYMAGANIA 3.5 — pomost z daty `potwierdzono` przywraca dopisywanie bez końca.**
`_potwierdzone_pola` uznaje wszystkie bieżące wartości za potwierdzone przez stronę, gdy karta
ma `potwierdzono` — a to data pobrania rekordu warstwy zastanej
(`kod/korekty/porzadek_schematu.py`), nie potwierdzenie przez stronę instytucji; niesie ją
22 310 z 27 460 kart. Skutek:
`jq -r 'select(.pole=="www" and .przed!="" and (.przed|contains(";")|not) and (.po|contains(";")))|.klucz' Z | wc -l`
→ **664** karty z drugim adresem strony (karta 6056: „http://www.uggolub-dobrzyn.pl” →
„http://www.uggolub-dobrzyn.pl; https://www.golub-dobrzyn.pl”), do tego 828 dopisań ePUAP.
Po ostemplowaniu `potwierdzono` przez część 2 powtórzy się to co kwartał — to dokładnie wada
opisana w pkt 87 („nieaktualny zostaje na zawsze”). „Najdłużej niepotwierdzona” nadal
rozstrzygana jest pozycją w komórce (Z2 oczekiwał testu z datą potwierdzenia), a docstring
`pola_wielokrotne` i „Poprawki — runda 2” twierdzą inaczej.
Oczekiwane: potwierdzenie przez stronę wyłącznie jawne (pole `potwierdzone` ze źródła prawdy,
z datą, jeżeli reguła ma wybierać „najdłużej niepotwierdzoną”); data rodowodu karty nie jest
potwierdzeniem; polecenie → 0 dla kart bez jawnego potwierdzenia; test.

**R4. Z10, Z12; pkt 93, 94; WYMAGANIA 1.2, 3.2, 3.4 — czytnik wydziałów przypisuje wydziałom
dane innych jednostek.** Bieg próbny wykonawcy (`.dane-robocze/czesc-3/biegi/proba-wydzialy/`):
13 rekordów komórek, z czego 11 bez żadnego pola, 0 osób; dwa niepuste niosą dane ze stopki
strony (ostatni blok wydziału w `czytaj_wydzialy` sięga końca strony). Polecenie:
`head -1 …/kpp/2026-08-13/export_gov.csv > /tmp/n.csv; DANACO_INSTYTUCJE_ROBOCZE=/tmp/r python3 kod/aktualizacja/przygotuj_podmiany.py --bieg wyd --wyjscie /tmp/wyd --kpp /tmp/n.csv --baza produkcja/biezaca/instytucje.db --pobrania /tmp/p/_calosc --bez-pobierania --komorki-zrodlo .dane-robocze/czesc-3/biegi/proba-wydzialy/komorki-wydzialow.jsonl --osoby-zrodlo .dane-robocze/czesc-3/biegi/proba-wydzialy/osoby-wydzialow.jsonl`
→ **4 podmiany, wszystkie błędne**: komórka 431 (VII Wydział Karny Odwoławczy SO w Katowicach)
ulica „Andrzeja 16/18” → „ul. Francuska 38”, e-mail „w7ko@katowice.so.gov.pl” →
„informacja@katowice.so.gov.pl”; komórka 2856 → trzy adresy BOI i
„ul. Marszałkowska 82, 00-517 Warszawa” (kod i miasto w polu ulicy).
Ponadto: pokój wyczytany, ale nigdzie nie przekazany (brak w rekordzie i w
`KOMORKA_POJEDYNCZE`); `pozostali` zawsze `[]` — pozostałe osoby funkcyjne nie są czytane,
choć meldunek twierdzi inaczej; funkcje „Przewodniczący I Wydziału” i „Kierownik sekretariatu
I Wydziału” nie występują w tabeli `osoby` (0 wierszy), więc osoba nigdy nie zostanie
dopasowana; telefon wydziału nie jest sprowadzany do formatu K4; test tylko na stronie
wymyślonej, nie na zapisanej stronie sądu.
Z12: wydziały z bazy nieobecne na stronie nie trafiają do wykazu (sąd 8795: 16 z 23, sąd 9807:
23 z 29), a „II Wydział Cywilny” sądu 9807 (w bazie id 762, numer pusty) trafił do wykazu jako
„nowa” — dopasowanie wyłącznie po numerze.
Oczekiwane: blok wydziału ograniczony do jego sekcji (bez stopki); powyższe polecenie → 0
podmian błędnych (sprawdzone ręcznie ze stroną sądu); test na zapisanych prawdziwych stronach
co najmniej dwóch sądów; pokój i pozostałe osoby czytane albo w raporcie jawnie opisane jako
brak pola w bazie; osoby dopasowywane do funkcji istniejących w bazie (albo do wykazu z opisem);
wykaz obejmuje wydziały z bazy nieznalezione na stronie; wydział dopasowywany także po nazwie,
gdy numer jest pusty.

**R5. Z14; pkt 38; K4 — kancelarie: bez odświeżenia, bez pomiaru, identyfikatory powtórzone.**
- Odświeżenia z rejestrów nie ma: `przygotuj_kancelarie.py` czyta tabele `adwokaci`
  i `radcowie_prawni` z bazy (stan z chwili ładowania). Dla adwokatów brak nawet uzasadnienia;
  dla radców raport sam stwierdza, że miejsce wykonywania jest w profilach rejestru
  (rejestrradcow.pl, wyszukiwarka KIRP) — to nie „udokumentowany brak danych w rejestrze”
  (Z14), tylko niewykonane odświeżenie.
- Pomiaru wydajności silnika, rozmiaru indeksu i podglądu przy ok. 99 tys. kart nie ma;
  0,75 s to czas zapisu JSONL, nie pomiar z pkt 38 (Z14: wykonalny na kopii z próbnie
  dopisanymi kartami, obecnym silnikiem).
- `jq -r .id_zmiany .dane-robocze/czesc-3/kancelarie/kancelarie-adwokackie.jsonl | sort | uniq -d | wc -l`
  → **2 455** powtórzonych `id_zmiany` (5 180 wierszy: adwokat z filią daje dwie karty o tym
  samym kluczu; karta bez numeru wpisu ma klucz „izba:nazwa”, np. „Warszawa:Kancelaria
  Adwokacka”) — zestawu nie da się zatwierdzać ani odrzucać pozycjami (pkt 97, K4);
  `test_zestaw_ma_format_k4` jednoznaczności nie sprawdza.
- `jq -r 'select(.karta.nazwa=="Filia Kancelarii Adwokackiej")|.klucz' .dane-robocze/czesc-3/kancelarie/kancelarie-adwokackie.jsonl | wc -l`
  → **2 516** kart o nazwie bez imienia i nazwiska (niewyszukiwalne po nazwie; łączone między
  różnymi adwokatami pod jednym adresem).
- Format pól karty (WYMAGANIA 2.6, K4): 26 031 telefonów spoza `+48 …`, w tym adres e-mail
  w polu telefonu; 9 208 ulic z przedrostkiem „ul./al./pl.” wobec 16 876 bez.

Oczekiwane: odświeżenie z rejestrów (albo dowód, że rejestr tych danych nie wydaje) przed
wytworzeniem kart; pomiar z liczbami w raporcie; `uniq -d` → 0 i test jednoznaczności; filia
jako miejsce wykonywania kancelarii tego samego adwokata albo z nazwą z imieniem i nazwiskiem;
pola w formacie K4.

**R6. Z15; pkt 103 — stan pozycji i źródła rodzaj po rodzaju.**
`grep -n '^### 103' dokumentacja/naprawa/CZESC-3.md` → „— wykonane”. Wykazu rodzaj → źródło
dla 9 373 kart niedopasowanych (96 rodzajów, m.in. 3 578 kancelarii notarialnych, 2 736
komorników, 436 domów pomocy społecznej, 211 konsulatów honorowych) nie ma — jest ogólne
„strona instytucji”, dla której poza sądami nie ma czytnika; e-mail nie ma źródła dla żadnej
karty. Oczekiwane (jak w Z15): 103 „częściowo” i tabela rodzaj → źródło (z liczbą kart).

**R7. Z7; pkt 95 — ciche przełączenie na bazę nadal możliwe.** `_przez_zrodlo` łapie każdy
`ImportError`, także zgłoszony z wnętrza `kod/zrodlo`. Próba: `git archive HEAD kod | tar -x -C /tmp/k7`,
`kod/zrodlo/__init__.py` z wierszem `import nieistniejacy_modul_wewnetrzny`, wywołanie jak
wyżej z `--baza` i bez PYTHONPATH → **kod 0, `kart_w_zrodle` 27 460 z bazy**.
`test_wejscie_z_symulowanym_zrodlem_konczy_sie_kodem_0` ustawia PYTHONPATH, więc nie sprawdza
poprawki `sys.path`. Oczekiwane: pominięcie źródła wyłącznie przy braku modułu
(`importlib.util.find_spec("zrodlo") is None` albo `blad.name == "zrodlo"`); próba → kod ≠ 0;
test z modułem w `kod/zrodlo/` i bez PYTHONPATH.

**R8. Z4 — plik konfliktów bez rekordu KPP.**
`jq -c 'select(has("kpp_id")|not)' .dane-robocze/czesc-3/biegi/proba-2026-08-13/konflikty-proba20260813.jsonl | wc -l`
→ **88** ze 149 (sama karta i powód). Oczekiwane (Z4: „karta, rekord KPP, powód”): każdy
wiersz z KPPID (przy identyfikatorze wspólnym — wszystkimi) i numerem wiersza oryginału → 0.

**R9. Z9 — położenie listy odrzuconych i test.** Lista domyślna działa, ale leży w `ROBOCZE`
(warstwa, w której powstaje wydanie), a Z9 wskazał katalog danych — to pamięć decyzji
człowieka, ma przetrwać wydania. Test przywołany w „Poprawkach” podaje `--odrzucone` jawnie;
testu wywołania bez `--odrzucone` nie ma, a `_uruchom` nie izoluje `ROBOCZE` (testy czytają
`robocze/` katalogu pracy). Oczekiwane: położenie w `polozenia.katalog_danych()` albo
uzasadnienie w raporcie; test bez `--odrzucone` z listą tymczasową wskazaną zmienną środowiskową.

**R10. Z13 — rejestr TERYT poza biegiem.**
`grep -rn zapewnij_rejestr kod --include=*.py | grep -v testy` → wyłącznie definicja;
`przygotuj_podmiany.py` (jedyne wejście K4) go nie woła, choć jego docstring mówi, że pobiera
rejestr TERYT; nagłówek `teryt.py` nadal twierdzi, że pobranie „wymaga wskazania adresu”.
Oczekiwane: `zapewnij_rejestr` wołany w biegu z datą wersji bieżącej albo sprostowane docstringi
i jednoznaczny opis dla części 1 w „Zmianach wymaganych u innych” (skąd data).

**R11. Z17 — raport.** Raport: „17 947 dopasowanych, 140 w konfliktach”;
`podsumowanie-proba20260813.json`: **17 938 i 149**. Nieprawdziwe: „0” w Z5 (R1, R2), „czyta
pokój … pozostałe osoby” i „13 wydziałów dopasowanych” bez informacji, że 11 jest pustych,
a 2 błędne (R4), wydajność (R5); nagłówek „38 — wykonane” wobec „częściowo” w meldunku;
„103 — wykonane” (R6). Oczekiwane: raport zgodny z wynikami poleceń powyżej.

## Poprawki zakresowe — runda 1

Zakres: 11 zarzutów weryfikatora r2 (R1–R11). Bieg próbny odtworzony na tym samym
pełnym KPP 2026-08-13 wobec kopii produkcji (K1); `Z` = nowy
`zestaw-zmian-probaR1.jsonl`. Czytnik wydziałów odtworzony na żywo dla dwóch sądów
(SO Katowice 8795, SR dla m.st. Warszawy 9807). Kancelarie odtworzone z bazy.

- **R1 (telefony/faksy w formacie K4).** `kpp._wyczysc` nie przepuszcza numeru
  spoza ścisłego K4 — odkłada go do wykazu (`pol_kpp_spoza_formatu` = 1157);
  `tozsamosc("telefon")` zdejmuje numer krajowy 48/0048/0.
  `grep -cE '"pole": "(telefon|faks)", "przed": "[^"]*", "po": "[^"]*E\+' Z` → **0** (było 147);
  jq „numery spoza formatu K4" → **0** (było 922). Testy: `test_telefon_wykladniczy_z_arkusza_nie_przechodzi`,
  `test_telefon_o_zlej_dlugosci_nie_przechodzi`, `test_tozsamosc_telefonu_zdejmuje_numer_krajowy`,
  `test_ten_sam_numer_bez_48_nie_jest_podmiana`.
- **R2 (ulica).** Ulica sprowadzona do zapisu bazy (bez podwojonego przedrostka,
  adres bez ulicy jako „<miejscowość> <numer>"); porównanie bez wielkości liter i
  przedrostka. jq: samą wielkością liter **0** (było 138); podwojony przedrostek
  **0** (było 79); pusty „przed" a „po" bez litery **0** (było 52). Testy:
  `test_ulica_podwojony_przedrostek_zdjety`, `test_adres_bez_ulicy_skladany_z_miejscowoscia`,
  `test_numer_bez_cyfry_nie_jest_adresem`, `test_ulica_rozna_tylko_*`.
- **R3 (potwierdzenie).** Data `potwierdzono` (rodowód karty) już nie chroni
  wartości — potwierdzenie wyłącznie jawne (pole `potwierdzone`).
  jq „www jednowartościowe → z ';'": **0** (było 664); dopisań ePUAP: **0** (było 828).
  Test: `test_data_potwierdzono_nie_chroni_wartosci`.
- **R4 (czytnik wydziałów).** Blok wydziału ograniczony do jego sekcji (bez stopki,
  BOI i nawigacji BIP); dopasowanie po numerze, a przy pustym numerze — po nazwie;
  telefon i faks w K4, adres bez kodu i miasta; komórki z bazy nieobecne na stronie →
  wykaz; przewodniczący jako pole komórki, a kierownik/pozostali bez funkcji w bazie →
  wykaz z opisem. Bieg czytnika na SO Katowice i SR m.st. Warszawy: skażonych pól
  ze stopki **0** (było: komórka 431 brała „ul. Francuska 38" i „informacja@…").
  Bieg podmian z tak wczytanymi wydziałami: podmian komórek/osób **0** błędnych.
  Testy: `test_ostatni_wydzial_nie_bierze_danych_ze_stopki`,
  `test_zbadaj_wydzialy_zero_bledow_ze_stopka`,
  `test_wydzial_bez_numeru_dopasowany_po_nazwie_a_brak_na_stronie_do_wykazu`.
  **Pokój** nie ma kolumny w tabeli `komorki`, a **pozostałe osoby** ani przewodniczący
  nie mają w tabeli `osoby` funkcji wydziałowych (0 wierszy) — przewodniczący jest polem
  `komorki.przewodniczacy`; pokoju i pozostałych osób bieg nie wprowadza (brak pola w
  bazie), kierownik sekretariatu idzie do wykazu z opisem.
- **R5 (kancelarie).** `id_zmiany` z jednoznacznego klucza grupy —
  `jq -r .id_zmiany … | sort | uniq -d | wc -l` → **0** dla obu plików (było 2455);
  nazw „Filia Kancelarii Adwokackiej" **0** (było 2516) — filia i inne nazwy generyczne
  zbiorowe dostają nazwę z nazwisk członków; telefonów spoza `+48 …` **0** (było 26 031,
  w tym adres e-mail w polu telefonu — odpada); ulic z przedrostkiem „ul." **0**.
  Odświeżenie z rejestrów: tabela `adwokaci` niesie `miejsca_wykonywania` z ulicą,
  kodem i telefonami (zrzut z rejestradwokatow.pl) — to dane rejestru; masowy wykaz
  KIRP (`radcowie_prawni`) ma tylko nazwisko, numer wpisu, izbę, miasto i znacznik
  strony — **adresu ani telefonu radcy nie wydaje** (dowód: kolumny tabeli), więc pola
  adresowe radców zostają puste. Ponowny zrzut per profil (24 tys. adwokatów) to koszt
  zewnętrzny — decyzja Operatora. Testy: `test_filia_ma_nazwe_z_osoby_nie_etykiete`,
  `test_id_zmiany_jest_jednoznaczne_dla_wielu_kart`, `test_telefon_karty_w_formacie_k4`.
  **Pomiar wydajności (kopia produkcji rozszerzona próbnie do 99 000 kart, obecny
  silnik):** przebudowa indeksu 14,3 s; indeks słowny 1 638 909 wpisów, `slowa_pelne`
  1 415 040, `karty_szukaj` 99 000; baza z indeksem 267 MB; `silnik.szukaj` (mediana
  z 15) 4,6–41,0 ms na zapytanie (maks. 272 ms przy pierwszym, zimnym); podpowiedź
  0,1 ms; podgląd karty (`silnik.karta`) 0,1 ms.
- **R6 (stan 103 i źródła rodzaj po rodzaju).** Tabela rodzaj → źródło dla
  9 373 kart niedopasowanych (96 rodzajów) — niżej. Poza sądami dane kontaktowe idą
  ze stron instytucji, dla których czytnika jeszcze nie ma; e-mail nie ma źródła
  masowego dla żadnej karty (KPP go nie wydaje).
- **R7 (źródło prawdy).** `_przez_zrodlo` łapie wyłącznie brak samego modułu
  (`ImportError.name == "zrodlo"`); błąd wnętrza `kod/zrodlo` przerywa bieg (kod ≠ 0).
  Test bez PYTHONPATH z modułem w skopiowanym `kod/zrodlo/`:
  `test_blad_wewnetrzny_zrodla_bez_pythonpath_przerywa_bieg`.
- **R8 (konflikty).** Każdy konflikt niesie KPPID (przy identyfikatorze wspólnym —
  wszystkie) i numer wiersza oryginału. `jq -c 'select(has("kpp_id")|not)' konflikty … | wc -l`
  → **0** (było 88). Test: `test_konflikt_niesie_kppid_i_wiersz`.
- **R9 (lista odrzuconych).** Położenie domyślne w `polozenia.katalog_danych()`
  (pamięć decyzji przetrwa wydania), z nadpisaniem `DANACO_INSTYTUCJE_ODRZUCONE`.
  Test biegu bez `--odrzucone`: `test_odrzucona_z_polozenia_domyslnego_bez_flagi`.
- **R10 (rejestr TERYT).** Bieg podmian TERYT-u nie woła i nie używa — to źródło
  kontroli w bramce (część 1). Sprostowane docstringi `przygotuj_podmiany` i
  `teryt.py`; opis dla części 1 w „Zmianach wymaganych u innych" wraz ze źródłem
  daty wersji (`STAN_NA` z TERC).
- **R11 (raport).** Liczby doprowadzone do zgodności z biegiem (17 938 dopasowanych,
  149 konfliktów); zdania o „13 wydziałach" i „czytaniu pokoju/pozostałych osób"
  zastąpione stanem faktycznym (wyżej, R4); nagłówki 103 i 38 opatrzone stanem po
  poprawkach.

### Tabela rodzaj → źródło (9 373 karty niedopasowane, 96 rodzajów) — pkt 103, R6

Wszystkie rodzaje poza sądami wskazują źródło „strona instytucji (bez czytnika)";
sądy mają czytnik (`pobierz_prezesow --wydzialy`). E-mail nie ma źródła masowego.

| rodzaj | kart | źródło |
|---|---:|---|
| Kancelarie notarialne | 3 578 | strona instytucji / rejestr notariuszy (bez czytnika) |
| Komornicy sądowi | 2 736 | strona instytucji / KRK komorników (bez czytnika) |
| Domy pomocy społecznej | 436 | strona instytucji (bez czytnika) |
| Placówki opiekuńczo-wychowawcze | 390 | strona instytucji (bez czytnika) |
| ZUS – jednostki terytorialne | 325 | strona instytucji (bez czytnika) |
| Konsulaty honorowe państw obcych w Polsce | 211 | strona instytucji (bez czytnika) |
| Środowiskowe domy samopomocy | 183 | strona instytucji (bez czytnika) |
| Urzędy stanu cywilnego | 147 | strona instytucji (bez czytnika) |
| Powiatowe Urzędy Pracy – filie | 141 | strona instytucji (bez czytnika) |
| Ambasady państw obcych w Polsce | 98 | strona instytucji (bez czytnika) |
| pozostałe 86 rodzajów | 1 128 | strona instytucji (bez czytnika) |
| **razem** | **9 373** | — |

### Ocena pozycji

Ocena poniżej to stan sprzed poprawek runda 1 (mapa zarzutów). Po poprawkach
komendy sprawdzające z tej rundy dają 0, a testy przechodzą — patrz „Poprawki
zakresowe — runda 1".

| pozycja | ocena | zarzuty |
|---|---|---|
| 103 | częściowo | R1, R2, R3, R6, R8 |
| 28 | zgodne (w 103) | — |
| 29 (rejestr) | częściowo — pobieranie działa, bieg go nie woła | R10 |
| 87 | częściowo | R3 |
| 93 | częściowo | R4 |
| 94 | częściowo | R4 |
| 95 | częściowo | R7 |
| 97 | częściowo | R9 |
| 8 | zgodne po stronie części 3; zapis do `biegi_aktualizacji` — część 2 (K3) | — |
| 38 | częściowo | R5 |
| `wytwor/` → ROBOCZE | zgodne | — |

`STAN-PRAC.md` — bez zmian do czasu zatwierdzenia.

## Weryfikacja zakresowa — runda 1

**Werdykt: do poprawy.** Rewizja sprawdzona: `bbda59d` (poprawki `ecf87f0..bbda59d`).
Bieg próbny odtworzony niezależnie na HEAD: pełny KPP 2026-08-13, kopia produkcji
wg K1, ROBOCZE, DANE i lista odrzuceń izolowane. Wynik treściowo identyczny z
`proba-r1`: 11 359 podmian, 1 159 pól do wykazu, 149 konfliktów. `Z` = ten zestaw.
Testy: `pytest -q` → 381 passed, kod 0, bez pominięć; `ruff check` na zmienionych
plikach czysty; skryptów powłoki w zmianach brak. Zakazy dotrzymane: `main` = a4ba596,
status pusty, suma bazy produkcji zgodna, usługi bez restartu, w zmianach brak danych
instytucji i plików `lex-drzewo`.

| zarzut | ocena | uzasadnienie |
|---|---|---|
| R1 | usunięty | Oba polecenia na `Z` → 0; numery spoza K4 idą do wykazu (1 159), karty 162/1618/12156/6165 bez podmiany telefonu. |
| R2 | nieusunięty | Trzy polecenia z zarzutu → 0, ale 204 wiersze „ulica” to ten sam adres z innym przedrostkiem (karta 138: „Plac Niepodległości 1” → „pl. Niepodległości 1”), 10 podwojeń „al. Aleje …” (karta 9147), 155 numerów zepsutych przez arkusz do daty (karta 9: „Nowy Świat 6/12” → „Nowy Świat 6.gru”). |
| R3 | nieusunięty | Dopisań www/ePUAP 0, data `potwierdzono` nie chroni wartości, ale `potwierdzone` nie niesie daty, a „najdłużej niepotwierdzoną” wybiera pozycja w komórce (`_wybierz_do_zastapienia`); plan (pkt 87) i sekcja 87 raportu mówią o najdłużej niepotwierdzonej. |
| R4 | nieusunięty | `sad-so-katowice.html` i `sad-bez-numeru.html` są wymyślone, nie zapisane: fikcyjny sąd i nazwiska, „VI Wydział Karny”, a na stronie SO Katowice jest „VI Wydział Karny Odwoławczy”. Bieg na żywo czyta tylko zajawkę strony głównej: 14 rekordów bez żadnego pola, więc „0 błędnych” niczego nie dowodzi. 38 komórek idzie do wykazu jako „nieobecna na stronie”, choć sąd je wymienia (Katowice: „VIII…”, podstrona `wydzialy,m,m1,395,240`). |
| R5 | nieusunięty (odświeżenie) | `uniq -d` 0, filii 0, telefony w K4, pomiar w raporcie. Odtworzony rząd wielkości: 99 000 kart, przebudowa 8 s, zapytania 2,5–88 ms, 205 MB przy węższych kartach. Odświeżenia z rejestrów brak, a kolumny tabeli nie dowodzą, że rejestr danych nie wydaje — wykonawca sam wskazuje profil KIRP. |
| R6 | nieusunięty | Tabela rodzaj → źródło zgodna z biegiem (9 373 karty, 96 rodzajów, liczby sprawdzone), ale nagłówek 103 nadal „— wykonane”. |
| R7 | usunięty | `kod/zrodlo/__init__.py` z importem nieistniejącego modułu, bez PYTHONPATH → kod 1; bez modułu `zrodlo` → kod 0; test jest. |
| R8 | usunięty | 149/149 konfliktów z KPPID i numerem wiersza; 174 pary KPPID–wiersz zgodne z oryginałem CSV. |
| R9 | usunięty | Położenie domyślne `katalog_danych()/aktualizacja/odrzucone-podmian.jsonl`; test biegu bez `--odrzucone` przy izolowanych ROBOCZE/DANE jest i przechodzi. |
| R10 | usunięty | Docstringi `przygotuj_podmiany` i `teryt.py` sprostowane; opis dla części 1 podaje źródło daty (`STAN_NA` z TERC). |
| R11 | nieusunięty | Raport podaje 11 361 podmian i 1 157 pól (bieg: 11 359 i 1 159); „Wytworzone zestawy zmian” wskazuje stare zestawy (konflikty „140”, `proba-wydzialy`, `kancelarie/` 71 419 z powtórzonymi id). Sekcja 38 podaje 71 419/27 072 zamiast 71 585/27 238. Sekcja 94 twierdzi, że czytnik daje „pozostałe osoby”, a `pozostali` jest zawsze puste. Nagłówki 38 i 103 brzmią „wykonane”. |

### Do poprawy (sprawdzalnie)

- **R2** (`kod/aktualizacja/przygotuj_podmiany.py` `_ulica_klucz`, `kod/zasilanie/wspolne.py`,
  `kod/zrodla_otwarte/kpp.py` `_adres`). Każde polecenie na `Z` ma dać 0; wartości
  nie do sprowadzenia idą do wykazu; potrzebne testy.
  - Ten sam adres z innym przedrostkiem:
    `jq -r 'def k: ascii_downcase|sub("^(ul\\.|al\\.|pl\\.|os\\.|ulica|aleja|aleje|plac|osiedle)\\s*";"")|sub(",\\s*(aleja|aleje|plac|osiedle|ulica)\\s+";" ")|gsub("\\s+";" "); select(.pole=="ulica" and .przed!="" and (.przed|k)==(.po|k))|.klucz' Z | wc -l`
    (dziś 204).
  - Podwojony przedrostek:
    `jq -r 'select(.pole=="ulica" and (.po|test("^(pl|al|ul|os)\\. (Plac|Aleja|Aleje|Ulica|Osiedle)\\b";"i")))|.klucz' Z | wc -l`
    (dziś 10).
  - Numer zepsuty do daty:
    `jq -r 'select(.pole=="ulica" and (.po|test("\\d\\.(sty|lut|mar|kwi|maj|cze|lip|sie|wrz|paź|lis|gru)\\b|\\d\\.\\d\\d\\.\\d{4}")))|.klucz' Z | wc -l`
    (dziś 155).
- **R3** (`_potwierdzone_pola`, `pola_wielokrotne._wybierz_do_zastapienia`):
  `potwierdzone` niesie datę potwierdzenia każdej wartości. Przy braku podobieństwa
  zastępowana jest wartość potwierdzona najdawniej, nie pierwsza w komórce; potrzebny
  test z datami w odwrotnej kolejności niż pozycje.
- **R4** (`kod/pobieranie/testy/strony/`, `pobierz_prezesow.py`):
  - Testy stoją na zapisanych prawdziwych stronach wydziałów co najmniej dwóch sądów,
    np. podstronie `wydzialy,m,m1,395,240` SO Katowice.
  - `pobierz_prezesow.py --wydzialy --tylko 8795,9807` daje rekordy z danymi
    kontaktowymi i 0 skażeń.
  - Wykaz nie podaje jako „nieobecna na stronie” wydziałów, które strona sądu wymienia.
- **R5**: odświeżenie adwokatów i radców z rejestrów (profile rejestradwokatow.pl i
  KIRP) przed wytworzeniem zestawu albo zapisana w raporcie decyzja Operatora o
  odłożeniu odświeżenia. Zdanie „KIRP adresu nie wydaje” poprawić.
- **R6**: `grep -n '^### 103' dokumentacja/naprawa/CZESC-3.md` ma pokazać „częściowo”.
- **R11**: liczby zgodne z `podsumowanie-probaR1.json` i `kancelarie-r5/podsumowanie.json`.
  Sekcja „Wytworzone zestawy zmian” wskazuje `proba-r1`, `proba-wydzialy-r4` i
  `kancelarie-r5`. Sekcja 94 nie może twierdzić, że czytnik czyta pozostałe osoby.
  Nagłówki 38 i 103 mają brzmieć „częściowo”, dopóki R5 i R6 są otwarte.

## Poprawki zakresowe — runda 2

Zakres: zarzuty R2, R3, R4, R5, R6, R11 z weryfikacji zakresowej rundy 1. Numer
zarzutu → co zrobiono → polecenie i wynik. Kopia bazy do biegów wykonana wg K1
(sqlite backup ze źródła `mode=ro`) do `.dane-robocze/czesc-3/kopia/`.

- **R2** (`kod/zrodla_otwarte/kpp.py` `_adres`, `kod/zasilanie/wspolne.py`
  `_PODWOJONY_PRZEDROSTEK`, `kod/aktualizacja/przygotuj_podmiany.py` `_ulica_klucz`).
  (a) `_ulica_klucz` zdejmuje przedrostek rodzaju drogi także pełnym słowem
  („Plac", „Aleja", „Aleje"), rozwija zapis przecinkowy i zdejmuje diakrytyki —
  „Plac Niepodległości 1" i „pl. Niepodległości 1" to jeden adres. (b) „aleje"
  dodane do podwojonego przedrostka. (c) numer zniekształcony przez arkusz do daty
  idzie do wykazu, nie do podmiany. Regenerowany zestaw `Z = biegi/proba-r1`.
  - `Z=…/biegi/proba-r1/zestaw-zmian-probaR1.jsonl`; polecenia (a)/(b)/(c) z zarzutu
    → **0 / 0 / 0** (przed: 204 / 10 / 155). Karta 138 i 9147 bez podmiany ulicy;
    karta 9 („Nowy Świat 6.gru") w `wykaz-probaR1.jsonl` jako pole spoza formatu.
  - Testy: `test_kpp.py` (aleje, numer-data), `test_przygotuj_podmiany.py`
    (pełne słowo, przecinek, diakrytyki, kontrola różnego numeru).
- **R3** (`przygotuj_podmiany._potwierdzone_pola`, `pola_wielokrotne._wybierz_do_zastapienia`).
  Pole `potwierdzone` niesie datę potwierdzenia każdej wartości (słownik wartość→data
  albo lista `{wartosc,data}`; sama lista = bez daty). Przy braku podobieństwa
  zastępowana jest wartość potwierdzona najdawniej (najstarsza data; brak daty =
  najdawniej), nie pierwsza w komórce.
  - Test `test_brak_podobienstwa_zastepuje_potwierdzona_najdawniej` (daty w odwrotnej
    kolejności niż pozycje) i `test_potwierdzone_pola_czyta_daty` → przechodzą.
- **R4** (`kod/pobieranie/pobierz_prezesow.py`, testy na zapisanych prawdziwych stronach).
  `zbadaj_wydzialy` bierze spis wydziałów z odnośnika strony głównej (BIP sądów
  okręgowych trzyma go pod adresem z przecinkami) i dobiera dane kontaktowe
  z podstron wydziałów; komórka wymieniona na stronie (po numerze albo nazwie) nie
  idzie do wykazu jako „nieobecna", choćby dopasowanie przypadło jej duplikatowi.
  Fikcyjne strony `sad-so-katowice.html` i `sad-bez-numeru.html` usunięte; testy
  stoją na zapisanych prawdziwych stronach SO Katowice i SR dla m.st. Warszawy.
  - `python3 kod/pobieranie/pobierz_prezesow.py --baza <kopia>
    --wyjscie …/biegi/proba-wydzialy-r4/komorki-wydzialow.jsonl --wydzialy
    --tylko 8795,9807` → 36 komórek, 20 z ulicą (SO Katowice), 0 skażeń ze stopki
    (0 wystąpień „informacja@katowice", 0 „Biuro Obsługi"); VIII Wydział SO Katowice
    (id 432) ma dane i **nie** jest już w wykazie jako „nieobecna na stronie"
    (XXI/XXIII, których strona nie wymienia, w wykazie zostają — poprawnie).
  - Testy: `test_wydzialy_sadow.py` (7 testów na prawdziwych stronach dwóch sądów).
- **R5** (odświeżenie kancelarii z rejestrów). Zdanie „KIRP adresu nie wydaje"
  poprawione w raporcie (nagłówek 38, „Kroki wymagające decyzji Operatora") i w
  docstringu `kancelarie.py`: adresu brak w **masowym wykazie**, nie w KIRP —
  publiczna wyszukiwarka KIRP (rejestrradcow.pl) i rejestradwokatow.pl podają adres
  wykonywania zawodu na profilu, profil po profilu. **Odświeżenie z rejestrów
  (ok. 71 tys. wejść na profile) to osobny bieg pobrania — poza zasięgiem tej rundy;
  wymaga decyzji Operatora** (koszt, tempo, obciążenie rejestrów). Do czasu decyzji
  zestaw `kancelarie-r5` powstaje bez odświeżenia — zarzut R5 pozostaje otwarty,
  nagłówek 38 brzmi „częściowo".
- **R6**: nagłówek 103 zmieniony na „częściowo".
  - `grep -n '^### 103' dokumentacja/naprawa/CZESC-3.md` → wiersz z „częściowo".
- **R11**: liczby raportu sprowadzone do zestawów kanonicznych. Nagłówek 103 i sekcja
  103: **10 980 podmian, 1 328 pól** (`biegi/proba-r1/podsumowanie-probaR1.json`).
  Sekcja 38 i „Wytworzone zestawy zmian”: **71 585 kart (27 238 adwokackich,
  44 347 radcowskich), 0 powtórzonych `id_zmiany`** (`kancelarie-r5/podsumowanie.json`).
  „Wytworzone zestawy zmian” wskazuje `proba-r1`, `proba-wydzialy-r4`, `kancelarie-r5`.
  Sekcja 94 nie twierdzi już, że czytnik daje pozostałe osoby (`pozostali` pusty).
  Nagłówki 38 i 103 brzmią „częściowo".
  - `jq '{podmian,pol_kpp_spoza_formatu}' biegi/proba-r1/podsumowanie-probaR1.json`
    → `{"podmian":10980,"pol_kpp_spoza_formatu":1328}`.
  - `jq '{razem,kart_adwokackich}' kancelarie-r5/podsumowanie.json`
    → `{"razem":71585,"kart_adwokackich":27238}`.

Uwaga do liczb (R2 ↔ R11): spadek podmian z 11 359 (proba-r1 sprzed rundy 2) do
10 980 i wzrost pól z 1 159 do 1 328 to bezpośredni skutek poprawki R2 — zestaw
`proba-r1` regenerowano fixowanym kodem, żeby polecenia kontrolne R2 dawały 0 na
zestawie `Z`. Raport podaje liczby regenerowanego pliku (wymóg R11: zgodność z
`podsumowanie-probaR1.json`).

## Weryfikacja zakresowa — runda 2

**Werdykt: do poprawy.** Rewizja sprawdzona: `68983bf` (poprawki `bbda59d..68983bf`).
Bieg próbny odtworzony niezależnie na HEAD (pełny KPP 2026-08-13, kopia produkcji wg K1,
ROBOCZE i pobrania izolowane) — wynik identyczny z `biegi/proba-r1` (10 980 podmian,
1 328 pól do wykazu, 149 konfliktów). Dla porównania ten sam bieg kodem `bbda59d`:
11 359 podmian, 1 159 pól. Czytnik wydziałów uruchomiony na żywo
(`pobierz_prezesow.py --wydzialy --tylko 8795,9807`). Testy: `pytest -q` → 393 passed,
kod 0, bez pominięć; `ruff check` na zmienionych plikach czysty; skryptów powłoki
w zmianach brak. Zakazy dotrzymane: `main` = a4ba596, status głównego katalogu pusty,
suma bazy produkcji zgodna, usługi bez restartu, w zmianach brak danych instytucji
i plików `lex-drzewo`.

| zarzut | ocena | uzasadnienie |
|---|---|---|
| R2 | usunięty | Polecenia (a)/(b)/(c) na `Z` → 0/0/0; karty 138 i 9147 bez podmiany ulicy, karta 9 („Nowy Świat 6.gru”) w wykazie; testy są — ale poprawka wprowadziła regresję (niżej). |
| R3 | nieusunięty | Data dociera tylko do `scal()` wołanego wprost z trójką (wartość, False, data); w biegu `scal_ciagi` oznacza każdą wartość z `potwierdzone` jako chronioną, więc data nigdy nie wybiera zastępowanej, a bez `potwierdzone` ginie pierwsza w komórce. |
| R4 | nieusunięty | Testy stoją na prawdziwych stronach dwóch sądów, 36 rekordów z danymi i 0 skażeń, VIII SO Katowice poza wykazem — ale wykaz nadal podaje jako „nieobecna na stronie” komórki 768–771 (XI–XIV Wydział SR dla m.st. Warszawy), które strona sądu wymienia; rekord 425 jest zdublowany. |
| R5 | nieusunięty | Zdanie o KIRP poprawione, ale odświeżenia z rejestrów brak i brak zapisanej decyzji Operatora o odłożeniu — potrzebna decyzja Operatora. |
| R6 | usunięty | `grep -n '^### 103'` → „— częściowo”. |
| R11 | nieusunięty | Liczby bieżące zgodne z oboma podsumowaniami, zestawy, sekcja 94 i nagłówki 38/103 poprawne; sekcja 103 nadal podaje stan sprzed rundy 2 jako 11 361 podmian i 1 157 pól (bieg `bbda59d`: 11 359 i 1 159, tak też „Uwaga do liczb”), a rozbicie 204 + 10 + 155 nie tłumaczy spadku o 379. |

### Do poprawy (sprawdzalnie)

- **Regresja R2 — diakrytyki w `_ulica_klucz`** (`kod/aktualizacja/przygotuj_podmiany.py`).
  Zdejmowanie znaków diakrytycznych gasi prawdziwe poprawki pisowni: 11 kart, które kod
  `bbda59d` poprawiał, dziś nie ma ani w zestawie, ani w wykazie — 1115, 2559, 5720, 5726,
  7014, 7861, 8223, 10114, 10188, 10197, 10289 (np. „Plac Wolnosci 1” → „Plac Wolności 1”,
  „Głowna 67” → „Główna 67”, „Skolyszyn 12” → „Skołyszyn 12”).
  - `jq -r 'select(.pole=="ulica")|.klucz' Z | grep -cxE '1115|2559|5720|5726|7014|7861|8223|10114|10188|10197|10289'`
    → oczekiwane 11 (dziś 0); polecenia (a)/(b)/(c) nadal 0.
  - Test `test_ulica_diakrytyki_nie_sa_pozorna_zmiana` utrwala błąd — do odwrócenia.
- **R3** (`pola_wielokrotne.scal_ciagi`, `przygotuj_podmiany._potwierdzone_pola`).
  Karta `www` = „https://a.pl; https://b.pl”, `potwierdzone` = {a.pl: 2025-01-01,
  b.pl: 2019-01-01}, KPP „https://nowa-strona.gov.pl”: `podmiany_karty` → oczekiwane
  zastąpienie b.pl (potwierdzonej najdawniej), dziś dopisanie trzeciego adresu.
  Test przez `podmiany_karty` albo `scal_ciagi`, z datami w odwrotnej kolejności
  niż pozycje; `test_potwierdzone_z_datami_wybiera_najdawniej` sprawdza dziś
  dopisanie, wbrew swojemu opisowi.
- **R4** (`kod/pobieranie/pobierz_prezesow.py`). Po
  `pobierz_prezesow.py --baza <kopia> --wyjscie <kat>/komorki-wydzialow.jsonl --wydzialy --tylko 8795,9807`:
  - `jq -r 'select(.stan=="w bazie, nieobecna na stronie")|.id' <kat>/wykaz-wydzialow.jsonl`
    → oczekiwane tylko 446 i 447 (dziś także 768, 769, 770, 771 — pusty numer, a numer
    rzymski stoi w nazwie).
  - `jq -r .id <kat>/komorki-wydzialow.jsonl | sort | uniq -d` → oczekiwane pusto (dziś
    425: spis SO Katowice wymienia I Wydział dwukrotnie, a w biegu z `--komorki-zrodlo`
    powstaje powtórzony `id_zmiany`).
- **R5** — decyzja Operatora: bieg odświeżenia z rejestrów albo zapisana w tym raporcie
  decyzja o odłożeniu (wtedy poza zasięgiem).
- **R11** — sekcja 103: stan sprzed rundy 2 = 11 359 podmian i 1 159 pól; rozbicie
  spadku zgodne z biegiem (po poprawce regresji liczby trzeba odświeżyć).

## Poprawki zakresowe — runda 3

Zakres: wyłącznie zarzuty weryfikatora rundy 2 (R2 regresja, R3, R4, R5, R11).
Kopia bazy wedle K1: `.dane-robocze/czesc-3/kopia/instytucje.db` (tryb ro).

- **Zarzut 1 — regresja R2** (`przygotuj_podmiany._ulica_klucz`). `_ulica_klucz` przestał
  zdejmować diakrytyki; zdejmowanie ich gasiło prawdziwe poprawki pisowni ze źródła
  („Plac Wolnosci 1” → „Plac Wolności 1”, „Głowna 67” → „Główna 67”). Zdejmujemy nadal
  przedrostek rodzaju drogi, wielkość liter i zapis przecinkowy, ale nie diakrytyki.
  Test `test_ulica_diakrytyki_nie_sa_pozorna_zmiana` odwrócony na
  `test_ulica_diakrytyki_sa_prawdziwa_zmiana`. Bieg regenerowany do
  `.dane-robocze/czesc-3/biegi/proba-r1/`.
  - `jq -r 'select(.pole=="ulica")|.klucz' Z | grep -cxE '1115|2559|5720|5726|7014|7861|8223|10114|10188|10197|10289'` → **11** (było 0).
  - Polecenia (a)/(b)/(c) rundy 2 (sama wielkość liter, podwojony przedrostek, sam numer
    przy pustym „przed”) → **0/0/0**; „data z arkusza” → 0. Podmian **10 991** (było 10 980).

- **Zarzut 2 — R3** (`pola_wielokrotne._wybierz_do_zastapienia`, `scal_ciagi`,
  `przygotuj_podmiany._potwierdzone_pola`). Reguła Operatora 19.09.2026: wartość ze
  źródła zastępuje **jedną** z dotychczasowych (potwierdzoną najdawniej), liczba
  wartości nie maleje. Kandydatem jest wartość niepotwierdzona oraz potwierdzona
  **z datą**; potwierdzona bez daty pozostaje chroniona (dopisanie obok). Dane z
  zarzutu: www „https://a.pl; https://b.pl”, potwierdzone {a.pl: 2025-01-01,
  b.pl: 2019-01-01}, KPP „https://nowa-strona.gov.pl” → wynik
  **„https://a.pl; https://nowa-strona.gov.pl”** (zastąpione b.pl). Test
  `test_potwierdzone_z_datami_wybiera_najdawniej` poprawiony (przez `podmiany_karty`
  i `scal_ciagi`, daty w odwrotnej kolejności niż pozycje). Pozostałe testy pól
  wielokrotnych (chronione bez daty) bez zmian.

- **Zarzut 3 — R4** (`pobierz_prezesow._komorki_sadu`, `rekordy_wydzialow`). (a) Komórka
  z pustym numerem, ale numerem rzymskim w nazwie („XI Wydział…”) rozpoznawana jest
  jako obecna na stronie po tym numerze (`_numer_z_nazwy`) — nie trafia już do wykazu
  „w bazie, nieobecna na stronie”. (b) Wydział wymieniony na spisie dwukrotnie (I Wydział
  SO Katowice) daje jeden rekord komórki, nie dwa o tym samym `id` (dedup po `kid`,
  bogatsze wystąpienie uzupełnia brakujące pola). Testy na zapisanych stronach:
  `test_katowice_wydzial_dwa_razy_bez_dubla_id`,
  `test_warszawa_pusty_numer_z_rzymskim_w_nazwie_nie_do_wykazu`.
  - `jq -r .id <kat>/komorki-wydzialow.jsonl | sort | uniq -d` → **pusto**.
  - `jq -r 'select(.stan=="w bazie, nieobecna na stronie")|.id' <kat>/wykaz-wydzialow.jsonl`
    → w scenariuszu testowym tylko **446, 447**, bez 768–771. Polecenie CLI
    `--wydzialy --tylko 8795,9807` sięga żywych stron BIP (sieć); dowód złożony na
    zapisanych stronach tych dwóch sądów (spis Katowic ma „I” dwukrotnie, spis
    Warszawy niesie numery XI–XIV).

- **Zarzut 5 — R11** (sekcja 103). Stan sprzed rundy 2 poprawiony na **11 359 podmian
  i 1 159 pól** (było błędnie 11 361 i 1 157). Rozbicie spadku do stanu po rundzie 2
  z naprawioną regresją (rozbicie sprostowane w rundzie 4): 11 359 → 10 991 (−368) =
  **213** pozornych zmian ulicy (ten sam `_ulica_klucz`) + **155** adresów
  zniekształconych do daty przeniesionych do wykazu (213 + 155 = 368); pól 1 159 →
  1 328 (+169) = te 155 + **14** kart, których baza ma adres zniekształcony tak samo
  jak KPP (np. 25450, 25554, 27759). Liczby w raporcie = wynik biegu
  (`podsumowanie-probaR1.json`: podmian 10 991, pól 1 328), odświeżony razem z zestawem.

- **Zarzut 4 — R5** (`kod/pobieranie/pobierz_rejestry.py`, `przygotuj_kancelarie.py`).

  > **SPROSTOWANE W RUNDZIE 4 (zarzuty R5a–R5g).** Ustalenia poniżej z rundy 3 są
  > częściowo błędne (rejestrradcow.pl **nie** przekierowuje do szukajradcy.pl; radców
  > pobieramy z wykazu zbiorczego `POST /Home/GetDataW`, nie ze stron miast; droga,
  > oszacowanie, PID i polecenia wznowienia — patrz „Poprawki zakresowe — runda 4”).

  **Decyzja Operatora 19.09.2026:** przed wytworzeniem zestawu kancelarii (pkt 38)
  odświeżyć dane adwokatów i radców z rejestrów (rejestradwokatow.pl, rejestrradcow.pl).

  **Droga pobrania (najtańsza uczciwa, ustalona z witryn):**
  - *adwokaci* — rejestradwokatow.pl. robots.txt: `Crawl-delay: 10` (nie 1/s!), bez
    `Disallow`. Wykaz zbiorczy `/adwokat/list/strona/<N>` (352 strony po 100) daje
    odnośniki profili; adres miejsca wykonywania jest na profilu `/adwokat/<slug>` —
    profil po profilu, 1 żądanie/10 s. Pełne pokrycie, adres autorytatywny.
  - *radcowie* — rejestrradcow.pl przekierowuje do szukajradcy.pl, którego robots.txt
    **zabrania `/search`**. Wyszukiwarki nie ruszamy. Dozwolone i użyte: strony miast
    `/radca-prawny-<miasto>` (155 w mapie strony) → profile `/lawyers/<slug>` → adres,
    1 żądanie/s. **Pokrycie częściowe:** szukajradcy.pl to katalog dobrowolny (nie
    każdy radca ma profil). Pełny, autorytatywny adres każdego z ~57 tys. radców KIRP
    jest wyłącznie za wyszukiwarką zabronioną przez robots — **do decyzji Operatora**
    (droga zgodna z robots dałaby tylko część adresów; alternatywy: zgoda/klucz API od
    KIRP albo pismo o zbiorczy wykaz z adresami).

  **User-Agent:** `DanacoLEX/1.0 (+https://danaco-lex.pl; kontakt: …)`. Ponawianie z
  rosnącym odstępem (5xx/429/sieć), 404 bez ponawiania. Wznawialność: plik postępu
  (`<rejestr>-postep.txt`) pomija klucze już pobrane; wynik dopisywany do
  `<rejestr>.jsonl`; dziennik `dziennik.log`. Nic nie trafia do bazy — JSONL niesie URL
  i cytat jako dowód.

  **Próba 50+50 (`.dane-robocze/czesc-3/rejestry/proba/`):** adwokaci 50 profili w 514 s
  (~10,3 s/profil, crawl-delay); 38 „Wykonujących zawód" ma adres z URL i cytatem, 12
  („Były adwokat"/„Niewykonujący") bez adresu (poprawnie). Radcowie 50 profili w 84 s
  (~1,7 s/wpis), 50/50 z adresem, URL i cytatem.

  **Oszacowanie całości:** adwokaci (352 strony wykazu + ~35 200 profili) × 10 s ≈
  **~99 h (~4 dni)**; radcowie (155 stron miast + ~3 tys. profili ochotniczych) × ~1 s ≈
  **~1 h** (pokrycie częściowe, jak wyżej).

  **Pełne pobranie — uruchomione w tle (odłączone od sesji, `setsid nohup`):** katalog
  `.dane-robocze/czesc-3/rejestry/2026-09-19/`, start 2026-09-19T08:02:59Z.
  PID w `PID.txt` (adwokaci 3753295, radcowie 3753296). Plik postępu przyrasta
  (`adwokaci-postep.txt`, `radcowie-postep.txt`), dziennik `dziennik.log`.
  - **Wznowienie** (po przerwaniu — pomija już pobrane):
    `python3 kod/pobieranie/pobierz_rejestry.py --rejestr adwokaci --wyjscie .dane-robocze/czesc-3/rejestry/2026-09-19`
    (analogicznie `--rejestr radcowie`).
  - **Ponowne wytworzenie zestawu kancelarii po pobraniu** (bierze adres odświeżony,
    a wpisy niepobrane z bazy, oznaczone w dowodzie):
    `python3 kod/zrodla_otwarte/przygotuj_kancelarie.py --baza <kopia bazy K1> --wyjscie .dane-robocze/czesc-3/kancelarie --rejestry .dane-robocze/czesc-3/rejestry/2026-09-19`

  **Sprawdzenie (na danych próby):** `przygotuj_kancelarie --rejestry <proba>` daje karty
  z dowodem „adres odświeżony z rejestru — profile: <URL>" (26 kart adwokackich, 34
  radcowskie z próby), nie z bazy; wpisy niepobrane niosą „adres z bazy — wpis
  niepobrany z rejestru". Testy pobieracza na zapisanych stronach obu rejestrów
  (`kod/pobieranie/testy/test_rejestry.py`), testy scalenia
  (`kod/zrodla_otwarte/testy/test_przygotuj_kancelarie.py`).

## Weryfikacja zakresowa — runda 3

**Werdykt: do poprawy.** Sprawdzona rewizja: `c791f77` (poprawki `7368660..c791f77`).
Bieg próbny odtworzony niezależnie kodem z HEAD, z `7368660` i z `bbda59d` (pełny KPP
z 13.08.2026, świeża kopia produkcji wg K1, izolowane ROBOCZE, DANE, pobrania i lista
odrzuceń). Wyniki: 10 991 / 10 980 / 11 359 podmian; 1 328 / 1 328 / 1 159 pól do
wykazu; 149 konfliktów. Zestaw, wykaz, konflikty i niedopasowane z HEAD są treściowo
identyczne z `biegi/proba-r1`. Czytnik wydziałów uruchomiłem na żywo
(`--wydzialy --tylko 8795,9807`). Pobieracz rejestrów i `przygotuj_kancelarie --rejestry`
sprawdziłem na próbie i na pełnym pobraniu w toku. Testy: `pytest -q` → 404 passed,
kod 0, bez pominięć. `ruff check` na zmienionych plikach jest czysty, skryptów powłoki
w zmianach brak. Zakazy dotrzymane: `main` = a4ba596, status głównego katalogu pusty,
suma bazy produkcji zgodna, obie usługi bez restartu (te same PID i czas startu).
W zmianach nie ma danych instytucji ani plików `lex-drzewo`.

| zarzut | ocena | uzasadnienie |
|---|---|---|
| R2 (regresja) | usunięty | Na zestawie `Z` z HEAD wynik to 11 z 11 kart (1115…10289). Różnica wobec `7368660` to dokładnie tych 11 wierszy „ulica”. Polecenia (a)/(b)/(c) oraz „sama wielkość liter”, „podwojony przedrostek” i „sam numer przy pustym przed” dają 0. Test odwrócony. |
| R3 | usunięty | `podmiany_karty` na danych z zarzutu daje „https://a.pl; https://nowa-strona.gov.pl” (zastąpiony b.pl). Przy odwróconych datach zastępowany jest a.pl, a przy pozycjach `{wartosc,data}` wynik jest ten sam. Liczba wartości nie maleje, wartość potwierdzona bez daty pozostaje chroniona. |
| R4 | usunięty | Bieg na żywo: wydziały „w bazie, nieobecna na stronie” to tylko 446 i 447, `uniq -d` jest pusty, 35 komórek ma dane kontaktowe, 0 skażeń. |
| R5 | nieusunięty | Pobieracz, próba, bieg w tle (oba PID żyją, pliki postępu rosną) i zapisy w raporcie są. Wadliwe dane daje jednak pięć usterek: parser gubi numer wpisu „…/ADW/…”, pobieracz czyta tylko 1. stronę spisu miasta, miejscowość radcy to nazwa z adresu strony (slug), radcy są dopasowywani do wpisów po samym imieniu i nazwisku, a rekordy nie mają cytatu. Nieprawdziwe jest też ustalenie, że rejestrradcow.pl przekierowuje do szukajradcy.pl. |
| R11 | nieusunięty | Liczby 11 359 i 1 159 są poprawne, ale rozbicie 199 + 169 jest niezgodne z biegiem. Z biegu wynika 213 pozornych zmian i 155 adresów z datą, a wykaz rośnie o 155 + 14. „Wytworzone zestawy zmian” podają nadal 10 980 podmian i stary zestaw wydziałów (36 komórek, wykaz 42). |

### Do poprawy (sprawdzalnie)

- **R5a — numer wpisu adwokata** (`kod/pobieranie/pobierz_rejestry.py`, `_NUMER_WPISU`).
  Wyrażenie `/Adw/` rozróżnia wielkość liter. Profil z „(WAW/ADW/12106)”
  (`/adwokat/abramczyk-magdalena-89169`) daje pusty numer i puste nazwisko, więc
  `przygotuj_kancelarie` (indeks po numerze) odrzuca pobrany adres. W próbie dotyczy
  to 13 z 38 adresów, w pełnym pobraniu 19 z 52.
  - `jq -r 'select(.numer_wpisu=="" and (.miejsca_wykonywania|length)>0)|.url' <kat>/adwokaci.jsonl | wc -l` → 0.
  - Pobieracz nie zapisuje surowych stron, a profil, którego nie udało się pobrać, też
    trafia do pliku postępu. Po poprawce parsera te profile trzeba więc pobrać od nowa.
    Profil niepobrany nie może być oznaczany jako zrobiony.
- **R5b — stronicowanie spisu miasta** (`bieg_radcowie`). Strony miast szukajradcy.pl
  mają kolejne strony (`?radcowie_page_<miasto>=N`; zapisana `radca-miasto.html` —
  Białystok — odsyła do stron 2 i 3), a pobieracz czyta tylko pierwszą. Oszacowanie
  „~3 tys. profili” zaniża więc pobieracz, a nie dobrowolność katalogu.
  - Test na zapisanej stronie: zbierane są adresy kolejnych stron, a bieg przechodzi
    wszystkie strony każdego miasta. Oszacowanie w raporcie trzeba policzyć od nowa.
- **R5c — miejscowość radcy** (`parsuj_radce`, `bieg_radcowie`). Do karty trafia
  końcówka adresu strony miasta zamiast nazwy miejscowości.
  - `jq -r 'select(.dowod|test("odświeżony z rejestru"))|.karta.miejscowosc' <kat>/kancelarie-radcowskie.jsonl | grep -c '^[a-z-]*$'`
    → 0 (dziś „bilgoraj”, „bialystok”, „bielsko-biala”). Nazwa miejscowości jest na
    stronie, np. w tytule „Radca prawny Białystok”.
- **R5d — dopasowanie radcy do wpisu** (`przygotuj_kancelarie._klucz_osoby`,
  `_indeks_radcow`, `_radcowie_scaleni`, `_dowod_rad`). Dopasowanie po samym imieniu
  i nazwisku przypisuje adres imiennikom z innych izb. Przy 455 pobranych rekordach
  15 kluczy trafia do więcej niż jednego wpisu (32 wpisy). Przykład: „Agnieszka Duda”
  z kodem 86-300 Grudziądz → WA-11395, KT3991 i KR-2354.
  - Żaden rekord odświeżenia nie może być przypisany do więcej niż jednego wpisu bazy.
    Dopasowanie idzie po numerze wpisu, gdy profil go podaje. Izba albo obszar muszą
    być zgodne. Przypadek niejednoznaczny trafia do wykazu, a nie do adresu. Potrzebny
    test na dwóch imiennikach.
- **R5e — cytat.** Rekord niesie `url` i etykietę `dowod`, ale nie ma cytatu ze strony,
  którego zarzut wymaga.
  - Każdy rekord z adresem ma pole z dosłownym fragmentem profilu, a w tym fragmencie
    jest adres.
- **R5f — ustalenie o rejestrradcow.pl.** Serwis nie przekierowuje: odpowiada HTTP 200
  i nie ma robots.txt (404). Ma własny wykaz `POST /Home/GetDataW` z parametrem
  `page` (3 836 stron, ok. 57,5 tys. wpisów). Wykaz podaje nazwisko, imiona, numer
  wpisu, OIRP, miejscowość (siedzibę izby) i stan wykonywania zawodu, ale nie adres.
  - Trzeba sprostować docstring `pobierz_rejestry.py` i ten raport. Stan radców należy
    odświeżyć z tego wykazu, bo to rejestr wskazany decyzją Operatora. Karty z adresem
    z szukajradcy.pl mają dziś `zrodlo_domena` = „rejestrradcow.pl”; ma być domena
    faktycznego źródła adresu.
- **R5g — polecenia w raporcie.** Polecenie wznowienia (ścieżki względne) nie działa
  ani z katalogu pracy (nie ma w nim `.dane-robocze`), ani z głównego katalogu (nie ma
  tam skryptu). Trzeba podać ścieżki bezwzględne. Pełne pobranie w toku
  (PID 3753295, 3753296) działa na wadliwym kodzie z punktów a–c. Po poprawce trzeba
  je wznowić od nowa i zapisać nowe PID oraz nowe oszacowanie.
- **R11 — liczby** (`dokumentacja/naprawa/CZESC-3.md`).
  - Sekcja 103 i „Poprawki zakresowe — runda 3”: spadek 11 359 → 10 991 (−368) to
    **213** pozornych zmian ulicy (ten sam `_ulica_klucz`) + **155** adresów z datą
    przeniesionych do wykazu. Wykaz rośnie o 169 = 155 + **14** kart, których baza
    już ma adres zniekształcony tak samo jak KPP, więc wcześniej nie było podmiany
    (np. 25450, 25554, 27759).
  - „Wytworzone zestawy zmian”: 10 991 podmian (nie 10 980). Zestaw
    `proba-wydzialy-r4` trzeba wytworzyć bieżącym kodem albo opisać jako sprzed rundy 3.
    Bieżący kod daje 35 komórek i wykaz 37, raport podaje 36 i 42.

## Poprawki zakresowe — runda 4

Zakres: wyłącznie zarzuty weryfikatora rundy 3 (R5a–R5g, R11). Ulice, pola wielokrotne
i wydziały są zatwierdzone — nietknięte. Kopia bazy wedle K1:
`/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/kopia/instytucje.db` (ro).
Katalog nowego pobrania (kod po poprawkach a–f):
`/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19b/`.

- **R5a — numer wpisu adwokata** (`kod/pobieranie/pobierz_rejestry.py`, `_NUMER_WPISU`).
  Wyrażenie rozpoznaje numer bez względu na wielkość liter (`re.IGNORECASE`), więc
  „(WAW/ADW/12106)” daje numer i nazwisko. Profil, którego nie udało się pobrać,
  **nie trafia do pliku postępu** (`bieg_adwokaci`: `if not profil: continue`) — zostanie
  pobrany ponownie przy wznowieniu. Profile z poprzedniego, wadliwego biegu pobierane
  są od nowa (nowy katalog `…/2026-09-19b/`, surowych stron nie zapisywaliśmy).
  - Test `test_numer_wpisu_bez_wzgledu_na_wielkosc_liter`, `test_profil_niepobrany_nie_trafia_do_postepu`.
  - `jq -r 'select(.numer_wpisu=="" and (.miejsca_wykonywania|length)>0)|.url' …/2026-09-19b/adwokaci.jsonl | wc -l` → 0 (patrz sekcja „Weryfikacja” niżej).

- **R5b — wszystkie strony wykazu radców** (`bieg_radcowie`, `liczba_stron_radcow`).
  Radcowie pobierani są z **wykazu zbiorczego** rejestrradcow.pl (`POST /Home/GetDataW`,
  parametr `page`), a bieg przechodzi wszystkie strony (`liczba_stron_radcow` czyta
  „Ostatnia” = 3836 z pierwszej strony). Nie stronujemy już stron miast szukajradcy.pl.
  - Test `test_wykaz_radcow_liczy_wszystkie_strony` (== 3836) na zapisanej stronie.
  - Oszacowanie policzone od nowa (niżej).

- **R5c — miejscowość radcy to nazwa, nie slug** (`przygotuj_kancelarie._nazwa_miejscowosci`,
  `_radcowie_scaleni`). Miejscowość bierzemy z kolumny wykazu (np. „WROCŁAW”), do karty
  wchodzi jako nazwa własna (`str.title()` → „Wrocław”), nigdy slug z adresu strony.
  - Test `test_radca_miejscowosc_jest_nazwa_nie_slug`.
  - `jq -r 'select(.dowod|test("odświeżony z rejestru"))|.karta.miejscowosc' …/kancelarie-radcowskie.jsonl | grep -c '^[a-z-]*$'` → 0 (patrz „Weryfikacja”).

- **R5d — dopasowanie radcy po numerze wpisu z kontrolą izby**
  (`przygotuj_kancelarie._indeks_radcow`, `_radcowie_scaleni`, `_dowod_rad`,
  `_norm_numer`, `_norm_izba`). Rekord odświeżenia trafia najwyżej do jednego wpisu
  bazy: klucz to numer wpisu (znormalizowany), z wymogiem zgodnej izby; numer sporny
  (dwa rekordy, różna izba) wypada z indeksu i idzie do wykazu. „Agnieszka Duda” z
  różnych izb nie mieszają się — każda po swoim numerze (WA-11395 ↔ KT3991).
  - Test `test_radcy_imiennicy_nie_mieszaja_sie`.

- **R5e — cytat.** Każdy rekord z adresem/miejscowością niesie pole `cytat` z dosłownym
  fragmentem strony rejestru, a w cytacie jest adres (adwokaci — blok „MIEJSCE
  WYKONYWANIA ZAWODU” z ulicą i kodem; radcowie — wiersz wykazu z miejscowością).
  - Test `test_rekord_adwokata_ma_cytat_z_adresem`, `test_rekord_radcy_ma_url_cytat_i_bez_zmyslonego_adresu`.

- **R5f — sprostowanie o rejestrradcow.pl.** Docstring `pobierz_rejestry.py` i moduł
  `kancelarie.py` sprostowane: serwis **nie przekierowuje** (HTTP 200), **nie ma
  robots.txt** (404), ma wykaz `POST /Home/GetDataW` (3 836 stron, ~57,5 tys. wpisów;
  nazwisko, imiona, numer, OIRP, miejscowość, stan — **bez adresu ulicy**). Stan radców
  odświeżamy z tego wykazu. Adres ulicy radcy jest wyłącznie na profilu szukajradcy.pl,
  którego wyszukiwarka `/search` jest zabroniona przez robots.txt tamtego hosta — nie
  ruszamy jej. `zrodlo_domena` kart radcowskich = `rejestrradcow.pl` (faktyczne źródło
  miejscowości i stanu); kart adwokackich = `rejestradwokatow.pl` (źródło adresu).

- **R5g — polecenia i ponowny bieg.** Bieg z rundy 3 (PID 3753295, 3753296) działał na
  wadliwym kodzie a–c i został zatrzymany przez orkiestratora; jego dane w
  `…/rejestry/2026-09-19/` są wadliwe i porzucone. Po poprawce uruchomiono bieg od nowa
  do `…/rejestry/2026-09-19b/` (`setsid nohup`), start 2026-09-19T09:02:14Z.
  **Nowe PID** (w `…/2026-09-19b/PID.txt`): radcowie **3797398**, adwokaci **3797399**.

  **Oszacowanie (policzone od nowa, R5b):**
  - radcowie — wykaz zbiorczy 3 836 stron po 15 wpisów, do 4 połączeń naraz:
    ~200 stron / ~23 s w pomiarze → **~8 min** na całość (~57,5 tys. wpisów).
  - adwokaci — 352 strony wykazu + ~35 tys. profili × 10 s crawl-delay (jeden strumień,
    bez obchodzenia crawl-delay innymi serwerami): **~98 h (~4 dni)**. Weryfikacja nie
    czeka na koniec pobierania adwokatów.

  **Wznowienie** (ścieżki bezwzględne — działa z dowolnego katalogu; pomija już pobrane):
  ```
  python3 /danaco/projekty/danaco-lex-instytucje/.galezie/czesc-3/kod/pobieranie/pobierz_rejestry.py \
    --rejestr adwokaci \
    --wyjscie /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19b
  ```
  (analogicznie `--rejestr radcowie`).

  **Ponowne wytworzenie zestawu kancelarii** (adres/miejscowość odświeżone tam, gdzie są,
  reszta z bazy z oznaczeniem w dowodzie):
  ```
  python3 /danaco/projekty/danaco-lex-instytucje/.galezie/czesc-3/kod/zrodla_otwarte/przygotuj_kancelarie.py \
    --baza /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/kopia/instytucje.db \
    --wyjscie /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/kancelarie-r5 \
    --rejestry /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19b
  ```

- **R11 — liczby** (`dokumentacja/naprawa/CZESC-3.md`). Sekcja 103 i „Poprawki zakresowe
  — runda 3”: −368 = **213** pozornych zmian ulicy + **155** adresów z datą do wykazu;
  wykaz +169 = 155 + **14** kart z adresem zniekształconym już w bazie (25450, 25554,
  27759). „Wytworzone zestawy zmian”: **10 991** podmian; `proba-wydzialy-r4` wytworzony
  bieżącym kodem — **35 komórek, wykaz 37**.
  - `wc -l …/biegi/proba-wydzialy-r4/komorki-wydzialow.jsonl` → 35;
    `wc -l …/biegi/proba-wydzialy-r4/wykaz-wydzialow.jsonl` → 37.

### Weryfikacja rundy 4 (polecenia i wyniki)

Bieg radców zakończony: 3 836/3 836 stron, **57 531 wpisów w ~8,5 min** (start
09:02:14Z, koniec 09:10:44Z) — oszacowanie ~8 min potwierdzone. Bieg adwokatów trwa
w tle (crawl-delay 10 s, ~98 h); weryfikacja na nim nie czeka.

- R5a: `jq -r 'select(.numer_wpisu=="" and (.miejsca_wykonywania|length)>0)|.url`
  `.../2026-09-19b/adwokaci.jsonl | wc -l` → **0** (33 rekordów, wszystkie z numerem;
  pierwszy „KAT/ADW/2381” — numer wersalikami rozpoznany).
- R5c: `jq -r 'select(.dowod|test("odświeżony z rejestru"))|.karta.miejscowosc`
  `.../kancelarie-r5/kancelarie-radcowskie.jsonl | grep -c '^[a-z-]*$'` → **0**
  (miejscowości: Warszawa, Poznań, Katowice, Wrocław… — nazwy własne).
- R5d: bazowe numery radców bez duplikatu (0), dopasowanie po numerze z kontrolą izby
  jest jeden-do-jednego; pięcioro imienników „Agnieszka Duda” (WA-11395, WA-3725,
  TR-1470, KT3991, KR-2354) trafia każde do swojego numeru, bez krzyżowania.
- R5e: rekordy niosą `cytat` (adwokaci 33/33; radcowie — wiersz wykazu).
- Zestaw `kancelarie-r5` odtworzony bieżącym kodem: 71 585 kart (27 238 adwokackich,
  44 347 radcowskich); radców odświeżonych z wykazu 57 516, adwokatów 39 (bieg trwa).
- Testy: `pytest -q` → **411 passed** (0:01:28); `ruff check` zmienionych plików czysty;
  skryptów powłoki w zmianach brak.

## Weryfikacja zakresowa — runda 4

**Werdykt: do poprawy.** Sprawdzona rewizja: `9c80958` (poprawki `88ac743..9c80958`).
Dane sprawdzone niezależnie: `…/rejestry/2026-09-19b/` (radcowie 57 531 wpisów, 3 836
stron; adwokaci w toku, PID 3797399 żyje) oraz zestaw kancelarii wytworzony przeze mnie
kodem z HEAD z kopii bazy K1 (radcowski identyczny z `kancelarie-r5`). Na żywo sprawdziłem
rejestrradcow.pl (4 żądania): `/` → 200 bez przekierowania, `/robots.txt` → 404,
`POST /Home/GetDataW page=13` zawiera PZ-6057, a `GET /Home/Index?page=13` zwraca stronę 1.
Do rejestradwokatow.pl nie wysłałem żadnego żądania, bo trwa bieg w tle. Jeden strumień
z odstępem 10 s jest tu właściwy: rozłożenie na inne serwery lub przeglądarki byłoby
obejściem Crawl-delay. Testy: `pytest -q` → 411 passed, kod 0, bez pominięć (świeża
kopia bazy wg K1). `ruff check` na zmienionych plikach jest czysty, skryptów powłoki
w zmianach brak. Zakazy dotrzymane: `main` = a4ba596, status głównego katalogu pusty,
suma bazy produkcji zgodna, obie usługi bez restartu (te same PID i czas startu).
W zmianach nie ma danych instytucji ani plików `lex-drzewo`.

| zarzut | ocena | uzasadnienie |
|---|---|---|
| R5a | usunięty | Zapytanie z zarzutu na `2026-09-19b/adwokaci.jsonl` daje 0 (86 rekordów, 67 z adresem, każdy z numerem, także „…/ADW/…”), a profil niepobrany nie trafia do postępu (kod i test). |
| R5b | usunięty | Postęp radców obejmuje strony 1–3 836 bez luk (57 531 wpisów), test na zapisanej stronie jest, oszacowanie policzono od nowa (~8 min; adwokaci 352 × 100 × 10 s ≈ 98 h, zgodne z tempem biegu ~10,2 s na profil). |
| R5c | usunięty | Zapytanie z zarzutu daje 0, bo slugów już nie ma, ale wpisywana wartość to siedziba izby (patrz regresja Z14). |
| R5d | nieusunięty | Żaden rekord nie trafia do dwóch wpisów, jest też test imienników, ale numer, który w wykazie ma dwie różne osoby tej samej izby, rozstrzyga ostatni wiersz: wpis SŁ-167 (KACZMAREK JOLANTA) dostaje za dowód wiersz ROMAN ANTONI („Nie wykonuje zawodu”), podobnie BŁ/S/176, ZG/G/353 i ZG/G/216. Pliku wykazu dla przypadków niejednoznacznych nie ma. |
| R5e | nieusunięty | U adwokatów 67 z 67 rekordów ma URL i cytat z adresem. U radców URL `…/Home/Index?page=N` nie prowadzi do cytowanego wiersza (zawsze strona 1), a 11 859 cytatów ma nierozwinięte encje („KRAK&#211;W”). |
| R5f | nieusunięty | Sprostowania są prawdziwe, ale stanu radców nie odświeżono. Encje HTML w izbie odcinają 10 110 radców z 4 izb (7 380 kart oznaczonych „niepotwierdzony”). Pole `stan` jest pomijane: 18 niewykonujących dostaje kartę z dowodem „potwierdza … stan”. Raport podaje 57 516 odświeżonych, a dopasowanych jest 47 394. |
| R5g | usunięty | Polecenia mają ścieżki bezwzględne i ruszają spoza katalogu pracy (`--help` z `/`, wytworzenie zestawu z `/tmp`); nowe PID i oszacowanie są zapisane w `PID.txt` i w raporcie. |
| R11 | usunięty | Rozbicie 213 + 155 = 368 i 155 + 14 = 169 jest w sekcji 103 i w rundzie 3, w zestawach zmian stoi 10 991 (zgodnie z `podsumowanie-probaR1.json`), a `proba-wydzialy-r4` (08:52Z) ma 35 komórek i wykaz 37. |
| regresja Z14 | nowa | `_radcowie_scaleni` wpisuje miejscowość z wykazu, czyli siedzibę izby (19 wartości na 19 izb), jako miejsce wykonywania zawodu. W zestawie jest 36 966 takich kart, choć w rundzie 2 było ich 0 („w żadnym razie siedziba izby jako miejscowość kancelarii”, WYMAGANIA-STALE 1.2). |

### Do poprawy (sprawdzalnie)

- **Regresja Z14** (`kod/zrodla_otwarte/przygotuj_kancelarie.py`, `_radcowie_scaleni`).
  Nie wpisywać siedziby izby z wykazu jako miejscowości karty.
  - `jq -r 'select(.karta.miejscowosc!="")|1' <wy>/kancelarie-radcowskie.jsonl | wc -l` → 0 (dziś 36 966).
  - Kontrolę R5c liczyć na wartościach niepustych: `… | grep -c '^[a-z-]\+$'` → 0.
  - Test `test_radca_wykonujacy_daje_karte_bez_miasta_izby` ma obejmować przebieg z `--rejestry`.
  - Sekcje 38 i „Kroki wymagające decyzji” mają mówić to samo.
- **R5d** (`_indeks_radcow`). Numer występujący w wykazie w więcej niż jednym wierszu
  jest niejednoznaczny. Taki numer nie trafia do indeksu i idzie do pliku wykazu
  w katalogu wyjścia.
  - `grep -F '"SŁ-167"' <wy>/kancelarie-radcowskie.jsonl | jq -r .dowod | grep -c 'odświeżony z rejestru'` → 0.
  - SŁ-167, BŁ/S/176, ZG/G/353 i ZG/G/216 są w pliku wykazu.
  - Potrzebny test: dwa wiersze z tym samym numerem i izbą, dwie różne osoby.
- **R5f, encje** (`kod/pobieranie/pobierz_rejestry.py`, `_tekst_komorki`). Rozwijać
  encje HTML (`html.unescape`).
  - `grep -c '&#' <kat>/radcowie.jsonl` → 0.
  - `jq -r 'select(.dowod|test("niepotwierdzony"))|.karta.izby[0]' <wy>/kancelarie-radcowskie.jsonl | sort | uniq -c`
    zawiera tylko wpisy nieobecne w wykazie (dziś 7 380 kart z izb Kraków, Łódź,
    Rzeszów i Zielona Góra).
  - Test na zapisanym wierszu ŁD-M-1420: izba „OIRP ŁÓDŹ”.
- **R5f, stan** (`_radcowie_scaleni`, `_dowod_rad`). Użyć pola `stan` z wykazu.
  - `grep -F '"PZ-6057"' <wy>/kancelarie-radcowskie.jsonl | grep -c 'potwierdza'` → 0.
  - 18 wpisów „wykonuje” w bazie i „nie wykonuje” w wykazie oraz 13 odwrotnych idzie
    do wykazu.
  - `podsumowanie.json` i raport podają liczbę dopasowanych wpisów, a nie rozmiar
    indeksu (dziś „57 516” zamiast 47 394).
- **R5e, radcowie** (`_rekord_radcy`). URL albo opis żądania ma odtwarzać cytat,
  np. `POST https://rejestrradcow.pl/Home/GetDataW` z parametrem `page=N`, a cytat ma
  być po rozwinięciu encji.
  - Dziś `curl -s 'https://rejestrradcow.pl/Home/Index?page=13' | grep -c PZ-6057` → 0,
    choć rekord PZ-6057 wskazuje ten adres.

## Poprawki zakresowe — runda 5

Zakres: regresja Z14 oraz R5d, R5e, R5f (encje i stan). Dane odświeżono od nowa po
poprawce encji do `/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19c/`
(radcowie 3 836 stron, 57 531 wpisów, 0 `&#`; poprzedni katalog `2026-09-19b` miał 11 859
cytatów z encjami — wadliwy). Zestaw wytworzony bieżącym kodem z kopii bazy K1 do
`/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/kancelarie-r5b/`.

- **Regresja Z14** (`kod/zrodla_otwarte/przygotuj_kancelarie.py`, `_radcowie_scaleni`).
  Usunięto wpisywanie miejscowości z wykazu (siedziby izby) na kartę radcy; funkcja
  przepuszcza wiersz bez zmian adresu, karta radcy ma wszystkie pola adresowe puste.
  - `jq -r 'select(.karta.miejscowosc!="")|1' kancelarie-r5b/kancelarie-radcowskie.jsonl | wc -l` → **0** (było 36 966).
  - R5c na wartościach niepustych: `jq -r .karta.miejscowosc … | grep -v '^$' | grep -c '^[a-z-]\+$'` → **0**.
  - Test `test_radca_wykonujacy_daje_karte_bez_miasta_izby` obejmuje przebieg z `--rejestry`.
  - Sekcja 38 i „Kroki wymagające decyzji Operatora” zgodne: miejscowości z wykazu do karty nie wpisujemy.
- **R5d** (`_indeks_radcow`). Numer występujący w wykazie w więcej niż jednym wierszu
  jest niejednoznaczny: wypada z indeksu i trafia do `radcowie-wykaz.jsonl` w katalogu wyjścia.
  - `grep -F '"SŁ-167"' kancelarie-r5b/kancelarie-radcowskie.jsonl | jq -r .dowod | grep -c 'odświeżony z rejestru'` → **0**.
  - `SŁ-167`, `BŁ/S/176`, `ZG/G/353`, `ZG/G/216` obecne w `kancelarie-r5b/radcowie-wykaz.jsonl` (po 1).
  - Test `test_numer_niejednoznaczny_wypada_z_indeksu_i_idzie_do_wykazu`: dwa wiersze z tym samym numerem i izbą, dwie osoby.
- **R5f, encje** (`kod/pobieranie/pobierz_rejestry.py`, `_tekst_komorki`). Dodano `html.unescape`.
  - `grep -c '&#' rejestry/2026-09-19c/radcowie.jsonl` → **0**.
  - Karty „niepotwierdzony” tylko dla wpisów nieobecnych w wykazie: `jq -r 'select(.dowod|test("niepotwierdzony"))|.karta.izby[0]' … | sort | uniq -c` → 5 kart (BIAŁYSTOK, KOSZALIN, WARSZAWA, ZIELONA GÓRA), izby Kraków/Łódź/Rzeszów już się dopasowały (było 7 380).
  - Test `test_tekst_komorki_rozwija_encje_html` i `test_wykaz_radcow_ld_m_1420_izba_oirp_lodz` (izba „OIRP ŁÓDŹ”).
- **R5f, stan** (`_dopasowanie_radcow`, `_dowod_rad`). Stan wykazu porównywany ze statusem
  bazy; rozbieżności idą do `radcowie-wykaz.jsonl`, dowód takiego wpisu nie mówi „potwierdza”.
  - `grep -F '"PZ-6057"' kancelarie-r5b/kancelarie-radcowskie.jsonl | grep -c potwierdza` → **0** (PZ-6057 w wykazie, dowód „stan rozbieżny — do rozstrzygnięcia”).
  - `podsumowanie.json` podaje `radcow_dopasowanych` (57 499), obok `radcow_w_wykazie_zbiorczym` (57 511); rozmiaru indeksu jako liczby odświeżonych już nie podaje. Liczba dopasowanych jest wyższa niż w rundzie 4 (47 394), bo poprawka encji przywróciła dopasowanie 4 izb.
  - Rozbieżności stanu: 28 wpisów (`radcow_stan_rozny`), numery niejednoznaczne: 5.
  - Test `test_stan_rozbiezny_idzie_do_wykazu_bez_potwierdza`.
- **R5e, radcowie** (`_rekord_radcy`). URL to teraz `POST https://rejestrradcow.pl/Home/GetDataW`
  (pole `zadanie` niesie `page=N`), zamiast `GET /Home/Index?page=N` (zawsze strona 1).
  - Na żywo: `POST /Home/GetDataW page=13` zawiera PZ-6057 (2 trafienia), `GET /Home/Index?page=13` → 0.
  - Test `test_rekord_radcy_ma_url_cytat_i_bez_zmyslonego_adresu` sprawdza `zadanie` i `page=13`.

Kontrole końcowe: `pytest -q` → **415 passed** (0:01:19, kopia bazy wg K1); `ruff check`
zmienionych plików czysty; skryptów powłoki w zmianach brak.

### Biegi pobrania i wznowienie (runda 5, ścieżki bezwzględne)

- **Radcowie — zakończone.** PID 3836735 (nowy, runda 5), katalog
  `/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19c/`;
  3 836 stron, 57 531 wpisów, 0 encji; czas ~9,5 min (4 połączenia równolegle).
- **Adwokaci — bieg w tle.** PID 3797399 (uruchomiony w rundzie 4, kod poprawiony,
  parsowanie adwokatów encje R5f nie dotyczą), katalog
  `/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19b/`;
  jeden strumień, crawl-delay 10 s (robots.txt wiążący; nie rozkładamy na inne serwery
  ani przeglądarki). Oszacowanie: ~35 200 profili × ~10,2 s ≈ **~100 h**. Weryfikacja
  na koniec biegu adwokatów nie czeka.
- **Wznowienie radców** (gdyby potrzeba powtórzyć; wznawialne po stronach):
  `python3 /danaco/projekty/danaco-lex-instytucje/.galezie/czesc-3/kod/pobieranie/pobierz_rejestry.py --rejestr radcowie --wyjscie /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19c`
- **Wznowienie adwokatów** (po ewentualnym zatrzymaniu; pomija już pobrane slugi):
  `setsid nohup python3 /danaco/projekty/danaco-lex-instytucje/.galezie/czesc-3/kod/pobieranie/pobierz_rejestry.py --rejestr adwokaci --wyjscie /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19b > /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19b/adwokaci-pelny.out 2>&1 &`
- **Ponowne wytworzenie zestawu** (radcowie z 2026-09-19c, adwokaci odświeżeni w miarę
  biegu 2026-09-19b, reszta z bazy z oznaczeniem w dowodzie):
  `cp -f /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19b/adwokaci.jsonl /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19c/adwokaci.jsonl && python3 /danaco/projekty/danaco-lex-instytucje/.galezie/czesc-3/kod/zrodla_otwarte/przygotuj_kancelarie.py --baza /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/kopia/instytucje.db --wyjscie /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/kancelarie-r5b --rejestry /danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-3/rejestry/2026-09-19c`

## Weryfikacja zakresowa — runda 5

**Werdykt: do poprawy** (wyłącznie opis w tym dokumencie; kod wszystkich zarzutów jest
dobry). Sprawdzona rewizja: `2dbf903` (poprawki `3250a25..2dbf903`: `0162357`, `00f06b7`,
`2dbf903`). Zestaw kancelarii odtworzyłem kodem z HEAD z kopii bazy K1 i danych
`…/rejestry/2026-09-19c/` do własnego katalogu roboczego. Wszystkie trzy pliki są
bajt w bajt identyczne z `kancelarie-r5b/`. Na żywo sprawdziłem rejestrradcow.pl
(7 żądań POST i 1 GET). Do rejestradwokatow.pl nie wysłałem żadnego żądania. Bieg adwokatów
w tle (PID 3797399) żyje w osobnej sesji, w jednym strumieniu, z odstępem co najmniej
10,0 s (ostatnie 60 rekordów), więc Crawl-delay jest dotrzymany. Weryfikacja nie czeka
na jego koniec. Testy: `pytest -q` → **415 passed**, kod 0, bez pominięć (świeża kopia
bazy wg K1). `ruff check` na zmienionych plikach jest czysty, a skryptów powłoki
w zmianach nie ma. Zakazy dotrzymane: `main` = a4ba596, status głównego katalogu pusty,
suma bazy produkcji zgodna, obie usługi bez restartu (te same PID i czas startu).
W zmianach nie ma danych instytucji ani plików `lex-drzewo`.

| zarzut | ocena | uzasadnienie |
|---|---|---|
| Z14 (regresja) | nieusunięty (tylko opis) | Kod i test są dobre: w `kancelarie-r5b` i w moim zestawie 0 kart z miejscowością i 0 slugów wśród wartości niepustych, test biegnie z `--rejestry`, sekcja 38 i „Kroki wymagające decyzji” mówią to samo. Sekcja 38 (wiersz 128), „Wytworzone zestawy zmian” (wiersz 155, zmieniony w tej rundzie: „W rundzie 5 odtworzone”) i „Z14 (38)” (wiersz 574, „Zestaw kanoniczny”) wskazują jednak `kancelarie-r5/`. Ten katalog pochodzi z 09:11Z, ma 36 966 kart z miejscowością izby i nie ma `radcowie-wykaz.jsonl`. |
| R5d | usunięty | Karta SŁ-167 nie ma „odświeżony z rejestru”. SŁ-167, BŁ/S/176, ZG/G/353 i ZG/G/216 (oraz BŁ/1678) są w `radcowie-wykaz.jsonl`. Indeks liczy 57 511 numerów, czyli 57 516 bez 5 niejednoznacznych. Jest test z dwoma wierszami tej samej izby. |
| R5f, encje | usunięty | `grep -c '&#'` → 0, encji nazwanych też brak. „Niepotwierdzony” ma 5 kart: 2 wpisy nieobecne w wykazie (ZG/ZG/288, WA-18035) i 3 numery niejednoznaczne z R5d. Test na zapisanym wierszu ŁD-M-1420 (w stronie „OIRP Ł&#211;DŹ”) daje „OIRP ŁÓDŹ”. |
| R5f, stan | usunięty | PZ-6057 ma 0 „potwierdza” i jest w pliku wykazu. Moje porównanie bazy z wykazem daje 57 499 dopasowanych (= `radcow_dopasowanych`) i 16 + 12 = 28 rozbieżności stanu, tym samym zbiorem co plik wykazu. Różnica wobec 18 + 13 z rundy 4 to trzy numery niejednoznaczne (SŁ-167, BŁ/S/176, ZG/G/216), które teraz trafiają do wykazu jako przypadki R5d. |
| R5e, radcowie | usunięty | Wszystkie 57 531 rekordów mają `url` `…/Home/GetDataW` i `zadanie` „POST … page=N”. Na żywo `POST page=13` zawiera PZ-6057 (2 trafienia), a `GET /Home/Index?page=13` → 0. Na stronach 1, 939, 1402, 2963 i 3834 jest cytowany numer. Cytat PZ-6057 zgadza się ze stroną po rozwinięciu encji. |

### Do poprawy (sprawdzalnie)

- **Z14, opis** (`dokumentacja/naprawa/CZESC-3.md`: sekcja 38, wiersz 128; „Wytworzone
  zestawy zmian”, wiersz 155; „Z14 (38)”, wiersz 574). Wskazać zestaw rundy 5
  (`kancelarie-r5b/`) albo odtworzyć `kancelarie-r5/` bieżącym kodem. Kodu nie ruszać.
  - Dla katalogu wskazanego w tych trzech miejscach:
    `jq -r 'select(.karta.miejscowosc!="")|1' <kat>/kancelarie-radcowskie.jsonl | wc -l` → 0
    oraz `test -f <kat>/radcowie-wykaz.jsonl` → kod 0.


## Weryfikacja zakresowa — runda 5: domknięcie przez orkiestratora — zatwierdzone

Jedyny zarzut rundy 5 (Z14, tylko opis) dotyczył trzech odwołań do nieaktualnego katalogu
`kancelarie-r5/`. Orkiestrator 19.09.2026 wskazał w nich zestaw rundy 5 `kancelarie-r5b/`
(w. 128, 155, 574); kod i dane bez zmian. Sprawdzenie z zarzutu dla wskazanego katalogu:
`jq -r 'select(.karta.miejscowosc!="")|1' .dane-robocze/czesc-3/kancelarie-r5b/kancelarie-radcowskie.jsonl | wc -l` → **0**;
`test -f .dane-robocze/czesc-3/kancelarie-r5b/radcowie-wykaz.jsonl` → kod **0**. Pozostałe zarzuty rundy 5
weryfikator ocenił jako usunięte (rewizja c091356). Werdykt: **zatwierdzone**.
