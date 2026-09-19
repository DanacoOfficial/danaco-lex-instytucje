---
name: KONTRAKTY
description: Wspólne ustalenia dla ośmiu agentów wykonawczych, ośmiu weryfikatorów i agenta scalającego — gałęzie, własność plików, interfejsy między częściami, zakazy
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: wiążące dla orkiestracji planu naprawczego
---

# Kontrakty wykonania planu naprawczego

Kolejność ważności: `dokumentacja/WYMAGANIA-STALE.md` → `dokumentacja/PLAN-NAPRAWCZY.md`
→ ten dokument. Pozostała dokumentacja opisuje stan dotychczasowy, nie zakres prac.
Pamięć projektu z uzasadnieniem każdej decyzji Operatora:
`/danaco/uzytkownik/danaco-root/.claude/projects/-danaco-projekty-danaco-lex-instytucje/memory/*.md`.

## K1. Gałąź i katalog pracy

| część | gałąź | katalog pracy (worktree) |
|---|---|---|
| N | `naprawa/N-<klucz>` | `/danaco/projekty/danaco-lex-instytucje/.galezie/czesc-N` |

- Gałęzie i katalogi pracy założono z tej samej rewizji `main`. Pracujesz **wyłącznie**
  w swoim katalogu pracy i na swojej gałęzi. Zatwierdzasz tam małymi rewizjami z polskim
  opisem, zakończonym wierszem `Co-Authored-By: Claude <noreply@anthropic.com>`.
- Pliki LFS (`robocza/zrodla`) są w katalogu pracy wskaźnikami. Materiał źródłowy czytasz
  z głównego katalogu projektu po ścieżce bezwzględnej, **tylko do odczytu**.
- Kopia bazy do testów — **nigdy dowiązanie, nigdy zapis do produkcji**:

  ```bash
  mkdir -p produkcja/biezaca && python3 -c "import sqlite3; s=sqlite3.connect('file:/danaco/projekty/danaco-lex-instytucje/produkcja/biezaca/instytucje.db?mode=ro', uri=True); d=sqlite3.connect('produkcja/biezaca/instytucje.db'); s.backup(d); d.close()"
  ```

  Ścieżka jest w `.gitignore`. Bez tej kopii część testów się pomija — to nie jest zielony wynik.
- Testy: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` w katalogu pracy.
  Kontrola: `ruff check kod produkcja`, `shellcheck` na zmienionych skryptach.

## K2. Zakazy — bezwzględne

1. Żadnej zmiany w głównym katalogu projektu poza swoim katalogiem pracy; żadnych
   operacji gita na `main` (checkout, merge, reset, rebase, commit).
2. Żadnego `push`, żadnego przepisywania historii, żadnego `git lfs prune` ani `gc --prune`.
3. Żadnych zmian w `/etc`, w jednostkach systemd na serwerze, w działających usługach
   (`systemctl start|stop|restart|reload`, `kill`), żadnego `sudo`, żadnego zapisu do
   `produkcja/` głównego katalogu. Produkcja zmienia się wyłącznie ręcznie, po decyzji
   Operatora — ostatnim krokiem całej orkiestracji jest kandydat w przedsionku.
4. Żadnych danych w gałęzi kodu (pkt 75 planu). Dane, które wytworzysz — zestawy zmian,
   wypisy, pobrania — idą do `/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-N/`
   (wewnątrz katalogu projektu, poza gitem kodu). Niczego poza katalog projektu.
5. Instalacja narzędzi tylko do `/danaco/programy`, z wpisem do `/context/rejestr`,
   i tylko gdy pozycja planu tego wymaga (część 7: Caddy z modułem limitu — obok
   działającego, bez podmiany; część 8: `git filter-repo`).
6. Niczego nie kasować w danych. Naprawiać, nie usuwać (`WYMAGANIA-STALE.md` 1.1).

## K3. Własność plików

Zmieniasz wyłącznie pliki swojej części. Zmianę potrzebną w cudzym pliku opisujesz
w raporcie, w sekcji „Zmiany wymagane u innych” (plik, właściciel, dokładna zmiana) —
wprowadza ją agent scalający.

| część | pliki własne |
|---|---|
| 1 Bramka | `kod/aktualizacja/test_bazy.py` (→ `bramka_bazy.py`) i jej testy, `kod/aktualizacja/sprawdz_swiezosc.py`, sekcja `[dependency-groups]` w `pyproject.toml`, `uv.lock` |
| 2 Wydania | `kod/aktualizacja/wejscie_na_produkcje.py`, `bieg_kwartalny.sh`, `wdroz_wytwor.sh`, `kopia_bezpieczenstwa.py`, `powiadom.py`, nowe polecenia zatwierdzenia i cofnięcia, `kod/ustawienia.py` (nowy), `dokumentacja/UKLAD.md` |
| 3 Źródła i bieg | `kod/pobieranie/*`, `kod/aktualizacja/odswiez_pola.py`, `kod/aktualizacja/bieg_raport.sh`, `kod/aktualizacja/raport_zmian.py`, `kod/aktualizacja/przygotuj_podmiany.py` (nowy), `kod/zrodla_otwarte/*` (nowy) |
| 4 Źródło prawdy | `kod/scalanie/*`, `kod/zrodlo/*` (nowy), `kod/korekty/nanies.py`, `produkcja/usluga/schemat.sql` |
| 5 Dane | `kod/poprawki/*` (nowy — narzędzia ustalania wartości), zestawy zmian w `.dane-robocze/czesc-5/` |
| 6 Wyszukiwarka | `kod/szukaj/*`, `kod/eksport/*`, `produkcja/usluga/api_szukaj.py`, `produkcja/usluga/testy/*` (8773), `dokumentacja/WYSZUKIWARKA.md`, `dokumentacja/ASYSTENT.md` |
| 7 Bezpieczeństwo | `produkcja/usluga/api_instytucje.py`, `most_instytucje.py`, `instytucje_db.py`, `produkcja/usluga/ochrona.py` (nowy), jednostki systemd w repozytorium, `produkcja/usluga/brama/*` (nowy — Caddy), `kod/podglad/*`, `produkcja/podglad/{index.html,podglad.js,styl.css}`, `kod/aktualizacja/podglad_przedsionka.sh`, `dokumentacja/INSTYTUCJE.md` |
| 8 Jakość | `pyproject.toml` (sekcje `[tool.*]`), `.gitignore`, `.gitattributes`, `typos.toml`, `.gitleaksignore`, `README.md`, `kod/korekty/*` poza `nanies.py` (testy, README), `kod/dokumentacja/*`, `kod/warty/*`, `kod/rodzaje/*` (nowy rejestr rodzajów), procedura podziału kod/dane |
| każda | `dokumentacja/naprawa/CZESC-N.md` (własny raport); w `dokumentacja/STAN-PRAC.md` wyłącznie sekcja własnej części — odhacza weryfikator |
| scalanie | sekcja „S” w `STAN-PRAC.md`; `dokumentacja/rozbudowa/*` — rozbudowę wykonaną w orkiestracji zdejmuje z katalogu (katalog trzyma wyłącznie rozbudowy niewykonane) |

## K4. Interfejsy między częściami — pisz pod nie, zanim istnieją

**Położenia (część 2, `kod/ustawienia.py`).** Nikt nie wpisuje ścieżek na sztywno.
Nazwy: `KORZEN`, `KATALOG_DANYCH` (`dane/`, zmienna `DANACO_INSTYTUCJE_DANE`),
`KATALOG_POBRAN` (`dane/pobrania`; dopóki nie istnieje — `robocza/zrodla`), `ZRODLO_PRAWDY`
(`dane/zrodlo-prawdy`), `ROBOCZE` (`robocze/`), `WYDANIA` (`wydania/`), `PRZEDSIONEK`,
`PRODUKCJA` (wskaźniki na katalog wydania z `kod/`, `baza/instytucje.db`, `podglad/`,
`MANIFEST.json`, `dziennik/`).

**Dwa repozytoria (pkt 75, 107).** Kod: `/danaco/projekty/danaco-lex-instytucje/.git`
→ GitHub `DanacoGroup/danaco-lex-instytucje`, prywatne, bez danych (`.gitignore` wyklucza `dane/`).
Dane: `/danaco/projekty/danaco-lex-instytucje/dane` (`KATALOG_DANYCH`), własny `.git`, tylko
lokalnie — bez zdalnego, z blokadą wypchnięcia. Manifest wydania: `rewizja_kodu` i `rewizja_danych`;
wydanie niesie zbudowaną bazę, nie kopię plików danych. Zatwierdzenie zapisuje rewizję w
repozytorium danych, potem wydaje parę; cofnięcie przestawia produkcję na poprzednie wydanie
(kod i baza razem) i odnotowuje jego parę rewizji.

**Źródło prawdy (część 4, `kod/zrodlo/`).** Układ odwzorowuje drzewo repozytorium do klikania:
`dane/zrodlo-prawdy/<grupa>/[<podgrupa>/]<rodzaj>/instytucje.jsonl` — jedna instytucja jeden
wiersz (z wydziałami, osobami, właściwością, drogą odwoławczą), porządek po stałym identyfikatorze
instytucji; `katalog.json` z grupami i gałęziami; nazwy katalogów bez polskich znaków i spacji;
karta z kilku gałęzi zapisana raz, w gałęzi głównej, w pozostałych odesłanie. Pobrania surowe —
też w układzie drzewa: `dane/pobrania/<grupa>/[<podgrupa>/]<rodzaj>/<źródło>/<data>/`; plik
obejmujący wiele gałęzi rozcinany na wyciągi według gałęzi, oryginał nietknięty raz w
`dane/pobrania/_calosc/<źródło>/<data>/`, każdy wyciąg z sumą kontrolną oryginału i numerami wierszy. Funkcje: `wczytaj(tabela)`, `zbuduj_baze(cel, rewizja=None)
-> Path`, `zastosuj_zestaw(sciezka_zestawu, zatwierdzajacy, powod) -> rewizja`,
`odcisk(tabela)`. Formaty kanoniczne pól (pkt 101): telefon `+48 22 270 70 69` (stacjonarny)
albo `+48 660 558 097` (komórkowy), kilka wartości rozdzielonych `; `, NIP 10 cyfr, REGON
9 albo 14 cyfr z zerami, TERYT 7 cyfr z zerem. Tabele i widoki czytane dziś przez 8772
zachowują nazwy i kolumny — budowane z tych samych wierszy źródła co karty.

**Zestaw zmian (tworzą części 3 i 5; stosuje część 4; pokazuje część 2).** JSONL, wiersz:
`{"id_zmiany","tabela","klucz","pole","przed","po","zrodlo_domena","dowod","ustalono","autor","uwagi"}`.
`dowod` to adres strony albo rejestru i cytat, z którego wartość ustalono.

**Bieg (część 3).** `python3 -m kod.aktualizacja.przygotuj_podmiany --bieg <nr> --wyjscie <katalog>`
— pobiera źródła (automatyka zależna), liczy podmiany wobec źródła prawdy wedle
`WYMAGANIA-STALE.md` 3.3–3.5, pomija odrzucone, zapisuje zestaw zmian i wykaz. Kod 0 —
wykonano, inny — awaria. `bieg_kwartalny.sh` (część 2) woła wyłącznie to.

**Bramka (część 1).** `python3 -m kod.aktualizacja.bramka_bazy --kandydat <baza> --biezaca <baza> --tryb bieg|wydanie --wynik <json>`
→ `{"werdykt": "zielony"|"czerwony"|"bez zmian", "zarzuty": [...], "liczby": {...}, "testy": {"srodowisko": "obecne"|"odtworzone", "przebieglo": N}}`.
Werdykt pomarańczowy nadaje część 2 (wydanie z biegu automatycznego), zielony — tylko
ręczne zatwierdzenie.

**Ochrona (część 7, `produkcja/usluga/ochrona.py`).** `sprawdz(zadanie) -> None | (kod, naglowki, tresc)`
na wejściu każdego żądania; `odnotuj_karte(uzytkownik, id_publiczny)` po wydaniu karty.
Część 6 wstawia oba wywołania w `api_szukaj.py` (import warunkowy), część 7 — w `api_instytucje.py`.

**Identyfikatory publiczne (część 6).** Karta ma w API identyfikator niekolejny; odwzorowanie
na identyfikator wewnętrzny trzyma część 6.

## K5. Raport części — `dokumentacja/naprawa/CZESC-N.md`

Dla każdej pozycji planu: stan (wykonane / częściowo / niewykonane + powód), dowód
(rewizja, test, polecenie z wynikiem), wytworzone zestawy zmian. Dalej: „Zmiany wymagane
u innych”, „Kroki dla agenta scalającego”, „Kroki wymagające decyzji Operatora”.
Weryfikator dopisuje sekcję „Weryfikacja” z werdyktem.
