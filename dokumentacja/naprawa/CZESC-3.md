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

- `pytest -q kod` — **299 zielonych** (pełen zestaw warstwy `kod/`; kopia bazy
  produkcyjnej zdjęta wedle K1 do `produkcja/biezaca/instytucje.db`).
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
6 409, nazwa+obszar 8), 20 123 policzone podmiany pól. Zestaw w
`.dane-robocze/czesc-3/biegi/proba-2026-08-13/`. Bieg z zegara ma odtąd adres
źródła — nie przerwie się na kroku 1.

### 28 — dopasowanie obejmuje karty bez zrodlo_id — wykonane (w 103)
Dopasowanie idzie po NIP/REGON/nazwie, nie po `zrodlo_id`, więc obejmuje karty
dotąd poza zasięgiem biegu; w biegu próbnym dopasowano 18 088 kart.

### 29 — rejestr TERYT — wykonane w części należącej do mnie (rejestr i kontrola)
`kod/zrodla_otwarte/teryt.py`: wczytanie TERC (trzy poziomy nazw) i SIMC z CSV
oraz `sprawdz_karte`/`sprawdz_baze` — kontrola kodu siedziby: istnienie w
rejestrze, zgodność gminy, województwa i powiatu z kartą. Funkcja gotowa do
wpięcia w bramkę (warta należy do części 1 — patrz „Zmiany wymagane u innych”).
**Pobranie pełnych plików GUS wymaga adresu** (zmienne `DANACO_TERYT_TERC_URL`,
`DANACO_TERYT_SIMC_URL` albo złożenie CSV ręcznie) — pełne pliki eteryt.stat.gov.pl
udostępniane są przez formularz ASP.NET, nie stałym adresem; program nie zgaduje,
tylko zgłasza brak (patrz „Kroki wymagające decyzji Operatora”).

### 87 — pola wielokrotne — wykonane
`kod/zrodla_otwarte/pola_wielokrotne.py`: liczba wartości nigdy nie maleje; nowa
wartość zastępuje najbardziej podobną niepotwierdzoną (człon przed @ albo domena/
host), w braku — najdłużej niepotwierdzoną, a gdy nie ma niepotwierdzonej —
dopisywana. Sprawdzone wprost tablicą rozstrzygającą z pkt 87. Reguła wspólna dla
biegu wobec źródła prawdy i dla `odswiez_pola.py` (dotąd dopisywał w nieskończoność).

### 93 — komórki (wydziały) w biegu — wykonane co do reguły; źródło sądów do dostarczenia
`przygotuj_podmiany.podmiany_komorki`: telefon, faks, e-mail, strona, adres i
przewodniczący wydziału; nazwy i numeru wydziału bieg nie rusza (decyzja 19.09).
Wejście wciąga dane wydziałów przez `--komorki-zrodlo`. **Źródłem dla sądów są ich
strony** — potrzebne rozszerzenie `pobierz_prezesow.py` o odczyt danych wydziałów
(dziś czyta strony sądów tylko po osoby kierujące). Patrz „Kroki wymagające decyzji”.

### 94 — wszystkie osoby funkcyjne w biegu — wykonane co do reguły; źródło sądów do dostarczenia
`przygotuj_podmiany.podmiany_osoby`: dopasowanie po funkcji w obrębie instytucji,
podmiana imienia, nazwiska, telefonu i e-maila — dla wszystkich funkcji, nie tylko
kierownictwa. Zakres 27.12 (decyzja): wydziały i osoby funkcyjne SĄDÓW; pozostałe
rodzaje po ustaleniu źródeł. Reader stron sądów dla pełnej obsady — jak w pkt 93.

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
z miejscem wykonywania zawodu; adwokaci grupowani w kancelarie (spółki i zespoły
łączą prawników pod jednym adresem, jednoosobowe kancelarie o nazwie generycznej
w tym samym budynku pozostają osobne). Wytworzono **zestaw dopisania 71 464 kart**
(27 117 adwokackich, 44 347 radcowskich — tylko wykonujący zawód) w
`.dane-robocze/czesc-3/kancelarie/`. **Kart nie dopisano** — dopisanie wyłącznie
ręcznie po zatwierdzeniu. Dane w bazie są z rejestrów otwartych, pobrane
14.09.2026 (świeże). Skala docelowa ok. 99 tys. kart (27 460 + 71 464) — zgodna
z planem; pomiar wydajności silnika i indeksu należy przeprowadzić po próbnym
załadowaniu (silnik i miernik są w części 6) — patrz „Kroki dla scalającego”.

### wytwor → ROBOCZE — wykonane
`bieg_raport.sh` pisze do `$ROBOCZE/raporty` (zmienna `DANACO_INSTYTUCJE_ROBOCZE`,
domyślnie `robocze/`). `raport_zmian.py` bierze ścieżki wyłącznie z argumentów —
nie ma w nim zaszytego `wytwor/`. Pobrania i wytwory biegu idą do `.dane-robocze`.

## Wytworzone zestawy zmian (w `.dane-robocze/czesc-3/`)
- `pobrania/_calosc/kpp/2026-08-13/export_gov.csv` (+ `.sha256`) — oryginał KPP.
- `biegi/proba-2026-08-13/zestaw-zmian-proba20260813.jsonl` — 20 123 podmiany (K4).
- `kancelarie/kancelarie-adwokackie.jsonl`, `kancelarie-radcowskie.jsonl` — 71 464
  wiersze dopisania kart (pkt 38), do ręcznego zatwierdzenia.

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
   `zastosuj_zestaw` przyjmujący format K4 wytwarzany tutaj; potwierdzenie wartości
   per pole (pkt 87/102) niech niesie źródło prawdy — `przygotuj_podmiany` już czyta
   `potwierdzone`.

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

## Kroki wymagające decyzji Operatora
- **Adres pobrania rejestru TERYT (pkt 29).** Pełne pliki GUS nie mają stałego
  adresu (formularz eteryt). Do ustalenia: stały adres/procedura pobrania TERC i
  SIMC albo ręczne złożenie CSV w `dane/…/teryt/<data>/`. Do tego czasu warta
  TERYT nie ma na czym pracować.
- **Reader stron sądów dla wydziałów i pełnej obsady (pkt 93, 94).** Reguła
  podmiany gotowa; brakuje odczytu danych wydziałów i wszystkich osób funkcyjnych
  ze stron sądów (rozszerzenie `pobierz_prezesow.py`). Zakres 27.12 obejmuje sądy —
  do decyzji, czy rozszerzenie wykonać w tej orkiestracji, czy w osobnym zadaniu.
- **Źródła dla pozostałych rodzajów (pkt 93, 94)** — do ustalenia rodzaj po rodzaju.
