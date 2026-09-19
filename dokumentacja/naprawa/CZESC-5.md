---
name: CZESC-5
description: Raport wykonawcy części 5 planu naprawczego — poprawki danych jako zestawy zmian z dowodem
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport części — do weryfikacji
---

# Część 5 — Poprawki danych

Gałąź `naprawa/5-dane`, katalog pracy `.galezie/czesc-5`, założone od rewizji
`a4ba596`. Wszystkie poprawki wytworzone jako **zestawy zmian** w formacie K4
(`kod/poprawki/zestaw.py`), zapisane w `/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5/`
(poza gitem kodu). Zmian bazy produkcyjnej nie wykonano — stosuje je część 4 w
źródle prawdy. Narzędzia w `kod/poprawki/`, testy w `kod/poprawki/testy/`.

Odtworzenie wszystkich zestawów i walidacja wg K4:

```
python3 kod/poprawki/uruchom.py
```

Kontrola: `ruff check kod produkcja` — czysto; `pytest -q kod/poprawki` — 47 zielonych.
Kopia bazy do testów wg K1 w `produkcja/biezaca/instytucje.db` (tylko odczyt źródła).

## Zbiorczo

| pkt | zmian | wykaz | stan |
|---:|---:|---:|---|
| 9 | 28 | 0 | wykonane |
| 10 | 9 | 19 | częściowo |
| 11 | 1 | 144 | wykonane (zakres pozycji) |
| 12 | 2 | 9 | częściowo |
| 13 | 754 | 377 | częściowo |
| 15 | 55 | 0 | wykonane |
| 16 | 237 | 2960 | częściowo |
| 17 | 2 | 0 | wykonane |
| 18 | 378 (+33 dedup) | 255 | częściowo |
| 100 | 6182 | 4938 | częściowo |
| 101 | 6438 | 1280 | częściowo |

„Wykaz" to pozycje do ręcznej weryfikacji — czego nie dało się ustalić ze źródła
publicznego bez zgadywania, z opisem czego szukano (reguła Operatora: naprawiać,
nie usuwać; nie zgadywać).

## Pozycje

### pkt 9 — NIP i REGON urzędów gmin — WYKONANE
- **Dowód:** rewizja `58f09ee`; `pytest kod/poprawki/testy/test_gminy.py`;
  `zestaw-p9.jsonl` (28 zmian, 14 z 27 kart).
- Warstwa zastana rozdawała jeden NIP/REGON urzędu wszystkim gminom imienniczkom.
  Reguła Operatora: karta „Urząd Gminy X" niesie NIP i REGON URZĘDU. Źródło:
  Katalog Podmiotów Publicznych (dane.gov.pl, CC0), rozróżnia urzędy po powiecie —
  dowód to KPPID, nazwa i powiat. Zgodne z ustaleniami załącznika 1 (BIP-y). Dwie
  karty o innej nazwie siedziby (Wierzbica-Osiedle, Czarna Górna) dodatkowo
  potwierdzone z BIP; przy nich KPP skorygowało niepewne wartości załącznika
  („bez oznaczenia"). Każda wartość docelowa przechodzi cyfrę kontrolną.
- 13 kart było już zgodnych z KPP — bez zmiany. Wykaz pusty.

### pkt 10 — wiązanie gmin o tej samej nazwie — CZĘŚCIOWO
- **Dowód:** rewizja `b24a829`; `test_wiazanie_dublety.py`; `zestaw-p10.jsonl`
  (9), `wykaz-p10.jsonl` (19).
- **Wykonane:** 9 kart z TERYT-em siedziby z innego województwa poprawione (kod
  zgodny z województwem i powiatem karty). 6 ustalono z kart tej samej gminy w
  bazie, 3 ze źródeł publicznych (ZPP, GUS, geoportal): Wierzbica chełmski
  0603122, Ostrówek lubartowski 0608112, Sławno wiejska 3213062.
- **Dołożenie TERYT do klucza nazwy** — zrealizowane w pkt 18 (`gen_dublety.py`).
- **Niewykonane (wykaz/inne):** „nadać karty 11 urzędom bez karty" — w bazie 19
  urzędów bez karty (część to duplikaty). Utworzenie kart to budowa źródła prawdy
  (część 4) — wykaz `wykaz-p10.jsonl`. „Przepięcie kart na właściwe wiersze"
  wynika z warstwy zastanej i należy do budowy źródła prawdy (część 4).

### pkt 11 — adres e-Doręczeń oddziału WIORiN w Prudniku — WYKONANE
- **Dowód:** rewizja `f1a7f1a`; `test_edoreczenia.py`; `zestaw-p11.jsonl` (1),
  `wykaz-p11.jsonl` (144).
- Karta 15122 niosła skrzynkę WIORiN w Poznaniu; poprawny adres to skrzynka WIORiN
  w Opolu `AE:PL-58397-32628-UGVGT-25` (strona inspektoratu gov.pl/web/wiorin-opole;
  oddziały korzystają ze skrzynki inspektoratu wojewódzkiego).
- **Kontrola zgodności skrzynki** (`kontrola_skrzynki.py`) dołożona i przetestowana;
  wykryła 145 różnic oddział↔macierz. Poza WIORiN część instytucji (ZUS, NBP,
  GDDKiA) nadaje oddziałom własne skrzynki — 144 pozostałe różnice w wykazie do
  weryfikacji, nie zmieniane (nie zgadujemy).

### pkt 12 — TERYT obszarów właściwości sądów — CZĘŚCIOWO
- **Dowód:** rewizja `82c4463`/`b9e2137`; `test_sady_teryt.py`; `zestaw-p12.jsonl`
  (2), `wykaz-p12.jsonl` (9).
- Kolizja nazw przy ładowaniu: 7 kodów TERYT przypisanych sądom z kilku
  województw. **Rozstrzygnięte ze źródła:** kod 1465108 (Śródmieście Warszawy)
  błędnie przy sądach rejonowych Kraków-Śródmieścia i Łódź-Śródmieścia —
  poprawione na delegatury 1261059 i 1061059 (rejestr TERC, wykaz.rky.pl/GUS).
- **Do weryfikacji (wykaz):** pozostałe 6 kodów — dzielnice Gdańska (Chełm,
  Siedlce, Rudniki, Brzeźno) i miejscowości o powtarzalnych nazwach (Nowe, Nowe
  Miasto). Poprawny kod SIMC ich własnego obszaru wymaga rejestru SIMC (pkt 29,
  część 3) i rozporządzenia o obszarach właściwości sądów — nie zgadujemy.

### pkt 13 (treść) — pole zakres właściwości — CZĘŚCIOWO
- **Dowód:** rewizja `e694bdc`; `test_zakres.py`; `zestaw-p13.jsonl` (754),
  `wykaz-p13.jsonl` (377).
- **Wykonane:** 377 wierszy „zakres spraw" miało doklejoną na końcu tablicę JSON
  kategorii. Tablica przeniesiona do pola ustrukturyzowanego `zakres_kategorie`,
  pole tekstowe `zakres` oczyszczone (operacja maszynowa, dowód to treść pola).
- **Do weryfikacji (wykaz):** wszystkie 377 zdań zaczyna się od „oraz…" (urwane,
  brak zdania głównego). Pełne brzmienie z rozporządzenia Ministra Sprawiedliwości
  — nie zgadujemy. „Uzupełnić zakres dla 2 608 sądów rejonowych z pustym polem":
  w bieżącej bazie żaden sąd rejonowy nie ma pustej właściwości (0) — stan planu
  był wcześniejszy; nie ma czego uzupełniać.

### pkt 15 (treść) — brakujące tryby terminy_zaskarzenia — WYKONANE
- **Dowód:** rewizja `58f3603`; `test_terminy.py` (test potwierdza, że tryby
  dokładnie pokrywają lukę wobec `sciezki_odwolawcze`); `zestaw-p15.jsonl` (55 =
  11 trybów × 5 pól).
- 11 trybów używanych w ścieżkach odwoławczych nie miało terminu — usługa nie
  wydałaby terminu, asystent nie odpowiedziałby o termin. Dopisane z terminem,
  podstawą prawną i cytatem przepisu (ISAP): apelacja, odwołanie do sądu
  ubezpieczeń, odwołanie w Ordynacji, odwołanie do zespołu wojewódzkiego, skarga
  do sądu penitencjarnego, skarga na komornika, żądanie skierowania wniosku o
  ukaranie, zażalenie do sądu, zażalenie notariusz, zażalenie do prokuratora
  nadrzędnego, zażalenie do sądu okręgowego.

### pkt 16 — rozjazdy telefonów i e-maili między warstwami — CZĘŚCIOWO
- **Dowód:** rewizja `dd78eb1`; `test_rozjazdy.py` (niezmienność: zmiana nie
  zmniejsza liczby numerów); `zestaw-p16.jsonl` (237), `wykaz-p16.jsonl` (2960).
- **Telefon:** różnice wartości między kartą a warstwą zastaną rozstrzygane z KPP
  (dane.gov.pl, po NIP/REGON). Poprawiono 237 przypadków, gdzie karta i KPP to
  pojedynczy, różny numer. Numery wielokrotne nie są podmieniane (zakaz
  zmniejszania liczby wartości, pkt 87) — do wykazu z numerem KPP jako tropem.
- **E-mail:** KPP nie zawiera adresu e-mail, więc każdą różnicę (464 dla warstwy
  urzedy, 267 dla jednostki) rozstrzyga strona instytucji — do wykazu z adresem
  www z KPP jako tropem. Nie zgadujemy.

### pkt 17 — dwa błędne REGON-y — WYKONANE
- **Dowód:** rewizja `77311bc`; `test_regon.py`; `zestaw-p17.jsonl` (2).
- SR w Kole `000323950`, PSSE w Zgierzu `471570296` — z BIP instytucji, każdy po
  cyfrze kontrolnej; zastane wartości cyfry kontrolnej nie przechodziły. Karta
  14334 („…w Zgierzu II") to duplikat karty 14333 — odnotowane dla pkt 18.
  Ustawianie `stan_na` razem z `user_version` należy do części 2 (patrz niżej).

### pkt 18 (duplikaty) — WYKONANE/CZĘŚCIOWO
- **Dowód:** rewizja `b24a829`; `test_wiazanie_dublety.py`; `zestaw-p18.jsonl`
  (378), `dedup-p18.jsonl` (33 grupy), `wykaz-p18.jsonl` (255).
- **Wykonane:** identyczne co do treści wiersze do scalenia — powiazania (31),
  rachunki (2) — w `dedup-p18.jsonl` (treść zachowana). `urzedy.klucz`: 82 puste
  uzupełnione wg konwencji `rodzaj|nazwa|miejscowość`; klucze zdublowane urzędów
  różnych (różny TERYT) rozróżnione dołożeniem TERYT.
- **Do weryfikacji (wykaz):** prawdziwe duplikaty urzędów (ten sam klucz i TERYT)
  do scalenia; kolizje klucza naturalnego w komórkach (136) i właściwości (80) —
  różna treść przy tym samym kluczu, wymagają decyzji przed założeniem UNIQUE
  (część 4). Komórki i właściwość nie mają wierszy identycznych co do treści —
  nie ma czego scalać bez utraty treści.

### pkt 100 — uzupełnienie danych TERYT — CZĘŚCIOWO
- **Dowód:** rewizja `29eef58`; `test_teryt.py`; `zestaw-p100.jsonl` (6182),
  `wykaz-p100.jsonl` (4938).
- **Wykonane (kierunek kod→nazwa, 1:1):** 6182 uzupełnień nazw województwa,
  powiatu i gminy z jednoznacznego identyfikatora TERC w bazie (kod wyznacza
  nazwy jednoznacznie). Do potwierdzenia rejestrem TERC (pkt 29, część 3).
- **Do weryfikacji (kierunek nazwa→kod):** 4938 kart bez kodu (miejscowość i
  powiat) oraz z kodem wieloznacznym — wyznaczenie kodu z nazwy jest
  wieloznaczne (źródło błędów pkt 12), więc do rejestru SIMC, bez zgadywania.

### pkt 101 (telefony) — ujednolicenie zapisu — CZĘŚCIOWO
- **Dowód:** rewizja `04b26fe`; `test_telefon.py`; `zestaw-p101.jsonl` (6438),
  `wykaz-p101.jsonl` (1280).
- **Wykonane:** ujednolicenie separatora na `; `, postać kanoniczna `+48`, dopiski
  wewnętrzne („wew. NN") wyjęte do osobnego pola. Dotyczy karty i komórek,
  telefonu i faksu.
- **Do weryfikacji:** 1280 pól z numerem niekanonicznym (zła liczba cyfr, treść
  nieczytelna, numery skrócone typu 19524) — do ustalenia ze strony instytucji,
  nie kasujemy ani nie zgadujemy.

## Zmiany wymagane u innych

Wprowadza je agent scalający (K3), bo dotyczą cudzych plików:

1. **Część 4 — schemat źródła prawdy (`produkcja/usluga/schemat.sql`, `kod/zrodlo/`):**
   - dodać pole ustrukturyzowane `zakres_kategorie` w warstwie właściwości (pkt 13);
   - dodać pola `telefon_dopisek` / `faks_dopisek` na dopiski wewnętrzne wyjęte z
     numeru (pkt 101);
   - przy budowie źródła prawdy zastosować `dedup-p18.jsonl` (scalenie identycznych
     wierszy) i rozstrzygnąć kolizje klucza naturalnego z `wykaz-p18.jsonl` przed
     założeniem `UNIQUE` (pkt 18);
   - utworzyć karty dla urzędów bez karty przy budowie (pkt 10, `wykaz-p10.jsonl`),
     pomijając prawdziwe duplikaty;
   - zastosować zestawy zmian części 5 wobec źródła prawdy (`zastosuj_zestaw`).
2. **Część 1 — bramka (`kod/aktualizacja/bramka_bazy.py`):** wpiąć jako wartę
   kontrolę zgodności skrzynki e-Doręczeń oddziału z macierzą
   (`kod/poprawki/kontrola_skrzynki.py`, pkt 11) oraz cyfrę kontrolną NIP/REGON
   (`kod/poprawki/walidatory.py`, pkt 9, 17).
3. **Część 2 — wydania (`kod/aktualizacja/wejscie_na_produkcje.py`):** ustawianie
   `stan_na` razem z `user_version` przy wydaniu (pkt 17, część planu 2).
4. **Część 3 — źródła i rejestry:** rejestr TERC/SIMC (pkt 29) jest warunkiem
   domknięcia pkt 100 (kierunek nazwa→kod), pkt 12 (6 kodów SIMC) i pkt 13
   (brzmienie z rozporządzenia). Bez rejestru te pozycje pozostają w wykazie.

## Kroki dla agenta scalającego

1. Odtworzyć zestawy: `python3 kod/poprawki/uruchom.py` (waliduje wg K4).
2. Wcielić pliki `kod/poprawki/*` do gałęzi scalonej (własność części 5, K3).
3. Zestawy zmian i wykazy z `.dane-robocze/czesc-5/` przekazać części 4 do
   zastosowania w źródle prawdy; wykazy odłożyć do weryfikacji w przedsionku.
4. Zrealizować „Zmiany wymagane u innych" u właściwych części.

## Kroki wymagające decyzji Operatora

- **Wykazy do weryfikacji pozycja po pozycji** (przedsionek): telefony i e-maile
  bez rozstrzygnięcia (pkt 16), numery niekanoniczne (pkt 101), karty bez kodu
  TERYT (pkt 100), kolizje klucza naturalnego (pkt 18), urwane zdania właściwości
  (pkt 13), pozostałe kolizje TERYT sądów (pkt 12).
- **Sprowadzenie rejestru TERC/SIMC** (pkt 29) — warunek domknięcia pkt 100, 12, 13.
  Pobranie z GUS wymaga formularza sesyjnego; automatyka zależna nie pobrała go
  bezpośrednio — do ustalenia sposobu pobrania.
