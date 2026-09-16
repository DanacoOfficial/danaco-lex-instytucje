# Podstawa prawna właściwości karty — raport z zadania 2.3

Klucz agenta: `podstawy_prawne`. Praca na kopii `.danaco/robocze/podstawy.db`
(zrzut produkcji z 2026‑09‑16). Produkcji nie tknięto zapisem.

## Co zbudowano

| plik | rola |
| --- | --- |
| `kod/podstawy/eli.py` | odczyt metadanych i treści aktu z API ELI Sejmu; adres API z argumentu `--api` albo ze zmiennej `DANACO_ELI_API`, ścieżka do Tiki z `--tika` albo `DANACO_TIKA`; pamięć podręczna aktów na dysku |
| `kod/podstawy/wypis.py` | wypis organów wymienionych w akcie wraz z jednostką redakcyjną oraz odczyt daty wejścia w życie z przepisu końcowego |
| `kod/podstawy/przypisz_podstawy.py` | wiązanie kart z aktami i zapis tabeli `podstawy_prawne`; sprawozdanie z przebiegu |
| `kod/podstawy/testy/` | 14 testów na bazie syntetycznej i na tekście złożonym jak w Dzienniku Ustaw |

Zmiany w istniejącym kodzie:

- `kod/scalanie/scal_bazy.py` — tabela `podstawy_prawne` i indeks `i_podst_inst`
  w stałej `SCHEMAT`, nazwa tabeli w krotce `WARSTWA_SCALONA` (schemat przetrwa
  przebudowę bazy);
- `kod/szukaj/silnik.py` — funkcja `podstawy_prawne` i pole `podstawy_prawne`
  w karcie zwracanej przez `silnik.karta` (a więc w `/instytucja`);
- `kod/podglad/zbuduj_podglad.py` — te same dane w pliku karty i osobna sekcja
  „Podstawa prawna właściwości” w podglądzie;
- `kod/aktualizacja/zrodla.tsv` — dopisany wiersz Dz.U. 2026 poz. 492.

Uruchomienie:

```
python3 kod/podstawy/przypisz_podstawy.py .danaco/robocze/podstawy.db \
    --pamiec <katalog pamięci podręcznej> --sprawozdanie <plik.json>
```

Krok należy stawiać **po** korektach (`kod/korekty/nanies.py`): korekta
`teryt_i_dublety` scala karty‑dublety i przepina do nich wiersze tabel
podrzędnych, a `podstawy_prawne` nie ma w jej wykazie tabel. Postawiony po
korektach krok widzi identyfikatory ostateczne i problem znika.

## Tabela `podstawy_prawne`

Klucz główny: `(instytucja_id, eli, jednostka_redakcyjna)`. Kolumny: `eli`,
`tytul`, `adres_publikacyjny`, `rocznik`, `pozycja`, `data_ogloszenia`,
`data_wejscia_w_zycie`, `zrodlo_daty`, `status`, `w_mocy`,
`tekst_jednolity_dla`, `zakres`, `nazwa_w_akcie`, `pobrano`.

`nazwa_w_akcie` niesie brzmienie, pod którym akt wymienia organ — to ono jest
dowodem powiązania i pozwala je sprawdzić bez powtarzania parsowania.
Silnik i podgląd wydają wyłącznie wiersze z `w_mocy = 1`.

## Akty i zasilenie

| akt | jednostka | kart | zakres |
| --- | --- | --- | --- |
| Dz.U. 2026 poz. 492 (t.j. rozp. MS z 28.12.2018) | § 1 / § 2 / § 3 | 377 | siedziba i obszar właściwości |
| Dz.U. 2026 poz. 351 (t.j. rozp. MS z 2016) | § 2 / § 3 / § 4 | 423 | siedziba i obszar właściwości |
| Dz.U. 2024 poz. 785 (t.j. rozp. Prezydenta RP z 2003) | § 1 | 16 | siedziba i obszar właściwości |
| Dz.U. 2022 poz. 361 (t.j. rozp. MRiF z 24.02.2017) | załącznik nr 2 lp. N | 380 | siedziba i obszar właściwości |
| Dz.U. 2026 poz. 395 (nowelizacja) | § 1 (załącznik nr 2 lp. 319) | 1 | obszar właściwości |

Razem 1197 wierszy na 1196 kartach (jedna karta — Urząd Skarbowy w Nowym
Mieście Lubawskim — ma tekst jednolity i nowelizującą go zmianę lp. 319).

Pokrycie po rodzajach: sądy apelacyjne 11/11, okręgowe 47/47, rejonowe 319/319,
WSA 16/16, urzędy skarbowe 380/380, prokuratury regionalne 11/11, okręgowe
47/49, rejonowe 365/369.

**Rozporządzenie o sądach powszechnych nie było wskazane w zleceniu ani
w `zrodla.tsv`** — `zrodla.tsv` wymieniał trzy akty, a żaden nie dotyczył sądów
powszechnych. Akt odnaleziono wyszukiwarką ELI; jest to tekst jednolity
z 2 kwietnia 2026 r., nowszy od wcześniejszego (Dz.U. 2025 poz. 925, status
„wygaśnięcie aktu”).

## Na czym stoi sprawdzalność

Powiązania nie wyprowadzono z rodzaju karty. Z tekstu ogłoszonego w Dzienniku
Ustaw wypisano organy wymienione z nazwy i związano kartę tylko wtedy, gdy jej
nazwa odpowiada nazwie z aktu. Liczby wypisu zgadzają się z liczbami kart co do
jednego: 11 + 47 + 319 sądów, 11 + 46 + 358 prokuratur, 16 WSA, 380 urzędów
skarbowych. Zgodność w obie strony (żadna nazwa z aktu bez karty) jest sama
w sobie kontrolą parsera.

Do wydobycia tekstu z PDF użyto Tiki — Dziennik Ustaw wydaje akty wyłącznie
w PDF, `textHTML` w API jest fałszem dla wszystkich pięciu aktów.

## Luki i granice poprawności

1. **Sześć kart prokuratur bez podstawy.** Prokuratura Okręgowa w Lublinie
   Ośrodek Zamiejscowy w Białej Podlaskiej i w Chełmie; Prokuratura Rejonowa
   w Ostródzie OZ w Morągu, w Przysusze OZ w Szydłowcu, w Szubinie OZ w Żninie;
   Prokuratura Rejonowa Szczecin‑Niebuszewo Dział ds. wojskowych. Rozporządzenie
   wymienia jednostkę macierzystą, ośrodka zamiejscowego i działu — nie.
   Przypisanie aktu ośrodkowi „bo dotyczy jednostki macierzystej” byłoby
   wnioskiem, nie odczytem, więc go nie wprowadzono.
2. **Data wejścia w życie tekstu jednolitego to data aktu pierwotnego.** Dla
   czterech tekstów jednolitych API nie podaje `entryIntoForce`; odczytano ją
   z przepisu końcowego rozporządzenia (2019‑01‑01, 2016‑03‑04, 2004‑01‑01,
   2017‑03‑01), co zapisano w `zrodlo_daty` jako „treść aktu”. **To data wejścia
   w życie rozporządzenia w brzmieniu pierwotnym, nie data, od której obowiązuje
   konkretna pozycja wykazu.** Najlepiej widać to na WSA w Gorzowie Wlkp.
   i w Kielcach: obie mają zapisane 2004‑01‑01, a powstały nowelizacją z 13
   sierpnia 2004 r. (weszła w życie 11 września 2004 r.). Daty wejścia w życie
   poszczególnych pozycji wykazu nie ustalono i nie wpisano.
3. **Uchylenie i tekst jednolity.** Zapisano `status`, `w_mocy` (z pola
   `inForce`) i `tekst_jednolity_dla`. Nie ma mechanizmu, który zauważy, że akt
   został uchylony po dacie `pobrano` — trzeba powtarzać krok z `--odswiez`.
   Do kontroli świeżości (`kod/aktualizacja/sprawdz_swiezosc.py`) tego nie wpięto.
4. **Poza zasileniem zostały:** Sąd Najwyższy, Naczelny Sąd Administracyjny,
   sądy wojskowe, izby administracji skarbowej (załącznik nr 1 tego samego
   rozporządzenia), urzędy celno‑skarbowe (załącznik nr 3), Krajowa Informacja
   Skarbowa (§ 2), Wydziały Zamiejscowe Prokuratury Krajowej (§ 1 Dz.U. 2026
   poz. 351) i cała reszta katalogu. Trzy pierwsze pozycje mają podstawę
   w ustawie, nie w rozporządzeniu, i wymagają osobnego rozstrzygnięcia;
   pozostałe to prosty przyrost tego samego parsera.
5. **Zakres powiązania jest jednakowy dla całego aktu**, bo wszystkie cztery
   akty ustalają w jednym przepisie siedzibę i obszar właściwości łącznie.
   Wyjątkiem jest nowelizacja Dz.U. 2026 poz. 395, która zmienia sam zasięg —
   ma zapisane `obszar właściwości`.
6. **Dywiz z łamania wiersza.** Po wydobyciu tekstu z PDF nie zawsze da się
   odróżnić dywiz nazwy własnej od znaku przeniesienia. Rozstrzygnięcie w
   `eli.ujednolic` jest tylko prawdopodobne, dlatego dopasowanie nazw porównuje
   postać pozbawioną znaków niealfanumerycznych — dla powiązań kart ten problem
   jest zneutralizowany, ale zapisana `nazwa_w_akcie` może w pojedynczych
   przypadkach nieść dywiz postawiony przez skład, nie przez ustawodawcę.
7. **Bramki wdrożeniowe nie wiedzą o nowej tabeli.** `kod/aktualizacja/test_bazy.py`
   (stała `WYMAGANE`) i `kod/kontrola/sprawdz_scalenie.py` (`WARSTWA_SCALONA`)
   mają własne wykazy tabel; świadomie ich nie ruszono, bo są bramką wejścia na
   produkcję poza zakresem tego zadania. Dopisanie `podstawy_prawne` do obu
   wykazu wyłapałoby zniknięcie warstwy przy przebudowie.

## Kontrola

- `pytest kod` — 58 testów zielonych (w tym 14 nowych).
- `ruff check --select F,E9,B` na `kod/podstawy`, `scal_bazy.py`, `silnik.py`,
  `zbuduj_podglad.py` — czysto.
- Podgląd zbudowany z kopii roboczej: 1196 kart niesie sekcję podstawy prawnej;
  `node --check` na wygenerowanym `podglad.js` — bez błędów.
