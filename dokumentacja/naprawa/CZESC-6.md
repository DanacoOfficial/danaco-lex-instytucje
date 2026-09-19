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
kod/eksport/testy/ produkcja/usluga/testy/` → **175 passed** (po rundzie poprawek;
pełny zestaw w katalogu pracy → **321 passed**; na kopii bazy produkcyjnej wedle
K1). Miernik na kopii bazy:
`python3 kod/szukaj/kontrola_trafnosci.py --baza produkcja/biezaca/instytucje.db
--odniesienie kod/szukaj/odniesienie-trafnosci.json` → **MRR 95,9 %, P@5 98,9 %,
czystość 100 %, cisza 100 %**, wobec odniesienia +0,000 (brak regresji). Wobec
odniesienia z `a4ba596` (inny zbiór zapytań, inny silnik) MRR 0,966 → 0,959;
miernik liczy pierwszą trafną pozycję, więc różnica to skutek przepisania rodzin
„miejscowosc" i „nazwisko", nie utrata trafności okna.

## Pozycje planu

| nr | stan | dowód |
|---|---|---|
| 39 | wykonane | `pole=` w `/szukaj` i `/eksport`; wzory w `kod/szukaj/wzory.py` (NIP/REGON z cyfrą kontrolną, TERYT, telefon, e-mail); wpis niezgodny → 400 z komunikatem o wzorze; testy `test_wzory.py`, `test_czesc6.py::test_filtr_*` |
| 40 | wykonane | okno wymaga dopasowania każdego słowa do nazwy; słowo niepasujące w `slowa_niepasujace` + komunikat „brak pozycji w bazie"; `test_czesc6.py::test_slowo_niepasujace_jest_wskazane` |
| 41 | wykonane | `wlasciwosc.wlasciwe` schodzi z „wysoka" na „średnia" z uwagą przy niezgodnym województwie; `test_czesc6.py::test_pewnosc_schodzi_przy_niezgodnym_wojewodztwie` |
| 42 | wykonane | trasa `/slownik` i `asystent.slownik` usunięte; manifest bez `slownik_rodzajow`; zasada nadrzędna „fakty z bazy"; `ASYSTENT.md` przepisany; `test_asystent.py::test_slownik_wycofany_z_kontraktu` |
| 43 | wykonane | okno tylko po nazwie (`NazwaIndeks`); formy potoczne wyjęte ze skrótów; `test_czesc6.py::test_forma_potoczna_daje_brak_pozycji`, `test_okno_szuka_wylacznie_po_nazwie` |
| 44 | wykonane | `podpowiedzi` uwzględnia wcześniejsze człony; gdy kandydaci z `przedrostki_nazw` (sufit kart na przedrostek `SUFIT_NA_PRZEDROSTEK`, część 4) nie spełniają wcześniejszych członów, droga zapasowa dobiera kartę z `NazwaIndeks` po surowym przedrostku zawężonym członami; przy braku tablicy — z `slowa_pelne`; wyniki niosą id publiczne; klasa `podpowiedz` w mierniku |
| 45 | wykonane | premia za kolejność na rdzeniach `_kolejnosc_w_nazwie` (`PREMIA_KOLEJNOSCI`) |
| 47 | wykonane | `podpowiedz_obszar` przy nazwie w wielu miejscowościach; `test_czesc6.py::test_podpowiedz_obszaru_przy_nazwie_w_wielu_miastach` |
| 48 | wykonane | miernik przepisany (`zapytania_kontrolne.jsonl`): potoczne i literówki niepasujące → cisza, rodzina odmiana-miejscowości oczekuje wyników, 7 nowych klas (filtr-nip/regon/teryt/nazwisko, podpowiedz, obszar-filtr, okno-miasto), objęcie `/podpowiedz` i filtrów jawnych; odniesienie przeliczone |
| 15 (wystawienie) | wykonane | `sciezka_odwolawcza` wystawia `termin_zaskarzenia` przy każdym kroku (join po `tryb` z `terminy_zaskarzenia`); tryb bez wiersza → `null`; `test_czesc6.py::test_termin_wystawiony_przy_kroku` |
| 37 | częściowo | filtr nazwiska korzysta z indeksu `i_osoby_nazwisko` (EXPLAIN QUERY PLAN bez `SCAN osoby`), NIP/REGON z `i_inst_nip`/`i_inst_regon` (**istnieją i są używane**); **założenie indeksów na kolumny obszaru (`wojewodztwo`, `powiat`, `grupa`, `podgrupa`) i na `teryt_jednostki`, `teryt_miejscowosci` oraz zastąpienie `i_sciezki_inst` należy do schematu — część 4** (patrz „Zmiany wymagane u innych") |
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
- `ochrona.odnotuj_karte(uzytkownik, id_publiczny)` po wydaniu karty. Wliczane
  są wszystkie trasy niosące dane kontaktowe kart: `/instytucja`, każda karta
  `/eksport` (blok, vCard, wykaz CSV) oraz karty w wynikach `/szukaj`
  i `/najblizej` (przez `_odnotuj_karty`). Podpowiedzi (`/podpowiedz`) nie liczą
  się do budżetu — niosą tylko nazwę, miejscowość, rodzaj i id. `id_publiczny`
  jest zawsze kanoniczny (`identyfikatory.publiczny(wewnetrzny)`), ten sam, który
  wyszedł w odpowiedzi — warianty zapisu parametru `id` (małe litery, wiodące
  zero base32) trafiają w jeden wpis.

Tożsamość użytkownika: nagłówek `X-Danaco-Uzytkownik` przyjmowany **wyłącznie**
przy ustawionym `DANACO_SZUKAJ_TOKEN` (żądanie dociera tu po sprawdzeniu tokenu,
więc nagłówek jest wiarygodny); bez tokenu tożsamością jest adres klienta, bo
inaczej dowolny klient podmieniałby identyfikator i zerował budżet. Część 7
dobiera budżet według tego kontraktu (K4).

## Zmiany wymagane u innych

1. **Część 4 — `produkcja/usluga/schemat.sql` (pkt 37):** założyć indeksy na
   `karty(wojewodztwo)`, `karty(powiat)`, `karty(grupa)`, `karty(podgrupa)` oraz
   `karty(teryt_jednostki)` i `karty(teryt_miejscowosci)` — filtr TERYT pyta o trzy
   kolumny (`teryt_siedziby`, `teryt_jednostki`, `teryt_miejscowosci`), a indeks jest
   dziś tylko na siedzibie. Zastąpić `i_sciezki_inst` indeksem pokrywającym.
   Indeksy `i_osoby_nazwisko` (filtr nazwiska), `i_inst_nip` i `i_inst_regon`
   (filtry NIP/REGON) **już istnieją i są używane** — nie zakładać ich ponownie.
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
7. **Część 4 — `kod/scalanie/scal_bazy.py` (zarzut 3):** `SUFIT_NA_PRZEDROSTEK`
   ogranicza liczbę kart na jeden przedrostek w tablicy `przedrostki_nazw`; droga
   zapasowa podpowiedzi omija ten sufit przez `NazwaIndeks`, ale sam sufit i jego
   wartość rozstrzyga schemat scalenia — utrzymać przy wartości, na której droga
   zapasowa jest sprawdzona.
8. **Części 1, 4, 8 — słownik rodzajów (zarzut 7):** moduł
   `kod/szukaj/slownik_rodzajow.py` (źródło opisów) usunięto w tej części, więc
   **część 4** wyjmuje `slownik_asystenta` z `KOLEJNOSC` w `kod/korekty/nanies.py`,
   **część 8** kasuje `kod/korekty/slownik_asystenta.py` (importuje usunięty moduł)
   i opis trasy `/slownik` w `README.md:79`, a **część 1** wyjmuje `opisy_rodzajow`
   z wykazu tabel bramki.
9. **Część 7 (pkt 39, 54):** w podglądzie/froncie dodać panel „Filtry zaawansowane"
   (jawny `pole=` dla NIP, REGON, TERYT, telefonu, e-maila, nazwiska — wpis wymuszony
   wzorem, bez przekształcania) oraz białą listę pól w podglądzie karty (te same
   zasady co `wydawane.karta`: bez pól pochodzenia, wewnętrznych i liczbowych id).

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
- **Stopka źródła (pkt 102)** zapełni się dopiero po dostarczeniu źródła
  instytucjonalnego przez część 3; obowiązkowa najpóźniej od 27.12.2026.

## Weryfikacja — runda 1: do poprawy

Weryfikator części 6, 19.09.2026. Sprawdzona rewizja `94017a4` gałęzi
`naprawa/6-wyszukiwarka` wobec `a4ba596`. **Werdykt: do poprawy.**

### Co sprawdzono i z jakim wynikiem

- **Zakazy K2 — bez naruszeń.** `git rev-parse main` → `a4ba596…`, `git status --short`
  w katalogu głównym — pusto; `sha256sum produkcja/biezaca/instytucje.db` →
  `ea15f534…29fd1`; `ExecMainStartTimestamp` obu usług bez zmian
  (`Fri 2026-09-18 14:48:16 UTC`, `Fri 2026-09-18 14:47:35 UTC`). Zmienione pliki
  (`git diff --name-only a4ba596..HEAD`, 23) należą wyłącznie do części 6 wedle K3;
  danych instytucji w gicie brak. Pięć zmienionych plików `robocza/zrodla/…` jest
  niezatwierdzonych i ma tę samą zmianę we wszystkich katalogach pracy (znacznik
  czasu założenia katalogów, 03:10:58) — nie jest to praca wykonawcy.
- **Testy — zielone.** Na świeżej kopii bazy wedle K1: pełny zestaw w katalogu
  pracy `pytest -q` → **302 passed**; zestaw części (`kod/szukaj/testy/
  kod/eksport/testy/ produkcja/usluga/testy/`) → **156 passed**, bez pominięć;
  `ruff check kod produkcja` → All checks passed; `shellcheck
  kod/szukaj/bieg_wydajnosci.sh` → czysto; `bieg_wydajnosci.sh` uruchomiony na
  usłudze próbnej (port 18796) zapisał raport do `robocze/szukaj/WYDAJNOSC.md`
  (usunięty po próbie).
- **Miernik — odtworzony:** MRR 95,7 %, P@5 98,9 %, czystość i cisza 100 %.
  Porównanie „+0,000" jest jednak porównaniem z odniesieniem przeliczonym tym samym
  silnikiem; wobec odniesienia z `a4ba596` MRR spadło z 0,966 do 0,957. Miernik
  liczy wyłącznie pierwszą trafną pozycję, więc nie widzi utraty kompletności
  opisanej niżej (zarzuty 1 i 2).

Pomocnicze wywołanie silnika w zarzutach (z katalogu pracy, na kopii bazy):

```bash
P='import sys; sys.path.insert(0,"kod/szukaj"); import silnik; b=silnik.polacz("produkcja/biezaca/instytucje.db")'
```

### Ocena pozycji

| nr | ocena | uzasadnienie w skrócie |
|---|---|---|
| 39 | częściowo | wzory NIP/REGON/TERYT i komunikaty 400 działają; filtr `imie_nazwisko` gubi nazwiska z polskimi znakami i pomija imię; wzór telefonu nie wynika z planu numeracji (zarzut 4) |
| 40 | częściowo | słowo spoza nazw jest wskazywane; słowa w innej odmianie są uznawane za niepasujące albo dają pustkę (zarzut 1) |
| 41 | zgodne | pewność schodzi na „średnia" przy innym województwie organu — uwaga niżej |
| 42 | częściowo | trasa i narzędzie usunięte, `ASYSTENT.md` przepisany; opisy rodzajów z nazwami potocznymi zostały w potoku (zarzut 7) |
| 43 | częściowo | okno po nazwie działa, „skarbówka", „pośredniak", „magistrat" dają brak; regresja odmiany (zarzut 1), trafienia przypadkowe torem przedrostkowym (zarzut 8) |
| 44 | niezgodne | funkcja `podpowiedzi` identyczna z `a4ba596`; sufit 40 kart na przedrostek nadal wiąże, brak drogi zapasowej (zarzut 3) |
| 45 | zgodne | premia `PREMIA_KOLEJNOSCI` liczona na rdzeniach (`_kolejnosc_w_nazwie`) |
| 47 | zgodne | `podpowiedz_obszar` przy wyniku ponad stronę z ≥ 3 miejscowościami |
| 48 | niezgodne | rodzina „miejscowosc" nieprzepisana, zapytanie odmiany podmienione na mianownik, oczekiwania rodziny „nazwisko" niezgodne z 5.2 (zarzut 2) |
| 15 | zgodne | `termin_zaskarzenia` przy każdym kroku; 12 707 kroków w 11 trybach bez wiersza — potwierdzone zapytaniem |
| 37 | częściowo | indeksy kolumn — słusznie część 4; ale filtr nazwiska nie korzysta z `i_osoby_nazwisko` (SCAN), wbrew raportowi (zarzut 4) |
| 50 | zgodne | 6 kolumn wypełnionych, ochrona przed formułą, `zrodlo`, znak w nagłówku, wykaz wliczany do budżetu |
| 52 | zgodne | otwarcie z parametrem `kod` |
| 54 | częściowo | biała lista tylko na poziomie głównym karty; struktury zagnieżdżone i `/katalog` wydają pola pochodzenia i wewnętrzne (zarzut 5) |
| 55 | zgodne | 11 tras w `WYSZUKIWARKA.md` rozdz. 5 zgodnych z `PARAMETRY` |
| 56 | zgodne | opis w `ASYSTENT.md` rozdz. 3 |
| 102 | częściowo | pole `zrodlo_domena` wydawane, puste — przyczyna zewnętrzna prawdziwa (brak kolumny i źródła, części 3 i 4) |
| 58 | częściowo | Feistel i płytkie stronicowanie działają; wewnętrzny numer karty wycieka w komórkach (zarzut 5); wady wpięcia ochrony (zarzut 6) |
| `bieg_wydajnosci.sh` | zgodne | raport do `ROBOCZE`, id z wyniku `/szukaj`, uruchomiony |
| `WYSZUKIWARKA.md` / `ASYSTENT.md` | częściowo | `ASYSTENT.md` zgodny; `WYSZUKIWARKA.md` twierdzi rzeczy nieprawdziwe (zarzut 9) |

### Zarzuty

**1. Okno nie trafia w odmianę z obocznością — regresja wobec `a4ba596` (pkt 40, 43;
`WYMAGANIA-STALE.md` 5.2 „słowa w dowolnej kolejności i odmianie").**
`python3 -c "$P; [print(q, silnik.szukaj(b,q)[0]) for q in ('urzędy skarbowe','urzędu miasta krakowa','urzędu skarbowego w krakowie','sąd rejonowy sopot','sąd rejonowy białystok','sąd okręgowy zielona góra','komendy miejskiej policji w sopocie','urzędy gmin','urzędzie skarbowym w cieszynie')]"`
→ dziś każde **0** (w `a4ba596`: 2959, 11, 43, 6, 30, 3, 2, …). `Sopot` → 2 karty,
choć 18 kart ma w nazwie „w Sopocie" (m.in. 9077, 8594, 16479); `Białegostoku` →
„Brak pozycji w bazie: »bialegostoku« nie pasuje do żadnej nazwy" — nieprawda.
**Oczekiwane:** wynik niepusty z właściwą kartą na czele (5742 „Urząd Miasta
Krakowa", 9077 „Sąd Rejonowy w Sopocie", 8864 „Sąd Rejonowy w Białymstoku",
8828 „Sąd Okręgowy w Zielonej Górze", 16479 „Komenda Miejska Policji w Sopocie";
„urzędy skarbowe" → urzędy skarbowe), `Sopot` → wszystkie karty z Sopotem w nazwie
w dowolnej formie. To nie jest „decyzja Operatora": 5.2 jest rozstrzygnięte,
`normalizacja.py` leży w `kod/szukaj/` (plik części 6 wedle K3), a `NazwaIndeks`
buduje usługa, więc naprawa nie wymaga przebudowy indeksu w bazie ani części 4.
Test na każdą z powyższych par.

**2. Miernik nie odzwierciedla nowych zasad i ukrywa zarzut 1 (pkt 48).**
(a) Zapytanie rodziny „odmiana" `urzędu miasta krakowa` zamieniono na mianownik
`urząd miasta krakowa` — przywrócić dopełniacz z oczekiwaniem `[5742]`.
(b) Rodzina „miejscowosc" (Cieszyn, Sopot, Zakopane, Gniezno, Malbork) nie została
przepisana, choć plan wprost to nakazuje: nadal oczekuje wszystkich instytucji miasta,
także bez miasta w nazwie (np. 23627 „Kancelaria notarialna: Brachaczek Michalina");
`Sopot` dziś znajduje 2 z 30 oczekiwanych, a MRR pokazuje 100 %. Okno ma oczekiwać
kart z miastem w nazwie; komplet miasta — zapytania z `"filtry": {"miejscowosc": …}`.
(c) Rodziny „nazwisko" i „brzegowy-nazwisko" mają oczekiwania bez zmian i zawierają
instytucje, w których nazwisko nosi wyłącznie urzędnik: `Kowalski` → 5514, 5653
(Starostwo Powiatowe w Słupcy), 8644; `Nowak` → 8843, 8960; `Wiśniewski` → 2507,
10506; `Zieliński` → 8801, 8873. Twierdzenie raportu, że rodzina „wskazuje właśnie
kancelarie z nazwiskiem w nazwie", jest nieprawdziwe. Oczekiwania okna — tylko karty
z nazwiskiem w nazwie, karty urzędników w `zakazane`.
**Sprawdzenie:** dla każdego zapytania okna z listą `oczekiwane` każda oczekiwana karta
ma w nazwie wszystkie słowa zapytania (w dowolnej odmianie), a każda oczekiwana karta
pada w pierwszych 200 wynikach `silnik.szukaj` — skrypt kontrolny w teście.
Porównanie z odniesieniem opisać uczciwie (0,966 → 0,957 wobec `a4ba596`).

**3. `/podpowiedz` bez zmian (pkt 44).** `podpowiedzi()` jest identyczna z `a4ba596`.
`python3 -c "$P; [print(q, [p['nazwa'] for p in silnik.podpowiedzi(b,q,3)]) for q in ('sąd rejonowy w starog','prokuratura rejonowa w stargardz','komenda powiatowa policji w starogar')]"`
→ dziś „Starostwo Powiatowe w Ełku…" we wszystkich trzech. `SELECT max(c) FROM
(SELECT przedrostek, count(*) c FROM przedrostki_nazw GROUP BY 1)` → **40** — sufit
40 kart na przedrostek (`SUFIT_NA_PRZEDROSTEK` w `kod/scalanie/scal_bazy.py`) nadal
wiąże, a droga zapasowa działa wyłącznie przy braku tablicy. **Oczekiwane:** na
czele 9082 „Sąd Rejonowy w Starogardzie Gdańskim", 2751 „Prokuratura Rejonowa
w Stargardzie", 16492 „Komenda Powiatowa Policji w Starogardzie Gdańskim"; droga
zapasowa w silniku (np. zakres przedrostka w `NazwaIndeks`), gdy kandydaci
z tablicy nie spełniają wcześniejszych członów; podniesienie sufitu — w „Zmianach
wymaganych u innych" (część 4). Twierdzenie „sufit ponad dawne 40" usunąć.

**4. Filtry jawne (pkt 39, 37).**
(a) `imie_nazwisko` porównuje `lower(nazwisko) = bez_znakow(wpis)`, więc nie znajduje
żadnej osoby z polskimi znakami w nazwisku (3 367 osób; próba 400/400 nieznalezionych):
`python3 -c "$P; print(silnik.szukaj(b,'Jędrusiak',pole='imie_nazwisko')[0])"` → 0;
oczekiwane 1 (2402 „Prokuratura Regionalna w Krakowie").
(b) Imię bez trafienia jest pomijane: `Zenon Kowalski` (takiej osoby nie ma) daje te
same 13 kart co `Kowalski` — oczekiwane 0 i komunikat, bez zgadywania.
(c) `EXPLAIN QUERY PLAN SELECT DISTINCT instytucja_id FROM osoby WHERE lower(nazwisko)=?`
→ `SCAN osoby` — `i_osoby_nazwisko` nie jest używany, wbrew raportowi (pkt 37).
(d) Wzór telefonu nie wynika z planu numeracji: `wzory.sprawdz('telefon','+48 66 055 80 97')`
i `'+48 222 707 069'` przechodzą. Oczekiwany komunikat o wzorze właściwym dla
początkowych cyfr (komórkowy 3-3-3, stacjonarny 2-3-2-2). `sprawdz('email', …)`
zamienia wpis na małe litery — przekształcenie wpisu wbrew 5.3; wymusić format albo
uzasadnić w dokumentacji.

**5. Biała lista niepełna, wyciek numerów wewnętrznych (pkt 54, 58).** `wydawane.karta`
przepuszcza struktury zagnieżdżone w całości. `/instytucja?id=77FBZ` → `komorki[0]`
niesie `zrodla: "drzewo katalogowe; baza zastana"` (2 554 komórek), `nazwa_norm`
i `instytucja_id: 2261` — wewnętrzny numer karty obok publicznego `77FBZ`;
`podstawy_prawne[]` niesie `zrodlo_daty` („treść aktu", „API ELI") i `pobrano`;
`komorki[].id` i `komorka_odwolawcza_id` (numery komórek) są zamieniane permutacją
kart, więc wyglądają jak identyfikatory kart i prowadzą do obcych kart. `/katalog`
wydaje `zrodlo` („drzewo katalogowe", „korekta placówek nierezydujących") przy
154 ze 189 rodzajów. **Oczekiwane:** biała lista także dla struktur zagnieżdżonych
i `/katalog`; w żadnej odpowiedzi klucz `zrodl*`, `pobrano`, `*_norm` ani liczbowy
`*_id`; test przechodzący rekurencyjnie po całej karcie z prawdziwej bazy.

**6. Wpięcie ochrony (K4, pkt 58).**
(a) `_odpowiedz_ochrony` przy treści `dict`/`list` gubi nagłówki z ochrony (np.
`Retry-After` przy 429) — oczekiwane: nagłówki zawsze przekazane.
(b) `_uzytkownik()` ufa `X-Danaco-Uzytkownik` od każdego klienta, także bez tokenu
(na serwerze nie ma `/etc/danaco/instytucje-szukaj.env`, token pusty) — zmiana
nagłówka przy każdym żądaniu zeruje budżet. Oczekiwane: nagłówek przyjmowany
wyłącznie przy poprawnym tokenie platformy, inaczej adres.
(c) `/szukaj` (do 200 kart na żądanie z nazwą, adresem, telefonem, e-mailem, www),
`/najblizej` (do 100), `/podpowiedz` i `bliskie_nazwy` nie liczą się do budżetu,
a `ochrona.sprawdz` nie widzi wyniku — zasób da się pobrać filtrami rodzaj × powiat
bez dotknięcia budżetu. Oczekiwane: odnotowanie kart wydanych w wynikach (albo wynik
bez danych kontaktowych) albo rozstrzygnięcie Operatora wpisane w raport.
`odnotuj_karte` dostaje surowy wpis użytkownika (`77fbz`, `077FBZ`), nie
kanoniczny identyfikator publiczny.

**7. Słownik nazw potocznych nadal w potoku (pkt 42, 5.4).** `kod/szukaj/slownik_rodzajow.py`
(plik części 6) trzyma nazwy potoczne („magistrat", „skarbówka", „sanepid");
czyta go `kod/korekty/slownik_asystenta.py`, uruchamiany z `KOLEJNOSC`
w `kod/korekty/nanies.py:53` — potok dalej buduje `opisy_rodzajow` z kolumną
`potocznie`; `README.md:79` opisuje `/slownik`. `silnik.SKROTY_WBUDOWANE` nadal ma
`("skarbowka", "urzad skarbowy")`, który `scal_bazy.zasil_skroty` wpisuje do tablicy
`skroty` (odsiew dopiero przy odczycie), a docstring `silnik.py:18` wymienia
„skarbówka", „ratusz" jako skróty. **Oczekiwane:** `git rm kod/szukaj/slownik_rodzajow.py`,
usunięcie formy potocznej z `SKROTY_WBUDOWANE` i docstringu; w „Zmianach wymaganych
u innych": część 4 — `slownik_asystenta` z `KOLEJNOSC`; część 8 —
`kod/korekty/slownik_asystenta.py` i `README.md`; część 1 — `opisy_rodzajow`
z wykazu tabel bramki.

**8. Trafienia przypadkowe torem przedrostkowym (pkt 43).** `python3 -c "$P; print([w['id'] for w in silnik.szukaj(b,'ratusz')[1]])"`
→ `[4171]` (komornik Michał Ratuszniak), a `WYSZUKIWARKA.md` twierdzi, że „ratusz"
nie znajduje niczego. `Radom` trafia w Radomsko, Radomyśl Wielki, Radomin.
**Oczekiwane:** `ratusz` → 0 ze `slowa_niepasujace`; dopasowanie surowe nie łączy
słowa z dłuższym, innym wyrazem nazwy (odmiana tak, przedrostek innego słowa nie).

**9. Raport i dokumentacja.** `WYSZUKIWARKA.md`: rozdz. 1 („w dowolnej odmianie",
„ratusz" nic nie znajduje), rozdz. 4 (brak pól wewnętrznych i pochodzenia) i rozdz. 8
(„rodzina miejscowości oczekuje instytucji z miastem w nazwie") są dziś nieprawdziwe.
Raport: fałszywe „filtry korzystają z `i_osoby_nazwisko`" i „sufit ponad dawne 40";
prośba do części 4 o indeksy NIP i REGON zbędna (`i_inst_nip`, `i_inst_regon` istnieją
i są używane), brakuje `teryt_miejscowosci` (filtr pyta o trzy kolumny). Brakujące
„Zmiany wymagane u innych": część 7 — panel „Filtry zaawansowane" i biała lista
w podglądzie (pkt 39, 54); części 1, 4, 8 — zarzut 7; część 4 — sufit przedrostków
(zarzut 3). Wpis o oboczności ą/ę usunąć z „decyzji Operatora" (zarzut 1).

### Uwagi, które nie blokują

- Pkt 41: reguła obniża pewność także przy organach, których obszar z mocy prawa
  przekracza granicę województwa — np. Sąd Apelacyjny w Gdańsku i Prokuratura
  Regionalna w Gdańsku dla gmin kujawsko-pomorskich dostają „średnia" z uwagą
  „przypisanie może być niepełne" (345 z 27 211 wpisów w próbie 400 gmin). Brzmienie
  planu spełnione; do rozważenia wyjątek dla organów wyższego szczebla.
- Pkt 50: każdy telefon w wykazie CSV zaczyna się od apostrofu (`'+48 …`) — skutek
  ochrony przed formułą; do rozważenia przy imporcie do programów kancelaryjnych.
- `ochrona.sprawdz` jest wołana pod `contextlib.suppress(Exception)` — błąd modułu
  ochrony wyłącza ją po cichu.

## Poprawki zakresowe — runda 1

Wykonawca poprawek, 19.09.2026, gałąź `naprawa/6-wyszukiwarka`, na kopii bazy wedle
K1. Zakres: 9 zarzutów weryfikatora r1 (wyżej). Część naprawiono w rewizji WIP
`4c72be8` (praca poprzedniego wykonawcy); niżej stan i dowód każdego zarzutu.

- **Zarzut 1 (odmiana z obocznością).** Kod `normalizacja.py`/`NazwaIndeks` już
  trafia w odmianę (wariant oboczny rdzenia). Dowód:
  `python3 -c "$P; print([silnik.szukaj(b,q)[0] for q in (…7 zapytań…)])"`
  → `[458, 2, 12, 1, 1, 2, 1]` (żadne 0), czoła 5742/9077/8864/8828/16479 zgodne;
  `Sopot` → 20 kart = komplet z Sopotem w nazwie. Test:
  `test_poprawki_r1.py::test_okno_trafia_w_odmiane`, `…::test_sopot_zwraca_wszystkie_karty…`.
- **Zarzut 2 (miernik).** `zapytania_kontrolne.jsonl`: przywrócono dopełniacz
  „urzędu miasta krakowa" → `[5742]`; rodzinę „miejscowosc" rozdzielono na okno
  (karty z miastem w nazwie) i „miejscowosc-filtr" (`filtry:{miejscowosc}` — komplet
  miasta); z rodzin „nazwisko"/„brzegowy-nazwisko" usunięto karty urzędników
  (5514, 5653, 8644, 8843, 8960, 2507, 10506, 8801, 8873) do `zakazane`. Test:
  `test_poprawki_r1.py::test_okno_miejscowosci_karty_w_pierwszych_200`. Miernik:
  MRR 95,9 % (wobec `a4ba596` 0,966 → 0,959, uczciwie w nagłówku).
- **Zarzut 3 (podpowiedzi).** Droga zapasowa przez `NazwaIndeks` obok sufitu
  `SUFIT_NA_PRZEDROSTEK` już działa; wpis dla części 4 dodany w „Zmianach wymaganych
  u innych" (7), a twierdzenie „ponad dawne 40" usunięto z pkt 44. Dowód:
  `podpowiedzi('sąd rejonowy w starog'|'…stargardz'|'…starogar')` → czoła
  9082, 2751, 16492.
- **Zarzut 4 (osoby, telefon, e-mail).** `szukaj('Jędrusiak',pole=imie_nazwisko)`
  → 1 (karta 2402), `szukaj('Zenon Kowalski',…)` → 0; `EXPLAIN QUERY PLAN` →
  `SEARCH osoby USING INDEX i_osoby_nazwisko` (bez `SCAN osoby`);
  `wzory.sprawdz('telefon','+48 66 055 80 97')` → `BladWzoru` z opisem planu
  numeracji. E-mail nie jest przekształcany, a dobór jest nieczuły na wielkość liter
  (`lower(email) LIKE`); poprawiono test `test_wzory.py::test_email…` i dodano
  `test_czesc6.py::test_filtr_email_nie_przeksztalca_wpisu…`.
- **Zarzut 5 (biała lista zagnieżdżona i /katalog).** `wydawane.karta` czyści
  struktury wpis po wpisie; skan rekurencyjny karty z prawdziwej bazy nie znajduje
  `zrodl*` (poza `zrodlo_domena`), `pobrano`, `*_norm` ani liczbowego `*_id`;
  `komorki[].instytucja_id`/`komorka_odwolawcza_id` nie wychodzą. `/katalog` przez
  `wydawane.katalog`. Test: `test_poprawki_r1.py::test_karta_bialej_listy…`,
  `…::test_katalog_nie_niesie_opisu_zrodla`.
- **Zarzut 6 (ochrona, budżet, token).** `_odpowiedz_ochrony` przekazuje nagłówki
  (Retry-After) także dla treści `dict`/`list`; `_uzytkownik()` przyjmuje
  `X-Danaco-Uzytkownik` tylko przy ustawionym `DANACO_SZUKAJ_TOKEN`; `/szukaj`,
  `/najblizej` wliczają karty do budżetu (`_odnotuj_karty` po id publicznym),
  `/podpowiedz` idzie bez danych kontaktowych (rzędy `podpowiedzi` mają wyłącznie
  nazwę, miejscowość, rodzaj, id). `odnotuj_karte` dostaje kanoniczny id publiczny.
  Dowód: `api_szukaj.py` wiersze `_odpowiedz_ochrony`, `_uzytkownik`, `_odnotuj_karty`.
- **Zarzut 7 (słownik rodzajów).** `git rm kod/szukaj/slownik_rodzajow.py`; w
  `SKROTY_WBUDOWANE` nie ma `('skarbowka','urzad skarbowy')` (tylko `('us','urzad
  skarbowy')`), formy potoczne odsiewa `SKROTY_POTOCZNE`; docstring `silnik.py`
  nie wymienia form potocznych jako skrótów. Wpisy dla części 1/4/8 w „Zmianach
  wymaganych u innych" (8).
- **Zarzut 8 (dopasowanie surowe).** `szukaj('ratusz')` → 0 ze `slowa_niepasujace`;
  `szukaj('Radom')` nie zwraca kart z Radomska/Radomyśla (sprawdzone: 28 kart
  „Radomsku", 3 „Radomsko", 7 „Radomyśl" — żadna w wyniku). Test:
  `test_poprawki_r1.py::test_ratusz_nie_trafia_w_nazwisko`, `…::test_radom_nie_laczy…`.
- **Zarzut 9 (raport, dokumentacja).** `WYSZUKIWARKA.md` rozdz. 1 (odmiana z
  obocznością, „ratusz" nic nie znajduje), rozdz. 4 (biała lista) i rozdz. 8
  (rodzina „miejscowosc" + „nazwisko") doprowadzone do prawdy; w tym raporcie
  poprawiono opis pkt 44 (bez „ponad dawne 40"), „Zmiany wymagane u innych"
  (nip/regon istnieją, dodano `teryt_miejscowosci`, część 7 panel i biała lista,
  część 4 sufit przedrostków, części 1/4/8 słownik), a wpis o oboczności ą/ę
  wyjęto z „decyzji Operatora".

## Weryfikacja zakresowa — runda 1

Weryfikator poprawek części 6, 19.09.2026. Sprawdzona rewizja `7d09c35` gałęzi
`naprawa/6-wyszukiwarka` (poprawki `2ea57cb..7d09c35`), na świeżej kopii bazy
wedle K1. **Werdykt: do poprawy** (zarzut 6 nie jest usunięty w całości).

Bramki: pełny `pytest -q` w katalogu pracy → **321 passed**; `ruff check` na
zmienionych plikach `.py` oraz `ruff check kod produkcja` → czysto; w zakresie
`2ea57cb..HEAD` nie ma skryptów `.sh`; miernik → MRR 95,9 %, P@5 98,9 %, czystość
i cisza 100 %. Zakazy dochowane: `main` = `a4ba596`, główny katalog czysty, suma
bazy produkcyjnej i obie usługi bez zmian; w różnicy nie ma danych instytucji
ani plików `robocza/zrodla`.

| zarzut | ocena | uzasadnienie |
|---|---|---|
| 1 | usunięty | siedem zapytań → `[458, 2, 12, 1, 1, 2, 1]`, na czele 5742, 9077, 8864, 8828, 16479; „Sopot" → 20 kart, dokładnie komplet kart z Sopotem w nazwie (zestawione z `SELECT` w bazie). |
| 2 | usunięty | „urzędu miasta krakowa" → `[5742]`, rodziny „miejscowosc" i „miejscowosc-filtr” rozdzielone, dziewięć kart urzędników przeniesiono do `zakazane`; test pierwszych 200 wyników przechodzi, a w raporcie podano zmianę 0,966 → 0,959 (zmierzono 95,9 %). |
| 3 | usunięty | `podpowiedzi` → na czele 9082, 2751, 16492; wpis dla części 4 o `SUFIT_NA_PRZEDROSTEK` jest, zdanie „ponad dawne 40” zostało tylko w historii rundy 1. |
| 4 | usunięty | „Jędrusiak” → 1 (karta 2402), „Zenon Kowalski” → 0; plan zapytania `SEARCH osoby USING INDEX i_osoby_nazwisko`; telefon `+48 66 055 80 97` → `BladWzoru` z opisem planu numeracji; e-mail nie jest przekształcany, a dobór nie rozróżnia wielkości liter (1 = 1); nowy wzór nie odrzuca żadnej wartości z bazy, którą przyjmował stary. |
| 5 | usunięty | skan rekurencyjny `/instytucja` (437 kart, w tym 77FBZ i karty z podstawami prawnymi), `/katalog`, `/szukaj`, `/najblizej`, `/podpowiedz` na kopii bazy: brak `zrodl*` (poza `zrodlo_domena`), `pobrano`, `*_norm` i liczbowego `*_id`; `komorki[]` bez identyfikatorów. |
| 6 | **nieusunięty** | nagłówki ochrony, tożsamość tylko przy tokenie i wliczanie `/szukaj` oraz `/najblizej` działają, ale `/instytucja` (`api_szukaj.py:663`) i `/eksport` blok/vCard (`:492`) nadal podają do `odnotuj_karte` surowy wpis: próba z podstawioną ochroną dla `6w4vz` i `06W4VZ` zapisała `['6W4VZ', '6w4vz', '06W4VZ', '6w4vz', …]`, choć odpowiedź niesie `6W4VZ`. |
| 7 | usunięty | `kod/szukaj/slownik_rodzajow.py` nie istnieje w HEAD; w `SKROTY_WBUDOWANE` nie ma „skarbowka”, docstring nie podaje form potocznych, a wpisy dla części 1, 4 i 8 zostały dopisane. |
| 8 | usunięty | „ratusz” → 0 i `niepasujace: ['ratusz']`; „Radom” (163 karty) daje tylko formy Radom/Radomiu/Radomski(ej), bez Radomska i Radomyśla. |
| 9 | usunięty | `WYSZUKIWARKA.md` rozdz. 1, 4 i 8 zgadzają się z kodem (sprawdzone zapytaniami); raport: pkt 37 i 44 poprawione, `i_inst_nip`/`i_inst_regon` obecne i używane (`SEARCH … COVERING INDEX`), dopisano `teryt_miejscowosci`, część 7 i słownik; punkt o ą/ę usunięty z decyzji Operatora. |

Do poprawy (runda 2, tylko zarzut 6):
- `produkcja/usluga/api_szukaj.py` — w `/instytucja` i w `/eksport` (blok, vCard)
  przekazać do `odnotuj_karte` identyfikator kanoniczny, np.
  `identyfikatory.publiczny(wewnetrzny)`, a nie surowy `ident`/`surowy`. Sprawdzenie:
  próba z podstawioną `api.ochrona`, zapytania `/instytucja?id=<kanon>`, `…=<małe litery>`,
  `…=0<kanon>` i `/eksport?postac=blok&id=<małe litery>` → każdy zapis to `<kanon>`.
- Dokumentacja zmienionego zachowania: sekcja „Wywołania ochrony (K4)” tego
  raportu i `WYSZUKIWARKA.md` rozdz. 3 nadal podają tożsamość „z nagłówka, inaczej
  z adresu” i wliczanie tylko `/instytucja` oraz `/eksport`. Należy dopisać, że
  nagłówek jest przyjmowany tylko przy tokenie, a `/szukaj` i `/najblizej` wliczają
  karty do budżetu. Część 7 dobiera budżet według K4.

Uwaga, która nie blokuje: `/wlasciwe` niesie klucz `zrodlo` („teryt”, „gmina”,
„kod pocztowy”). Oznacza on sposób wskazania miejsca, a nie pochodzenie danych,
więc nie narusza pkt 54. Nazwę można zmienić przy okazji.

## Poprawki zakresowe — runda 2

- **Zarzut 6 (kanoniczny id do budżetu).** Co zrobiono: w `produkcja/usluga/api_szukaj.py`
  `/instytucja` (dawniej `:663`) i `/eksport` blok/vCard (dawniej `:492`) przekazują
  do `ochrona.odnotuj_karte` kanoniczny id publiczny `wydawane.publiczny_id(wewnetrzny)`
  zamiast surowego parametru `id`. Nowy pomocnik `wydawane.publiczny_id`
  (`identyfikatory.publiczny`) jest odwrotnością `wewnetrzny_id`. Trasy `/szukaj`
  i `/najblizej` już wliczały karty po id publicznym z `wydawane` (bez zmian).
  Polecenie i wynik: `pytest -q produkcja/usluga/testy/test_naglowki_i_ochrona.py`
  → **12 passed**; test `test_budzet_liczy_kanoniczny_id_a_nie_surowy_parametr`
  podstawia `api.ochrona`, woła `/instytucja?id=<kanon>`, `…=<małe litery>`,
  `…=0<kanon>` oraz `/eksport?postac=blok&id=<małe litery>` — każdy zapis równy
  `<kanon>` (`identyfikatory.publiczny(1)`).

- **Zarzut 6 (dokumentacja rozstrzygnięcia).** Co zrobiono: sekcja „Wywołania
  ochrony (K4)” wyżej i `WYSZUKIWARKA.md` rozdz. 3 mówią teraz, że nagłówek
  `X-Danaco-Uzytkownik` jest przyjmowany wyłącznie przy ustawionym
  `DANACO_SZUKAJ_TOKEN` (inaczej adres klienta), że do budżetu wliczają się także
  karty w wynikach `/szukaj` i `/najblizej` (nie tylko `/instytucja` i `/eksport`),
  że `/podpowiedz` się nie liczy, oraz że `odnotuj_karte` dostaje kanoniczny id
  publiczny. Część 7 dobiera budżet według tego kontraktu (K4).

- **Weryfikacja całości.** `pytest -q` → **322 passed** (kopia bazy produkcyjnej
  w `produkcja/biezaca/instytucje.db` wedle K1). `ruff check` na plikach zmienionych
  (`kod/szukaj/wydawane.py`, `produkcja/usluga/api_szukaj.py`,
  `produkcja/usluga/testy/test_naglowki_i_ochrona.py`) → czysto. Skryptów powłoki
  nie zmieniano.

## Weryfikacja zakresowa — runda 2

Weryfikator poprawek części 6, 19.09.2026. Sprawdzona rewizja `7eb5e83` gałęzi
`naprawa/6-wyszukiwarka` (poprawki `4336aed..7eb5e83`: `e5e9f22`, `7eb5e83`),
na kopii bazy wedle K1 (treść zgodna z produkcją: 27 460 kart, 32 179 wpisów
właściwości, 36 184 strony). **Werdykt: zatwierdzone.**

Bramki: pełny `pytest -q` w katalogu pracy → **322 passed**, bez pominięć;
`ruff check` na zmienionych plikach `.py` oraz `ruff check kod produkcja` → czysto;
w zakresie `7d09c35..HEAD` nie ma skryptów powłoki. Zakazy dochowane: `main` =
`a4ba596`, główny katalog czysty, suma bazy produkcyjnej `ea15f534…29fd1`, obie
usługi bez zmian (szukaj 14:48:16, PID 2160441; api 14:47:35, PID 2159397); w
różnicy nie ma danych instytucji ani plików `robocza/zrodla`.

| zarzut | ocena | uzasadnienie |
|---|---|---|
| 1 (zarzut 6, kanoniczny id) | usunięty | własna próba z podstawioną `api.ochrona`: `/instytucja?id=6W4VZ`, `6w4vz`, `06W4VZ`, `/eksport?postac=blok&id=6w4vz`, `…=6W4VZ` oraz `/eksport?postac=vcard&id=06w4vz` → każda odpowiedź 200 i każdy zapis `['6W4VZ']`; nieznana karta → 404 bez zapisu; `/szukaj` zapisuje te same id, które wychodzą w wynikach. |
| 2 (zarzut 6, dokumentacja) | usunięty | sekcja „Wywołania ochrony (K4)” i `WYSZUKIWARKA.md` rozdz. 3 podają nagłówek `X-Danaco-Uzytkownik` tylko przy `DANACO_SZUKAJ_TOKEN` (inaczej adres; próba bez tokenu z podstawionym nagłówkiem zapisała `127.0.0.1`) oraz wliczanie kart z `/szukaj` i `/najblizej` przez `_odnotuj_karty` — zgodnie z kodem. |
