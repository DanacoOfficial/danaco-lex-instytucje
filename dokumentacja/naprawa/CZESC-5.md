---
name: CZESC-5
description: Raport wykonawcy części 5 planu naprawczego — poprawki danych jako zestawy zmian z dowodem
product: Danaco LEX — instytucje
version: 3.0.0
date: 19.09.2026
mark: raport części — runda poprawek 3, do weryfikacji
---

# Część 5 — Poprawki danych

Gałąź `naprawa/5-dane`, katalog pracy `.galezie/czesc-5`, założone od rewizji
`a4ba596`. Wszystkie poprawki wytworzone jako **zestawy zmian** w formacie K4,
zapisane w `/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5/`
(poza gitem kodu). Bazy produkcyjnej nie zmieniano — zestawy stosuje część 4 w
źródle prawdy. Narzędzia w `kod/poprawki/`, ustalone wartości w
`.dane-robocze/czesc-5/wejscie/`, rejestry urzędowe w
`.dane-robocze/czesc-5/rejestry/`.

Odtworzenie wszystkich zestawów i walidacja (K4 + bramka kolizji między zestawami):

```
python3 kod/poprawki/uruchom.py
```

Kontrola: `ruff check kod produkcja` — czysto; `pytest -q kod/poprawki` — zielone;
pełny `pytest -q` — 325 zielone. Kopia bazy do testów wg K1 w
`produkcja/biezaca/instytucje.db` (odczyt źródła w trybie ro).

## Zbiorczo (stan po rundzie 3)

| pkt | zmian | wykaz | stan | uwaga |
|---:|---:|---:|---|---|
| 9 | 56 | 0 | wykonane | karta + warstwa zastana (urzedy) |
| 10 | 56 | 0 | wykonane | przepięcie 22 kart, dowód z TERC |
| 11 | 6 | 144 | wykonane | obie warstwy: skrzynka, www, e-mail |
| 12 | 13 | 6 | wykonane (SR nazwane) | 9 obszarów + 2 Śródmieścia + 2 warstwa zastana |
| 13 | 754 | 1 | wykonane | 377 zdań uzupełnionych z t.j. Dz.U. 2026 poz. 492; 2608 pustych opisane |
| 15 | 55 | 0 | wykonane | adres aktu + dosłowny cytat |
| 16 | 246 | 3729 | częściowo | telefon+SN+e-mail (3 US); właściwość i reszta → wykaz |
| 17 | 1 | 1 | częściowo | 8949 poprawione; 14334 (REGON nieustalony) w wykazie |
| 18 | 417 (+37 dedup) | 46 | wykonane | rozróżnienie, nie scalanie |
| 100 | 9290 | 2127 | częściowo | oba kierunki z TERC/SIMC |
| 101 | 6268 | 1293 | częściowo | dopiski bez utraty treści; osoby.telefon |

„Wykaz” to pozycje do ręcznej weryfikacji — czego nie dało się ustalić ze źródła
publicznego bez zgadywania, z opisem **czego szukano**.

## Pozycje

### pkt 9 — NIP i REGON urzędów gmin — WYKONANE
Lista 27 kart w `wejscie/pkt9-karty.jsonl`. Dla każdej dopasowanie w Katalogu
Podmiotów Publicznych (dane.gov.pl) po powiecie; karta „Urząd Gminy X” niesie NIP
i REGON URZĘDU (reguła Operatora). **Warstwa zastana:** gdy karta wskazuje wiersz
`urzedy` swojego powiatu z cudzym NIP/REGON/kpp_id (rozdanym imienniczce),
poprawiany jest też wiersz `urzedy` (zarzut 7). 56 zmian: karty i wiersze urzedy.
Każda wartość docelowa przechodzi cyfrę kontrolną. Dowód: KPPID, nazwa, powiat.

### pkt 10 — wiązanie i przepięcie gmin — WYKONANE
Pary w `wejscie/pkt10-pary.jsonl` (11 par = 22 karty). Każda karta przepięta na
wiersz `urzedy` swojego powiatu (`tabela_zastana`, `id_zastany`) i dostaje właściwy
`teryt_siedziby`; 11 urzędów bez karty (np. urzedy/100981 Wierzbica chełmski)
dostaje kartę przez przepięcie. Dowód każdego kodu — wiersz rejestru TERC (GUS,
`rejestry/TERC_Urzedowy_2026-09-19.csv`) oraz wiersz `urzedy`. 56 zmian. Dodatkowo
poprawka warstwy zastanej urzedy/103364 (Sławno gmina wiejska, kod gminy wiejskiej).

### pkt 11 — WIORiN Prudnik — WYKONANE
Obie warstwy (karta 15122 i urzedy/107442): skrzynka e-Doręczeń
`AE:PL-58397-32628-UGVGT-25`, www `gov.pl/web/wiorin-opole/oddzialy-kontakt`,
e-mail `o-prudnik@opole.piorin.gov.pl` — wszystko ze strony inspektoratu
(sprawdzone 19.09.2026). Kontrola zgodności skrzynki dołożona; 144 pozostałe
różnice oddział↔macierz w wykazie (ZUS/NBP/GDDKiA nadają oddziałom własne skrzynki).

### pkt 12 — TERYT obszarów właściwości sądów — WYKONANE (sądy nazwane)
Rozstrzygnięcia w `wejscie/pkt12-sady.jsonl`, dowód — wiersz TERC/SIMC. 13 zmian:
9 obszarów sądów rejonowych (Nowe Miasto nad Pilicą 1406083, Nowe Miasto 1420083,
Nowe Miasto nad Wartą 3025032, Nowe Miasto Lubawskie 2812011, Poznań-Nowe Miasto
3064049, dzielnice Gdańska Chełm/Siedlce/Rudniki/Brzeźno → Gdańsk 2261011),
Kraków-Śródmieście 1261059 i Łódź-Śródmieście 1061059, oraz **warstwa zastana**
(`wlasciwosc_miejscowa` jednostek 2618 i 2689). Klucz zmiany jednoznaczny (JSON).
6 wierszy na wyższych instancjach (SO/SA) w wykazie — obszar per sąd z rozporządzenia.

### pkt 13 — pole zakres właściwości — WYKONANE
Tablica JSON przeniesiona do `zakres_kategorie`, `zakres` uzupełniony (754 zmiany).
**Klucz jednoznaczny** {instytucja_id, rodzaj_obszaru, obszar} (zarzut 2).
- **2608 pustych `zakres` sądów rejonowych:** to wiersze **terytorialne**
  (2155 gmin, 407 miejscowości, 46 dzielnic). Puste `zakres` jest tu poprawne —
  zakres przedmiotowy niesie osobny wiersz `zakres spraw`, obecny dla wszystkich
  319 sądów rejonowych. Nie uzupełniamy (podmiana na treść byłaby błędna). Opis
  w wykazie z rozbiciem — nie twierdzimy „0 pustych”.
- **377 urwanych zdań** (zaczynały się od „oraz…”): uzupełnione pełnym brzmieniem
  z jednolitego tekstu rozporządzenia (t.j. Dz.U. 2026 poz. 492, ELI DU/2026/492).
  Brzmienia wydobyte z tekstu aktu do `wejscie/pkt13-zakres.jsonl` (id, obszar, `po`,
  URL, cytat) — nie zgadywane. Po zmianie żadne pole `zakres` nie zaczyna się od
  „oraz” (`grep -c '^oraz'` → 0). Szczegóły w sekcji „Poprawki zakresowe — runda 2”.

### pkt 15 — brakujące tryby terminy_zaskarzenia — WYKONANE
11 trybów w `wejscie/pkt15-terminy.jsonl`, każdy z **adresem aktu (Dz.U. t.j.) i
dosłownym cytatem** przepisu (teksty jednolite przez API eLI Sejmu). Poprawione
błędy (zarzut 9):
- `skarga_do_sadu_penitencjarnego`: art. **7 § 3** k.k.w. (Dz.U. 2024 poz. 706), nie § 2;
- `zazalenie_notariusz`: art. **83 § 1** Prawa o notariacie (Dz.U. 2024 poz. 1001),
  termin tygodnia od doręczenia uzasadnienia odmowy — bez odwołania do art. 394 k.p.c.;
- `zadanie_skierowania_wniosku_o_ukaranie`: dla odmowy przyjęcia mandatu **nie ma
  terminu 7 dni** (art. 97 § 2 i art. 99 k.p.w., Dz.U. 2024 poz. 977); termin
  wpisany jako „nie dotyczy”, uwaga wyjaśnia art. 98 § 3 (mandat kredytowany).

### pkt 16 — rozjazdy między warstwami — CZĘŚCIOWO
- **Telefon:** 239 zmian — różnica wartości karta↔zastana rozstrzygnięta z KPP
  (pojedynczy numer). Numery wielokrotne → wykaz (nie zmniejszamy liczby wartości).
- **Osoby kierujące:** przykład z planu **rozstrzygnięty** — Pierwszym Prezesem SN
  jest **Zbigniew Kapiński** (powołany 27.05.2026, sn.pl/prezydent.pl); poprawione
  obie warstwy: `osoby` 10044 (karta 5415, była nieaktualna J. Misztal-Konecka) i
  zniekształcony rekord `osoby_funkcyjne` 3972 (imię „Najwyższego”). Pozostałe
  różnice nazwisk tej samej funkcji → wykaz (10) z opisem, co sprawdzono.
- **E-mail:** adres ustalany ze strony kontaktowej instytucji
  (`wejscie/pkt16-email.jsonl`: kid, adres, URL, cytat) — zmiana warstwy różniącej
  się, z URL i cytatem (urzędy skarbowe/celne 8439, 8513, 2169). Rozjazdy bez
  ustalonego adresu (728: komornicy, urzędy gmin, PUP, PCPR…) → wykaz ze wskazaniem
  strony kontaktowej; pełne pobranie wymaga osobnego biegu (runda 2).
- **Rachunki:** sprawdzone — 0 rozjazdów. **Właściwość:** porównanie zbiorów TERYT
  `wlasciwosc` ↔ `wlasciwosc_miejscowa`/`urzedy_wlasciwosc_miejscowa` (różnica →
  wykaz z wypisem kodów: 35 jednostek + 11 urzędów); kod obszaru prostuje pkt 12.
- W 6 polach karty.telefon (1148,1151,1156,1159,1161,2091) **nie ma już kolizji**
  z pkt 101: numery są już kanoniczne, więc pkt 101 ich nie zmienia; bramka w
  `uruchom.py` odrzuca kolizje między zestawami.

### pkt 17 — błędne REGON-y — CZĘŚCIOWO
`wejscie/pkt17-regon.jsonl`. Karta 8949 (SR w Kole) → **31161505700046** ze strony
`kolo.sr.gov.pl` („REGON 311615057-00046”), cyfra kontrolna poprawna. Karta 14334
(PSSE Zgierz II) → **wykaz**: w KPP (KPPP093359) pole REGON uszkodzone eksportem do
notacji naukowej („4,7157E+13”); numeru jednostki lokalnej nie przypisujemy z
macierzy (zakaz zgadywania) — do ustalenia z rejestru REGON GUS.

### pkt 18 — duplikaty i klucze — WYKONANE
Zasada: różne instytucje **rozróżniamy, nie scalamy**. `zestaw-p18.jsonl` (417):
puste klucze uzupełnione; klucze zdublowane rozróżnione rozróżnikiem w kolejności
kpp_id → TERYT → NIP (303 po kpp_id — to były grupy błędnie zalecane wcześniej do
scalenia; 32 po TERYT). `dedup-p18.jsonl` (37) — wyłącznie **warianty jednej
pozycji bez utraty treści**: identyczne wiersze powiazania/rachunki, warianty
zapisu komórek (np. instytucja 2398 „Budżetowo - Administracyjny” /
„Budżetowo-Administracyjny”), warianty obszaru właściwości (np. instytucja 2453
„Toruń” / „Toruń obejmującej obszar”), duplikaty urzędów o wspólnym kpp_id.
46 pozycji w wykazie — kolizje bez jednoznacznego rozróżnika (decyzja człowieka).

### pkt 100 — uzupełnienie TERYT — CZĘŚCIOWO
Źródło: rejestry TERC i SIMC (GUS) w `rejestry/` (moduł `rejestry.py`), pobrane
procedurą z pamięci projektu. 9290 zmian:
- **kod→nazwa** (6567): nazwy powiatu (3283) i gminy (3284) z rejestru TERC dla
  kart z 7-cyfrowym kodem; dowód — kod i nazwa z rejestru (nie z bazy — zarzut 8);
- **nazwa→kod** (2723): kod gminy siedziby z rejestru SIMC dla kart z miejscowością
  i powiatem, dopasowanie jednoznaczne; dowód — wiersz SIMC.
Wieloznaczne (2127) → wykaz z kandydatami (rozstrzyga kod pocztowy/współrzędne).

### pkt 101 — ujednolicenie telefonów — CZĘŚCIOWO
Objęte pola: karty (telefon, faks), komórki (telefon, faks), **osoby (telefon)**.
6268 zmian: separator `; `, postać kanoniczna `+48 …`; **dopiski słowne
przeniesione do `<pole>_dopisek` bez utraty treści** (telefon_dopisek 516,
faks_dopisek 182) — kontrola liter pilnuje, że nic z pola źródłowego nie ginie
(zarzut 3, test w `test_telefon.py`). Dodane strefy 26 i 47 (numery Policji nie są
mylone z komórkowymi); numery już kanoniczne nie są przeliczane. 1293 pól z
numerem niekanonicznym → wykaz (nie kasujemy, nie zgadujemy).

## Poprawki — runda 2 (odpowiedź na zarzuty weryfikatora)

Dla każdego zarzutu: co zmieniono i dowód.

1. **Pkt 17 (8949/14334).** `wejscie/pkt17-regon.jsonl`; `zestaw-p17` → 8949 =
   `31161505700046` (dowód `curl -s https://kolo.sr.gov.pl/ | grep -o 'REGON [0-9-]*'`
   → `REGON 311615057-00046`); 14334 w `wykaz-p17` bez numeru macierzy. Test
   `test_regon.py`. Rewizja `0d6d128`.
2. **Pkt 13 (2608 i 377, klucz).** Zapytanie potwierdza 2608 (wszystkie wiersze
   terytorialne) — opisane w `wykaz-p13` z rozbiciem, bez twierdzenia „0”. 377 zdań
   w `wykaz-p13` z adresem rozporządzenia Dz.U. 2018 poz. 2548. Klucz zmiany to
   JSON {instytucja_id, rodzaj_obszaru, obszar}. Test `test_zakres.py`. Rewizja `5d76ed5`.
3. **Pkt 101 (dopiski, osoby, jq 5022).** `telefon.py` przenosi dopiski słowne do
   `*_dopisek` (5022: „(komornik)”/„(sekretariat)” w telefon_dopisek); kontrola
   liter; objęte `osoby.telefon`. Test `test_dopisek_slowny_nie_ginie`. Rewizja `0d6d128`.
4. **Pkt 16/101 (6 pól, kolizje).** Numery 1148/1151/1156/1159/1161/2091 są już
   kanoniczne → pkt 101 ich nie zmienia; `uruchom.py` ma bramkę kolizji między
   zestawami (test `test_walidator_wykrywa_kolizje_miedzy_zestawami`). Walidacja:
   „bez kolizji między zestawami”. Rewizja `0d6d128`.
5. **Pkt 16 (osoby, właściwość, rachunki, SN).** Zweryfikowany Pierwszy Prezes SN
   (Kapiński) w obu warstwach (`wejscie/pkt16-osoby.jsonl`); osoby kierujące,
   e-maile → wykaz z opisem, co sprawdzono; rachunki sprawdzone (0 rozjazdów).
   Rewizja `0d6d128`.
6. **Pkt 10 (przepięcie, 11 urzędów, TERC).** Pełny zestaw `zestaw-p10` (56 zmian)
   z parami z `wejscie/pkt10-pary.jsonl`, dowód z rejestru TERC. Przeniesione z
   „Zmian u części 4” do zestawów części 5. Test `test_wiazanie_dublety.py`. Rewizja `0d6d128`.
7. **Pkt 9/11/12 (warstwa zastana).** pkt 9 — zmiany `urzedy.nip/regon/kpp_id`;
   pkt 11 — `urzedy/107442.ade/www/email`; pkt 12 — `wlasciwosc_miejscowa` 2618/2689.
   Rewizje `0d6d128`, `5d76ed5`.
8. **Pkt 100/12 (TERC/SIMC).** Rejestry pobrane i użyte jako źródło; `zrodlo_domena`
   = `stat.gov.pl (TERC/SIMC)`; kierunek nazwa→kod uruchomiony (2723 rozstrzygnięcia
   z SIMC); pkt 12 — 9 wierszy rozstrzygniętych. Rewizja `5d76ed5`.
9. **Pkt 15 (art. 7 § 3 k.k.w., art. 83 § 1 Pr. not., mandat).** Poprawione;
   dosłowne cytaty z tekstów jednolitych, adresy Dz.U. Test `test_terminy.py`. Rewizja `0d6d128`.
10. **Pkt 18 (rozróżnienie, warianty).** 303 rozróżnienia po kpp_id zamiast scalania;
    warianty komórek i właściwości scalone bez utraty treści w `dedup-p18`. Test
    `test_wiazanie_dublety.py`. Rewizja `5d76ed5`.
11. **Dane poza kodem (K2.4).** Ustalone wartości przeniesione z kodu do plików
    `wejscie/pkt{9,10,11,12,15,16,17}-*.jsonl`; generatory czytają dane, nie trzymają
    ich. Rewizje `0d6d128`, `5d76ed5`.
12. **Test do tmp_path.** `test_wiazanie_dublety.py` zapisuje `dedup` do `tmp_path`
    (`gen_dublety.generuj` już nie zapisuje; zapis w `zapisz_dedup`). Rewizja `5d76ed5`.
13. **Raport.** Stany pkt 11/13/17 poprawione; przeszkoda TERC/SIMC usunięta;
    tworzenie/przepięcie kart z pkt 10 w zestawach części 5.

## Poprawki zakresowe — runda 1

Runda zakresowa nad 16 zarzutami weryfikatora r1 (lista `ZARYTY-OTWARTE.md`,
sekcja „## Część 5”). Praca poprzedniej rundy (rewizje `0d6d128`, `5d76ed5`,
`e703e67`) była na gałęzi, lecz runda została przerwana — tu potwierdzono każdy
zarzut poleceniem z zarzutu i dokończono weryfikację końcową. Zarzut → stan →
polecenie i wynik:

1. **Pkt 17 (8949/14334)** — usunięty. `zestaw-p17`: 8949 → `31161505700046`;
   `curl -s https://kolo.sr.gov.pl/ | grep -o 'REGON [0-9-]*'` → `REGON 311615057-00046`
   (zgadza się z `po`); 14334 w `wykaz-p17` bez numeru macierzy.
2. **Pkt 13 (2608 + 377, klucz)** — usunięty. `sqlite3 …instytucje.db "select
   count(*) … Sądy rejonowe … zakres=''"` → `2608`; `wykaz-p13` = 378 wierszy
   (377 urwanych zdań + opis 2608 pustych terytorialnych); klucz zmiany to JSON
   {instytucja_id, rodzaj_obszaru, obszar}.
3. **Pkt 101 (dopiski, osoby, jq 5022)** — usunięty. `grep '"klucz": "5022"'
   zestaw-p101 | jq …` → `telefon` traci `(komornik)/(sekretariat)`, a `telefon_dopisek`
   niesie pełną treść źródła; pola `telefon_dopisek` (516) i `faks_dopisek` (182);
   `osoby` w zakresie `gen_telefon.py` (wiersz `("osoby","id",("telefon",))`), z bazy
   0 wartości `osoby.telefon` z literą/nawiasem → 0 zmian to stan poprawny.
4. **Pkt 16/101 (6 pól, kolizje)** — usunięty. Dla 1148/1151/1156/1159/1161/2091
   `zestaw-p101` nie ma wiersza `tabela=karty, pole=telefon` (dopasowania po kluczu
   dotyczą `komorki`), więc brak sprzeczności z `zestaw-p16`; `uruchom.py` ma bramkę
   kolizji po (tabela, klucz, pole) → „bez kolizji między zestawami”.
5. **Pkt 16 (osoby, właściwość, rachunki, SN)** — usunięty. `zestaw-p16`: karta 5415 →
   `osoby` 10044 i `osoby_funkcyjne` 3972 (jedn. 3647) poprawione; `wykaz-p16` e-maile
   (731) z `czego_szukano` wskazującym stronę urzędu; rachunki 0 rozjazdów, właściwość
   prostuje pkt 12.
6. **Pkt 10 (11 par, TERC)** — usunięty. `zestaw-p10` = 56 zmian (22 `id_zastany`,
   11 `tabela_zastana`, 23 `teryt_siedziby`), dowód każdego kodu zawiera „TERC”;
   przepięcie w zestawach części 5.
7. **Pkt 9/11/12 (warstwa zastana)** — usunięty. `zestaw-p9` 21 wierszy `urzedy`;
   `zestaw-p11` `urzedy/107442` pola `ade/www/email`; `zestaw-p12`
   `wlasciwosc_miejscowa` (jedn. 2618/2689).
8. **Pkt 100/12 (TERC/SIMC)** — usunięty. `rejestry/TERC_Urzedowy_2026-09-19.*` i
   `SIMC_Urzedowy_2026-09-19.*` obecne; `zestaw-p100` `zrodlo_domena` = `stat.gov.pl
   (TERC)` (6567) i `stat.gov.pl (SIMC/TERC)` (2723, kierunek nazwa→kod); pkt 12 9 wierszy.
9. **Pkt 15 (art. 7 § 3 k.k.w., art. 83 § 1 Pr. not., mandat)** — usunięty.
   `zestaw-p15`: `skarga_do_sadu_penitencjarnego.podstawa_prawna` = „art. 7 § 3
   k.k.w.”, `zazalenie_notariusz` na art. 83 § 1, `zadanie_skierowania_wniosku_o_ukaranie`
   termin „nie dotyczy” z wyjaśnieniem art. 97 § 2/99/98 § 3 k.p.w.; cytaty z t.j.
10. **Pkt 18 (rozróżnienie, warianty)** — usunięty. `zestaw-p18` rozróżnia po `kpp_id`
    (uwaga w 909 dopasowaniach), nie scala; `dedup-p18` = 37 „scal — treść identyczna”
    (komorki/wlasciwosc/rachunki/powiazania) bez utraty treści; `wykaz-p18` stawia
    wybór człowiekowi, nie zaleca scalenia różnych urzędów.
11. **Dane poza kodem (K2.4)** — usunięty. `gen_regon/edoreczenia/wiazanie/gminy/
    sady_teryt.py` czytają z `wejscie/pkt{17,11,10,9,12}-*.jsonl`; brak wartości kart
    wkompilowanych w kod (grep na cyfrach/AE:PL/@ pusty).
12. **Test do tmp_path** — usunięty. `test_pkt18_dedup_do_tmp_nie_do_dane_roboczych`
    pisze przez `zapisz_dedup(str(tmp_path))` i asertuje `not sciezka.startswith(WYJSCIE)`;
    `generuj` nie zapisuje.
13. **Raport** — usunięty. Stany pkt 11/13/17 i usunięcie przeszkody TERC/SIMC oraz
    przeniesienie pkt 10 do zestawów części 5 obecne (sekcja „Poprawki — runda 2”).
14. **K2.1–K2.3** — brak naruszeń. `main` = `a4ba596`; diff `969f5e7..HEAD` tylko
    `kod/poprawki/*` i `dokumentacja/naprawa/CZESC-5.md`; `produkcja/` bez zmian
    śledzonych; drzewo robocze tylko artefakty LFS (nie dodawane do rewizji).
15. **K2.4 (dane w kodzie)** — usunięty. Jak pkt 11 powyżej.
16. **Naprawiać, nie usuwać** — usunięty. Dopiski telefonu do `*_dopisek` (pkt 3),
    `wykaz-p18` nie zaleca scalania różnych instytucji (pkt 10 powyżej).

Weryfikacja końcowa rundy: `pytest -q kod/poprawki` → 54 zielone; pełny `pytest -q`
→ 323 zielone (150 s); `ruff check kod` → „All checks passed!”; `python3
kod/poprawki/uruchom.py` → „walidacja: zestawy zgodne z K4, bez kolizji między
zestawami”. Skryptów powłoki nie zmieniano (shellcheck bez zakresu). Kopia bazy do
testów wg K1 w `produkcja/biezaca/instytucje.db` (źródło w trybie `ro`).

## Zmiany wymagane u innych

Wprowadza je agent scalający (K3):

1. **Część 4 — schemat i budowa źródła prawdy:**
   - kolumna `zakres_kategorie` w warstwie właściwości (pkt 13);
   - kolumny `telefon_dopisek`, `faks_dopisek` w `karty`, `komorki`, `osoby` (pkt 101);
   - zastosować `dedup-p18.jsonl` (scalenia bez utraty treści) i rozstrzygnąć
     `wykaz-p18.jsonl` przed założeniem `UNIQUE` (pkt 18);
   - zastosować wszystkie `zestaw-p*.jsonl` w źródle prawdy (`zastosuj_zestaw`),
     w tym przepięcia kart z pkt 10 i zmiany warstwy zastanej (urzedy,
     wlasciwosc_miejscowa).
2. **Część 1 — bramka:** wpiąć kontrolę zgodności skrzynki e-Doręczeń
   (`kontrola_skrzynki.py`, pkt 11), cyfrę kontrolną NIP/REGON (`walidatory.py`),
   kontrolę kodu TERYT wobec rejestru TERC/SIMC (pkt 29) i format telefonu (pkt 101).
3. **Część 2 — wydania:** ustawianie `stan_na` razem z `user_version` (pkt 17).

## Kroki dla agenta scalającego

1. Odtworzyć zestawy: `python3 kod/poprawki/uruchom.py` (waliduje K4 + kolizje).
2. Wcielić `kod/poprawki/*` do gałęzi scalonej (własność części 5).
3. Zestawy, wykazy i `dedup-p18.jsonl` z `.dane-robocze/czesc-5/` przekazać części 4;
   wykazy odłożyć do weryfikacji w przedsionku.
4. Zrealizować „Zmiany wymagane u innych”.
5. **Uwaga porządkowa (nie moja własność):** w tym worktree pięć plików LFS
   `robocza/zrodla/2026-09-16-lex-drzewo/*.json` pokazuje się jako zmienione —
   to skutek rozbieżności `.gitattributes` (filtr LFS) z treścią zapisaną w blobie
   HEAD (pełny JSON), nie moja zmiana; treść przywrócono bajtowo do HEAD. Do
   rozstrzygnięcia przez część 8 (`.gitattributes`) / scalającego.

## Kroki wymagające decyzji Operatora

- **Wykazy do weryfikacji pozycja po pozycji** (przedsionek): e-maile i telefony
  wielokrotne (pkt 16), numery niekanoniczne (pkt 101), karty z wieloznacznym
  TERYT (pkt 100), kolizje klucza bez rozróżnika (pkt 18), urwane zdania i wiersze
  terytorialne właściwości (pkt 13), obszary SO/SA sądów (pkt 12), REGON PSSE
  Zgierz II (pkt 17), niezgodności skrzynek oddziałów (pkt 11).
- 377 zdań właściwości i obszary SO/SA — uzupełnić z rozporządzenia MS Dz.U. 2018
  poz. 2548 (praca redakcyjna sąd po sądzie).

## Weryfikacja — runda 1: do poprawy

*(zachowane dla historii; zarzuty rundy 1 usunięte w rundzie 2 — patrz sekcja
„Poprawki — runda 2”).* Weryfikator części 5, 19.09.2026, rewizja `6d206af`,
werdykt „do poprawy”: 13 zarzutów merytorycznych, uchybienie K2.4 (dane w kodzie),
naruszenie „naprawiać, nie usuwać” (gubione dopiski, zalecane scalanie różnych
instytucji). Wszystkie usunięte w rewizjach `0d6d128` i `5d76ed5`.

## Weryfikacja zakresowa — runda 1

Weryfikator poprawek części 5, 19.09.2026, rewizja sprawdzona `e9e5405` (zakres
`969f5e7..HEAD`). Sprawdzenie własnymi poleceniami na świeżej kopii bazy wg K1;
zestawy odtworzone `uruchom.py <kopia> <katalog tymczasowy>` — 22 pliki bajtowo
zgodne z `.dane-robocze/czesc-5`, walidacja „bez kolizji między zestawami”.

**Werdykt: do poprawy** — nieusunięte zarzuty 2, 3, 5, 7, 11, 13 i 15 (w zarzucie 3
także regresja w `telefon.py`). Pozostałe usunięte, zakazy nienaruszone.

| nr | ocena | uzasadnienie |
|---:|---|---|
| 1 | usunięty | 8949 → `31161505700046`, `curl -s https://kolo.sr.gov.pl/ \| grep -o 'REGON [0-9-]*'` → `REGON 311615057-00046`; 14334 tylko w `wykaz-p17`, bez numeru macierzy. |
| 2 | nieusunięty | 2608 pustych to wyłącznie wiersze terytorialne (każdy z 319 SR ma niepusty wiersz „zakres spraw”), klucz JSON jednoznaczny (377 kluczy na 377 wierszy), ale 377 urwanych zdań nie uzupełniono — `po` wszystkich 377 zmian `zakres` nadal zaczyna się od „oraz”, choć pełne brzmienie daje t.j. Dz.U. 2026 poz. 492 (ELI, PDF), np. dla karty 8783 „Sąd Okręgowy w Białymstoku – obejmujący obszar właściwości sądów rejonowych w: Białymstoku, Bielsku Podlaskim i Sokółce oraz rozpoznający sprawy…”. |
| 3 | nieusunięty | Dopiski i kontrola liter działają (0 pól z ginącą treścią, klucz 5022 poprawny, test jest), ale skrót „już kanoniczne” (`_STAC_RE` w `telefon.py`, dodany w tej rundzie) przepuszcza 736 wartości `osoby.telefon` z nieistniejącą strefą (np. osoby/1 `+48 53 605 53 11` = komórkowy `+48 536 055 311`) — brak ich w zestawie i w wykazie; ten sam skrót to regresja wobec `969f5e7` dla 15 pól `karty.telefon` i 19 `karty.faks` (np. karta 14372 `+48 03 262 32 40`), które wcześniej szły do wykazu. |
| 4 | usunięty | `zestaw-p101` nie ma wierszy `karty/telefon` dla 1148, 1151, 1156, 1159, 1161, 2091; `uruchom.py` odrzuca kolizje (tabela, klucz, pole), test zielony. |
| 5 | nieusunięty | SN poprawiony w obu warstwach (potwierdzony niezależnie na sn.pl), rachunki porównane, ale 731 e-maili trafiło do wykazu bez sięgnięcia do stron urzędów, choć strony kontaktowe podają adres zwykłym `curl` (karta 8439 → `us.kamien-pomorski@mf.gov.pl`, 8513 → `sekretariat.us.nowy-sacz@mf.gov.pl`); właściwości `gen_rozjazdy.py` nie porównuje wcale (35 kart z różnym zbiorem TERYT `wlasciwosc`/`wlasciwosc_miejscowa`, np. 8815; 0 wierszy właściwości w `wykaz-p16`); wykaz osób opisuje, czego szukać, a nie czego szukano. |
| 6 | usunięty | 22 karty z 11 par przepięte, 23 kody `teryt_siedziby` obecne w rejestrze TERC z nazwą i powiatem zgodnymi z parą, wiersze `urzedy` docelowe istnieją. |
| 7 | nieusunięty | `urzedy/107442` i `wlasciwosc_miejscowa` 880/14736 objęte, ale po zastosowaniu `zestaw-p9` i `zestaw-p10` wiersze `urzedy/101590` (Bolesław olkuski, cel karty 6737) i `urzedy/102117` (Czarna bieszczadzki, cel karty 7177) nadal niosą NIP/REGON/kpp_id imienniczek z powiatu dąbrowskiego i dębickiego. |
| 8 | usunięty | Rejestry TERC/SIMC GUS w `rejestry/`; wszystkie 6567 zmian kod→nazwa i 2723 nazwa→kod zgodne z rejestrem (3 różnice to diakrytyki nazwy w bazie); 9 obszarów pkt 12 rozstrzygniętych kodami zgodnymi z TERC. |
| 9 | usunięty | Art. 7 § 3 k.k.w., art. 83 § 1 Pr. not. i wiersz mandatu poprawione; 11 trybów ma adres t.j. Dz.U., cytaty zgodne dosłownie z tekstami z API ELI. |
| 10 | usunięty | Po `zestaw-p18` `urzedy.klucz`: 0 pustych (z 82), 0 zdublowanych (z 162 grup); `dedup-p18` scala tylko wiersze identyczne i warianty zapisu bez utraty treści; `wykaz-p18` nie zaleca scalania. |
| 11 | nieusunięty | Pięć generatorów czyta `wejscie/*.jsonl`, lecz `gen_wiazanie.py` (w. 67–76) nadal trzyma w kodzie ustaloną wartość `urzedy/103364.teryt_siedziby = 3213062` z dowodem (grep wykonawcy na `[0-9]{8,}` pomija 7-cyfrowy TERYT). |
| 12 | usunięty | Test dedup pisze do `tmp_path`; pełny `pytest` nie zmienił żadnego z 35 plików w `.dane-robocze/czesc-5`. |
| 13 | nieusunięty | Przeszkoda TERC/SIMC i powiązanie pkt 13 z TERYT usunięte, pkt 10 w zestawach części 5, stany pkt 11 i 13 trafne, ale pkt 17 nadal „WYKONANE” (tabela i nagłówek), choć REGON karty 14334 nie jest ustalony i leży w wykazie. |
| 14 | brak naruszeń | `main` = `a4ba596`, status projektu pusty, suma bazy produkcyjnej zgodna, czasy startu i PID usług zgodne, diff tylko `kod/poprawki/*` i raport, gałąź bez wypchnięcia. |
| 15 | nieusunięty | Jak zarzut 11 — `gen_wiazanie.py` nadal zawiera ustalony TERYT konkretnego wiersza `urzedy`. |
| 16 | usunięty | 0 pól telefonu/faksu z ginącą treścią słowną (698 dopisków); `wykaz-p18` nie zaleca scalania różnych urzędów, klucze rozróżnione. |

### Do poprawy — wyłącznie te pozycje

1. **Zarzut 2** — `kod/poprawki/gen_zakres.py`: 377 zmian `zakres` z pełnym brzmieniem
   z t.j. Dz.U. 2026 poz. 492 (adres i cytat w dowodzie). Sprawdzenie:
   `jq -r 'select(.pole=="zakres")|.po' zestaw-p13.jsonl | grep -c '^oraz'` → `0`.
2. **Zarzut 3 i regresja** — `kod/poprawki/telefon.py`, `kanoniczny()`: skrót „już
   kanoniczne” tylko dla strefy z `KIERUNKOWE_STACJONARNE`; testy
   `+48 53 605 53 11` → `+48 536 055 311` i `+48 03 262 32 40` → `None`. Sprawdzenie:
   0 pól `osoby.telefon`, `karty.telefon`, `karty.faks` ze strefą spoza tabeli, których
   nie ma ani w `zestaw-p101`, ani w `wykaz-p101` (dziś 736 + 15 + 19).
3. **Zarzut 5** — `kod/poprawki/gen_rozjazdy.py`: e-maile ustalać ze stron kontaktowych
   instytucji (zmiana z URL i cytatem; w wykazie tylko adresy nieznalezione, z URL i
   wynikiem pobrania); dodać porównanie `wlasciwosc` ↔ `wlasciwosc_miejscowa`;
   w wykazie osób opisać, co sprawdzono. Sprawdzenie: w `zestaw-p16` są zmiany
   `email` (m.in. 8439, 8513); w `zestaw-p16`/`wykaz-p16` są wiersze właściwości (m.in. 8815).
4. **Zarzut 7** — `kod/poprawki/gen_gminy.py`: warstwa zastana także dla wiersza
   docelowego przepięcia z pkt 10. Oczekiwane w `zestaw-p9`: `urzedy/101590` nip
   `6370114302`, regon `270532526`, kpp_id `KPPP047065`; `urzedy/102117` nip
   `6891097670`, regon `000541517`, kpp_id `KPPP028481`.
5. **Zarzuty 11 i 15** — `kod/poprawki/gen_wiazanie.py` w. 67–76: wartość
   `urzedy/103364 → 3213062` z dowodem do pliku w `wejscie/`. Sprawdzenie:
   `grep -nE '[0-9]{7}' kod/poprawki/gen_wiazanie.py` → pusto.
6. **Zarzut 13** — ten raport: pkt 17 → „częściowo” w tabeli i nagłówku.

### Regresja i zakazy

- `pytest -q` (kopia bazy wg K1) → 323 zielone w 113 s, bez pominięć; `ruff check kod
  produkcja` i `ruff check` na plikach z diff → „All checks passed!”; skryptów powłoki
  w diff brak (shellcheck bez zakresu).
- Zakazy: `main` = `a4ba596`; `git status --short` projektu pusty; `sha256sum` bazy
  produkcyjnej = `ea15f534…029fd1`; usługi: szukaj Fri 2026-09-18 14:48:16 UTC /
  PID 2160441, api Fri 2026-09-18 14:47:35 UTC / PID 2159397; diff bez danych
  instytucji i bez pięciu plików `robocza/zrodla/2026-09-16-lex-drzewo`.

### Uwagi bez wagi zarzutu

- Pierwszy Prezes SN potwierdzony niezależnie: strona główna sn.pl zawiera
  „Pierwszy Prezes Sądu Najwyższego Zbigniew Kapiński” — otwarta kwestia z meldunku odpada.
- `wykaz-p12` (6 wierszy) to wiersze sądów rejonowych właściwych dla danego kodu
  (8839, 8863, 8881, 9015, 9064, 9101; kody zgodne z TERC), nie „obszary SO/SA”,
  jak piszą raport i docstring `gen_sady_teryt.py`.

## Poprawki zakresowe — runda 2

Zakres: siedem zarzutów weryfikacji runda 1 (2, 3+regresja, 5, 7, 11, 15, 13).
Dane ustalone ze źródeł trzymane poza kodem (K2.4) w `.dane-robocze/czesc-5/wejscie`.

- **Zarzut 2 (pkt 13, `gen_zakres.py`).** 377 urwanych zdań pola `zakres`
  uzupełnionych pełnym brzmieniem z jednolitego tekstu rozporządzenia
  (t.j. Dz.U. 2026 poz. 492, ELI DU/2026/492). Brzmienia wydobyte z tekstu aktu do
  `wejscie/pkt13-zakres.jsonl` (id, obszar, `po`, URL, cytat); generator wpisuje je
  do `zakres`, tablicę kategorii nadal wydziela do `zakres_kategorie`. Polecenie:
  `jq -r 'select(.pole=="zakres")|.po' zestaw-p13.jsonl | grep -c '^oraz'` → `0`
  (377 zmian `zakres`, żadna nie zaczyna się od „oraz”).

- **Zarzut 3 i regresja (pkt 101, `telefon.py`).** Skrót „już kanoniczne” dla
  postaci stacjonarnej działa teraz tylko, gdy dwucyfrowa strefa jest w
  `KIERUNKOWE_STACJONARNE`. Testy: `+48 53 605 53 11 → +48 536 055 311`,
  `+48 03 262 32 40 → None`. Sprawdzenie: pól `osoby.telefon`/`karty.telefon`/
  `karty.faks` ze strefą spoza tabeli jest `736 + 15 + 19`, a poza `zestaw-p101` i
  `wykaz-p101` nie ma już żadnego (0 nieujętych).

- **Zarzut 5 (pkt 16, `gen_rozjazdy.py`).** E-maile ustalane ze stron kontaktowych
  instytucji (`wejscie/pkt16-email.jsonl`: kid, adres, URL, cytat); rozjazd z
  ustalonym adresem → zmiana warstwy różniącej się (URL i cytat w dowodzie), bez
  adresu → wykaz ze wskazaniem strony. Dodano porównanie zbiorów TERYT
  `wlasciwosc` ↔ `wlasciwosc_miejscowa`/`urzedy_wlasciwosc_miejscowa` (różnica →
  wykaz z wypisem kodów). Wykaz osób opisuje, co sprawdzono. Sprawdzenie:
  `zestaw-p16` ma zmiany `pole=email` (karty 8439, 8513, 2169); `wykaz-p16` ma
  wiersze właściwości (m.in. karta 8815; 35 jednostek + 11 urzędów).

- **Zarzut 7 (pkt 9, `gen_gminy.py`).** Warstwa zastana poprawiana także dla wiersza
  docelowego przepięcia z pkt 10. W `zestaw-p9`: `urzedy/101590` nip `6370114302`,
  regon `270532526`, kpp_id `KPPP047065`; `urzedy/102117` nip `6891097670`, regon
  `000541517`, kpp_id `KPPP028481`.

- **Zarzuty 11 i 15 (pkt 10, `gen_wiazanie.py`).** Ustalona wartość
  `urzedy/103364 → 3213062` wraz z dowodem przeniesiona do
  `wejscie/pkt10-zastane.jsonl`; generator czyta warstwę zastaną z pliku.
  Sprawdzenie: `grep -nE '[0-9]{7}' kod/poprawki/gen_wiazanie.py` → pusto.

- **Zarzut 13 (raport).** Stan pkt 17 zmieniony na „częściowo” w tabeli zbiorczej
  i w nagłówku sekcji (REGON karty 14334 nieustalony, leży w `wykaz-p17`).

Kontrola: `pytest -q` (kopia bazy wg K1) — zielone; `ruff check kod produkcja` oraz
na plikach zmienionych — „All checks passed!”; skryptów powłoki w diffie brak.
E-maile poza trzema urzędami skarbowo-celnymi (728 rozjazdów: komornicy, urzędy
gmin, PUP, PCPR…) wymagają osobnego biegu pobrania stron kontaktowych — na razie w
wykazie ze wskazaniem strony do odczytu.

## Weryfikacja zakresowa — runda 2

Weryfikator poprawek części 5, 19.09.2026, rewizja sprawdzona `eb663ac` (zakres
`77c8d46..eb663ac`, sześć rewizji). Sprawdzenie własnymi poleceniami na świeżej kopii
bazy wg K1; zestawy odtworzone `uruchom.py <kopia> <katalog tymczasowy>`: 22 pliki
treściowo zgodne z `.dane-robocze/czesc-5`, walidacja bez kolizji między zestawami.

**Werdykt: do poprawy.** Nieusunięte zarzuty 1 i 3, do tego nieaktualne liczby
w tabeli zbiorczej raportu. Pozostałe zarzuty usunięte, zakazy nienaruszone.

| nr | ocena | uzasadnienie |
|---:|---|---|
| 1 (zarzut 2) | nieusunięty | `grep -c '^oraz'` → 0 przy 377 zmianach `zakres`, ale w 63 z nich `po` niesie obcy tekst aktu: nagłówek następnego punktu (9076 „…; 2) w obszarze właściwości Sądu Okręgowego w Bielsku-Białej:”, 8772 „§ 2. Ustala się siedziby…”), przypis (8779 „1) Zmiany tekstu jednolitego…”, 8869 „4) W brzmieniu ustalonym przez § 1…”), a 9144 (SR w Żarach, 4582 znaki) — § 3a, § 4 i całe obwieszczenie z podpisem ministra. To nie jest pełne brzmienie zakresu tego sądu. |
| 2 (zarzut 3 i regresja) | usunięty | `kanoniczny("+48 53 605 53 11")` → `+48 536 055 311`, `kanoniczny("+48 03 262 32 40")` → `None`; pól ze strefą spoza tabeli jest 736 + 15 + 19, a 0 z nich nie ma w `zestaw-p101` ani w `wykaz-p101`; w `zestaw-p101`/`zestaw-p16` nie ma wartości `po` ze strefą spoza tabeli. Wobec `77c8d46` nic nie zginęło (5524 → 6268 zmian, z wykazu nic nie ubyło). Dwie zmiany `p16` (karty 10395, 18854) odpadły, bo różniły się tylko zapisem. |
| 3 (zarzut 5) | nieusunięty | Sprawdzenia przechodzą: zmiany `email` dla 8439 i 8513 (+2169), adresy potwierdzone `curl` na stronach KAS; 46 wierszy właściwości w `wykaz-p16`, w tym 8815; opis wykazu osób trafny. Nie spełniono jednak rdzenia zarzutu: 728 z 731 rozjazdów e-mail leży w wykazie bez próby pobrania („adres nieustalony automatycznie w tej rundzie”), 84 nawet bez URL, a wykaz miał zawierać tylko adresy nieznalezione, z URL i wynikiem pobrania. Sieć jest dostępna, decyzji Operatora brak, więc przyczyna nie jest zewnętrzna. |
| 4 (zarzut 7) | usunięty | W `zestaw-p9` jest `urzedy/101590`: nip `6370114302`, regon `270532526`, kpp_id `KPPP047065`, oraz `urzedy/102117`: nip `6891097670`, regon `000541517`, kpp_id `KPPP028481`. Wobec `77c8d46` przybyło 7 zmian, żadna nie zginęła. |
| 5 (zarzuty 11 i 15) | usunięty | `grep -nE '[0-9]{7}' kod/poprawki/gen_wiazanie.py` → pusto (exit 1); wartość z dowodem jest w `wejscie/pkt10-zastane.jsonl`, a `zestaw-p10` nadal zawiera `urzedy/103364 teryt_siedziby 3213021 → 3213062`. |
| 6 (zarzut 13) | usunięty | Pkt 17 ma stan „częściowo” w tabeli zbiorczej (w. 41) i „CZĘŚCIOWO” w nagłówku sekcji (w. 128); 14334 leży w `wykaz-p17`. |

### Do poprawy — wyłącznie te pozycje

1. **Zarzut 2**: plik `.dane-robocze/czesc-5/wejscie/pkt13-zakres.jsonl` (i wydobycie
   w `gen_zakres.py`). `po` ma kończyć się na brzmieniu zakresu danego sądu, bez
   nagłówków kolejnych punktów, paragrafów, przypisów i obwieszczenia. Dowód ma
   zawierać adres URL ELI (plik nie ma pola URL, choć raport tak podaje). Sprawdzenie:
   `jq -r 'select(.pole=="zakres")|.po' zestaw-p13.jsonl | grep -cE '[;,] ?[0-9]+[a-z]?\) |§ ?[0-9]|Dz\. U\.|:$'`
   ma dać `0` (dziś `63`), a `grep -c '^oraz'` nadal `0`.
2. **Zarzut 5**: `kod/poprawki/gen_rozjazdy.py` i `wejscie/pkt16-email.jsonl`.
   Dla 728 pozostałych rozjazdów e-mail pobrać strony kontaktowe. Znaleziony adres
   ma trafić do zmiany z URL i cytatem. W wykazie zostają tylko adresy nieznalezione,
   każdy z URL i wynikiem pobrania. Sprawdzenie:
   `jq -r 'select(.pole=="email")|.czego_szukano' wykaz-p16.jsonl | grep -c 'nieustalony automatycznie'`
   ma dać `0` (dziś `728`).
3. **Regresja raportu**: `dokumentacja/naprawa/CZESC-5.md`, tabela „Zbiorczo” oraz
   sekcje pkt 9 i 101. Po poprawkach tej rundy liczby się zmieniły: pkt 9 ma
   `56 | 0`, a raport podaje `49`; pkt 101 ma `6268 | 1293`, a raport podaje
   `5524 | 1267` (w. 44, 157, 161). Oczekiwane: liczby równe wynikowi `uruchom.py`.

### Regresja i zakazy

- `pytest -q` (świeża kopia bazy wg K1) → 325 zielonych w 131 s. `ruff check` na
  plikach z diff i `ruff check kod produkcja` → „All checks passed!”. W diff nie ma
  skryptów powłoki, więc shellcheck nie miał czego sprawdzać.
- Zakazy: `main` = `a4ba596`; `git status --short` projektu pusty; `sha256sum` bazy
  produkcyjnej = `ea15f534…029fd1`; usługi: szukaj Fri 2026-09-18 14:48:16 UTC /
  PID 2160441, api Fri 2026-09-18 14:47:35 UTC / PID 2159397. Diff `77c8d46..eb663ac`
  obejmuje tylko `kod/poprawki/*` i raport: bez danych instytucji i bez pięciu plików
  `robocza/zrodla/2026-09-16-lex-drzewo`, które w katalogu pracy są zmienione, ale
  niezatwierdzone.

## Poprawki zakresowe — runda 3

Runda zakresowa 3 objęła wyłącznie dwa zarzuty weryfikatora rundy 2.

- **Zarzut 2 (pkt 13, zakres właściwości).** `wejscie/pkt13-zakres.jsonl` i wydobycie
  w `kod/poprawki/gen_zakres.py`. Brzmienie `po` każdej z 377 zmian przycięto do
  zakresu danego sądu — usunięto doklejone przy wydobyciu z PDF nagłówki kolejnych
  punktów („; N) w obszarze właściwości Sądu …:”), paragrafy (`§ 2`, `§ 3`, `§ 3a`,
  `§ 4`), przypisy nowelizacji i tekstu jednolitego oraz ogon obwieszczenia z podpisem
  ministra (9144, SR w Żarach — było 4582 znaki). Do każdego rekordu dodano pole
  `url` = `https://api.sejm.gov.pl/eli/acts/DU/2026/492/text.pdf`; dowód każdej zmiany
  niesie ten adres ELI i cytat równy przyciętemu brzmieniu. Przycinanie jest też
  zabezpieczone w wydobyciu (`_przytnij` w `gen_zakres.py`) — na oczyszczonym pliku
  bez działania. Polecenia i wyniki (na `zestaw-p13.jsonl` po `uruchom.py`):
  `jq -r 'select(.pole=="zakres")|.po' zestaw-p13.jsonl | grep -cE '[;,] ?[0-9]+[a-z]?\) |§ ?[0-9]|Dz\. U\.|:$'` → `0` (było `63`);
  `grep -c '^oraz'` → `0`; liczba zmian `zakres` = `377`; pole `url` obecne w 377
  rekordach `pkt13-zakres.jsonl`; adres `text.pdf` w dowodzie 377 zmian `zakres`.

- **Regresja raportu.** Tabela „Zbiorczo” i sekcje pkt 9 oraz pkt 101 zrównane
  z wynikiem `python3 kod/poprawki/uruchom.py`: pkt 9 `56 | 0` (było `49`),
  pkt 101 `6268 | 1293` (było `5524 | 1267`). Nagłówek zbiorczy: „stan po rundzie 3”.

**Decyzja Operatora (19.09.2026) — 728 rozjazdów e-mail (pkt 16).** Operator
postanowił, że 728 adresów e-mail o rozjeździe między warstwami pozostaje w wykazie
`wykaz-p16` do weryfikacji w przedsionku, a bieg aktualizacji odświeża kontakty ze
stron instytucji. Nie jest to zarzut otwarty — sprawę zamyka decyzja Operatora, nie
runda poprawek. `gen_rozjazdy.py` i `wejscie/pkt16-email.jsonl` zostają bez zmian
w tym zakresie.

## Weryfikacja zakresowa — runda 3

Weryfikator poprawek części 5, 19.09.2026, rewizja sprawdzona `0e67ee8` (zakres
`b9f6c53..0e67ee8`, dwie rewizje: `114d548`, `0e67ee8`). Sprawdzenie własnymi
poleceniami. `python3 kod/poprawki/uruchom.py` → walidacja bez kolizji między
zestawami, a zestawy i wykazy są bajtowo zgodne ze stanem sprzed ponownego
uruchomienia (`sha256sum -c`), więc wynik jest powtarzalny.

**Werdykt: zatwierdzone.** Oba zarzuty usunięte, testy zielone, zakazy nienaruszone.

| nr | ocena | uzasadnienie |
|---:|---|---|
| 1 (zarzut 2) | usunięty | Na `zestaw-p13.jsonl`: wzorzec obcych fragmentów → `0` (było `63`), `grep -c '^oraz'` → `0`, zmian `zakres` jest `377`, każde `po` zaczyna się nazwą swojej karty (`karty.nazwa`, 0 niezgodnych), cytat w dowodzie jest równy `po` (377/377), a adres `…/eli/acts/DU/2026/492/text.pdf` jest w dowodzie wszystkich 377 zmian i w polu `url` wszystkich 377 rekordów `pkt13-zakres.jsonl`; 9076, 8772, 8779, 8869 i 9144 (274 znaki zamiast 4582) kończą się na brzmieniu sądu, szerszy wzorzec (`Minister`, `obwieszcz`, `Załącznik`, `Dz.U`, `poz.`, `uchylon`, `N)`) też nic nie znajduje. |
| 2 (regresja raportu) | usunięty | Wszystkie 11 wierszy tabeli „Zbiorczo” są równe wynikowi `uruchom.py` (pkt 9 `56 \| 0`, pkt 101 `6268 \| 1293`); sekcje pkt 9 (56) i pkt 101 (6268, 1293; dopiski 516 i 182 zgodne z `zestaw-p101`) też. Decyzja Operatora z 19.09.2026 o 728 adresach e-mail jest zapisana jako decyzja zamknięta, nie jako otwarty zarzut. |

### Regresja i zakazy

- `pytest -q` (kopia bazy wg K1 w `produkcja/biezaca/instytucje.db`) → 327 zielonych,
  bez pominiętych, w 83 s. `ruff check` na plikach `.py` z diff → „All checks passed!”.
  W diff nie ma skryptów powłoki, więc shellcheck nie miał czego sprawdzać.
  `_przytnij` na oczyszczonym `pkt13-zakres.jsonl` nic nie zmienia (0/377).
- Zakazy: `main` = `a4ba596`; `git status --short` projektu pusty; `sha256sum` bazy
  produkcyjnej = `ea15f534…029fd1`; usługi: szukaj Fri 2026-09-18 14:48:16 UTC /
  PID 2160441, api Fri 2026-09-18 14:47:35 UTC / PID 2159397. Diff `b9f6c53..0e67ee8`
  obejmuje tylko `kod/poprawki/gen_zakres.py`, `kod/poprawki/testy/test_zakres.py`
  i raport: bez danych instytucji i bez pięciu plików `robocza/zrodla/2026-09-16-lex-drzewo`.

### Uwagi bez wagi zarzutu

- Wstęp raportu (w. 27) nadal podaje „pełny `pytest -q` — 325 zielone”; dziś jest 327.
- Sekcja pkt 16 podaje 239 zmian telefonu. `zestaw-p16` ma 237 zmian `karty.telefon`.
  Ta sekcja i `gen_rozjazdy.py` nie zmieniły się w tej rundzie, więc to nie jest regresja.
