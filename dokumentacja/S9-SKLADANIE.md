---
name: S9-SKLADANIE
description: Zadanie agenta składającego — scalenie poprawek ośmiu sekcji w jedną bazę instytucji i zbudowanie repozytorium do ręcznego klikania z wyszukiwaniem
product: Danaco — baza instytucji (osobna od LEX)
version: 1.0.0
date: 15.09.2026
mark: zadanie S9 — rusza dopiero, gdy wszystkie osiem sekcji zamknie pracę
---

# S9 — złożenie bazy i repozytorium

Wchodzisz **po** S1–S8. Twoim wejściem jest wykaz z 14.09 plus osiem katalogów poprawek.
Wyjściem — jedna baza i repozytorium, które człowiek otwiera i klika.

## 1. Scalenie

Wejście: `wykazy-20260914/*.tsv` + `weryfikacja-20260915/S1..S8/{poprawki,uzupelnienia,nowe,osoby,watpliwe}.jsonl`.

Reguły nanoszenia:
- **Poprawka bez `zrodlo` nie wchodzi.** Odrzucone wiersze lądują w `odrzucone.jsonl` z powodem.
- Dwie sekcje poprawiają to samo pole tego samego rekordu sprzecznie → wygrywa `pewnosc: wysoka`
  nad `srednia`; przy równej pewności rekord idzie do `sporne.jsonl` i **zostaje wartość pierwotna**.
- `nowe.jsonl`: przed dopisaniem sprawdź, czy instytucji naprawdę nie ma — po `regon`, po `nip`,
  po (`nazwa` + `teryt_siedziby`), po domenie `www`. Duplikat → `sporne.jsonl`.
- Każdy rekord dostaje `stan_danych` i `zrodla_uzupelniajace` — ślad, skąd wartość pochodzi.
  Historia zmian idzie do `zmiany-20260915.tsv` w postaci zgodnej z istniejącym `zmiany.tsv`.
- Numeracja `id` z wykazu 14.09 **zostaje nietknięta**; nowe instytucje dostają `id` od 200000 w górę.

Wyjście scalenia — `baza-instytucji-20260915/`:
`jednostki.tsv`, `urzedy.tsv`, `osoby_funkcyjne.tsv`, `wydzialy.tsv`, `izby_komornicze.tsv`,
`komornicy_dodatkowe.tsv`, `wlasciwosc_miejscowa.tsv`, `urzedy_rachunki.tsv`, `zakres_spraw_jednostki.tsv`,
`adwokaci.jsonl`, `radcowie_prawni.jsonl`, `notariusze.jsonl`,
`zmiany-20260915.tsv`, `sporne.jsonl`, `odrzucone.jsonl`, `METRYKA.json`, `RAPORT-ZLOZENIA.md`.

Baza zostaje **osobna od LEX** — nie ładujesz jej do PostgreSQL LEX-a, nie ruszasz `baza/`, `bazy/`, `uslugi/`.

## 2. Repozytorium do ręcznego klikania

Katalog `repozytorium/`. Ma działać **z pliku, bez serwera** — otwierasz `index.html` i klikasz.
Generator: `zbuduj_repozytorium.py` (jest już napisany i działa na wykazie 14.09 — uruchom go na
bazie po scaleniu; popraw, jeśli scalenie zmieniło strukturę).

Trzy drzewa wejścia do tego samego materiału:
1. **Terytorialne** — województwo → powiat → gmina/miejscowość → instytucje.
2. **Rzeczowe** — kategoria → rodzaj → instytucje (kategorie w `KATEGORIE` generatora).
3. **Zawodowe** — zawód → izba → miejscowość → osoby (adwokaci, radcowie, notariusze, komornicy).

Każdy węzeł drzewa jest zakładką rozwijalną; liść prowadzi do strony szczegółów instytucji
(`i/<klucz>.html`) z pełnym adresem, telefonami, e-mailem, ePUAP, ADE, NIP, REGON, kierownictwem,
jednostką nadrzędną, jednostkami podległymi i odnośnikiem do źródła każdej wartości.

Wyszukiwarka działa po **nazwie, miejscowości, ulicy, rodzaju i nazwisku osoby funkcyjnej**,
bez sieci, na indeksie zbudowanym do plików JSON obok stron.

## 3. Kontrola przed oddaniem

- Każdy `jednostka_nadrzedna_id` wskazuje istniejący rekord (0 wiszących).
- Każda gmina z TERC ma urząd; każdy urząd ma gminę z TERC.
- 0 rekordów bez `nazwa`, `miejscowosc`, `wojewodztwo`.
- 0 zerwanych odnośników w `repozytorium/` (sprawdź programowo, nie na oko).
- `METRYKA.json` zgadza się z liczbą plików i wierszy — wyliczona, nie przepisana.

## 3a. Gotowe polecenia

Wszystkie trzy narzędzia są napisane, uruchomione na wykazie 14.09 i sprawdzone
(22 262 instytucje, 22 294 strony, **0 zerwanych odnośników, 0 sierot, 0 pustych stron**).
Katalog roboczy: `zrodla/90-poza-baza/instytucje`.

```
python3 weryfikacja-20260915/scal_sekcje.py \
    --wykazy wykazy-20260914 --sekcje weryfikacja-20260915 --wyjscie baza-instytucji-20260915

python3 weryfikacja-20260915/zbuduj_repozytorium.py \
    --wykazy baza-instytucji-20260915 --zawody wykazy-20260914-uzupelnienia --wyjscie repozytorium

python3 weryfikacja-20260915/sprawdz_repozytorium.py --repo repozytorium

python3 weryfikacja-20260915/zbuduj_sqlite.py \
    --baza baza-instytucji-20260915 --zawody wykazy-20260914-uzupelnienia \
    --plik baza-instytucji-20260915/instytucje-20260915.db
```

Czwarte polecenie daje bazę do odpytywania obok repozytorium do klikania — 18 tabel, widok
`instytucje` scalający jednostki z urzędami oraz indeks pełnotekstowy `szukaj`. Tekst w indeksie
jest **znormalizowany bez znaków diakrytycznych**, bo wbudowany `remove_diacritics` SQLite-a nie
zna „ł" i bez tego „lodz" nie znajdowało Łodzi; do wyświetlenia służą kolumny `nazwa_oryginal`
i `miejscowosc_oryginal`. Przykład: `SELECT rodzaj, nazwa_oryginal FROM szukaj WHERE szukaj
MATCH 'kozlowo'`.

Trzecie polecenie kończy się kodem 0 tylko wtedy, gdy nie ma zerwanych odnośników, sierot
i pustych stron. **Kod różny od zera znaczy, że repozytorium nie jest gotowe do oddania.**

Co repozytorium już pokazuje poza danymi teleadresowymi: właściwość miejscową z rozporządzeń
(3 347 obszarów, rozróżnianych po TERYT, więc Bolesławiec dolnośląski i łódzki to osobne wpisy),
zakres spraw sądów, rewir i rachunek kancelarii komorniczej, rachunki bankowe urzędów w postaci
do przelewu, wydziały sądów, jednostki podległe, kierownictwo, oraz odnośnik z listy adwokatów
i radców wprost na kartę ich izby (24 izby adwokackie, 19 OIRP, 5 izb notarialnych).

## 3b. Narzędzia do repozytorium kodu

Cały katalog `zrodla/` jest wyłączony z gita (`.gitignore:2`), bo trzyma dane. Skrypty tam nie
należą: po złożeniu przenieś czwórkę narzędzi (`scal_sekcje.py`, `zbuduj_repozytorium.py`,
`sprawdz_repozytorium.py`, `zbuduj_sqlite.py`) razem z `UMOWA.md` i tym dokumentem do
`katalogowanie/instytucje/`, który jest wersjonowany. W `zrodla/` zostają wyłącznie dane:
wykazy, poprawki sekcji, złożona baza i repozytorium.

Przenieś, nie kopiuj — dwie kopie tego samego skryptu rozjadą się przy pierwszej poprawce.

## 4. Raport

`RAPORT-ZLOZENIA.md`: co wniosła każda sekcja (poprawki / uzupełnienia / nowe / osoby), ile wierszy
odrzucono i dlaczego, ile spornych, jakie rodzaje instytucji zostały niekompletne, co wymaga decyzji
Operatora. Bez lukrowania — liczba niesprawdzalnych ma być widoczna.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
