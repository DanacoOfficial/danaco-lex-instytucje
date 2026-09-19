---
name: CZESC-6
description: Raport wykonania części 6 planu naprawczego — wyszukiwarka i kontrakt asystenta
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport wykonawcy części 6
---

# Część 6 — Wyszukiwarka i kontrakt asystenta

Gałąź `naprawa/6-wyszukiwarka`, katalog pracy `.galezie/czesc-6`, od rewizji
`a4ba596`. Kontrola: `ruff check kod produkcja` → All checks passed;
`shellcheck kod/szukaj/bieg_wydajnosci.sh` → czysto. Testy części:
`/danaco/programy/srodowiska/narzedzia/bin/pytest -q kod/szukaj/testy/
kod/eksport/testy/ produkcja/usluga/testy/` → **156 passed** (na kopii bazy
produkcyjnej wykonanej wedle K1). Miernik na kopii bazy:
`python3 kod/szukaj/kontrola_trafnosci.py --baza produkcja/biezaca/instytucje.db
--odniesienie kod/szukaj/odniesienie-trafnosci.json` → **MRR 95,7 %, P@5 98,9 %,
czystość 100 %, cisza 100 %**, wobec odniesienia +0,000 (brak regresji).

## Pozycje planu

| nr | stan | dowód |
|---|---|---|
| 39 | wykonane | `pole=` w `/szukaj` i `/eksport`; wzory w `kod/szukaj/wzory.py` (NIP/REGON z cyfrą kontrolną, TERYT, telefon, e-mail); wpis niezgodny → 400 z komunikatem o wzorze; testy `test_wzory.py`, `test_czesc6.py::test_filtr_*` |
| 40 | wykonane | okno wymaga dopasowania każdego słowa do nazwy; słowo niepasujące w `slowa_niepasujace` + komunikat „brak pozycji w bazie"; `test_czesc6.py::test_slowo_niepasujace_jest_wskazane` |
| 41 | wykonane | `wlasciwosc.wlasciwe` schodzi z „wysoka" na „średnia" z uwagą przy niezgodnym województwie; `test_czesc6.py::test_pewnosc_schodzi_przy_niezgodnym_wojewodztwie` |
| 42 | wykonane | trasa `/slownik` i `asystent.slownik` usunięte; manifest bez `slownik_rodzajow`; zasada nadrzędna „fakty z bazy"; `ASYSTENT.md` przepisany; `test_asystent.py::test_slownik_wycofany_z_kontraktu` |
| 43 | wykonane | okno tylko po nazwie (`NazwaIndeks`); formy potoczne wyjęte ze skrótów; `test_czesc6.py::test_forma_potoczna_daje_brak_pozycji`, `test_okno_szuka_wylacznie_po_nazwie` |
| 44 | wykonane | `podpowiedzi` uwzględnia wcześniejsze człony, sufit kandydatów `KROTNOSC_KANDYDATOW_PODPOWIEDZI × limit` (ponad dawne 40), droga zapasowa przez `slowa_pelne` gdy brak `przedrostki_nazw`; wyniki niosą id publiczne; klasa `podpowiedz` w mierniku |
| 45 | wykonane | premia za kolejność na rdzeniach `_kolejnosc_w_nazwie` (`PREMIA_KOLEJNOSCI`) |
| 47 | wykonane | `podpowiedz_obszar` przy nazwie w wielu miejscowościach; `test_czesc6.py::test_podpowiedz_obszaru_przy_nazwie_w_wielu_miastach` |
| 48 | wykonane | miernik przepisany (`zapytania_kontrolne.jsonl`): potoczne i literówki niepasujące → cisza, rodzina odmiana-miejscowości oczekuje wyników, 7 nowych klas (filtr-nip/regon/teryt/nazwisko, podpowiedz, obszar-filtr, okno-miasto), objęcie `/podpowiedz` i filtrów jawnych; odniesienie przeliczone |
| 15 (wystawienie) | wykonane | `sciezka_odwolawcza` wystawia `termin_zaskarzenia` przy każdym kroku (join po `tryb` z `terminy_zaskarzenia`); tryb bez wiersza → `null`; `test_czesc6.py::test_termin_wystawiony_przy_kroku` |
| 37 | częściowo | filtry NIP/REGON/TERYT/nazwisko korzystają z kolumn i istniejącego indeksu `i_osoby_nazwisko`; **założenie indeksów na kolumny (`wojewodztwo`, `powiat`, `grupa`, `podgrupa`, `nip`, `regon`, TERYT) i zastąpienie `i_sciezki_inst` należy do schematu — część 4** (patrz „Zmiany wymagane u innych") |
| 50 | wykonane | `postacie.wykaz_csv`: sześć kolumn wypełnionych przez `karty_do_wykazu`, zabezpieczenie przed formułą arkusza, kolumna `zrodlo`, znak wydawcy w nagłówku; eksport wliczany do budżetu (`odnotuj_karte`); `test_postacie.py::test_csv_*` |
| 52 | wykonane | otwarcie „Znajdź urząd" używa parametru `kod`, nie `gmina`; `asystent.OTWARCIA` |
| 54 | wykonane | biała lista `kod/szukaj/wydawane.py` odcina pola pochodzenia i wewnętrzne, zostawia znak wydawcy; `test_wydawane.py` |
| 55 | wykonane | `WYSZUKIWARKA.md` rozdz. 5 wymienia komplet tras (w tym `/eksport`, `/narzedzia`, `/otwarcia`), bez `/slownik` |
| 56 | wykonane | filtr nazwiska opisany jako jawny (`pole=imie_nazwisko`, `/komornicy?nazwisko=`) w `ASYSTENT.md` rozdz. 3 |
| 102 (pole) | częściowo | usługa wydaje pojedyncze pole `zrodlo_domena` do stopki, z ochroną (nigdy pośrednik); **dopóki bieg części 3 nie zapisze źródła instytucjonalnego przy wartościach, pole jest puste** — stopka obowiązkowa od 27.12.2026; `test_wydawane.py::test_stopka_zrodla_nie_bierze_posrednika` |
| 58 (niekolejne id, płytkie stronicowanie) | wykonane | `kod/szukaj/identyfikatory.py` (Feistel 24-bit, base32) — id publiczne w każdej odpowiedzi, dekodowane na wejściu; płytki `MAKS_OFFSET`; eksport wliczany do budżetu; `test_identyfikatory.py`, `test_trasy.py::test_karta_wydaje_identyfikator_publiczny` |
| bieg_wydajnosci.sh z wytwor/ | wykonane | raport do `ROBOCZE/szukaj/WYDAJNOSC.md` (ścieżka z `kod/ustawienia.py`, fallback `robocze/`); id próby brany z wyniku `/szukaj`; shellcheck czysto |
| WYSZUKIWARKA.md, ASYSTENT.md | wykonane | oba przepisane w całości wedle ustaleń z 19.09.2026 |

## Wywołania ochrony (K4)

`api_szukaj.py` woła (import warunkowy `ochrona`, moduł pisze część 7):
- `ochrona.sprawdz(zadanie)` na wejściu każdego żądania z danymi; `zadanie` to
  słownik `{"uzytkownik", "adres", "trasa", "parametry", "naglowki"}`; zwrot
  `None` przepuszcza, trójka `(kod, naglowki, tresc)` jest odpowiedzią;
- `ochrona.odnotuj_karte(uzytkownik, id_publiczny)` po wydaniu karty przez
  `/instytucja` i każdej karty w `/eksport`.
Tożsamość użytkownika: nagłówek `X-Danaco-Uzytkownik`, inaczej adres klienta.

## Zmiany wymagane u innych

1. **Część 4 — `produkcja/usluga/schemat.sql` (pkt 37):** założyć indeksy na
   `karty(wojewodztwo)`, `karty(powiat)`, `karty(grupa)`, `karty(podgrupa)` oraz
   `karty(nip)`, `karty(regon)`, `karty(teryt_siedziby)`, `karty(teryt_jednostki)`
   — wykorzystywane przez filtry `pole=`; zastąpić `i_sciezki_inst` indeksem
   pokrywającym. Indeks `i_osoby_nazwisko` już istnieje (filtr nazwiska).
2. **Część 4 — schemat/potok (pkt 102):** dodać kolumnę źródła instytucjonalnego
   przy karcie (nazwa robocza `zrodlo_domena`) albo śledzenie źródła per wartość;
   usługa czyta `rekord["zrodlo_domena"]` i wydaje samą domenę. Dziś kolumny brak,
   więc pole stopki jest puste (bezpiecznie).
3. **Część 3 (pkt 102):** zapisywać domenę źródła instytucjonalnego danych
   kontaktowych (dane.gov.pl albo strona instytucji), nigdy serwisu
   pośredniczącego — wtedy stopka się zapełni.
4. **Część 5 (pkt 15 treść):** uzupełnić 11 brakujących trybów w
   `terminy_zaskarzenia` (dziś 12 707 kroków ścieżek ma tryb bez wiersza terminu);
   usługa wystawi je automatycznie, gdy się pojawią.
5. **Część 2 — `kod/ustawienia.py`:** udostępnić `ROBOCZE`; `bieg_wydajnosci.sh`
   już go czyta (z fallbackiem `robocze/`).
6. **Część 7 — `produkcja/usluga/ochrona.py`:** dostarczyć `sprawdz` i
   `odnotuj_karte` wedle interfejsu wyżej; `api_szukaj.py` sam je podłączy.

## Kroki dla agenta scalającego

- Po scaleniu części 4 i 7 przebudować bazę i uruchomić ponownie
  `pytest` części 6 oraz miernik z `--odniesienie` — powinny pozostać zielone.
- `NazwaIndeks` i indeks publicznych id są liczone w usłudze, nie w bazie —
  przebudowa bazy ich nie dotyczy.
- Odniesienie trafności (`kod/szukaj/odniesienie-trafnosci.json`) jest przeliczone
  dla nowego silnika; nie nadpisywać starą wersją.

## Kroki wymagające decyzji Operatora

- **Odstępstwo od dosłownego brzmienia pkt 48 — rodzina „nazwisko".** Plan każe
  „nazwiska w oknie bez filtru" dawać „brak pozycji". Zachowaliśmy jednak wynik
  dla nich, bo `WYMAGANIA-STALE.md` 5.2 (nadrzędne) wprost dopuszcza nazwę
  będącą imieniem i nazwiskiem (kancelaria komornicza), a zapytania kontrolne tej
  rodziny wskazują właśnie kancelarie z nazwiskiem w nazwie. Okno znajduje więc
  kancelarię po nazwie; szukanie instytucji po nazwisku jej urzędnika (spoza
  nazwy) daje „brak". Do potwierdzenia przez Operatora.
- **Oboczność ą/ę w oknie.** Stemmer nie sprowadza „urzędu" do „urząd" (ą/ę),
  więc dopełniacz „urzędu miasta krakowa" w oknie nie trafia (mianownik „urząd"
  trafia). Przypadki, którym stemmer obcina człon rdzenia jak końcówkę (Radom),
  ratuje dopasowanie przedrostkowe na formie surowej. Pełne zniesienie oboczności
  ą/ę wymagałoby zmiany reguł rdzeniowania w `normalizacja.py` i przebudowy
  indeksu (koordynacja z częścią 4) — do decyzji, czy warto.
- **Stopka źródła (pkt 102)** zapełni się dopiero po dostarczeniu źródła
  instytucjonalnego przez część 3; obowiązkowa najpóźniej od 27.12.2026.
