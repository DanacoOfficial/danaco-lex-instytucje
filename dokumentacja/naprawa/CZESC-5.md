---
name: CZESC-5
description: Raport wykonawcy części 5 planu naprawczego — poprawki danych jako zestawy zmian z dowodem
product: Danaco LEX — instytucje
version: 2.0.0
date: 19.09.2026
mark: raport części — runda poprawek 2, do weryfikacji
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

Kontrola: `ruff check kod produkcja` — czysto; `pytest -q kod/poprawki` — 54 zielone;
pełny `pytest -q` — 323 zielone. Kopia bazy do testów wg K1 w
`produkcja/biezaca/instytucje.db` (odczyt źródła w trybie ro).

## Zbiorczo (stan po rundzie 2)

| pkt | zmian | wykaz | stan | uwaga |
|---:|---:|---:|---|---|
| 9 | 49 | 0 | wykonane | karta + warstwa zastana (urzedy) |
| 10 | 56 | 0 | wykonane | przepięcie 22 kart, dowód z TERC |
| 11 | 6 | 144 | wykonane | obie warstwy: skrzynka, www, e-mail |
| 12 | 13 | 6 | wykonane (SR nazwane) | 9 obszarów + 2 Śródmieścia + 2 warstwa zastana |
| 13 | 754 | 378 | częściowo | 377 zdań i 2608 pustych opisane w wykazie |
| 15 | 55 | 0 | wykonane | adres aktu + dosłowny cytat |
| 16 | 245 | 4687 | częściowo | telefon + SN; e-maile/osoby → wykaz |
| 17 | 1 | 1 | wykonane | 8949 poprawione, 14334 do wykazu |
| 18 | 417 (+37 dedup) | 46 | wykonane | rozróżnienie, nie scalanie |
| 100 | 9290 | 2127 | częściowo | oba kierunki z TERC/SIMC |
| 101 | 5524 | 1267 | częściowo | dopiski bez utraty treści; osoby.telefon |

„Wykaz” to pozycje do ręcznej weryfikacji — czego nie dało się ustalić ze źródła
publicznego bez zgadywania, z opisem **czego szukano**.

## Pozycje

### pkt 9 — NIP i REGON urzędów gmin — WYKONANE
Lista 27 kart w `wejscie/pkt9-karty.jsonl`. Dla każdej dopasowanie w Katalogu
Podmiotów Publicznych (dane.gov.pl) po powiecie; karta „Urząd Gminy X” niesie NIP
i REGON URZĘDU (reguła Operatora). **Warstwa zastana:** gdy karta wskazuje wiersz
`urzedy` swojego powiatu z cudzym NIP/REGON/kpp_id (rozdanym imienniczce),
poprawiany jest też wiersz `urzedy` (zarzut 7). 49 zmian: karty i wiersze urzedy.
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

### pkt 13 — pole zakres właściwości — CZĘŚCIOWO
Tablica JSON przeniesiona do `zakres_kategorie`, `zakres` oczyszczony (754 zmiany).
**Klucz jednoznaczny** {instytucja_id, rodzaj_obszaru, obszar} (zarzut 2).
- **2608 pustych `zakres` sądów rejonowych:** to wiersze **terytorialne**
  (2155 gmin, 407 miejscowości, 46 dzielnic). Puste `zakres` jest tu poprawne —
  zakres przedmiotowy niesie osobny wiersz `zakres spraw`, obecny dla wszystkich
  319 sądów rejonowych. Nie uzupełniamy (podmiana na treść byłaby błędna). Opis
  w wykazie z rozbiciem — nie twierdzimy „0 pustych”.
- **377 urwanych zdań** (zaczynają się od „oraz…”): pełne brzmienie członu głównego
  daje rozporządzenie MS z 28.12.2018 (Dz.U. 2018 poz. 2548 ze zm.). Człon
  terytorialny jest już w wierszach terytorialnych sądu; brzmienia nie zgadujemy —
  wykaz z adresem aktu.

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
- **E-mail:** KPP nie zawiera pola e-mail (sprawdzone); 731 różnic → wykaz ze
  wskazaniem strony instytucji do odczytu adresu.
- **Rachunki:** sprawdzone — 0 rozjazdów (1977 rachunków warstwy zastanej ma
  odpowiednik na karcie). **Właściwość:** kod TERYT obszaru prostuje pkt 12.
- W 6 polach karty.telefon (1148,1151,1156,1159,1161,2091) **nie ma już kolizji**
  z pkt 101: numery są już kanoniczne, więc pkt 101 ich nie zmienia; bramka w
  `uruchom.py` odrzuca kolizje między zestawami.

### pkt 17 — błędne REGON-y — WYKONANE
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
5524 zmiany: separator `; `, postać kanoniczna `+48 …`; **dopiski słowne
przeniesione do `<pole>_dopisek` bez utraty treści** (telefon_dopisek 516,
faks_dopisek 182) — kontrola liter pilnuje, że nic z pola źródłowego nie ginie
(zarzut 3, test w `test_telefon.py`). Dodane strefy 26 i 47 (numery Policji nie są
mylone z komórkowymi); numery już kanoniczne nie są przeliczane. 1267 pól z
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
