---
name: CZESC-4
description: Raport wykonawcy części 4 — źródło prawdy, potok, schemat; dowody, zmiany wymagane u innych, kroki dla scalającego
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport części orkiestracji planu naprawczego (K5)
---

# Część 4 — Źródło prawdy, potok, schemat

Gałąź `naprawa/4-zrodlo-prawdy`, katalog pracy `.galezie/czesc-4`, od rewizji
`a4ba596`. Kopia bazy do testów zdjęta wedle K1 (backup SQLite, tylko odczyt
produkcji). Testy: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` —
części własne zielone; pełny bieg repozytorium **294 passed**. Kontrola:
`ruff check kod produkcja` — czysto; `shellcheck kod/scalanie/zloz_baze.sh` — czysto.

Rdzeń części — nowy pakiet `kod/zrodlo/` — realizuje jedyne źródło prawdy:
wersjonowane pliki danych w układzie drzewa, z których buduje się baza. Dowód
najważniejszy (warunek warty 91): baza zbudowana z wypisu produkcji jest
treściowo równa produkcji.

## Wypis produkcji (warunek warty 91)

Wypis wykonany do `/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-4/zrodlo-prawdy/`
(poza gitem kodu, K2): 189 gałęzi, 27 460 kart w plikach `instytucje.jsonl`,
warstwa zastana i słowniki w `_tabele/`, `katalog.json`, `schemat.json`.

Budowa bazy z tego wypisu i porównanie treści tabela po tabeli
(`test_rownosc_produkcji`, na kopii produkcji): **45 z 46 tabel zgodnych co do
odcisku treści** — karty i wszystkie dzieci (komórki, osoby, właściwość,
rachunki, powiązania, podstawy), cała warstwa zastana (urzędy, jednostki,
wydziały, osoby funkcyjne, adwokaci, radcowie…), indeks słowny i pełnotekstowy
(`slowa`, `slowa_pelne`, `karty_szukaj`, `szukaj`). Jedyna różnica —
`przedrostki_nazw` — to indeks podpowiedzi, który produkcja trzyma
nieodświeżony, bo `zbuduj_przedrostki` nie był wpięty w potok (pkt 22);
budowa ze źródła daje wartość wedle bieżącej reguły. To nie utrata danych,
tylko naprawa.

## Pozycje planu

| poz. | stan | dowód |
|---|---|---|
| **89** źródło prawdy | wykonane | `kod/zrodlo/wypis_zrodla.py`; wypis 189 gałęzi / 27 460 kart do `.dane-robocze/czesc-4/zrodlo-prawdy`; jedna instytucja jeden wiersz z wydziałami, osobami, właściwością, drogą odwoławczą, rachunkami, podstawami; karta z kilku gałęzi raz + odesłania (`test_karta_w_wielu_galeziach_zapisana_raz`); nazwy katalogów bez polskich znaków i spacji (`uklad.sciezka_galezi`); `katalog.json` z grupami i gałęziami |
| **90** potok tylko ze źródła | wykonane w zakresie / częściowo | `kod/zrodlo/buduj.py` buduje bazę **wyłącznie** ze źródła prawdy; tabele czytane przez 8772 (urzedy/jednostki/wydzialy/osoby_funkcyjne/wlasciwosc_miejscowa) i przez 8773 (karty i dzieci) powstają z tych samych plików źródła (`test_warstwa_zastana_zgodna`, `test_karty_i_dzieci_zgodne_co_do_bajtu`). **Częściowo:** pełne zniesienie niezależnej kopii — uczynienie warstwy zastanej *pochodną* kart — wymaga zmiany modelu danych 8772 (część 7); dziś obie warstwy pochodzą ze źródła, ale są w nim przechowywane osobno |
| **91** warta produkcja == źródło | wykonane (mechanizm i dowód) | `odcisk_tabeli`/`zbuduj_baze` + `test_rownosc_produkcji` (6 prób) dowodzą równości; sama **warta w bramce** to plik części 1 — patrz „Zmiany wymagane u innych” |
| **96** zapis w obu kierunkach | wykonane | `kod/zrodlo/zestaw.py` `zastosuj_zestaw` nanosi zestaw zmian na źródło z bramką na „przed", zapisuje rewizję do `rewizje.jsonl`, zwraca jej numer (`test_zestaw`); `zbuduj_baze(cel, rewizja=...)` zapisuje rewizję źródła w metryce bazy wydanej |
| **36** DDL w jednym pliku + wersja | wykonane | `produkcja/usluga/schemat.sql` zebrany w jeden plik (pełny DDL, `IF NOT EXISTS`, idempotentny), nagłówek z numerem wersji; `schemat_wersja` w metryce (`scal_bazy.WERSJA_SCHEMATU`, `test_wersja_schematu_w_metryce`); testy części 7 zielone |
| **18** dublety + UNIQUE | częściowo | `scal_bazy.scal_dublety_i_zaloz_unique` scala dokładne dublety `powiazania` (31) i `rachunki` (2) i zakłada na nich UNIQUE (`test_schemat_dedup`). `komorki`/`wlasciwosc` — 0 dubli, UNIQUE w docelowym `schemat.sql`. **Nie wykonane:** `urzedy.klucz` (82 puste, 162 zdublowane) — to dane warstwy zastanej; naprawa przez źródło prawdy należy do części 5 |
| **19** `--zrodla` w parserze | wykonane | `scal_bazy.main` przyjmuje `--zrodla`; test dymny `main()` (`test_main_dymny`, 2 próby) |
| **22** `zbuduj_przedrostki` w potoku | wykonane | wpięte w `scal_bazy.main` i w `po_korektach.py`; wynik w wyjściu biegu; różnica `przedrostki_nazw` wobec produkcji to właśnie skutek dawnego braku |
| **25** heredoki → pliki `.py` | wykonane | kroki po korektach w `kod/scalanie/po_korektach.py`; `zloz_baze.sh` woła plik zamiast heredoców |
| **26** zaszyta data | wykonane | `zloz_baze.sh` bierze katalog kierownictwa po nazwie (`polozenia.najnowsze_kierownictwo`), bez wpisanego dnia; `scal_bazy` nie ustawia `stan_na` przy pustym `--zrodla` |
| **101** formaty kanoniczne + warta | wykonane | `kod/zrodlo/formaty.py`: wzory telefonu/NIP/REGON/TERYT, rozdzielnik `; `, `warta_formatow` (`test_formaty`); warta na produkcji wskazała 3 202 pola niezgodne (2 816 telefon — głównie rozdzielnik `, `, 2 REGON = pkt 17, 314 teryt_jednostki) |
| **34** klucze obce, NOT NULL, CHECK | niewykonane (opisane) | nałożenie więzów na tabele scalone wymaga albo zmiany `scal_bazy.SCHEMAT` (ryzyko dla korekt części 8, które wstawiają do `komorki`/`wlasciwosc`/`osoby`), albo zunifikowania potoku, by czytał `schemat.sql` (pkt 66, cała orkiestracja). Poza bezpiecznym zakresem części 4 solo — patrz „Zmiany wymagane u innych” |
| **14** rozdział właściwości | częściowo | dane rozróżnialne po `rodzaj_obszaru` (`zakres spraw` = rzeczowa, reszta = miejscowa: 377 vs 31 802 wierszy). Rozdział na dwie tabele łamie pozycyjne `INSERT INTO wlasciwosc VALUES (?,?,?,?,?)` w części 6 i 8 — kształt docelowy opisany, wpięcie wymaga tych części |
| **13** pole ustrukturyzowane `zakres` | częściowo | ustalono: 377 wierszy `zakres spraw` niesie doklejoną tablicę JSON w polu `zakres` (źródło: `zakres_spraw_jednostki.rodzaje_spraw`). Wydzielenie do osobnej kolumny `zakres_dane` jest dodatkiem, ale 6. kolumna łamie pozycyjne wstawienia części 6/8 — transform opisany, wpięcie wymaga tych części. Uzupełnienie treści rozporządzeń i pustych zakresów to dane (część 5) |
| **`wytwor/` → `ROBOCZE`** | wykonane | `zloz_baze.sh` używa `robocze/` przez `polozenia.robocze` zamiast `wytwor/`; ścieżki nie wpisane na sztywno (K4) |
| **testy potoku** | wykonane | 32 nowe próby (kod/zrodlo/testy — 15, kod/scalanie/testy — 17); w tym dowód równości na kopii produkcji |

## Wytworzone dane

- Wypis źródła prawdy: `.dane-robocze/czesc-4/zrodlo-prawdy/` (175 MB, poza gitem kodu).
  Odtwarzalny poleceniem `python3 kod/zrodlo/wypis_zrodla.py --baza <produkcja> --korzen <cel>`.
- Nie wytworzono zestawów zmian (to części 3 i 5); część 4 dostarcza mechanizm ich stosowania.

## Zmiany wymagane u innych

| plik | właściciel | zmiana |
|---|---|---|
| `kod/aktualizacja/bramka_bazy.py` | część 1 | wpiąć wartę 91: zbudować bazę ze źródła (`kod.zrodlo.zbuduj_baze`) i porównać odciski tabel z kandydatem (`kod.zrodlo.odcisk_tabeli`); rozjazd = zarzut. Wpiąć `kod.zrodlo.formaty.warta_formatow` jako wartę formatów (pkt 101) |
| `kod/korekty/pola_tekstowe.py` | część 8 | `kanoniczny_telefon` łączy numery rozdzielnikiem `, ` — ujednolicić na `; ` zgodnie z formatem kanonicznym (pkt 101); dziś 1 500+ pól ma `, `, 616 `; ` |
| `kod/ustawienia.py` (nowy) | część 2 | dodać `ROBOCZE`, `KATALOG_POBRAN`, `ZRODLO_PRAWDY` — `kod/scalanie/polozenia.py` i `kod/zrodlo` odczytają je zamiast domyślnych |
| `kod/szukaj/*`, `kod/podglad/zbuduj_podglad.py` | część 6 | dla pkt 13/14: przejść z pozycyjnych `INSERT INTO wlasciwosc VALUES (?,?,?,?,?)` na kolumny nazwane, przyjąć kolumnę `zakres_dane` i rozdział miejscowa/rzeczowa |
| `produkcja/usluga/instytucje_db.py` | część 7 | dla pkt 34 uzgodnić FK/NOT NULL/CHECK; dla pełni pkt 90 rozważyć, by `urzedy`/`jednostki` stały się pochodną kart |

## Kroki dla agenta scalającego

1. Docelowe położenie źródła prawdy to `dane/zrodlo-prawdy/` (repozytorium danych, część 5/75); dziś wypis leży w `.dane-robocze/czesc-4/zrodlo-prawdy/`. Przy scaleniu przenieść wypis do `dane/` i ustawić `ZRODLO_PRAWDY` w `kod/ustawienia.py`.
2. Zestawy zmian części 3 i 5 stosować w źródle prawdy przez `kod.zrodlo.zastosuj_zestaw(sciezka, zatwierdzajacy, powod)` — nie ręcznie w bazie.
3. Pierwsze wydanie budować przez `kod.zrodlo.zbuduj_baze(cel, rewizja)` (baza pochodna źródła), nie starym torem z drzewa wi.lex.pl.
4. `dublety_scalone`, `przedrostki_podpowiedzi`, `schemat_wersja` doszły do wyjścia/metryki — uwzględnić w manifeście wydania (część 2).

## Kroki wymagające decyzji Operatora

1. **Pełne zniesienie niezależnej kopii warstwy zastanej (ideał pkt 90):** czy `urzedy`/`jednostki` (model 8772) mają stać się pochodną kart, czy pozostać osobną warstwą przechowywaną w źródle prawdy. Dziś obie pochodzą ze źródła, ale są w nim osobno.
2. **Kolejność wdrożenia pkt 34/14/13** wobec części 6 i 7 — więzy schematu i rozdział właściwości łamią dzisiejszych konsumentów; wymagają skoordynowanej zmiany.
