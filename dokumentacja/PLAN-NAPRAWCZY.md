---
name: PLAN-NAPRAWCZY
description: Wiążący wykaz prac naprawczych uzgodnionych z Operatorem 19.09.2026 — jedyne źródło zakresu prac
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: zakres uzgodniony — wiążący dla wykonawców
---

# Plan naprawczy po audycie

**Ten plik jest jedynym źródłem zakresu prac.** Treść każdej pozycji odzwierciedla ustalenia z Operatorem z 19.09.2026 i ma pierwszeństwo przed jakimkolwiek wcześniejszym dokumentem, raportem czy rekomendacją. Raport z audytu, z którego plan wyrósł, został usunięty jako nieaktualny. Numeracja stała — odwołania po numerze.

**Zasada obowiązująca w całym planie: każda pozycja naprawia, nie usuwa.** Zła
wartość jest ustalana ze źródła publicznego i wpisywana poprawna. Brak wartości
jest dopuszczalny wyłącznie przejściowo, do czasu jej ustalenia — nigdy jako
wynik naprawy.

★ — pozycja wymaga decyzji Operatora przed pracą.

**Termin wiążący: 27.12.2026, 04:00 — pierwsza prawdziwa aktualizacja** (zegar: ostatnia niedziela
marca, czerwca, września i grudnia). Bieg 27.09.2026 przerwie się na kroku 1 (brak źródła) i niczego
nie zmieni. Do 27.12 muszą być gotowe: 83–85 (stop w przedsionku), 86–87 (zakaz usuwania, pola
wielokrotne), 89 i 95–97 (źródło prawdy — inaczej aktualizacja znów zmieni tylko gotową bazę),
103 (Katalog Podmiotów Publicznych), 102 (stopka), 1–8 (obrony bramki). Także 93–94 w zakresie sądów (wydziały i osoby — źródło gotowe); pozostałe rodzaje po ustaleniu źródeł (przyjęte 19.09.2026). Łącznie ≈ 120–140 h.

---

## Podział wykonania na 8 części (orkiestracja agentowa)

Osiem części wykonywanych równolegle, każda na własnej gałęzi, każda sprawdzana przez
własnego weryfikatora; na końcu agent scalający. Kontrakty, własność plików i zakazy:
`dokumentacja/naprawa/KONTRAKTY.md`. Stan wykonania na bieżąco: `dokumentacja/STAN-PRAC.md`.

| część | temat | pozycje planu | dokumenty do przebudowy |
|---|---|---|---|
| **1** | Bramka i warty | 2, 3, 4, 5, 24, 35, 69, 72, 86, 91; warty z 29, 61, 101; testy bramki | — |
| **2** | Wydania, przedsionek, zatwierdzanie, cofanie — wzorem Vercela | 104, 21, 30, 31, 32, 33, 99, 83, 84, 85, 98, 1, 6, 7, 17 (`stan_na`), 76; skrypt migracji układu (przygotowany, nieuruchomiony) | **`UKLAD.md`** |
| **3** | Źródła otwarte i bieg aktualizacji | 103, 28, 29 (rejestr), 87, 93, 94, 95, 97, 8, 38 | — |
| **4** | Źródło prawdy, potok, schemat | 89, 90, 96, 36, 34, 14, 18 (schemat), 13 (pole ustrukturyzowane), 19, 22, 25, 26, 101 (formaty); testy potoku | — |
| **5** | Poprawki danych | 9, 10, 11, 12, 13 (treść), 15 (treść), 16, 17 (REGON), 18 (dane), 100, 101 (telefony) — jako zestawy zmian z dowodem | — |
| **6** | Wyszukiwarka i kontrakt asystenta | 39, 40, 41, 42, 43, 44, 45, 47, 48, 15 (wystawienie terminów), 37, 50, 52, 54, 55, 56, 102 (pole), 58 (niekolejne id, płytkie stronicowanie) | **`WYSZUKIWARKA.md`**, **`ASYSTENT.md`** |
| **7** | Bezpieczeństwo, usługi, ochrona przed pobieraniem, podgląd | 57, 58 (budżet, limity, wykrywanie, powiadomienia), 51, 59, 60, 61, 62, 63, 64, 65, 73, 49; testy 8772 i uwierzytelnienia 8773 | **`INSTYTUCJE.md`** |
| **8** | Jakość kodu, repozytorium, dokumentacja | 68, 70, 71, 75 (procedura i próba), 77, 78, 79, 80, 81, 82, 23, 74, 66 (przygotowanie); testy modułów korekt | `README.md` |
| **D** | Domknięcie — agent domykający z weryfikatorem, po scaleniu | 105–111; 29 (droga pobierania TERYT) | dokumenty wiążące |
| **S** | Scalanie (po wszystkich weryfikacjach) | scalenie ośmiu gałęzi, zmiany wymagane między częściami, 66, 70, 71 na całości, zastosowanie zestawów zmian w źródle prawdy, 75 (podział kod/dane i wypchnięcie kodu do prywatnego repozytorium), pierwsze wydanie w nowym układzie jako kandydat w przedsionku, pakiet przełączenia produkcji dla Operatora | — |

**Stan końcowy orkiestracji:** wszystko scalone i sprawdzone, kandydat w przedsionku
z werdyktem pomarańczowym, pakiet przełączenia gotowy. **Przełączenie produkcji, restart
usług i zmiany w `/etc` wykonuje się dopiero po decyzji Operatora** — wprost z jego zasady
„na produkcję wyłącznie ręcznie, po weryfikacji”.

---

## A0. Wymagania stałe Operatora dla biegu automatycznego (19.09.2026)

**Zasada 1 — wyłącznie podmiana, nigdy usunięcie.** Dotyczy każdego pola każdej
instytucji, także komórek (wydziałów) i osób funkcyjnych, osobno dla każdej wartości:
wartość taka sama jak na stronie instytucji — zostaje; inna — zastąpiona nową;
brak jej na stronie — zostaje ta z bazy. Nigdy pusta komórka w miejscu wartości.

**Zasada 2 — stop w przedsionku, werdykt pomarańczowy.** Automat pracuje na warstwie
roboczej, oznacza dokonane podmiany i zatrzymuje się w przedsionku z werdyktem
„do weryfikacji”. Na produkcję kandydata wydaje wyłącznie człowiek, ręcznie, po
weryfikacji. Do tego czasu obowiązuje baza produkcyjna.

- [ ] **83.** Trzy stany werdyktu zamiast dwóch:
  - **czerwony** — bramka znalazła wadę; kandydat odrzucony i zachowany do wglądu, produkcja bez zmian;
  - **pomarańczowy — do weryfikacji** — bramka nie znalazła wady; kandydat czeka w przedsionku, produkcja bez zmian;
  - **zielony** — wyłącznie po ręcznej weryfikacji i ręcznym wydaniu (pkt 84); automat tego stanu nie nadaje nigdy.

  Bieg uruchomiony zegarem kończy się najwyżej na pomarańczowym. Do chwili ręcznego wydania obowiązuje baza produkcyjna. Wymuszone mechanizmem, nie skryptem: kod podmiany produkcji odmawia pracy bez zatwierdzenia wydanego poleceniem z pkt 84, więc przeróbka `bieg_kwartalny.sh` nie otworzy drogi na produkcję. Jeżeli bieg nie znalazł żadnej zmiany, werdykt brzmi „bez zmian” i nie ma czego weryfikować. *Dziś narusza zasadę 2: przy werdykcie zielonym automat sam podmienia produkcję.*
- [ ] **84.** Ręczne wydanie po weryfikacji jednym poleceniem (`zatwierdz_bieg.sh <numer biegu>`): ponowny bieg bramki, nadanie werdyktu zielonego, zapis zatwierdzonych podmian w źródle prawdy i wydanie bazy zbudowanej z nowego stanu (pkt 96). Odmowa, jeżeli produkcja zmieniła się od chwili zdjęcia kandydata, bo wydanie cofnęłoby zmiany wprowadzone w międzyczasie. Kandydat pomarańczowy, na którego w międzyczasie przyszedł nowszy bieg, dostaje status „zastąpiony” i zostaje w archiwum, nie jest kasowany.
- [ ] **85.** Materiał do weryfikacji w powiadomieniu pomarańczowym: wykaz podmian (karta, pole, przed, po, źródło) z pliku `zmiany-pol-<bieg>.jsonl`, który bieg już zapisuje, liczby bramki i zastrzeżenia, gotowe polecenie wydania.
- [ ] **86.** Warta zakazu usuwania w biegu automatycznym: żadna tabela nie traci ani jednego wiersza, żadne pole nie przechodzi z wartości w pustkę, zmieniają się wyłącznie pola z zakresu biegu (łączy się z pkt 3). *Dziś `odswiez_pola.py` zasadę 1 zachowuje w kodzie, ale nic jej nie wymusza.*
- [ ] **87.** Pola wielokrotne (kilka e-maili, telefonów, stron, skrzynek w jednej komórce — np. 154 karty z kilkoma e-mailami): bieg dziś **dopisuje** nowy adres obok starego, więc nieaktualny zostaje na zawsze. Reguła Operatora (19.09.2026): **liczba wartości nigdy nie maleje; nowa wartość ze strony instytucji najpierw zastępuje wartość przez stronę niepotwierdzoną, a dopiero gdy takiej nie ma — jest dopisywana.**

  | mamy | na stronie | wynik |
  |---|---|---|
  | a, b | a | a, b |
  | a, b | c | c, b |
  | a, b | a, c | a, c |
  | a, b | c, d | c, d |
  | a | a, c | a, c |
  | a, b | nic | a, b |

  Przy kilku wartościach niepotwierdzonych zastępowana jest najbardziej podobna (ten sam człon przed @ albo ta sama domena), w braku podobieństwa — najdłużej niepotwierdzona. Każda podmiana trafia do wykazu do weryfikacji (pkt 85); wartość zastąpiona zostaje w nim jako „przed”.
- [ ] **93.** Bieg kwartalny obejmuje dane kontaktowe wszystkich komórek (2 637, w tym wydziały sądów; dziś nie odświeża ich wcale). Aktualizowane w każdym wydziale: telefon, faks, e-mail, adres, pokój, przewodniczący, kierownik sekretariatu i pozostałe osoby funkcyjne — według reguły z pkt 87. **Nazwy i numery wydziałów nie są aktualizowane** (decyzja Operatora 19.09.2026). Wydział nowy albo nieznaleziony na stronie nie jest dodawany ani usuwany automatycznie — trafia do wykazu do weryfikacji. Źródło dla sądów: strony sądów, które bieg już czyta po prezesów; dla pozostałych rodzajów do ustalenia rodzaj po rodzaju.
- [ ] **94.** Bieg kwartalny obejmuje wszystkie osoby funkcyjne (10 001) — dziś odświeża 504 (prezes, wiceprezes, dyrektor sądu). Źródła do ustalenia rodzaj po rodzaju.
- [x] **88.** Wymagania stałe zebrane w `dokumentacja/WYMAGANIA-STALE.md` (19.09.2026) — zastępuje rozdział 10 usuniętego dokumentu przekazania. Utrzymywać przy każdej nowej decyzji Operatora.

## A1. Wymaganie stałe Operatora — jedno źródło prawdy (19.09.2026)

**Jedynym źródłem prawdy są wersjonowane pliki danych w repozytorium danych** (osobnym od repozytorium kodu, pkt 75). Baza
produkcyjna, podgląd i obie usługi są wyłącznie pochodną, budowaną z tych plików.
Każda zmiana danych — ręczna poprawka albo podmiana z biegu automatycznego — trafia
do źródła prawdy, nigdy tylko do gotowej bazy. Inaczej przebudowa ze źródeł byłaby
cofnięciem w czasie i zniszczeniem zasobu.

```
 pobrania ze stron instytucji  →  automat liczy podmiany wobec źródła prawdy
   →  PRZEDSIONEK (pomarańczowy, wykaz podmian)  →  ręczna weryfikacja i zatwierdzenie
   →  do tyłu: zapis w źródle prawdy   +   do przodu: baza zbudowana ze źródła na produkcję
```

**Stan dziś — narusza wymaganie w całości.** Bieg kwartalny zmienia wyłącznie kopię
bazy produkcyjnej; w żadnym pliku źródłowym nie zostaje ślad. Warstwa zastana
istnieje tylko w bazie produkcyjnej. Potok czyta produkcję jako własne wejście
(`zloz_baze.sh:7`). W jednej bazie dwie warstwy opisują te same instytucje
niezależnie: 8773 czyta `karty`, 8772 czyta `urzedy`/`jednostki`, bieg odświeża
tylko pierwszą.

- [ ] **89.** Założenie źródła prawdy: jednorazowy wypis aktualnych, prawdziwych danych z produkcji (po rozstrzygnięciu rozjazdów z pkt 16) do plików danych w repozytorium danych `dane/` (osobnym od kodu, tylko lokalnym, pkt 75), w postaci wierszowej — jedna instytucja, jeden wiersz — żeby każda podmiana była widoczna w historii. Rozdział: **dane** (np. NIP) w plikach źródła; **reguły wyliczające** (np. drogi odwoławcze z przepisów) jako kod potoku. Pobrania ze stron zostają jako dowód (co automat zobaczył i kiedy), nie jako źródło. Wchłania dawne pkt 20 i 27. (≈ 50 h łącznie z pkt 95–97) **Układ źródła prawdy odwzorowuje drzewo repozytorium do klikania** (Operator 19.09.2026): `dane/zrodlo-prawdy/<grupa>/[<podgrupa>/]<rodzaj>/instytucje.jsonl` — jedna instytucja jeden wiersz, razem z jej wydziałami, osobami, właściwością i drogą odwoławczą; `katalog.json` z wykazem grup i gałęzi i ich kolejnością; nazwy katalogów bez polskich znaków i spacji, jednoznacznie odpowiadające nazwom w repozytorium; karta z kilku gałęzi zapisana raz, w gałęzi głównej, w pozostałych — odesłanie. **Zmiana decyzji (Operator 19.09.2026, po zbudowaniu dane/): pobrania surowe nie są trzymane w repozytorium danych** — po przerobieniu na zestaw zmian są balastem i kuszą, by budować z nich zamiast ze źródła prawdy. Bieg pobiera je do `robocze/pobrania/` (`ustawienia.KATALOG_POBRAN`) wyłącznie na czas biegu; dowód (adres, data, dosłowny cytat) zostaje w wierszu zestawu zmian, a pobrania z budowy dane/ są dostępne w historii repozytorium danych (`git -C dane show <rewizja>:pobrania/…`). Dawny opis (nieobowiązujący): pobrania surowe w układzie drzewa `dane/pobrania/<grupa>/[<podgrupa>/]<rodzaj>/<źródło>/<data>/`. Źródło podzielone na gałęzie (strony sądów, BIP-y instytucji) leży wprost w gałęzi. Plik obejmujący wiele gałęzi (Katalog Podmiotów Publicznych, rejestr TERYT, akty ELI) jest rozcinany na wyciągi według gałęzi, a oryginał leży nietknięty raz, w `dane/pobrania/_calosc/<źródło>/<data>/`; każdy wyciąg niesie sumę kontrolną oryginału i numery wierszy, z których powstał — dowód pozostaje sprawdzalny. Dziś `robocza/zrodla` zawiera wyłącznie dane (bez kodu), ale ułożone wedle dnia i źródła pobrania, a drzewo wi.lex.pl — 243 pliki nazwane numerami gałęzi serwisu zewnętrznego.
- [ ] **90.** Potok buduje bazę wyłącznie ze źródła prawdy; wszystkie lokalizacje (obie usługi, podgląd) są pochodną tego samego źródła; podgląd pokazuje stan roboczy, usługi — wydanie produkcyjne. W bazie żadna tabela nie jest niezależną kopią danych innej — 8772 czyta dane zbudowane z tych samych wierszy źródła co 8773.
- [ ] **91.** Warta w bramce: **produkcja == zbudowane ze źródła prawdy.** Przy każdym wydaniu bramka buduje bazę ze źródła i porównuje treść z kandydatem; rozjazd = zarzut. To dowód, że przebudowa nie cofnie zasobu w czasie.
- [x] **92.** → wchłonięty przez pkt 88.
- [ ] **95.** Bieg kwartalny liczy podmiany wobec źródła prawdy (nie wobec kopii produkcji) i odkłada je w przedsionku jako zestaw zmian do zatwierdzenia.
- [ ] **96.** Zatwierdzenie zapisuje zmianę w obu kierunkach naraz: zestaw zmian → zapis w źródle prawdy (rewizja w repozytorium danych `dane/` z datą i zatwierdzającym), baza zbudowana z nowego stanu → produkcja. Para rewizji — kodu i danych — zapisana w bazie wydanej i w manifeście wydania.
- [ ] **97.** Weryfikacja pozycja po pozycji: zatwierdzenie całości albo odrzucenie wybranych podmian. Odrzucone trafiają na listę odrzuconych, żeby automat nie proponował tej samej złej wartości co kwartał.
- [ ] **98.** Usługa przy starcie sprawdza zgodność kodu z bazą (wersja schematu z pkt 36) i przy niezgodności odmawia startu z czytelnym komunikatem — kod zestawiony z niewłaściwą bazą nie podaje błędnych wyników.
- [ ] **99.** Trzy ostatnie sprawne wydania gotowe do natychmiastowej podmiany; starsze odtwarzalne z rewizji źródła prawdy i rewizji kodu (pkt 89, 91), więc nic nie przepada. → realizowane w układzie z pkt 104.
- [ ] **100.** Uzupełnianie danych z rejestru TERYT: 1 627 kart z miejscowością i powiatem, bez kodu TERYT → kod z SIMC; co najmniej 1 651 kart bez nazwy powiatu i 2 022 bez nazwy gminy, ale z kodem → nazwy z TERC; 3 223 karty z samą miejscowością → przy nazwie niejednoznacznej rozstrzyga kod pocztowy albo współrzędne, w braku rozstrzygnięcia — do weryfikacji, bez zgadywania. Każde uzupełnienie przez przedsionek i do źródła prawdy.
- [ ] **101.** Jeden format zapisu dla każdego pola w źródle prawdy i warta w bramce, która to pilnuje — warunek wymuszonego wzoru wpisu w wyszukiwarce (pkt 39). Stan: NIP, TERYT jednolite; REGON — 2 wpisy błędne (pkt 17); **telefon — 390 różnych zapisów**: ok. 1 500 pól z kilkoma numerami po przecinku i 616 po średniku (ujednolicić separator), dopiski w treści (przenieść do osobnego pola), 222 numery niekanoniczne (ustalić poprawne ze stron instytucji, nie usuwać).
- [ ] **102.** Stopka źródła (Operator 19.09.2026): na każdej stronie instytucji w serwisie platformy, na dole, „Źródło: <domena>” dla danych kontaktowych tej karty. **Wskazywane jest źródło instytucjonalne** — strona samej instytucji albo oficjalny rejestr (np. dane.gov.pl) — **nigdy serwis pośredniczący**. Tekst, nie odnośnik. Usługa wydaje jedno pole z domeną; źródło śledzone dla każdej wartości (pkt 87). Małym drukiem na dole karty. **Obowiązkowa najpóźniej od pierwszej aktualizacji (27.12.2026)** — wtedy dane pochodzą z biegu, a stopka przenosi odpowiedzialność za ich treść na źródło publiczne; dziś dane są aktualne i stopka nie jest pilna. Wymaga pkt 103.
- [ ] **103.** Dane kontaktowe i bieg kwartalny na źródłach otwartych (zatwierdzone 19.09.2026): **Katalog Podmiotów Publicznych** (dane.gov.pl, zbiór 3520, COI, CC0 — ok. 87 tys. podmiotów z NIP, REGON, adresem, telefonem, ePUAP, e-Doręczeniami) oraz strony samych instytucji — zamiast drzewa z wi.lex.pl (komercyjne). Dopasowanie kart do katalogu po NIP, REGON, a w braku — po nazwie i TERYT; karty spoza katalogu — strona instytucji. Bieg pobiera jeden plik CSV zamiast przechodzić drzewo stron. Jednostkę biegu skonfigurować na nowe źródło (dziś brak adresu — bieg przerywa się na kroku 1).

## A2. Układ katalogów wzorem Vercela (Operator 19.09.2026 — wskazywany wielokrotnie)

- [ ] **104.** Układ katalogu projektu według modelu Vercela — czytelny, czysty, z natychmiastowym powrotem. Wszystko wewnątrz `/danaco/projekty/danaco-lex-instytucje` (pkt 75).

  | Vercel | u nas |
  |---|---|
  | deployment — nienaruszalny, z własnym numerem | **wydanie** `wydania/<data>-<nr>/`: kod, baza, podgląd, `MANIFEST.json`, `dziennik/`; po zbudowaniu nikt go nie zmienia |
  | preview | wskaźnik **`przedsionek`** → wydanie z werdyktem pomarańczowym (pkt 83) |
  | production | wskaźnik **`produkcja`** → wydanie bieżące; usługi czytają zawsze przez wskaźnik |
  | promote to production | zatwierdzenie przestawia wskaźnik `produkcja` (pkt 84) |
  | instant rollback | cofnięcie przestawia wskaźnik na poprzednie działające wydanie — bez kopiowania (pkt 30) |
  | dziennik deploymentu | `wydania/<nr>/dziennik/`: dziennik biegu, wykaz podmian, wynik bramki, list |

  ```
  danaco-lex-instytucje/
    kod/  dokumentacja/  pyproject.toml  README.md     repozytorium kodu (GitHub)
    dane/                                             repozytorium danych (tylko serwer)
    robocze/          warstwa robocza — tu powstaje nowe wydanie; to pokazuje podgląd (pkt 49)
    wydania/
      2026-12-27-01/  kod/  baza/  podglad/  MANIFEST.json  dziennik/
      2026-09-18-01/  …
    przedsionek  →  wydania/2026-12-27-01             pomarańczowy, czeka na Operatora
    produkcja    →  wydania/2026-09-18-01             obowiązuje
  ```

  **Kopia bezpieczeństwa przestaje być osobnym bytem — jest nią poprzednie wydanie.** Znika kopiowanie bazy przed podmianą, a z nim wady z audytu: dwa niezgodne manifesty kopii, `cp` żywej bazy WAL, kopia samej bazy bez kodu. Przechowywanie: trzy ostatnie działające wydania gotowe do przełączenia; ze starszych i z odrzuconych na zawsze zostają `MANIFEST.json` i `dziennik/`, a ciężka baza — odtwarzalna z rewizji kodu i danych — może zejść (pkt 33, 99). Przełączenie wskaźnika atomowe; usługi restartowane po przełączeniu, a usługa przy starcie sprawdza zgodność kodu z bazą (pkt 98). Porządek dzisiejszego `produkcja/aktualizacje/` (17 luźnych plików) — przeniesienie do dzienników wydań, których dotyczą. Obejmuje i porządkuje pkt 21, 30, 31, 32, 33, 99; `UKLAD.md` przepisany według tego wzoru (pkt 79). **Katalog `wytwor/` znika — jego rolę przejmuje `robocze/`** (Operator 19.09.2026: katalog `wytwor/` usunięty w całości jako nieaktualny — `scalona` była kopią produkcji, identyczną treścią poza dziennikiem biegów, `raporty` i `szukaj` pochodziły z 16.09 z drzewa wi.lex.pl; baza ma być budowana wyłącznie ze źródła prawdy). **Nie odtwarzać `wytwor/`.** Ścieżki `wytwor/` wpisane na sztywno przestawić na `ROBOCZE` z `kod/ustawienia.py`: `zloz_baze.sh` (część 4), `wdroz_wytwor.sh` i `bieg_kwartalny.sh` (część 2), `bieg_raport.sh` i `raport_zmian.py` (część 3), `bieg_wydajnosci.sh` (część 6), opis w jednostce `danaco-instytucje-raport.service` (część 7).


## A3. Domknięcie po orkiestracji — przepięcia i usunięcia (Operator 19.09.2026)

Zakres ustalony w trakcie działania orkiestracji. Wykonuje **agent domykający (Opus 5, effort max)
z weryfikatorem (Opus 5, effort xhigh)**, po agencie scalającym. Gałąź `naprawa/9-domkniecie`
scala jako pierwszą — niesie ten zapis planu.

- [ ] **105.** **Przepięcia i usunięcia w pakiecie przełączenia produkcji.** Każda pozycja dotyka produkcji, więc agent wbudowuje ją w pakiet przełączenia jako krok z warunkiem bezpieczeństwa i sprawdza kompletność; wykonuje się wyłącznie przy ręcznym uruchomieniu pakietu przez Operatora:

  | co | krok w pakiecie |
  |---|---|
  | `produkcja/biezaca/` | **przepiąć** → pierwsze wydanie `wydania/2026-09-18-01/` (kod, baza, podgląd, manifest, dziennik); wskaźnik `produkcja` na nie |
  | `produkcja/aktualizacje/` (dzienniki wdrożeń, listy, `cofniete/`, `dodane/`) | **przepiąć** → `dziennik/` wydań, których dotyczą; nic nie przepada |
  | `produkcja/kopia-bezpieczenstwa/` | **przepiąć** na wydanie poprzednie, jeśli da się przypisać jej rewizję kodu; inaczej **usunąć** dopiero, gdy istnieją dwa wydania i cofnięcie zostało sprawdzone |
  | `kod/podglad/statyczne/` (zrzut statyczny, 93 MB) | **usunąć** dopiero po sprawdzeniu, że podgląd na żywo odpowiada pod test.danaco-lex.pl |
  | `produkcja/przedsionek/README.md`, `produkcja/kopia-bezpieczenstwa/README.md` | **usunąć** razem z katalogami (opisują stary układ i nieistniejące `--cofnij`) |

- [x] **106.** **Usunięcie martwego kodu — PIERWSZE zadanie agenta domykającego, zaraz po scaleniu.** Kodem nośnym jest wyłącznie kod pierwszego finalnego wydania; artefakty porzuconej koncepcji do kosza, historię zachowuje git (Operator 19.09.2026; **zastępuje brzmienie pkt 23** „wpiąć albo opisać”). Usunięcie nie mogło nastąpić w trakcie orkiestracji: pliki są w gicie gałęzi głównej, której nie wolno było ruszać.

  **Na pewno do usunięcia** — nie woła ich nic już dziś:

  | plik | czym był |
  |---|---|
  | `kod/pobieranie/pobierz_drzewo.py`, `kod/pobieranie/karta_drzewa.py` | pobieranie drzewa wi.lex.pl — źródło porzucone (pkt 103); dziś woła je tylko `bieg_kwartalny.sh`, który część 2 przestawia na Katalog Podmiotów Publicznych |
  | `kod/pobieranie/scal_czesci.py` | nie woła go nic |
  | `kod/pobieranie/nauka.py`, `kod/pobieranie/word_drogi_kultura.py`, `kod/pobieranie/pobierz_wlodarzy.py` | jednorazowe pobieracze dawnej rozbudowy |
  | `kod/zasilanie/*` poza `wspolne.py`, wraz z `kod/zasilanie/przetwarzanie/README.md` | jednorazowe ładowacze rozbudowy; dane, które wprowadziły, są w źródle prawdy |

  **Do usunięcia po sprawdzeniu, że scalony potok ich nie woła** — w chwili zapisu część 4 przepisywała `kod/scalanie/zloz_baze.sh`, który je wołał:

  | plik | czym był |
  |---|---|
  | `kod/kontrola/porownaj_z_katalogiem.py`, `kod/kontrola/sprawdz_katalog.py`, `kod/kontrola/sprawdz_scalenie.py` | kontrole warstwy katalogowej wi.lex.pl i dawnego scalania |
  | `kod/podglad/zbuduj_podglad.py` wraz z `kod/podglad/testy/test_zbuduj_podglad.py`, `kod/aktualizacja/podglad_przedsionka.sh` | budowa statycznego zrzutu podglądu — zastępuje go podgląd na żywo (pkt 49) |

  Jeżeli scalony kod któregoś z nich jednak używa — nie usuwać, tylko zapisać w raporcie, co go woła i dlaczego. Po usunięciu: pełne testy, `ruff`, `shellcheck`, sprawdzenie, że żaden plik nie odwołuje się do usuniętych nazw (`rg`), usunięcie odwołań z dokumentacji.

  **Wykonane (tor 2 domknięcia, 19.09.2026):** usunięte wszystkie pozycje obu tabel — żadnej nie wołał import, skrypt `.sh`, jednostka systemd ani test; dodatkowo `kod/pobieranie/oczysc_zrodla.py` z testem (materiał wi.lex.pl, poza potokiem). Zdjęte wyłączenia listy C w `pyproject.toml` (ruff, mypy); odwołania w `README.md`, `NARZEDZIA-RECZNE.md` i `kod/korekty/katalog_i_wlodarze.py` poprawione. Szczegóły i dowody: `dokumentacja/naprawa/SCALENIE.md`, sekcja „Tor 2”.
- [ ] **107.** **Model dwóch repozytoriów** (Operator 19.09.2026). Repozytorium kodu — wyłącznie kod, prywatne na GitHubie. Repozytorium danych `dane/` — własny git, **tylko na serwerze**, z blokadą wypchnięcia (hook `pre-push` odrzucający wszystko) i bez adresu zdalnego. Drzewo robocze `dane/` = wyłącznie stan bieżący (aktualne źródło prawdy, najnowsze pobranie każdego źródła); starsze wersje i pobrania zostają w historii jako dokumentacja. Propozycje biegu i ich pobrania wyłącznie w przedsionku; **akceptacja = jedna rewizja w `dane/` z opisem: co, gdzie, kiedy, dlaczego, kto zatwierdził**. **Cofnięcie jednym poleceniem** przestawia produkcję na wskazane wydanie i przywraca `dane/` do rewizji z manifestu tego wydania (jako rewizja z opisem); zatwierdzenie tak samo w jednym kroku — nigdy dwie osobne czynności. Warta spójności: bramka i usługa przy starcie porównują rewizję `dane/` z manifestem wydania na produkcji; rozjazd zgłaszany natychmiast.

  **Pobrania do zdjęcia z drzewa `dane/`** (zostają w historii repozytorium danych jako dokumentacja; nie mogły zejść w trakcie orkiestracji — są w gicie gałęzi głównej, a część 3, 4 i 8 się do nich odwoływały):

  | pobranie | dlaczego |
  |---|---|
  | `2026-09-16-lex-drzewo` (124 pliki, 12 MB) | surowe drzewo wi.lex.pl — źródło porzucone (pkt 103) |
  | `2026-09-16-kierownictwo` (8 plików) | zastąpione pobraniem z 17.09 |

  Przed zdjęciem: usunąć odwołania do nich ze scalonego kodu i dokumentów (w chwili zapisu: `kod/scalanie/zloz_baze.sh` i `kod/scalanie/testy/test_main_dymny.py` — część 4, `kod/aktualizacja/bieg_raport.sh` — część 3, `README.md` — część 8). **Testy nie mogą wskazywać katalogów z danymi** — po podziale dane nie leżą w repozytorium kodu; testy korzystają z małych danych próbnych zapisanych przy testach.

- [~] **108.** **Dokumenty wiążące zgodne z pkt 105–107:** `WYMAGANIA-STALE.md` (2.1, 2.3 — model dwóch repozytoriów, cofanie w parze), plan (75, 89, 96, 30, 23), `KONTRAKTY.md` (K4); odhaczenie w `STAN-PRAC.md`.
- [~] **109.** **Weryfikacja przedsionka na dowodach, nie na ślepo** (Operator 19.09.2026). Weryfikację kandydata w przedsionku zawsze wykonuje agent powołany przez Operatora; forma jest obojętna, ale agent musi móc rzeczywiście ocenić jakość każdej zmiany. Rozszerza pkt 85 i 97. Próbny bieg części 3 zaproponował 20 123 podmiany — przegląd pozycja po pozycji jest niewykonalny, ocena na ślepo niedopuszczalna.
  1. **Dowód przy każdej zmianie** w wykazie podmian: karta, pole, przed, po, klasa zmiany (różnica zapisu / uzupełnienie pustego / zmiana rzeczywista), adres strony albo rejestru źródłowego, data pobrania, **dosłowny fragment surowego pobrania** i suma kontrolna pliku pobrania.
  2. **Sygnały ostrzegawcze liczone automatycznie** przy każdej zmianie: ta sama nowa wartość na wielu kartach (wzór cudzych NIP-ów gmin z audytu); telefon niezgodny z planem numeracji albo kierunkowym województwa; domena e-maila inna niż domena instytucji; NIP/REGON z błędną cyfrą kontrolną albo należący do innego podmiotu (gmina zamiast urzędu); adres lub kod pocztowy niezgodny z TERYT; rozbieżność między źródłami (Katalog Podmiotów Publicznych a strona instytucji); zmiana wartości niedawno potwierdzonej.
  3. **Stała procedura dla agenta weryfikującego** — dokument `dokumentacja/WERYFIKACJA-PRZEDSIONKA.md`, czytany na starcie: zmiany z sygnałem sprawdzane w całości; z pozostałych próbka losowa w każdej klasie (rozmiar próbki zapisany w procedurze); każda sprawdzana pozycja pobrana ze źródła **samodzielnie** i porównana z propozycją; werdykt dla grup i dla pozycji; odrzucone na listę odrzuconych (pkt 97); raport weryfikacji w `dziennik/` wydania; zatwierdzenie wyłącznie poleceniem z pkt 84, z wykazem pozycji przyjętych.
- [ ] **110.** **Mapa Google na karcie instytucji** (Operator 19.09.2026). Zakaz „odnośników do cudzych serwisów” dotyczy **serwisów konkurencyjnych** (inne bazy prawne i wykazy instytucji, np. wi.lex.pl) — Mapy Google są pożądanym narzędziem dla użytkownika. Na stronie karty, w obrębie naszej strony (bez nowego okna):
  - **„Pokaż na mapie Google”** — osadzona mapa Google (Maps Embed API, tryb miejsca) z wizytówką instytucji; wyszukanie po nazwie i adresie, w braku trafienia — po współrzędnych. Użytkownik jednym kliknięciem sprawdza, czy pod adresem rzeczywiście jest ta instytucja;
  - **„Wyznacz trasę”** — oficjalne adresy Map Google (bez klucza); na telefonie otwiera nawigację z trasą;
  - mapa **ładowana dopiero po kliknięciu**, nie przy każdym otwarciu karty — szybkość i brak przekazywania do Google danych o każdej oglądanej karcie; kliknięcie jest świadomą zgodą użytkownika na treść Google.

  Po stronie projektu: pole `mapa` w odpowiedzi `/instytucja` (nazwa z adresem do wyszukania, szerokość, długość) — **bez adresów URL Google w danych**; mapa z przyciskami w podglądzie Operatora; opis dla serwisów platformy w dokumentacji usługi. **Klucz gotowy i sprawdzony 19.09.2026:** projekt Google Cloud „Danaco Core”, włączona Maps Embed API (warunki EOG zaakceptowane przez Operatora), klucz „Klucz API 1” ograniczony do stron `https://e-kancelaria.app`, `https://*.e-kancelaria.app`, `https://danaco-lex.pl`, `https://*.danaco-lex.pl` i wyłącznie do Maps Embed API. Sprawdzone z serwera: z test.danaco-lex.pl i e-kancelaria.app mapa się otwiera (HTTP 200), z obcej strony i bez strony odsyłającej — odmowa (403), inne usługi Google — odmowa. Dopisanie kolejnej domeny serwisu = dopisanie jej w ograniczeniach klucza. Plik `/etc/danaco/mapy-google.env` (root:danaco-user, 640), zmienna `GOOGLE_MAPS_EMBED_KEY`; nigdy w repozytorium. Kod czyta klucz z tego pliku; przy jego braku przycisk mapy się nie pokazuje (bez błędu), a „Wyznacz trasę” działa bez klucza. Wizytówka Google daje użytkownikowi godziny, telefony i opinie (istotne np. przy adwokatach i komornikach); bezpłatność osadzania potwierdzić w cenniku Google przy zakładaniu. Doprecyzować `WYMAGANIA-STALE.md` 1.4 (zakaz dotyczy serwisów konkurencyjnych) i zdjąć ze sprawy „mapa w podglądzie” w `rozbudowa/README.md` (rozstrzygnięta).
- [~] **111.** **Jedno polecenie roota dla Operatora — `kod/instalacja/przygotuj_serwer.sh`**. Polityka `sudo` serwera celowo blokuje agentom `chown`, `chmod`, `install`, `cp`, `mv`, `tee`, `sed` i kasowanie, więc wszystkie czynności wymagające roota zbiera jeden skrypt, uruchamiany przez Operatora raz, jako root, z podsumowaniem, co zrobił. Idempotentny (drugie uruchomienie niczego nie psuje). Zakres: (1) katalogi środowiska testowego bramki — `/danaco/programy/uv`, `/danaco/programy/uv/cache`, `/danaco/programy/uv/python`, `/danaco/programy/srodowiska/bramka-testy` (danaco-root:danaco-user, 2775) — bez nich bramka nie odtworzy środowiska testów (pkt 4); (2) klucz Map Google — przeniesienie z pliku tymczasowego `/danaco/uzytkownik/danaco-root/.config/danaco/mapy-google.env` (600, klucz podany przez Operatora 19.09.2026) do `/etc/danaco/mapy-google.env` (root:danaco-user, 640), potem usunięcie pliku tymczasowego; (3) pozostałe kroki roota z pakietu przełączenia (pkt 105) — albo jako druga część tego skryptu, albo przez wywołanie pakietu. Uruchamiacz `/danaco/programy/bin/uv` → `/danaco/programy/python/uv` założony 19.09.2026 (`sudo ln -s` jest dozwolone).

## A. Pilne — przed pierwszym działającym biegiem automatycznym (≈ 12 h)

- [ ] **1.** Kod wyjścia `bieg_kwartalny.sh` zgodny z wynikiem: 0 dla „pomarańczowy — do weryfikacji” i „bez zmian” (zwykły wynik biegu), inny niż 0 dla „czerwony” i awarii — żeby systemd nie zgłaszał awarii co kwartał, a nieudany bieg nie meldował sukcesu.
- [ ] **2.** Objąć progiem spadku 2 % cztery tabele warstwy prawnej spoza wykazu `WYMAGANE` (drogi odwoławcze, przedrostki, podstawy ELI, terminy zaskarżenia; opisy rodzajów odpadają wraz ze słownikiem — pkt 42) i dać każdej podłogę bezwzględną (np. drogi odwoławcze ≥ 60 000). Dziś podłogi mają tylko karty i słowa indeksu.
- [ ] **3.** Odcisk treści liczony osobno dla każdej tabeli, także właściwości, osób, powiązań, komórek, rachunków i warstwy zastanej, oraz reguła, co wolno zmieniać: w biegu kwartalnym dozwolone są zmiany danych kontaktowych, adresowych i identyfikacyjnych instytucji i wydziałów oraz wszystkich osób funkcyjnych (pkt 87, 93, 94); zmiana nazw, struktury (instytucje, wydziały) i warstw prawnych daje zarzut. NIP i REGON w zakresie biegu (przyjęte 19.09.2026, `WYMAGANIA-STALE.md` 3.3); w wydaniu korekt bramka wypisuje zmiany tabela po tabeli z liczbą wierszy. Dziś odcisk służy wyłącznie do rozpoznania, czy bieg coś zmienił, i nie zgłasza zarzutu nigdy.
- [ ] **4.** Automatyka zależna dla testów w bramce: jest pytest → testy biegną; nie ma → bramka sama odtwarza środowisko i uruchamia testy. Wykonanie: zależność testowa zadeklarowana w `pyproject.toml` z wersją zamrożoną w `uv.lock` (pytest 9.1.1), uruchamiana przez `uv run --frozen`, który przy braku albo uszkodzeniu środowiska odtwarza je z zamrożonych wersji; środowisko i pamięć podręczna uv w `/danaco/programy`, żeby odtworzenie działało także bez sieci. W wyniku bramki: środowisko obecne czy odtworzone, liczba testów, które przebiegły. Werdykt czerwony wyłącznie wtedy, gdy zawiedzie sama instalacja. (≈ 3 h)
- [ ] **5.** Pozostałe cztery ciche warty bramki mają zgłaszać zarzut, zamiast zwracać pustą listę.
- [ ] **6.** Sprawdzać plik `produkcja/STOP` wewnątrz `wejscie_na_produkcje.py`, nie tylko w skryptach powłoki.
- [ ] **7.** Przed podmianą bazy sprawdzać, czy usługi faktycznie stanęły.
- [ ] **8.** Zapisywać liczbę pominiętych kart w `biegi_aktualizacji`.

## B. Dane nieprawdziwe (≈ 30 h)

- [ ] **9.** Ustalić poprawne NIP i REGON dla 27 kart gmin ze stron BIP i wpisać je. **Reguła (decyzja Operatora 19.09.2026): identyfikator idzie za podmiotem, który karta opisuje** — karta „Urząd Gminy” niesie NIP i REGON urzędu, karta gminy niesie NIP i REGON gminy. Stan ustaleń: załącznik 1. Poprawka wchodzi do źródła prawdy (pkt 89), nie tylko do bazy.
- [ ] **10.** Poprawić wiązanie gmin o tej samej nazwie: dołożyć TERYT do klucza nazwy, przepiąć karty na właściwe wiersze, poprawić 9 kart z TERYT-em siedziby z innego województwa, nadać karty 11 urzędom, które ich nie dostały.
- [ ] **11.** Ustalić właściwy adres e-Doręczeń oddziału WIORiN w Prudniku (karta 15122) ze strony inspektoratu albo z publicznej wyszukiwarki adresów do e-Doręczeń i wpisać go; dołożyć kontrolę zgodności skrzynki z instytucją.
- [ ] **12.** Ustalić z rozporządzenia o obszarach właściwości sądów poprawne przypisanie 7 kodów TERYT, dziś wskazujących sądy z kilku województw, i poprawić je (m.in. sąd krakowski przypisany do Warszawy-Śródmieścia).
- [ ] **13.** Pole `zakres` właściwości: przenieść doklejoną tablicę JSON do osobnego pola ustrukturyzowanego, uzupełnić 377 urwanych zdań pełną treścią rozporządzenia, uzupełnić zakres dla 2 608 sądów rejonowych z pustym polem.
- [ ] **14.** Rozdzielić tabelę właściwości na miejscową i rzeczową.
- [ ] **15.** Dopisać 11 brakujących trybów do `terminy_zaskarzenia` wraz z terminem i podstawą prawną. Termin wystawić w odpowiedzi usługi przy każdym kroku drogi odwoławczej — dziś żadna trasa nie wydaje `terminy_zaskarzenia`, a asystent bierze fakty wyłącznie z bazy (pkt 42), więc nie odpowie na pytanie o termin wcale.
- [ ] **16.** Rozjazdy między warstwami, rozstrzygnięte przed ujednoliceniem (pkt 89): 655 telefonów i 464 e-maile (z 2 847 różnic w zapisie 1 101 to ten sam numer, 1 091 częściowo zgodne), a także osoby kierujące, właściwość i rachunki. Dla każdej różnicy ustalić ze strony instytucji wartość aktualną i wpisać ją do źródła prawdy. Przykład: Sąd Najwyższy — karta podaje Joannę Misztal-Konecką, warstwa zastana podaje Zbigniewa Kapińskiego.
- [ ] **17.** Ustalić i wpisać poprawne 2 błędne REGON-y; ustawiać `stan_na` razem z `user_version`. Zapis wielu numerów — według pkt 101 (jedno pole, jeden separator).
- [ ] **18.** Scalić zdublowane wpisy w powiązaniach, komórkach, właściwości i rachunkach (bez utraty treści) i założyć `UNIQUE`; uzupełnić 82 puste i rozróżnić 162 zdublowane `urzedy.klucz`. Po założeniu źródła prawdy (pkt 89) `urzedy.klucz` przeformułować — warstwa zastana wchodzi do źródła prawdy.

## C. Potok i odtwarzalność (≈ 35 h)

- [ ] **19.** Dopisać `--zrodla` do parsera `scal_bazy.py`; test dymny `main()`.
- [ ] **20.** → wchłonięty przez pkt 89 (źródło prawdy zamiast wypisu samej warstwy zastanej).
- [ ] **21.** **Wydanie = kod + baza + podgląd** (decyzja Operatora 19.09.2026). Wydanie to jeden katalog z jednym numerem i manifestem (rewizja kodu, rewizja źródła prawdy, sumy kontrolne); produkcja wskazuje bieżące wydanie. Kandydat w przedsionku zawiera kod i bazę, a bramka testuje je razem. Usługi uruchamiane z kodu wydania, nie z `kod/`. *Dziś 8773 ładuje kod wprost z `kod/szukaj/` z pominięciem przedsionka — zmiana z 18.09 14:45 weszła na produkcję bez testu.* → realizowane w układzie z pkt 104.
- [ ] **22.** Wpiąć `zbuduj_przedrostki()` do potoku.
- [x] **23.** Moduły osierocone (16 wg audytu) — **rozstrzygnięte wedle pkt 106**, nie przez opisywanie: martwy kod porzuconej koncepcji usunięty (lista w `kod/dokumentacja/NARZEDZIA-RECZNE.md`, sekcja „Usunięte”); `sprawdz_swiezosc.py` wpięty w bieg kwartalny (pkt 24); narzędziami ręcznymi z poleceniem uruchomienia zostają `pobierz_prezesow.py`, `geokoduj.py`, `dublety.py` i `kod/podstawy/przypisz_podstawy.py` (warstwa ELI — nowy przebieg wchodzi zestawem zmian do źródła prawdy).
- [ ] **24.** Wpiąć w bieg kontrolę świeżości źródeł i sprawdzenie kopii.
- [ ] **25.** Przenieść logikę z heredoców powłoki do plików `.py`.
- [ ] **26.** Usunąć zaszytą datę w `zloz_baze.sh` (ścieżka pytest — w pkt 4).
- [ ] **27.** → wchłonięty przez pkt 89 i 91 (baza zawsze budowana ze źródła prawdy, zgodność sprawdzana przy wydaniu).
- [ ] **28.** → wchłonięty przez pkt 103: dopasowanie do Katalogu Podmiotów Publicznych obejmuje wszystkie karty, także 18 008 bez `zrodlo_id`, które dziś są poza zasięgiem biegu kwartalnego.
- [ ] **29.** **Obowiązkowe** (Operator 19.09.2026). Rejestr TERYT z GUS (TERC — jednostki, SIMC — miejscowości) jako plik źródłowy z datą, w repozytorium, w postaci CSV (XML wyklucza `.gitignore`). Kontrola w bramce jako zarzut: kod istnieje, nazwa gminy się zgadza, województwo i powiat zgodne z kartą — dziś 22 446 kodów siedzib nigdy nie porównanych. Brak rejestru → bieg sam go pobiera; bieg kwartalny pobiera wersję bieżącą (GUS zmienia rejestr głównie 1 stycznia), zmiany przez przedsionek.

  **Droga pobierania ustalona i sprawdzona 19.09.2026** (do wpięcia w moduł rejestru TERYT części 3 przez agenta domykającego — wykonawca części 3 zgłosił brak stałego adresu): strona `https://eteryt.stat.gov.pl/eTeryt/rejestr_teryt/udostepnianie_danych/baza_teryt/uzytkownicy_indywidualni/pobieranie/pliki_pelne.aspx` to formularz ASP.NET. (1) GET z zachowaniem ciasteczka sesji; (2) odczyt pól ukrytych (`__VIEWSTATE`, `__VIEWSTATEGENERATOR`, `__EVENTVALIDATION`, jeśli jest) i pola daty `ctl00$body$TBData` (stan danych, domyślnie dziś); (3) POST na ten sam adres z `__EVENTTARGET` = `ctl00$body$BTERCUrzedowyPobierz` albo `ctl00$body$BSIMCUrzedowyPobierz` (także `…BULICUrzedowyPobierz`, `…Adresowy…`); (4) odpowiedź `application/zip`, `attachment; filename=TERC_Urzedowy_<data>.zip` — w środku XML **i CSV**. Sprawdzone: TERC 134 KB (CSV 206 KB), SIMC 3,3 MB (CSV 5,6 MB), stan rejestru 2026-01-01. Nagłówek User-Agent z adresem kontaktowym. Zmiana nazw przycisków po stronie GUS → zarzut w biegu (automatyka zależna), nie cisza.

## D. Kopia i cofanie (≈ 6 h)

- [ ] **30.** Cofnięcie ręczne jednym poleceniem: przestawia produkcję na poprzednie sprawne wydanie — **kod i baza razem, w parze rewizji kodu i danych z manifestu** — sprawdza, że usługi stanęły, restartuje je, sprawdza zdrowie, zapisuje w dzienniku, wysyła powiadomienie. Automatyczne cofnięcie po nieudanej podmianie również przywraca parę, nie samą bazę. *Dziś `--cofnij` istnieje tylko w dokumentacji, a cofanie automatyczne przywraca wyłącznie bazę.* → realizowane w układzie z pkt 104.
- [ ] **31.** Kopia do szybkiej podmiany obejmuje całe wydanie (kod, baza, podgląd) z jednym manifestem: SHA-256, liczby tabel, `integrity_check`, rewizja kodu i źródła prawdy. *Dziś dwa niezgodne zapisywacze manifestu i kopia samej bazy.* → realizowane w układzie z pkt 104.
- [ ] **32.** Zdejmować kopię przez `VACUUM INTO` zamiast `cp` żywej bazy WAL. → odpada w układzie z pkt 104: kopią jest poprzednie wydanie, nic nie jest kopiowane przed podmianą.
- [ ] **33.** Kandydaci odrzuceni i zastąpieni: **na zawsze** zostają wykaz podmian, powód i manifest (wymagają tego pkt 84 i 97). Porządkowane są wyłącznie ciężkie kopie bazy kandydata — odtwarzalne z rewizji źródła prawdy i zestawu zmian — z zachowaniem trzech ostatnich. → realizowane w układzie z pkt 104.

## E. Schemat bazy (≈ 30 h)

- [ ] **34.** Zadeklarować klucze obce, `NOT NULL` i `CHECK`.
- [ ] **35.** Odcisk schematu liczyć z pełnej treści `sqlite_master.sql`.
- [ ] **36.** Zebrać DDL w jednym pliku; osobna wersja schematu w `metryka`.
- [ ] **37.** Indeksy na filtry województwo, powiat, grupa, podgrupa; zbędny `i_sciezki_inst` zastąpić istniejącym indeksem pokrywającym; indeksy NIP i REGON wykorzystać w wyszukiwaniu po identyfikatorze (pkt 39).
- [ ] **38.** Adwokaci (23 928) i radcowie prawni (57 517) wchodzą do repozytorium jako kancelarie, tak jak komornicy — wyszukiwalne po nazwie (nazwą kancelarii bywa imię i nazwisko) i przez filtr nazwiska (Operator 19.09.2026). Dokumentacji RODO ani licencyjnej nie przygotowujemy. Do zaprojektowania: karta na miejsce wykonywania zawodu, kancelarie wieloosobowe i spółki, odświeżenie danych z rejestrów przed założeniem kart (dane w bazie są stanem z chwili ładowania). Skala: zasób rośnie z 27 460 do ok. 100 tys. kart — sprawdzić wydajność silnika, rozmiar indeksu i podglądu. Wejście przez źródło prawdy i przedsionek, zatwierdzone ręcznie — bieg automatyczny instytucji nie dodaje.

## F. Wyszukiwarka (≈ 40 h)

- [ ] **39.** Filtry zaawansowane z jawnym wyborem pola „szukaj w”: nazwa (domyślnie), NIP, REGON, telefon, e-mail, TERYT, imię i nazwisko (zatwierdzone 19.09.2026 — np. komornik o danym nazwisku); do tego filtry obszaru i rodzaju. **Wzór pola wyszukiwania wynika z zaznaczonego filtru i jest dokładnie formatem zapisu w bazie** — pole wymusza wpis w tym formacie, wyszukiwarka niczego nie przekształca (Operator 19.09.2026): NIP — `5213199092`, 10 cyfr bez odstępów, z cyfrą kontrolną; REGON — 9 albo 14 cyfr z zerami na początku, z cyfrą kontrolną; TERYT — 7 cyfr z zerem na początku; telefon — `+48 22 270 70 69` (stacjonarny) albo `+48 660 558 097` (komórkowy), wzór podpowiadany po pierwszych cyfrach wedle planu numeracji; e-mail — adres z @ i domeną. Przy polu z kilkoma numerami trafienie w którykolwiek z nich. Warunek: pkt 101. Wpis niezgodny ze wzorem daje komunikat o wzorze albo o błędnej cyfrze kontrolnej, nie „brak pozycji”. Parametr jawny w API (`pole=`), panel „Filtry zaawansowane” w podglądzie, opis w manifeście asystenta. Dziś NIP, REGON i TERYT dają 0 trafień, a telefon — cudze karty. **Wartość filtru spoza słownika** (np. rodzaj „Urzędy Skarbowe” zamiast „Urzędy skarbowe”) daje komunikat „nieznany rodzaj” z podpowiedzią poprawnej nazwy, nie cichą pustkę — dotyczy wszystkich tras z filtrem, także `/najblizej` (stwierdzone 19.09.2026: `/najblizej?...&rodzaj=Urzędy Skarbowe` → 0 wyników bez komunikatu).
- [ ] **40.** Każde słowo zapytania musi pasować do nazwy. Słowo, które nie pasuje do niczego, daje „brak pozycji w bazie” ze wskazaniem tego słowa. Dziś jest po cichu pomijane (`sad rejonowy xyzqwerty` → 3 223 trafienia).
- [ ] **41.** `/wlasciwe`: pewność zgodna ze stanem — nie „wysoka”, gdy województwo organu nie zgadza się z obszarem.
- [ ] **42.** **Słownik asystenta wycofany** (Operator 19.09.2026): model na platformie rozumie polszczyznę i sam przekłada słowa użytkownika (potoczne i opisowe) na oficjalny rodzaj z `/katalog`; gdy nie jest pewien — dopytuje. Trasa `/slownik` i opisy rodzajów wychodzą z kontraktu asystenta i z potoku (treść zostaje w historii repozytorium). Poprawić: `ASYSTENT.md` — wzorzec rozmowy bez kroku słownika, a zasada nadrzędna z rozróżnieniem: wiedza językowa do ułożenia zapytania, **fakty (adres, telefon, NIP, termin, organ właściwy) wyłącznie z bazy**; manifest `/narzedzia`; propozycje `/otwarcia`; test zgodności tras z manifestem.
- [ ] **43.** Okno wyszukiwania szuka wyłącznie po nazwie instytucji; forma potoczna („pośredniak”, „skarbówka”) daje „brak pozycji w bazie” (decyzja Operatora 19.09.2026). Usunąć dzisiejsze trafienia przypadkowe: „pośredniak” zwraca kartę filii w Wolinie, „skarbówka” trafia przez rdzeń. Wymaganie pierwotne „`wrocław` daje wszystkie instytucje z Wrocławia” zastąpione: okno daje instytucje z Wrocławiem w nazwie, wszystkie instytucje miasta — filtr obszaru (przyjęte 19.09.2026, `WYMAGANIA-STALE.md` 5.2).
- [ ] **44.** `/podpowiedz`: uwzględniać wcześniejsze człony, podnieść sufit 40 kart na przedrostek, dopuścić drogę zapasową.
- [ ] **45.** Premia za kolejność słów liczona na rdzeniach.
- [x] **46.** ~~Rozpoznawanie form przymiotnikowych miejscowości~~ — odpada (przyjęte 19.09.2026): miejsce wskazuje filtr obszaru.
- [ ] **47.** Przy nazwach powtarzających się w wielu miejscowościach — podpowiedź filtru obszaru.
- [ ] **48.** Miernik trafności: 7 nowych klas zapytań, objęcie `/podpowiedz`, oczekiwane wyniki w rodzinie „odmiana-miejscowości”. Przepisać oczekiwania miernika według zasad wyszukiwarki z 19.09.2026: rodziny, które dziś oczekują wyników, a mają dawać „brak pozycji” — nazwy potoczne (3 zapytania), nazwiska w oknie bez filtru (4) — i rodzinę miejscowości (5) — miejsce przez filtr obszaru (pkt 43). Bez tego bramka uzna nową wyszukiwarkę za regresję.
- [ ] **49.** **Podgląd = okno Operatora na pracę w toku** (Operator 19.09.2026): pokazuje stan roboczy bazy na żywo — czyta najnowszą roboczą wersję bezpośrednio, bez statycznego zrzutu, więc każda praca jest widoczna od razu, bez udziału agenta. U góry czas zbudowania i rewizja; widok „zmiany względem produkcji”; karta pokazana tak, jak zobaczy ją użytkownik. Wyszukiwarka podglądu na silniku usługi. *Dziś podgląd pokazuje produkcję z chwili ostatniego wdrożenia (zrzut 93 MB odświeżany przy podmianie bazy) — pracy w toku nie widać.*

## G. Trasy i kontrakt asystenta (≈ 14 h)

- [ ] **50.** `/eksport`: wypełnić 6 pustych kolumn, sufit 200 wierszy zostaje, eksport wliczany do budżetu kart z pkt 58 (stronicowanie otworzyłoby drogę do pobrania całości), zabezpieczyć komórki przed formułą arkusza, przenieść znak wydawcy do nagłówka. Kolumna „źródło” w wykazie — ta sama ochrona co stopka na karcie (pkt 102).
- [ ] **51.** Wdrożyć kody 429, 503 i 404 zadeklarowane w manifeście (429 razem z limitem żądań); ujednolicić sufit limitu.
- [ ] **52.** `/otwarcia`: poprawić propozycję z kodem pocztowym w parametrze `gmina`.
- [x] **53.** ~~Wyrównać liczby kart w `/katalog` i `/slownik`~~ — odpada wraz z `/slownik` (pkt 42).
- [ ] **54.** Jedna biała lista pól wydawanych użytkownikowi przez `/instytucja`, `/szukaj` i podgląd: tylko pola użytkowe. Na produkcji użytkownik nie widzi pól wewnętrznych ani **żadnych opisów pochodzenia danych i tekstów licencyjnych** (Operator 19.09.2026) — dziś karta wydaje m.in. `zrodla` („wykaz instytucji publicznych, pobranie 2026-09-16; baza zastana: jednostki/2804”), `zrodlo_polozenia` („PRG — punkty adresowe (GUGiK…)”), `zrodlo_url` (15 148 kart), `telefon_zrodlowy`. Znak wydawcy zostaje (wymaganie stałe). **Jedyny wyjątek:** pole ze źródłem danych kontaktowych karty (domena serwisu źródłowego) dla stopki z pkt 102.
- [ ] **55.** Uzupełnić dokumentację o 4 brakujące trasy.
- [ ] **56.** `/komornicy?nazwisko=` — **zgodne z zasadą** (Operator 19.09.2026): to jawny filtr nazwiska. Do zrobienia wyłącznie opis w dokumentacji zgodny z zasadami wyszukiwarki.

## H. Bezpieczeństwo i usługi (≈ 15 h)

- [ ] **57.** Zahartować 8773: konto bez prawa zapisu, dyrektywy systemd, token.
- [ ] **58.** **Ochrona przed pobieraniem maszynowym** (Operator 19.09.2026: zablokować także pobieranie powolne, rozłożone na dni; normalny użytkownik i własne usługi nie mogą tego odczuć). Całkowite wycięcie jest niemożliwe — cel: pobranie całości trwa miesiące i jest wykryte w pierwszych dniach. Warstwy:
  - **budżet różnych kart na użytkownika** — na dobę i na 30 dni (np. 300 / 2 000); główna obrona przed pobieraniem powolnym;
  - limity zapytań — sekunda, godzina, doba; po przekroczeniu 429 z czasem ponowienia; w bramie podglądu wymaga przebudowy Caddy z modułem limitu (do `/danaco/programy`, wpis do rejestru narzędzi);
  - **identyfikatory kart niekolejne** w API publicznym — dziś kolejne liczby (6207, 7177, 8839), więc skrypt przejdzie `id=1…30000` bez wyszukiwania;
  - płytkie stronicowanie wyników — dalej tylko przez zawężenie filtrem;
  - wykrywanie wzorca — karty bez wcześniejszego wyszukiwania, równe odstępy, przechodzenie całych gałęzi;
  - powiadomienie Operatora przy zbliżeniu do budżetu, blokada po przekroczeniu.

  Platforma łączy się tokenem i przekazuje identyfikator zalogowanego użytkownika — limity liczone per człowiek, platforma nieograniczana. Po stronie platformy: logowanie, tożsamość, ewentualna próba „czy jesteś człowiekiem”. Budżet kart dotyczy serwisu użytkowników. Podgląd jest wyłącznie dla Operatora (pkt 49): hasło bez zmian, a na wypadek jego wycieku — brak zrzutu całości (dziś 93 MB statycznie), wydawanie karta po karcie, limit na adres, hasło i żeton w pliku poświadczeń (pkt 62).
- [ ] **59.** Jednostka API w repozytorium zgodna z czynną; wdrożyć drop-in pamięci.
- [ ] **60.** `MemoryMax` dla 8773.
- [ ] **61.** Jednostki systemd w jednym katalogu, porównywane z `/etc` w bramce; uporządkować pozostałość `.przed-procesami`.
- [ ] **62.** Podgląd: przenieść hasło i stały żeton sesji z jawnej konfiguracji bramy do chronionego pliku poświadczeń. Hasło bez loginu zostaje (decyzja 18.09.2026). ~~Decyzja: zakres danych podglądu~~ — rozstrzygnięte: podgląd pokazuje pełny stan roboczy wyłącznie Operatorowi (pkt 49).
- [ ] **63.** Odebrać grupie prawo zapisu do `produkcja/biezaca/`.
- [ ] **64.** Zatrzymać zbłąkany proces Caddy z poprzedniej sesji.
- [ ] **65.** Most e-kancelarii: rozróżniać rodzaje błędów.

## I. Kod i testy (≈ 70 h)

- [ ] **66.** Układ pakietowy zamiast 83 `sys.path.insert`; ujednolicić dwa pliki `word_drogi_kultura.py`.
- [ ] **67.** Testy: rdzeń `scal_bazy.py`, bramka, warstwa HTTP 8772, `nanies.py` i 20 modułów korekt, uwierzytelnienie 8773.
- [ ] **68.** Pomiar pokrycia obejmujący wszystkie moduły (dziś nie widzi 24).
- [ ] **69.** Warta: `KOLEJNOSC` zgodna z plikami w `kod/korekty/`.
- [ ] **70.** Włączyć mypy do kontroli i naprawić 40 niezgodności typów.
- [ ] **71.** ruff: dołożyć SIM115, S110, S112, PLW2901, RUF100; włączyć reguły, na które powołują się istniejące dyrektywy `noqa`.
- [ ] **72.** Przemianować `test_bazy.py` na `bramka_bazy.py`.
- [ ] **73.** `instytucje_db.py`: wydzielić `norm()` do modułu wspólnego, zabezpieczyć przed wykonaniem schematu na bazie serwowanej.
- [ ] **74.** Rejestr rodzajów w jednym miejscu.

## J. Repozytorium i dokumentacja (≈ 10 h)

- [ ] **75.** **Kod i dane osobno** (Operator 19.09.2026). **Nie uruchamiać poza zaplanowaną orkiestracją** — zadanie dla zespołu agentów.

  **Cel.** Zdalne repozytorium na GitHubie, **prywatne**, jest **wyłącznie kopią kodu źródłowego** — na wypadek utraty gita na serwerze albo zepsucia kodu; nic się tam nie odtwarza ani nie testuje. Zawiera kod, jednostki systemd, dokumentację i pliki konfiguracyjne (`zrodla.tsv`, `mapa_rodzajow.json`, `opisy.json`, `imiona.json`, `zapytania_kontrolne.jsonl`, `odniesienie-trafnosci.json`) — żadnych danych. **Dane, kopie i punkty cofnięcia wyłącznie na tym serwerze**, docelowo także na drugim serwerze.

  **Ograniczenie wiążące: wszystko wewnątrz głównego katalogu projektu** `/danaco/projekty/danaco-lex-instytucje`. Żadnego drugiego katalogu na zewnątrz, niczego nie wyprowadzać poza katalog projektu. Rozdział wyłącznie środkami gita — `.gitignore` repozytorium kodu wyklucza katalog danych, który ma własne repozytorium z własną historią. Układ docelowy:

  ```
  /danaco/projekty/danaco-lex-instytucje/
    .git              repozytorium kodu → GitHub (prywatne)
    .gitignore        wyklucza dane/ oraz produkty (produkcja/biezaca, przedsionek, kopie, wytwor, podglad)
    kod/  kod/usluga/  dokumentacja/  pyproject.toml  README.md
    dane/             repozytorium danych — własny .git, tylko lokalnie: bez zdalnego, blokada wypchnięcia
      pobrania/<grupa>/[<podgrupa>/]<rodzaj>/<źródło>/<data>/
                                    dawne robocza/zrodla — pobrania surowe w układzie drzewa
      pobrania/_calosc/<źródło>/<data>/
                                    oryginały plików ogólnokrajowych, nietknięte (dowód)
      zrodlo-prawdy/<grupa>/[<podgrupa>/]<rodzaj>/instytucje.jsonl
                                    źródło prawdy — układ jak drzewo repozytorium (pkt 89)
      teryt/  kpp/      rejestr TERYT (pkt 29), Katalog Podmiotów Publicznych (pkt 103)
  ```

  **Pułapka — nic nie może przepaść.** Starsze wersje pobrań istnieją **wyłącznie w `.git/lfs/objects`** (363 MB, 183 pliki w bieżącym stanie, więcej w historii), nie w katalogu roboczym. Kolejność obowiązkowa: (1) repozytorium danych w `dane/` przejmuje pełną dotychczasową historię **razem ze wszystkimi obiektami LFS** i to sprawdzone jest liczbą i sumami kontrolnymi obiektów; (2) dopiero potem przepisanie historii repozytorium kodu bez danych (`git filter-repo` do `/danaco/programy`, wpis do rejestru); (3) żadnego `git lfs prune` ani `gc --prune` przed potwierdzeniem kroku 1. Po przepisaniu numery rewizji kodu się zmieniają; dawna historia danych przechodzi do `dane/`, repozytorium kodu nie niesie danych ani ich historii.

  **Dalej:** potok czyta położenie danych z jednego ustawienia zamiast `robocza/zrodla` wpisanego w 8 plikach (`bieg_kwartalny.sh`, `bieg_raport.sh`, `zloz_baze.sh`, `katalog_i_wlodarze.py`, `samorzady_zawodowe.py`, `kierownictwo_sadow.py`, `przetwarzanie/README.md`, `geokoduj.py`); manifest wydania zapisuje rewizję kodu i rewizję danych (wydanie niesie zbudowaną bazę, nie kopię plików danych); pełny zestaw testów zielony przed wypchnięciem; gitleaks (`/danaco/programy/bezpieczenstwo/gitleaks`) na przepisanej historii; wypchnięcie kodu na GitHub po każdej zatwierdzonej zmianie.

  **Stan 19.09.2026:** konto DanacoGroup, klucz SSH i token (`/etc/danaco/github.env`) działają; repozytorium `DanacoGroup/danaco-lex-instytucje` jeszcze nie istnieje (utworzyć jako prywatne); `.git` 374 MB, z czego 363 MB dane; gitleaks na całej historii — 0 trafień. (≈ 6–8 h)
- [ ] **76.** Znaczniki wydań przy każdym wydaniu (numeracja wydań kod + baza, pkt 21). ~~Plik licencji~~ — nie przygotowujemy (Operator 19.09.2026).
- [ ] **77.** `.gitignore` o `.coverage` i `htmlcov/`; `.gitleaksignore`; `typos.toml` ze słownikiem polskim.
- [ ] **78.** Przenieść 28 MB surowego XML z historii git do LFS (`git lfs migrate`) — materiał zostaje.
- [ ] **79.** Poprawić dokumentację według `WYMAGANIA-STALE.md`: README, liczba modułów korekt, wykaz narzędzi ręcznych, opis `--cofnij`. `UKLAD.md` — w pkt 104 (część 2). `WYSZUKIWARKA.md` i `ASYSTENT.md` — w części 6. `INSTYTUCJE.md` — w części 7.
- [ ] **80.** `kod/korekty/README.md` z kontraktem modułu korekty.
- [ ] **81.** Liczby modułów i testów wyliczane automatycznie.
- [ ] **82.** `sprzatanie.sh` (`git lfs prune --verify-remote=false`): **nie wpinać.** Po podziale (pkt 75) w repozytorium kodu nie ma danych do sprzątania, a w repozytorium danych nie wolno kasować obiektów bez potwierdzonej kopii poza serwerem.

---

**Razem ≈ 285 h + źródła dla pkt 93–94 i 103 (do wyceny po ustaleniu źródeł).** Pozycje 83–84 i 1–8 — przed pierwszym działającym biegiem automatycznym. Bieg z zegara 27.09.2026 przerwie się na kroku 1 (brak adresu źródła, pkt 103) i produkcji nie dotknie. Rozstrzygnięcia przyjęte bez odrębnej odpowiedzi Operatora — wymienione na końcu `WYMAGANIA-STALE.md`.

---

## Załącznik 1. Stan ustaleń do pkt 9 (w toku)

Numery odczytane ze stron samych gmin (strona główna, kontakt, BIP). Wniosek już
teraz: **warstwa zastana bazy jest tu zawodna** — trzyma NIP urzędu jednej gminy
z grupy i rozdaje go wszystkim imienniczkom; wykaz podatników VAT nie pomaga,
bo NIP-y urzędów nie są w nim ujęte. Każda gmina ma dwa numery: gminy i urzędu.

| karta | gmina (powiat) | w bazie | NIP urzędu (strona) | NIP gminy (strona) |
|---:|---|---|---|---|
| 6106 | Rogowo (rypiński) | 5621064565 | 892-12-64-614 | 892-142-97-88, REGON 910866732 |
| 6155 | Rogowo (żniński) | 5621064565 | 562-17-11-384 (bez oznaczenia) | — |
| 7729 | Słupia (jędrzejowski) | 6561817670 | **656-18-17-670 = baza**, REGON 000547307 | 656-22-14-287, REGON 291010694 |
| 10264 | Słupia (konecki) | 6561817670 | 6581555227 | 6581939790, REGON 291010702 |
| 6806 | Radzanów (białobrzeski) | 7981249090 | 7981435208 (bez oznaczenia) | — |
| 6207 | Wierzbica (chełmski) | 7991458033 | 5632160522 (bez oznaczenia) | — |
| 7011 | Wierzbica (radomski) | 7991458033 | 9482382481 (bez oznaczenia) | — |
| 7261 | Czermin (mielecki) | 8171080300 | 817-217-53-91 (bez oznaczenia) | — |
| 8070 | Czermin (pleszewski) | 8171080300 | 617-17-88-067 | 608-003-68-06 |
| 7653 | Miedźna (pszczyński) | 8241261373 | — | 6381642424 |
| 7890 | Świętajno (olecki) | 8470005016 | — | 8471612190 |
| 7923 | Świętajno (szczycieński) | 8470005016 | 745-00-05-484 (bez oznaczenia) | 7451811224 |
| 6737 | Bolesław (olkuski) | 8711220208 | 637-011-43-02 | 637-19-97-976 |
| 7177 | Czarna (bieszczadzki) | 8721357162 | 689-11-90-205 (bez oznaczenia) | — |
| 7188 | Czarna (dębicki) | 8721357162 | 872-22-20-488 (bez oznaczenia) | — |
| 6039 | Osiek (brodnicki) | 8741290627 | 874 16 87 632 (bez oznaczenia) | — |
| 7540 | Osiek (starogardzki) | 8741290627 | — | 592 16 46 366 |
| 6227 | Rudnik (krasnostawski) | 9221203255 | **9221203255 = baza** | 5641751719 |

Do ustalenia — strona nie podała numeru przy pierwszym przejściu:
6725 i 6792 Spytkowice, 10136 Radzanów (mławski), 7071 Miedzna (węgrowski),
6278 i 6365 Adamów, 6650 Bolesław (dąbrowski), 10173 Czarna (łańcucki),
7661 Rudnik (raciborski).

Pozycje „bez oznaczenia” — strona podaje jeden NIP bez wskazania, czyj; do
potwierdzenia w BIP przed wpisaniem.
