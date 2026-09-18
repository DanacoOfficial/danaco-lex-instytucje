---
name: PRZEKAZANIE-SESJI
description: Pełny stan projektu Danaco LEX — instytucje na dzień przekazania: co zbudowano, jak to działa, co jest wadą i co zostaje do zrobienia
product: Danaco LEX — instytucje
version: 1.0.0
date: 18.09.2026
mark: dokument przekazania — czytaj w całości przed pierwszą zmianą
---

# Przekazanie projektu Danaco LEX — instytucje

Dokument jest pisany dla osoby albo agenta, który **nie brał udziału w dotychczasowej
pracy** i ma ją przejąć. Zawiera stan faktyczny, nie życzeniowy: gdzie projekt stoi,
czym jest broniony, co w nim jest wadą i czego brakuje. Liczby pochodzą z bazy
serwowanej, nie z wcześniejszych dokumentów.

---

## 1. Czym jest ten projekt

Repozytorium instytucji publicznych Rzeczypospolitej — **27 460 kart** w 188 rodzajach
i 19 grupach, z własnym silnikiem wyszukiwania, warstwą prawną (drogi odwoławcze,
właściwość miejscowa, podstawy ELI), potokiem aktualizacji kwartalnej i podglądem
do klikania. Zasób powstał wyłącznie ze źródeł otwartych i publicznych — nigdy komercyjnych.
Licencja każdego z 91 źródeł stoi w kolumnie `licencja` wykazu
`kod/aktualizacja/zrodla.tsv`.

Katalog: `/danaco/projekty/danaco-lex-instytucje`. Repozytorium git, 98 rewizji,
materiał źródłowy przez Git LFS.

---

## 2. Układ — cztery warstwy i droga między nimi

```
robocza/zrodla/   →   wytwor/   →   produkcja/przedsionek/   →   produkcja/biezaca/
 materiał źródłowy   produkt         kandydat pod testem         baza serwowana
 (LFS, nietykalny)   (odtwarzalny)                                       │
                                                                         ↓
                                                    produkcja/kopia-bezpieczenstwa/
```

**Zasada nadrzędna: produkcja zmienia się wyłącznie przez przedsionek.** Żaden program
nie zapisuje wprost do `produkcja/biezaca/`. Pełny opis: `dokumentacja/UKLAD.md`.

### Droga od źródeł do wytworu — jedno polecenie

```bash
kod/scalanie/zloz_baze.sh robocza/zrodla/<dzień>-lex-drzewo
```

Kroki: indeks warstwy katalogowej → kontrola indeksu i pokrycia → scalenie z warstwą
zastaną → kontrola scalenia → **korekty (`kod/korekty/nanies.py`, 32 moduły)** →
przebudowa indeksu po korektach → podgląd → statystyki planisty.

> Korekty stały poza potokiem do 18.09.2026 — baza odtworzona ze źródeł wychodziła
> bez dróg odwoławczych, bez właściwości i bez słownika asystenta. Wpięte.

### Wejście na produkcję

```bash
kod/aktualizacja/wdroz_wytwor.sh --na-sucho      # test w przedsionku
kod/aktualizacja/wdroz_wytwor.sh --zatwierdzam   # pełne wdrożenie
kod/aktualizacja/wdroz_wytwor.sh --zatwierdzam --zmiana-skladu "powód"
kod/aktualizacja/wejscie_na_produkcje.py --cofnij   # powrót z kopii
```

---

## 3. Stan zasobu (baza serwowana, 18.09.2026)

| warstwa | liczba | pokrycie kart |
|---|---:|---:|
| karty instytucji | 27 460 | — |
| rodzaje / gałęzie katalogu / grupy | 188 / 189 / 19 | — |
| komórki organizacyjne | 2 637 | 1,8 % |
| osoby funkcyjne | 10 001 | 31,1 % |
| powiązania | 136 394 | 77 % |
| **drogi odwoławcze** | 66 393 kroków | **77,8 %** (21 363 karty) |
| **właściwość miejscowa** | 32 179 wpisów | **53,3 %** (14 645 kart) |
| podstawy prawne ELI | 1 197 | 4,4 % |
| słownik rodzajów dla asystenta | 188 | 100 % rodzajów |
| skróty | 153 | — |
| indeks słowny / przedrostki | 482 041 / 72 903 | — |

Pokrycie pól: miejscowość 99,4 %, kod pocztowy 93,8 %, ulica 93,0 %, telefon 92,2 %,
współrzędne 95,8 %, TERYT 81,7 %, data potwierdzenia 81,2 %, witryna 68,5 %,
e-mail 66,9 %, ePUAP 53,2 %, e-Doręczenia 44,5 %, REGON 42,5 %, NIP 37,0 %.

Plik bazy: 142 MB. Cztery kopie (bieżąca, przedsionek, kopia bezpieczeństwa, podgląd)
to wymóg standardu przedsionka, nie marnotrawstwo.

---

## 4. Co działa — usługi

| usługa | port | stan |
|---|---|---|
| `danaco-instytucje-szukaj` | 127.0.0.1:8773 | czynna, **4 procesy** (`SO_REUSEPORT`) |
| `danaco-instytucje-api` | 127.0.0.1:8772 | czynna, token wymagany |
| podgląd | https://test.danaco-lex.pl | czynny, hasło bez loginu |
| `danaco-instytucje-aktualizacja.timer` | — | kwartalnie, ostatnia niedziela, 04:00 |

**Trasy wyszukiwarki:** `/szukaj`, `/instytucja`, `/podpowiedz`, `/wlasciwe`,
`/najblizej`, `/katalog`, `/eksport`, `/stan`, `/zdrowie` oraz warstwa asystenta:
`/narzedzia`, `/slownik`, `/otwarcia`.

**Wydajność:** zapytanie wąskie ~9 ms, podpowiedź 0,4 ms, karta 0,4 ms,
właściwość ~10 ms, przepustowość 156 zad./s przy ośmiu wątkach.
**Trafność:** MRR 96,6 %, trafienie w piątce 98,8 %, czystość czołówki 100 %,
milczenie na szumie 100 % (95 zapytań kontrolnych).

---

## 5. Czym projekt jest broniony

**Bramka wejścia** (`kod/aktualizacja/test_bazy.py`) odrzuca kandydata, gdy:
ubytek rekordów powyżej progu (2 %, a przy świadomej zgodzie — 10 % bezwzględnie),
podłogi liczebności, rozjazd liczników katalogu, zmiana schematu albo indeksów,
zmiana treści niezauważona przez liczniki (`odcisk_tresci`), regres indeksu
pełnotekstowego, **zerwany odsyłacz w dwunastu relacjach**, podstawy prawne spoza
wykazu, spadek trafności poniżej progu, czerwone testy, rozjazd dokumentacji z bazą.

**Warunek twardy Operatora** — bieg kwartalny nigdy nie dodaje ani nie kasuje
instytucji; odświeża wyłącznie adresy fizyczne, elektroniczne, e-doręczeń, e-maile,
telefony i osoby kierujące. Strażnik jest w mechanizmie (`_sklad()` + rollback +
`SystemExit`), nie w skrypcie; 14 testów, w tym wprost na ten warunek.

**Testy:** 269, zielone. `ruff` wedle `pyproject.toml` czysty, `shellcheck` na
9 skryptach bez zastrzeżeń.

---

## 6. Warstwa asystenta — kontrakt dla platformy

Asystent rozmawiający z człowiekiem **należy do platformy** (e-kancelaria,
danaco-lex.pl), nie do bazy. Tutaj leży kontrakt, z którego korzysta:

- `GET /narzedzia` — manifest 1.1.0: 10 narzędzi w postaci definicji funkcji, zasady
  użycia, sufity liczbowe, kody błędów, opis stronicowania;
- `GET /slownik` — 188 rodzajów opisanych sprawami („PIT, zaświadczenie
  o niezaleganiu, czynny żal") i nazwami potocznymi („skarbówka", „pośredniak");
- `GET /otwarcia` — powitanie i pięć propozycji z gotowym wywołaniem narzędzia;
- wyjaśnienie pustego wyniku w `/szukaj` — przyczyna i podpowiedź, co zrobić dalej.

Pełny opis: `dokumentacja/ASYSTENT.md`. **Zasada nadrzędna:** model woła narzędzia
i streszcza to, co zwróciła baza; nie uzupełnia odpowiedzi własną wiedzą.

---

## 7. Historia prac — co zbudowano

Rozbudowa zasobu: e-Doręczenia, lasy i przyroda, samorządy zawodowe, nauka, pomoc
społeczna, WORD i drogi, kultura, dyplomacja. Zasób 23 900 → 27 460 kart,
153 → 188 rodzajów.

Warstwy pochodne: drogi odwoławcze (36,6 % → 77,8 % w sześciu etapach), właściwość
miejscowa, podstawy ELI, geokodowanie (95,8 %), eksport kancelaryjny, kontrola
dubletów.

Silnik: 17 ulepszeń (karty doboru w pamięci, materializowany indeks podpowiedzi
11–20 ms → 0,4 ms, tor pełnotekstowy, odmiana nieregularna miejscowości,
wieloprocesowość 79 → 156 zad./s, miernik trafności, znamię reguł indeksu).

Potok: bramka z jedenastoma wartami, przedsionek, kopia bezpieczeństwa, cofanie,
bieg kwartalny, powiadomienia, dziennik biegów.

Szczegółowy wykaz wszystkich zleceń i ich stanu: `dokumentacja/ZLECENIA-STAN.md`.

---

## 7a. Kontrola odbiorowa i weryfikacja (18.09.2026)

Projekt przeszedł cztery niezależne sprawdzenia: dwa audyty, odbiór inspektorski
i weryfikację napraw. Każde z nich znajdowało wady i każde zostało zamknięte.

### Co znalazł odbiór i co z tym zrobiono

| ustalenie | stan |
|---|---|
| **2 598 wpisów właściwości opisywało powiatową administrację zespoloną** (Policja, PSP, nadzór budowlany, sanepid, weterynaria) jako „zadania własne jednostki samorządu" — to administracja rządowa pod zwierzchnictwem starosty | zdjęte, wprowadzone na nowo z właściwym zakresem |
| **512 komisariatów miało obszar całego powiatu**, choć obejmują jego część | obszar zdjęty — lepszy brak niż wskazanie nieprawdziwe |
| **bramka pilnowała jednej relacji z dwunastu** — baza z krokami do nieistniejącego organu przechodziła na zielono | trzynaście kolumn pod wartą, dwa testy |
| 10 sierot w `przedrostki_nazw` | zdjęte |
| **korekt nie wołał żaden skrypt** — baza odtworzona ze źródeł wychodziła bez warstw prawnych | wpięte w `zloz_baze.sh` |
| **20 prób warstwy HTTP poza biegiem**, którym bramka potwierdza jakość | `testpaths` i `KATALOGI_TESTOW` obejmują `produkcja/` |
| manifest asystenta bez trzech parametrów, bez sufitów i kodów błędów | wersja 1.1.0, test zgodności z białą listą |
| wyjaśnienie pustki działało dla 3 filtrów z 7 | obejmuje wszystkie osiem |

### Co znalazła weryfikacja tych napraw

Siedem twierdzeń potwierdzonych w pełni, dwa częściowo, **pięć nowych wad** —
wszystkie zamknięte tego samego dnia:

1. **Filie urzędów pracy i oddziały terenowe ZHW dostały obszar całego powiatu** —
   powtórzenie błędu komisariatów pod inną nazwą (5 wpisów). Wykaz członów
   pomijanych rozszerzony o „Filia", „Oddział Terenowy", „Laboratorium",
   „Zakład Higieny Weterynaryjnej", „Delegatura".
2. **Kontrola modułu używała węższego dopasowania niż reguła wstawiania**
   (przedrostek zamiast podciągu) — dlatego wada 1 przeszła na zielono. Jedno
   dopasowanie (`pomijana()`) dla wstawiania, zdejmowania i kontroli.
3. **Urzędy stanu cywilnego** stały wśród zadań własnych gminy, a rejestracja stanu
   cywilnego jest **zadaniem zleconym** (art. 4 Prawa o aktach stanu cywilnego).
4. **`komorki.jednostka_odwolawcza_id`** — 2 195 wskazań na karty poza wykazem
   bramki. Dopisane jako trzynasta kolumna.
5. **Przyczyna pustki dla `q` bywała nieprawdziwa**: przy `q=notariusz` z filtrem
   `rodzaj=Sądy apelacyjne` mówiła „żadne słowo nie trafiło w indeks", choć samo
   `notariusz` daje 2 386 trafień. Teraz: *„zapytanie 'notariusz' znajduje karty,
   ale nie wśród spełniających filtr: rodzaj"*.

**Stan po naprawach:** 269 testów zielonych, `ruff` czysty, `shellcheck` na
9 skryptach bez uwag, zarzutów odsyłaczy brak, MRR 96,6 %, bramka zielona.
Pokrycie właściwości **53,3 %** — po zdjęciu jedenastu wpisów, które nie miały prawa
tam stać.

---

## 8. Wady, które zostają w projekcie

Wykaz jest pełny i ułożony wedle wagi. Nic z tego nie jest ukryte przed bramką:
każda pozycja albo jest zgłaszana jako zastrzeżenie, albo opisana w tym dokumencie.

### 8.1. Braki zasobu (niepełność, nie usterka)

| co | stan | dlaczego |
|---|---|---|
| podstawy prawne ELI | **4,4 %** | wymaga wykładni akt po akcie; wygenerowanie z reguły dałoby cytaty prawdopodobne zamiast prawdziwych |
| właściwość miejscowa | **53,4 %** | reszta wymaga rozporządzeń, których nie ma w zasobie |
| NIP / REGON | 37,0 % / 42,5 % | reszty nie ma w wykazach otwartych; droga: API BIR GUS, ale wymaga klucza od GUS |
| pomoc społeczna | 1 312 z ~3 000 | trzy rejestry wojewódzkie nie odpowiadają: śląski zwraca 404 na każdą ścieżkę, wielkopolski i świętokrzyski zrywają TLS |
| telefony poza postacią kanoniczną | **222** | usterki źródła: numer urwany, kierunkowy nieistniejący, numer siedmiocyfrowy, infolinia. Zgadywanie cyfr = numer, pod którym nikt nie odbiera |
| karty bez własnej daty potwierdzenia | **5 150** | nie mają rodowodu w warstwie zastanej; dostaną datę przy pierwszym biegu kwartalnym |
| komisariaty, filie i oddziały bez obszaru właściwości | 512 + 11 | obszar wyznacza zarządzenie albo statut, którego w zasobie nie ma — lepszy brak niż wskazanie nieprawdziwe |

### 8.2. Jedyne obciążenie licencyjne

Trzy wykazy MSZ, z których pochodzi warstwa dyplomatyczna (**811 kart, 3 % zasobu**),
są wydane na **CC BY-SA 4.0** — licencji z klauzulą „na tych samych warunkach".
Pozostałe 88 źródeł to informacja publiczna, CC0, CC BY albo warunki dane.gov.pl,
czyli bez warunku innego niż wskazanie pochodzenia.

Dopóki baza służy Operatorowi i jego serwisom, klauzula nie rodzi obowiązku poza
wskazaniem źródła. Znaczenie miałaby dopiero przy **udostępnieniu zasobu dalej**
— wtedy tę warstwę trzeba albo oznaczyć licencją, albo odtworzyć ze stron samych
placówek, które wydają te same dane jako informację publiczną (jeden bieg
pobrania). Same fakty — nazwa, adres, telefon placówki — ochronie autorskiej
nie podlegają; klauzula dotyczy doboru i układu wykazu.

### 8.3. Otwarte po weryfikacji — wskazane, nienaprawione

| co | nakład | dlaczego zostaje |
|---|---:|---|
| `wlasciwosc.zakres` z warstwy zastanej: 2 608 wpisów sądów rejonowych ma puste pole, a kilkadziesiąt niesie urwane zdanie rozporządzenia z doklejoną tablicą JSON (`…["cywilne", "karne"…]`) — trafia do odpowiedzi usługi | 3–4 h | wada odziedziczona po warstwie zastanej, nie po tych pracach; wymaga rozbioru treści rozporządzeń |
| `kod/zasilanie/`, `kod/geokodowanie/`, `kod/podstawy/` nie są wołane przez żaden skrypt | 2–4 h (wpięcie) albo 0,5 h (zapis w `UKLAD.md`) | geokodowanie i ELI mają koszt zewnętrzny i są wołane świadomie ręcznie; `zasilanie/` to luka: bazy „od zera" tym potokiem nie odtworzysz, potok wchodzi zawsze na istniejącą warstwę zastaną |

### 8.4. Dług techniczny

- **Pokrycie testami nierówne.** 266 testów, ale 21 z 32 modułów korekt nie ma
  własnego pliku testu; `scal_bazy.py` (rdzeń potoku) ma pokrycie częściowe.
- **Usługi nie są zahartowane.** Jednostki systemd bez `NoNewPrivileges`,
  `ProtectSystem`, `PrivateTmp`, `SystemCallFilter`. Brak limitu żądań na klienta.
  `DANACO_SZUKAJ_TOKEN` nieustawiony — 8773 broni wyłącznie nasłuch na pętli.
  **Przed wystawieniem poza pętlę: obowiązkowo.**
- **Dwa moduły osierocone:** `kod/zasilanie/panstwa.py` i
  `kod/zasilanie/edoreczenia_dopasowanie.py` — nic ich nie woła. Są to jednorazowe
  ładowacze użyte przy budowie warstwy dyplomatycznej i e-Doręczeń; do rozstrzygnięcia,
  czy zostają jako materiał odtworzeniowy, czy schodzą.
- **Identyfikatory osób nie są trwałe między przebiegami** łańcucha korekt:
  2 478 z 10 001 wierszy `osoby` dostaje nowy `id` przy każdym nałożeniu. Treść bez
  zmian, ale odbiorca odwołujący się do `osoby.id` straci wskazanie.

---

## 9. Czego pilnować przy każdej zmianie

1. **Nie omijać bramki.** Produkcja zmienia się wyłącznie przez
   `wdroz_wytwor.sh`; `--zmiana-skladu` wymaga powodu, a powyżej 10 % ubytku nie
   przechodzi nic.
2. **Po zmianie danych — przebudować indeks** i dopiero wtedy wdrażać. Indeks
   zbudowany przed korektami opisuje zasób, którego już nie ma.
3. **Po zmianie liczb — odświeżyć dokumentację**
   (`python3 kod/dokumentacja/odswiez_liczby.py --baza <baza> README.md
   dokumentacja/WYSZUKIWARKA.md`), inaczej bramka zgłosi rozjazd.
4. **Nowa podstawa prawna** musi trafić do `PODSTAWY_DOPUSZCZALNE` w bramce —
   świadomie, nie przez obejście kontroli.
5. **Nowa trasa usługi** musi trafić do manifestu asystenta; test porównuje jedno
   z drugim w obie strony.
6. **Nie zgadywać danych.** Brak jest lepszy od wskazania nieprawdziwego — ta zasada
   kosztowała już dwa razy: obszar komisariatów i podstawa administracji zespolonej.
7. **Po każdej zmianie:** `pytest -q`, `ruff check kod produkcja`, `shellcheck` na
   skryptach, `kontrola_trafnosci.py` przy zmianach silnika.

---

## 10. Wymagania stałe Operatora (obowiązujące bezterminowo)

- jedna baza, własny silnik, własna indeksacja; każde słowo jest kluczem;
- aktualizacja kwartalna, ostatnia niedziela, 04:00; **nigdy nie dodaje ani nie
  kasuje instytucji**; odświeża wyłącznie adresy, kontakty i osoby kierujące;
- źródła wyłącznie otwarte i publiczne, nigdy komercyjne;
- **nigdzie żadnych odnośników do cudzych serwisów**, tym bardziej w warstwie
  indeksowej;
- znak wydawcy w danych, nie w indeksie;
- podgląd na test.danaco-lex.pl, **dostęp bez loginu, samo hasło** (hasło zostaje
  bez zmian — decyzja Operatora z 18.09.2026);
- zero śmieci w katalogach, standard porządku utrzymywany na bieżąco;
- wyszukiwanie **po danych instytucji, nie po nazwiskach** (wyszukiwanie po nazwisku
  istnieje jako skutek uboczny indeksu i ma pozostać nienazwane);
- poświadczenia OVH w `/etc/danaco/ovh.env`, **nigdy w repozytorium**.

---

## 11. Co robić dalej — kolejność zalecana

1. **Przed sprzedażą albo wystawieniem na zewnątrz:** zahartować jednostki systemd,
   ustawić token wyszukiwarki, dołożyć limit żądań (≈ 5 h).
2. **Przed przekazaniem platformie:** nic — kontrakt asystenta jest gotowy
   (`dokumentacja/ASYSTENT.md`). Praca po stronie platformy: okno czatu, pętla
   wywołań narzędzi, dziennik rozmów, dobór modelu.
3. **Podniesienie wartości zasobu:** ELI i właściwość miejscowa (≈ 40 h z wykładnią),
   NIP/REGON po uzyskaniu klucza GUS (≈ 8 h), dokończenie pomocy społecznej po
   odzyskaniu dostępu do trzech rejestrów (≈ 10 h).
4. **Dług techniczny:** testy 21 modułów korekt (≈ 16 h), trwałe identyfikatory osób
   (≈ 3 h), rozstrzygnięcie losu dwóch modułów osieroconych (≈ 1 h).

---

## 12. Gdzie co leży

| dokument | o czym |
|---|---|
| `README.md` | wykaz katalogów, stan liczbowy, opis warstw |
| `dokumentacja/UKLAD.md` | układ projektu, cztery warstwy, standard przedsionka |
| `dokumentacja/ZLECENIA-STAN.md` | wszystkie zlecenia i ich stan, wraz z otwartymi |
| `dokumentacja/WERYFIKACJA-KONCOWA.md` | sprawdzenie spójności, silnika i bramki |
| `dokumentacja/ASYSTENT.md` | kontrakt dla asystenta na platformie |
| `dokumentacja/WYSZUKIWARKA.md` | opis silnika, indeksu i reguł normalizacji |
| `dokumentacja/INSTYTUCJE.md` | warstwa zastana i API 8772 |
| `dokumentacja/rozbudowa/` | sprawozdania z prac nad rozszerzeniem zasobu |
| `kod/aktualizacja/zrodla.tsv` | wykaz 91 źródeł wraz z licencjami |

---

## 13. Wycena i rozmowa sprzedażowa

Dwie niezależne wyceny rzeczoznawcze (17.09.2026), obie liczone od kosztu
odtworzenia, nie od porównania transakcji — bo takich w Polsce nie ma jawnych:

| | pierwsza | druga |
|---|---:|---:|
| koszt odtworzenia | 330 000 zł | ~166 000 zł |
| niska | 150 000 zł | 180 000 zł |
| **realna** | **290 000 zł** | **340 000 zł** |
| wysoka | 520 000 zł | 520 000 zł |
| **wywoławcza** | 420 000 zł | 395 000 zł |

Wszystkie kwoty netto, za zbycie całości wraz z kodem i prawami — **nie** za
przychód z abonamentów.

**Gdzie leży wartość:** nie w adresach, które kupiec pobierze sam, tylko w warstwie
odwoławczej (66 393 kroki z podstawą prawną, niedostępne komercyjnie w Polsce),
we właściwości miejscowej i w silniku z polską fleksją. Gdyby zbywać samą warstwę
kontaktową, realna wycena spada do ~45 000 zł.

Operator oświadczył 18.09.2026, że **nie planuje sprzedaży** — wycena powstała
wyłącznie dla jego wiedzy. Zostawiam ją w dokumencie jako miarę wartości pracy,
nie jako przygotowanie do transakcji.

---

## 14. Stan na dzień przekazania

```
baza          27 460 kart, 142 MB, integralność ok
testy         269 zielonych
ruff          czysto (F, E9, B wedle pyproject.toml)
shellcheck    9 skryptów, bez uwag
bramka        zielona
trafność      MRR 96,6 % · P@5 98,8 % · czystość 100 % · milczenie 100 %
usługi        8773 (4 procesy) i 8772 czynne; podgląd czynny
git           99 rewizji, drzewo czyste
sieroty       zero w trzynastu relacjach
```

Zlecenia Operatora: **53 wykonane**, 2 otwarte z przyczyn zewnętrznych
(niedostępne rejestry, brak klucza GUS), 2 odrzucone świadomie przez Operatora
(wyszukiwanie po nazwisku jako funkcja, podgląd danych historycznych).

---

## 14a. Skąd wziąć zapis dotychczasowej pracy

Sesja, w której powstała całość opisana w tym dokumencie:

```
numer sesji   6a32514d-5c7b-4bf3-9dd5-5a41fb6c7dbd
zapis         /danaco/uzytkownik/danaco-root/.claude/projects/
              -danaco-projekty-danaco-lex-instytucje/
              6a32514d-5c7b-4bf3-9dd5-5a41fb6c7dbd.jsonl   (37 MB)
konto         danaco-root
katalog       /danaco/projekty/danaco-lex-instytucje
```

Zapis jest pełną historią rozmowy i wszystkich wywołań narzędzi — sięgaj do niego
wyłącznie po szczegół, którego nie ma w tym dokumencie ani w historii git
(`git log` liczy 99 rewizji z opisem każdej zmiany i jej powodu). Czytanie go
w całości nie ma sensu: 37 MB przepełni każdy kontekst.

---

## 15. Następny projekt

Operator zapowiedział kolejne zlecenie: **kalkulator odsetkowy, kalkulator
podatkowy i kalkulator opłat sądowych**. Szczegóły ma podać przy otwarciu nowej
sesji. Ten projekt jest domknięty na tyle, żeby przejść do tamtego — otwarte
pozycje z pkt 8 i 11 nie blokują ani serwisu, ani sprzedaży.

---

*Dokument spisany 18.09.2026 na zamknięcie sesji. Liczby pochodzą z bazy
serwowanej i z biegów wykonanych tego dnia, nie z wcześniejszych dokumentów.*
