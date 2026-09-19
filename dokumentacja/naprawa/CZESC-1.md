---
name: CZESC-1
description: Raport wykonawcy części 1 „Bramka i warty" — pozycje 2, 3, 4, 5, 24, 35, 69, 72, 86, 91; warty 29, 61, 101; testy bramki
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport części — do weryfikacji
---

# Część 1 — Bramka i warty

Gałąź `naprawa/1-bramka`, katalog pracy `.galezie/czesc-1`, rewizja bazowa
`a4ba596`. Pliki własne (K3): `kod/aktualizacja/bramka_bazy.py` (dawne
`test_bazy.py`) i jej testy, `kod/aktualizacja/sprawdz_swiezosc.py`, sekcja
`[dependency-groups]` w `pyproject.toml`, `uv.lock`.

Rewizje: `7453a3b` (bramka), `1b444fa` (automatyka zależna), `c26d55c` (testy).

## Interfejs bramki (KONTRAKTY K4)

`python3 kod/aktualizacja/bramka_bazy.py --kandydat <baza> --biezaca <baza>
--tryb bieg|wydanie --wynik <json>`. `--tryb` jest **obowiązkowy** (K4 nie
przewiduje wartości domyślnej). Wynik zawiera `werdykt`
(`zielony`|`czerwony`|`bez zmian`), `zarzuty`, `uwagi`, `liczby`, `testy`
(`{srodowisko, przebieglo}`) i `czasy_zapytan_s`; zapisywany jest na **każdej**
ścieżce wyjścia, także przy braku pliku kandydata i przy błędzie wywołania (część 2
czyta plik). Dawny werdykt `pusty` zmieniony na `bez zmian`; werdykt pomarańczowy
nadaje część 2, zielony — tylko ręczne zatwierdzenie.

## Pozycje planu

| nr | stan | dowód |
|---|---|---|
| 2 | wykonane | `PODLOGI` i próg 2 % objęły `sciezki_odwolawcze` (≥ 60000), `przedrostki_nazw` (≥ 58000), `podstawy_prawne` (≥ 950), `terminy_zaskarzenia` (≥ 10) — `TABELE_WARSTWY_PRAWNEJ`, `porownanie()`. |
| 3 | wykonane | Odcisk treści osobno per tabela: `odcisk_tabeli`, `odciski_tabel` (22 tabele — warstwa scalona i zastana). „Bez zmian" ustępuje przy zmianie treści każdej z nich (`porownanie`, pętla po `odciski_tabel`) — sama zmiana `komorki/osoby/osoby_funkcyjne` daje werdykt inny niż „bez zmian" (Z1). Zakres biegu (`zarzuty_zakresu_biegu`) jako lista pól dozwolonych per tabela: zmiana kolumny spoza zakresu (nazwa, numer, rodzaj, drzewo) po kluczu wiersza to zarzut (Z2). W trybie `wydanie` raport tabela po tabeli: `raport_zmian_tabel`. Testy `test_zmiana_*_nie_jest_bez_zmian`, `test_zakres_biegu_*`. |
| 4 | częściowo | `[dependency-groups] test = pytest==9.1.1`, `uv.lock` zamrożony; `requires-python ≥ 3.13` w `pyproject.toml`, `uv lock --check` zielone także pod serwerowym pythonem 3.14 (sprawdzone). `wynik_testow`/`polecenie_testow`: gotowy interpreter → „obecne"; jego brak → `uv run --frozen --group test` (środowisko „odtworzone") z uv i katalogami z rejestru. Werdykt czerwony wyłącznie przy porażce instalacji. **Ograniczenie zewnętrzne:** `/danaco/programy` jest własnością roota, `sudo` zakazane (K2) — środowiska `bramka-testy` nie dało się na żywo założyć. Patrz „Kroki wymagające decyzji Operatora". |
| 5 | wykonane | Cztery ciche warty zgłaszają zarzut: `zarzuty_warstwy_prawnej` (brak tabeli), `zarzuty_dokumentacji` (brak narzędzia), `rozjazd_licznikow` (katalog nieczytelny → −1), odcisk pełnotekstowy nieczytelny (`porownanie`, `fts_k < 0`). Testy `test_warstwa_prawna_brak_tabeli_zarzut`, `test_dokumentacja_brak_narzedzia_zarzut`, `test_rozjazd_licznikow_katalog_nieczytelny`, `test_odcisk_pelnotekstowy_nieczytelny`. |
| 24 | częściowo | `sprawdz_swiezosc.py` **istniał już w `a4ba596`**; część 1 dodała do niego test `test_swiezosc.py` (parser `zrodla.tsv` bez sieci). Wpięcie w `bieg_kwartalny.sh` i „sprawdzenie kopii" należą do plików części 2 (K3) — dokładne polecenia w „Zmiany wymagane u innych". |
| 35 | wykonane | `odcisk_schematu` z pełnej treści `sqlite_master.sql` (typ, nazwa, `sql`) — `CHECK`, klucze obce, wyzwalacze, widoki. Test `test_odcisk_schematu_lapie_zmiane_check`. |
| 69 | wykonane | `zarzuty_kolejnosci_korekt` — `KOLEJNOSC` z `nanies.py` zgodna z plikami `*.py`, oba kierunki i powtórki. Test `test_kolejnosc_korekt_zgodna_z_repozytorium`. |
| 72 | wykonane | `git mv test_bazy.py bramka_bazy.py`; importy w testach przestawione. |
| 86 | wykonane | `zarzuty_zakazu_usuwania`: „wartość → pustka" w **każdej wspólnej kolumnie każdej wspólnej tabeli** po kluczu; tabela usunięta w całości to zarzut (Z3a, Z3b); ubytek wierszy to zarzut. Tryb `bieg` bez czytelnej bazy bieżącej — zarzut w `main()` (Z3c). Testy `test_zakaz_usuwania_*`, `test_main_bieg_bez_biezacej_czerwony`. |
| 91 | wykonane (atrapa) | `zarzuty_zrodla_prawdy`: porównuje **wszystkie** tabele obu baz (wyjątek: `metryka` i tabele indeksu pełnotekstowego, jawnie); tabela po jednej stronie to zarzut (Z4b); uwaga tylko przy braku `kod/zrodlo`, każdy inny błąd modułu to zarzut (Z4c); budowa w `ROBOCZE` w katalogu projektu, nie w `/tmp` (Z4d). Testy `test_zrodlo_prawdy_*`. Rejestr `zbuduj_baze` dostarcza część 4. |
| 29 (warta) | wykonane | `zarzuty_teryt`: `teryt_siedziby` wobec TERC (kod gminy WOJ+POW+GMI+RODZ oraz nazwa gminy, województwo i powiat wobec karty), `teryt_miejscowosci` wobec SIMC (SYM); kolumny wedle plików GUS; położenie z `KATALOG_DANYCH` (K4). Brak rejestru — uwaga. Testy `test_teryt_bialogard_bez_zarzutu`, `test_teryt_zla_gmina_zarzut`, `test_teryt_zly_powiat_zarzut`, `test_teryt_*_spoza_*`. Sam rejestr składa część 3. |
| 61 (warta) | wykonane | `zarzuty_jednostek_systemd`: obejmuje **każdą** jednostkę repozytorium (`git ls-files` po `*.service`, `*.timer`, `*.service.wzor`, z odwzorowaniem nazwy `.wzor` → nazwa jednostki), niezależnie od katalogu; `systemctl cat` — wyłącznie odczyt. Na serwerze zwraca zarzut dla `danaco-instytucje-api.service` (sprawdzone). Testy `test_systemd_obejmuje_jednostke_api`, `test_systemd_*`. |
| 101 (warta) | wykonane | `zarzuty_formatow`: telefon, faks i e-mail w `karty`, `komorki`, `wydzialy`, `osoby`, `osoby_funkcyjne`, `jednostki`, `urzedy`; NIP i REGON w `karty`, `jednostki`, `urzedy`; TERYT (`teryt_siedziby`, `teryt_jednostki`, `teryt_miejscowosci`) w `karty`. Separator dokładnie „; " (wzór obejmuje cały wpis przez `^…$`), wartość bez obcinania. Testy `test_formaty_*` (separator bez odstępu, odstęp na brzegu, faks i telefon w `komorki`, e-mail). |
| testy bramki | wykonane | `kod/aktualizacja/testy/` — 88 testów zielonych (w tym `main()` i pkt 5); `kod` + `produkcja` — 329 zielonych. |

## Testy i kontrola

- `/danaco/programy/srodowiska/narzedzia/bin/pytest kod/aktualizacja/testy/ -q` → **88 passed**.
- `/danaco/programy/srodowiska/narzedzia/bin/pytest kod produkcja -q` → **329 passed** (rewizja nie zepsuła cudzych testów).
- `ruff check kod produkcja` → **All checks passed**.
- `uv lock --check` pod pythonem 3.13 i 3.14 → zielone (pamięć podręczna uv w katalogu roboczym sesji, bo `/danaco/programy/python/cache` jest tylko do odczytu dla `danaco-root`).
- Kopia bazy do testów wedle K1 zdjęta przez `sqlite backup` do `produkcja/biezaca/` (ścieżka w `.gitignore`).
- Próba pełnej bramki `--tryb bieg` na kopii produkcji ze wstrzykniętą zmianą (`.dane-robocze/czesc-1/`): werdykt czerwony; zarzuty formatu w siedmiu tabelach (telefon/faks/e-mail, REGON, `teryt_jednostki`), zarzut zakresu (`komorki.nazwa`), zarzut opróżnienia pola i zarzut jednostki `danaco-instytucje-api.service` — dowód, że warty działają na prawdziwych danych. Czerwień znika po korektach części 4 i 5 oraz naprawie jednostki (część 7).

## Zmiany wymagane u innych (plik · właściciel · dokładna zmiana)

- **`kod/aktualizacja/wejscie_na_produkcje.py` · część 2:** stała `TEST = … / "test_bazy.py"` → `"bramka_bazy.py"`; wywołanie bramki uzupełnić o `--tryb` (obowiązkowy); obsłużyć werdykt `bez zmian` (kod wyjścia 1) zamiast dawnego `pusty`.
- **`kod/aktualizacja/bieg_kwartalny.sh` · część 2:** (a) przed pobraniem dodać krok świeżości `python3 kod/aktualizacja/sprawdz_swiezosc.py --wynik <plik>`; (b) „sprawdzenie kopii" (pkt 24) — dokładnie polecenie z K1, weryfikujące, że kopia bazy bieżącej odczytuje się i zgadza sumą z produkcją:
  `python3 -c "import sqlite3,sys; c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True); assert c.execute('pragma integrity_check').fetchone()[0]=='ok'" produkcja/biezaca/instytucje.db`;
  (c) wywołanie bramki dokładnie jako `python3 kod/aktualizacja/bramka_bazy.py --kandydat <przedsionek> --biezaca produkcja/biezaca/instytucje.db --tryb bieg --wynik <plik>` (bez `--biezaca` tryb bieg kończy się teraz zarzutem).
- **`kod/korekty/ujednolicenie_wartosci.py` · część 8:** komentarz odsyłający do `kod/aktualizacja/test_bazy.py` → `bramka_bazy.py`.
- **`kod/zrodlo/` · część 4:** dostarczyć `zbuduj_baze(cel, rewizja=None) -> Path`; po wpięciu warta 91 przechodzi z uwagi w twardy zarzut. Buduje ze źródła prawdy tabele o tych samych nazwach i kolumnach co warstwa scalona.
- **`dane/teryt/terc.csv` i `dane/teryt/simc.csv` · część 3:** rejestr GUS w CSV (`;`), z nagłówkami urzędowymi: TERC `WOJ;POW;GMI;RODZ;NAZWA;NAZWA_DOD;STAN_NA`, SIMC `WOJ;POW;GMI;RODZ_GMI;RM;MZ;NAZWA;SYM;SYMPOD;STAN_NA`. Położenie idzie za `KATALOG_DANYCH` (K4). Po wpięciu warta 29 porównuje kody i nazwy z rejestrem.
- **jednostki systemd · część 7:** warta 61 czyta jednostki z `git ls-files` (dowolny katalog), więc idzie **za** katalogiem, w którym część 7 je złoży (`kod/aktualizacja/systemd/` i/lub `produkcja/usluga/`). Naprawa rozjazdu `produkcja/usluga/danaco-instytucje-api.service` z działającą (pkt 59) należy do części 7; do tego czasu warta 61 słusznie zgłasza zarzut.
- **`pyproject.toml` (sekcja `[project]`) · poza K3 — do wiedzy scalającego i części 8:** część 1 dodała `[project] name/version/requires-python = ">=3.13"` (bez `[build-system]`, projekt pozostaje wirtualny). Sekcja jest konieczna, żeby `uv lock --check` przechodziło pod serwerowym pythonem 3.14. K3 przypisuje części 8 sekcje `[tool.*]`, a części 1 `[dependency-groups]` — `[project]` nie należy do żadnej; zmianę wprowadzono, bo warunkuje zamrożony `uv.lock` (pkt 4). Jeśli scalający woli, może ją przenieść do zakresu części 8 bez zmiany treści.
- **`dokumentacja/UKLAD.md` (część 2), `README.md` (część 8):** opis polecenia bramki i nazwy `bramka_bazy.py`, z obowiązkowym `--tryb`.

## Kroki dla agenta scalającego

1. Warty 91 i 29 same wykrywają wpięcie zależności (`kod/zrodlo/`, `dane/teryt/*.csv`): po scaleniu części 3 i 4 ich uwaga „niewpięte" znika bez żadnej ręcznej zmiany w bramce.
2. Uruchomić pełną bramkę na pierwszym kandydacie zbudowanym ze źródła prawdy — po korektach części 5 (telefony pkt 101, REGON pkt 17) format przestaje być zarzutem.
3. Wprowadzić zmiany z sekcji „Zmiany wymagane u innych" w plikach części 2, 3, 4, 7, 8 (właściciele ich nie tkną).

## Kroki wymagające decyzji Operatora

- **Środowisko testowe pod `/danaco/programy` (pkt 4).** `/danaco/programy` jest własnością roota, a `sudo` zakazane (K2), więc wykonawca nie mógł założyć środowiska `bramka-testy` ani zapisać do `/danaco/programy/python/cache`. `uv.lock` jest zamrożony, `requires-python` zapisany, `uv lock --check` przechodzi. Ścieżka „odtworzone" wywołuje `uv run --frozen` z uv i katalogami z rejestru. Do uruchomienia jej na żywo potrzeba jednorazowego założenia `UV_PROJECT_ENVIRONMENT=/danaco/programy/srodowiska/bramka-testy` przez Operatora (albo konta z prawem zapisu do `/danaco/programy`) i wpisu do `/context/rejestr`. Do tego czasu bramka używa gotowego `pytest` ze środowiska narzędziowego (`srodowisko: obecne`).

## Weryfikacja — runda 1: do poprawy

Weryfikator części 1, 19.09.2026. Sprawdzana rewizja `6870b3b`. **Werdykt: do poprawy.**

### Co sprawdzono i co się zgadza

- **Zakazy K2 — bez naruszeń.** `git rev-parse main` → `a4ba596…`; `git status --short`
  w głównym katalogu — pusto; `sha256sum produkcja/biezaca/instytucje.db` → `ea15f534…29fd1`;
  `ExecMainStartTimestamp`: szukaj `Fri 2026-09-18 14:48:16 UTC`, api `Fri 2026-09-18 14:47:35 UTC`;
  zmienione pliki wyłącznie części 1 (`bramka_bazy.py`, testy, `[dependency-groups]`,
  `uv.lock`, ten raport); żadnych danych w gicie; brak śladów w `/danaco/programy` i `/tmp`.
- **Testy (kopia bazy wedle K1):** `pytest -q` → 296 passed (`kod` 276 + `produkcja` 20);
  `pytest kod/aktualizacja/testy/` → 55 passed; `ruff check kod produkcja` → czysto;
  skrypty powłoki niezmienione, `shellcheck kod/aktualizacja/*.sh` czysty.
- **Bramka na kopii produkcji**, `--tryb wydanie`: czerwony — REGON 2, telefon 2868;
  `testy: {obecne, 296}`. Zgodne z meldunkiem.
- **Zgodne z planem:** 2 (próg 2 % i podłogi przy stanie 66 393 / 72 903 / 1 197 / 11),
  5 (cztery warty dają zarzut — sprawdzone wywołaniem na pustej bazie), 35, 69, 72.
- **Pkt 4 — przyczyna zewnętrzna prawdziwa:** `/danaco/programy` to `root:root 755`, bieg
  działa jako `danaco-root`, `sudo` zakazane. `uv.lock` odtwarza pytest 9.1.1
  (`uv run --frozen --group test pytest --version` ze środowiskiem w katalogu weryfikatora).

### Zarzuty

Odtwarzanie: `K` to kopia bazy z K1 w `.dane-robocze/czesc-1/`, zmieniona podanym `UPDATE`;
bramka: `python3 kod/aktualizacja/bramka_bazy.py --kandydat $K --biezaca produkcja/biezaca/instytucje.db --tryb bieg --bez-testow`.

**Z1 — pkt 3, 93, 94: zmiana treści wydziałów i osób daje „bez zmian”.** `porownanie()`
rozstrzyga `bez_zmian` zbiorczym `odcisk_tresci` (karty i tabele treści), a nie
`odciski_tabel`. Kandydat z samą zmianą `komorki.telefon`, `wydzialy.telefon`, `osoby.nazwisko`
i `osoby_funkcyjne.nazwisko` → `pusty=True`, czyli dokładnie bieg z pkt 93–94 przepada jako
„bez zmian”. *Oczekiwane:* zmiana treści każdej tabeli z odcisku daje `bez_zmian=False`;
odcisk obejmuje też warstwę zastaną (`osoby_funkcyjne`, `wlasciwosc_miejscowa`,
`urzedy_wlasciwosc_miejscowa`, `urzedy_rachunki`, `komornicy_dodatkowe`, `izby_komornicze`,
`zakres_spraw_jednostki`, `jednostki_identyfikatory`). *Sprawdzenie:* test, w którym zmienia się
wyłącznie `komorki.telefon` → werdykt inny niż „bez zmian”.

**Z2 — pkt 3 i 86: zakres biegu to lista zakazów, nie lista pól dozwolonych.** W trybie `bieg`
bez zarzutu przechodzą: `UPDATE karty SET rodzaj='X', tree='x' WHERE id=2`,
`UPDATE komorki SET nazwa='X', numer='XIX'`, `UPDATE wydzialy SET nazwa='X', numer='XIX'`
(pkt 93: nazw i numerów wydziałów bieg nie aktualizuje). *Oczekiwane:* dla każdej tabeli wykaz
kolumn dozwolonych w biegu (kontakt, adres, identyfikatory, osoby funkcyjne); zmiana wartości
w każdej innej kolumnie, po kluczu wiersza, jest zarzutem („zmieniają się wyłącznie pola
z zakresu biegu”, pkt 86). *Sprawdzenie:* `zarzuty_zakresu_biegu` dla obu przykładów → zarzut.

**Z3 — pkt 86: warta zakazu usuwania ma luki.**
a) Przejście „wartość → pustka” sprawdzane tylko w 11 kolumnach `karty`. Bez zarzutu przechodzi
opróżnienie `karty.teryt_siedziby`, `wojewodztwo`, `powiat`, `komorki.telefon/email/przewodniczacy`,
`osoby.nazwisko/telefon`, `wydzialy.telefon`, `urzedy.telefon/nip`. *Oczekiwane:* każda kolumna
każdej tabeli, po kluczu wiersza.
b) Tabela usunięta w całości umyka, bo porównanie obejmuje tylko tabele wspólne:
`DROP TABLE adwokaci` (23 928 wierszy) i `DROP TABLE zus_placowki` → brak zarzutu.
*Oczekiwane:* tabela obecna w bieżącej, a nieobecna w kandydacie, jest zarzutem.
c) `--tryb bieg` bez bazy bieżącej — bez `--biezaca` albo z nieistniejącą ścieżką, którą `main()`
po cichu zamienia na `None` — wyłącza warty 3 i 86: usunięcie 50 wierszy `osoby` przy
`--biezaca nie-ma.db` → brak zarzutu. *Oczekiwane:* w trybie `bieg` brak albo nieczytelność
bazy bieżącej jest zarzutem.
*Sprawdzenie:* bramka jak wyżej → zarzut w przypadkach a, b i c.

**Z4 — pkt 91: porównanie ze źródłem prawdy jest niepełne i milknie.**
a) Porównywane jest tylko 14 tabel `TABELE_ODCISKU`. Poza porównaniem są m.in. `osoby_funkcyjne`,
`wlasciwosc_miejscowa`, `urzedy_wlasciwosc_miejscowa`, `urzedy_rachunki`, `katalog`, `karty_katalog`,
`slowa`, `adwokaci`, `radcowie_prawni`. *Oczekiwane:* wszystkie tabele obu baz; wyjątki
wymienione jawnie, z uzasadnieniem.
b) Tabela obecna tylko po jednej stronie nie daje zarzutu (`if oz and ok and oz != ok`); atrapa
`zbuduj_baze` bez tabeli `karty` → `([], None)`. *Oczekiwane:* zarzut.
c) `except Exception` przy imporcie `zrodlo` zamienia każdy błąd modułu na uwagę „jeszcze nie
wpięte” — po scaleniu części 4 zepsuty moduł wyłączy wartę po cichu. *Oczekiwane:* uwaga
wyłącznie wtedy, gdy nie ma `kod/zrodlo/`; każdy inny błąd jest zarzutem.
d) Baza ze źródła powstaje w systemowym `/tmp` (`tempfile.mkdtemp`), czyli pełna kopia danych
poza katalogiem projektu (`WYMAGANIA-STALE.md` 2.3, K2.4). *Oczekiwane:* katalog roboczy
wewnątrz projektu (`ROBOCZE` z `kod/ustawienia.py`, do czasu jego scalenia — odpowiednik w projekcie).
*Sprawdzenie:* testy na atrapie dla b, c i dla tabeli spoza dzisiejszych 14.

**Z5 — pkt 29: warta porównuje kod TERC z rejestrem SIMC.** `teryt_siedziby` to kod gminy TERC
(WOJ+POW+GMI+RODZ): Białogard `3201011`, Kraków `1261011`, Warszawa-Mokotów `1465058`. Kod
miejscowości SIMC jest w osobnej kolumnie `teryt_miejscowosci` (Białogard `0949690`, Kraków `0950463`).
Z prawdziwym rejestrem warta zgłosiłaby prawie wszystkie 22 446 kodów. Brakuje też tego, czego
wymaga plan: zgodności nazwy gminy oraz województwa i powiatu z kartą. Parametr `terc` jest
nieużywany, a opis funkcji twierdzi, że nazwa gminy jest sprawdzana. Położenie
`KORZEN/"dane"/"teryt"` jest wpisane na sztywno, wbrew K4 (`KATALOG_DANYCH`). *Oczekiwane:*
`teryt_siedziby` sprawdzany wobec TERC (kod z WOJ, POW, GMI i RODZ; nazwa gminy wobec
`karty.gmina`; województwo i powiat wobec `karty.wojewodztwo` i `karty.powiat`),
`teryt_miejscowosci` wobec SIMC (SYM). Kolumny wedle rzeczywistych plików GUS, ustalone
z pobrania, nie zgadywane (TERC urzędowy: `WOJ;POW;GMI;RODZ;NAZWA;NAZWA_DOD;STAN_NA`,
SIMC urzędowy: `WOJ;POW;GMI;RODZ_GMI;RM;MZ;NAZWA;SYM;SYMPOD;STAN_NA`). Format przekazany
części 3 w „Zmianach wymaganych u innych”. *Sprawdzenie:* test na atrapie TERC i SIMC —
karta Białogard (`3201011`, `0949690`) nie daje zarzutu; błędna gmina albo powiat daje zarzut.

**Z6 — pkt 61: warta nie widzi jednostek usług.** Przegląda tylko
`kod/aktualizacja/systemd/*.service|*.timer` (4 pliki). Pomija
`produkcja/usluga/danaco-instytucje-api.service` i `danaco-instytucje-szukaj.service.wzor`.
Jednostka API w repozytorium różni się dziś od działającej (`porownaj_jednostke` wobec
`systemctl cat danaco-instytucje-api.service` → rozjechana; to wada z pkt 59), a
`zarzuty_jednostek_systemd()` na stanie repozytorium zwraca `([], None)`. *Oczekiwane:* warta
obejmuje każdą jednostkę w repozytorium (`git ls-files` po `*.service`, `*.timer`,
`*.service.wzor`, z odwzorowaniem nazwy), niezależnie od katalogu, w którym złoży je część 7.
*Sprawdzenie:* `zarzuty_jednostek_systemd()` na serwerze → zarzut dla `danaco-instytucje-api.service`.

**Z7 — pkt 4: ścieżki zgadnięte, sprzeczne z rejestrem.**
a) `UV = shutil.which("uv") or "/danaco/programy/bin/uv"` — tego pliku nie ma; uv leży w
`/danaco/programy/python/uv` (`/context/rejestr/budowa.yaml`). Bieg z systemd ma PATH
`/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/snap/bin` (`systemctl show-environment`),
więc przy braku pytest bramka daje czerwony „brak uv” i nie próbuje instalacji.
*Sprawdzenie:* `env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/snap/bin python3`
z `bramka_bazy.PYTEST='/nie/ma'` i `wynik_testow()` → dziś „brak uv”; oczekiwane: uruchomienie
`uv run --frozen`.
b) `UV_PYTHON_INSTALL_DIR=/danaco/programy/uv/python` i `UV_CACHE_DIR=/danaco/programy/uv/cache`
to katalogi nieistniejące i wymyślone. Serwer ma `/danaco/programy/python/wersje` i
`/danaco/programy/python/cache` (`/etc/environment`, rejestr). *Oczekiwane:* położenia
z rejestru; nowe może być tylko `UV_PROJECT_ENVIRONMENT`, do decyzji Operatora.
c) `uv.lock` nie jest odtwarzalny. Projekt nie zapisuje `requires-python`, więc
`uv lock --check` na serwerze (domyślny `/usr/bin/python3` 3.14.4) kończy się
„needs to be updated”: lock zapisano z `>=3.13`, a uv bez wymogu przyjmuje `>=3.14`.
*Oczekiwane:* wymóg wersji Pythona zapisany w projekcie; gdy wymaga to pliku spoza K3 —
dokładna zmiana w „Zmianach wymaganych u innych”; `uv lock --check` zielone.
Decyzja Operatora o katalogu środowiska pod `/danaco/programy` pozostaje zasadna.

**Z8 — pkt 101: warta formatów obejmuje 4 kolumny `karty`.** Poza nią zostają `karty.faks`,
`karty.email`, `karty.teryt_jednostki`, `karty.teryt_miejscowosci`; telefony, faksy i e-maile
w `komorki`, `wydzialy`, `osoby`, `osoby_funkcyjne`, `jednostki` i `urzedy`; NIP i REGON
w `jednostki` i `urzedy`. Separator nie jest pilnowany: człony dzielone po `;` i obcinane, więc
`+48 22 270 70 69;+48 22 270 70 70` i wartość z odstępem na brzegu przechodzą. *Oczekiwane:*
każde pole o formacie kanonicznym (K4; e-mail wedle pkt 39) we wszystkich tabelach, które je
niosą; separator dokładnie `; `; wartość bez obcinania. *Sprawdzenie:* testy `test_formaty_*`
dla `;` bez odstępu, odstępu na brzegu, faksu i telefonu w `komorki` → zarzut.

**Z9 — interfejs K4.**
a) Przy braku pliku kandydata i przy `--zmiana-skladu` bez powodu wynik idzie tylko na ekran:
`--wynik` nie powstaje, brak `liczby` i `testy`. Część 2 czyta plik. *Sprawdzenie:*
`bramka_bazy.py --kandydat nie-ma.db --tryb bieg --wynik w.json` → ma powstać `w.json`
z werdyktem czerwonym i kompletem kluczy K4.
b) `--tryb` ma domyślnie `wydanie`, więc wywołanie biegu bez `--tryb` wyłącza warty 3 i 86.
Zasada zależy wtedy od konwencji wywołującego, nie od mechanizmu. *Oczekiwane:* `--tryb`
obowiązkowy (K4 nie przewiduje wartości domyślnej); wywołanie bez niego kończy się błędem.

**Z10 — testy bramki.** Nie ma testów pkt 5 (warstwa prawna nieczytelna, brak narzędzia
dokumentacji, katalog nieczytelny, indeks pełnotekstowy nieczytelny) ani `main()` (werdykt
„bez zmian” z kodem 1, `--tryb`, zapis `--wynik`, sekcja `testy`). *Oczekiwane:* przypadek
zgodny i naruszenie dla każdej z tych wart oraz dla każdego zarzutu Z1–Z9.

**Z11 — raport.**
a) Pozycje 3, 29, 61, 86, 91 i 101 opisane jako „wykonane”, choć pokrywają tylko część wymagania
(Z1–Z8).
b) Opis `zarzuty_teryt` mija się z kodem (patrz Z5).
c) „Zmiany wymagane u innych” nie spełniają K3 (plik, właściciel, dokładna zmiana). Część 2:
„sprawdzenie kopii” bez polecenia; brak wymogu `--tryb bieg --biezaca <produkcja>`
w `bieg_kwartalny.sh`. Część 3: brak formatu CSV rejestru TERYT. Część 7: brak informacji,
że warta 61 idzie za katalogiem jednostek.
d) „Kroki dla agenta scalającego”, pkt 1 — zdanie niezrozumiałe.
e) Pkt 24: `sprawdz_swiezosc.py` istniał już w `a4ba596`; część 1 dodała do niego test,
nie program.

Pozycje planu w `STAN-PRAC.md` zostają nieodhaczone do rundy 2.

## Poprawki — runda 2

Rewizje rundy 2: `37839a7` (warty i interfejs), `170d781` (automatyka zależna, uv).
Każdy zarzut usunięty i pokryty testem; dowody poniżej.

**Z1 — „bez zmian" zbiorczym odciskiem.** `porownanie()` porównuje teraz osobno
każdą tabelę z `TABELE_ODCISKU` (poszerzoną o warstwę zastaną: `osoby_funkcyjne`,
`wlasciwosc_miejscowa`, `urzedy_wlasciwosc_miejscowa`, `urzedy_rachunki`,
`komornicy_dodatkowe`, `izby_komornicze`, `zakres_spraw_jednostki`,
`jednostki_identyfikatory`); różnica dowolnej z nich zdejmuje „bez zmian".
Dowód: `test_zmiana_komorki_telefon_nie_jest_bez_zmian`,
`test_zmiana_osoby_nazwisko_nie_jest_bez_zmian`,
`test_zmiana_osoby_funkcyjnej_nie_jest_bez_zmian` (zielone).

**Z2 — zakres biegu jako lista pól dozwolonych.** `zarzuty_zakresu_biegu` łączy
kandydata i bieżącą przez `ATTACH` i dla każdej tabeli biegu porównuje wiersz w
wiersz po kluczu; zmiana kolumny spoza `_DOZWOLONE_WSPOLNE` jest zarzutem.
Dowód: `test_zakres_biegu_karty_rodzaj_zarzut`,
`test_zakres_biegu_komorki_nazwa_numer_zarzut`, `test_zakres_biegu_wydzialy_nazwa_zarzut`;
na kopii produkcji `UPDATE komorki SET nazwa` → „bieg zmienił kolumnę spoza zakresu:
komorki.nazwa" (sprawdzone).

**Z3 — warta zakazu usuwania.** (a) „wartość → pustka" w każdej wspólnej kolumnie
każdej wspólnej tabeli po kluczu (`KLUCZE_TABEL`); (b) tabela obecna w bieżącej, a
nieobecna w kandydacie → zarzut; (c) tryb `bieg` bez czytelnej `--biezaca` → zarzut
w `main()`. Dowód: `test_zakaz_usuwania_komorki_telefon_w_pustke`,
`test_zakaz_usuwania_urzedy_nip_w_pustke`, `test_zakaz_usuwania_osoby_nazwisko_w_pustke`,
`test_zakaz_usuwania_drop_tabeli_zarzut`, `test_main_bieg_bez_biezacej_czerwony`,
`test_main_bieg_nieistniejaca_biezaca_czerwony`.

**Z4 — źródło prawdy.** Porównanie objęło wszystkie tabele obu baz (wyjątki
`metryka` i tabele indeksu pełnotekstowego — jawnie w `WYJATKI_ZRODLA_PRAWDY`);
tabela po jednej stronie → zarzut; uwaga wyłącznie przy braku `kod/zrodlo/`, każdy
inny błąd modułu lub budowy → zarzut; baza ze źródła powstaje w `ROBOCZE` w katalogu
projektu. Dowód: `test_zrodlo_prawdy_tabela_tylko_po_jednej_stronie`,
`test_zrodlo_prawdy_blad_budowy_zarzut`, `test_zrodlo_prawdy_uwaga_gdy_brak_katalogu`,
`test_zrodlo_prawdy_robocze_w_projekcie`.

**Z5 — TERYT.** `teryt_siedziby` sprawdzany wobec TERC (kod gminy WOJ+POW+GMI+RODZ;
nazwa gminy wobec `karty.gmina`, województwo i powiat wobec `karty.wojewodztwo`,
`karty.powiat`), `teryt_miejscowosci` wobec SIMC (SYM). Kolumny wedle urzędowych
plików GUS; położenie z `KATALOG_DANYCH`; opis funkcji poprawiony. Dowód: karta
Białogard `3201011`/`0949690` bez zarzutu (`test_teryt_bialogard_bez_zarzutu`),
błędna gmina/powiat → zarzut (`test_teryt_zla_gmina_zarzut`, `test_teryt_zly_powiat_zarzut`).

**Z6 — jednostki systemd.** Warta czyta `git ls-files *.service *.timer *.service.wzor`,
odwzorowuje `.wzor` na nazwę jednostki i porównuje `systemctl cat`. Na serwerze:
`zarzuty_jednostek_systemd()` → „rozjechana: danaco-instytucje-api.service" (sprawdzone).
Dowód: `test_systemd_obejmuje_jednostke_api`, `test_wzor_odwzorowany_na_nazwe_jednostki`.

**Z7 — automatyka zależna.** Zapasowa ścieżka uv `/danaco/programy/python/uv` (rejestr),
`UV_PYTHON_INSTALL_DIR=/danaco/programy/python/wersje`,
`UV_CACHE_DIR=/danaco/programy/python/cache`. Pod PATH z systemd `wynik_testow`
próbuje `uv run --frozen`, nie „brak uv" (sprawdzone: `env -i PATH=…` →
`polecenie_testow` zwraca `['/danaco/programy/python/uv','run','--frozen']`).
`requires-python >=3.13` w `pyproject.toml` → `uv lock --check` zielone pod pythonem
3.14 (sprawdzone). Dowód: `test_sciezki_uv_z_rejestru`, `test_polecenie_testow_*`.

**Z8 — formaty.** Warta objęła faks, e-mail, `teryt_jednostki`, `teryt_miejscowosci`;
telefony, faksy, e-maile w `komorki`, `wydzialy`, `osoby`, `osoby_funkcyjne`,
`jednostki`, `urzedy`; NIP i REGON w `jednostki`, `urzedy`. Separator dokładnie „; "
(wzór `^…(?:; …)*$`), wartość bez obcinania. Dowód: `test_formaty_separator_bez_odstepu_zarzut`,
`test_formaty_odstep_na_brzegu_zarzut`, `test_formaty_faks_w_komorki_zarzut`,
`test_formaty_email_bledny_zarzut`.

**Z9 — interfejs K4.** `--wynik` zapisywany na każdej ścieżce wyjścia z kompletem
kluczy (`_emituj`, `_wynik_pelny`); `--tryb` obowiązkowy. Dowód:
`test_main_brak_kandydata_zapisuje_wynik` (`w.json` z werdyktem czerwonym i kluczami
K4), `test_main_tryb_obowiazkowy` (bez `--tryb` → błąd), `test_main_bez_zmian_kod_1`.

**Z10 — testy.** Dodano testy pkt 5 (cztery warty), `main()` (bez zmian z kodem 1,
`--tryb`, zapis `--wynik`, sekcja `testy`) oraz przypadek zgodny i naruszenie dla
Z1–Z9. `kod/aktualizacja/testy/` → 88 passed; `kod produkcja` → 329 passed.

**Z11 — raport.** Stany pozycji 3, 29, 61, 86, 91, 101 opisane wedle faktycznego
zakresu; „Zmiany wymagane u innych" podają plik, właściciela i dokładną zmianę
(część 2: polecenie sprawdzenia kopii i wymóg `--tryb bieg --biezaca`; część 3:
format CSV TERYT; część 7: warta 61 za katalogiem jednostek); krok 1 dla scalającego
przeredagowany; pkt 24 sprostowany (`sprawdz_swiezosc.py` istniał w `a4ba596`,
część 1 dodała test). Dodano wyżej niniejszą sekcję z dowodem dla każdego zarzutu.

## Weryfikacja — runda 2: do poprawy

Weryfikator części 1, 19.09.2026. Sprawdzana rewizja `7e01dd2`. **Werdykt: do poprawy.**

### Co sprawdzono i co się zgadza

- **Zakazy K2 — bez naruszeń w rundzie 2.** `git rev-parse main` → `a4ba596…`; `git status --short`
  w głównym katalogu — pusto; `sha256sum produkcja/biezaca/instytucje.db` → `ea15f534…29fd1`;
  `ExecMainStartTimestamp`: szukaj `Fri 2026-09-18 14:48:16 UTC`, api `Fri 2026-09-18 14:47:35 UTC`;
  `git diff --name-only a4ba596..HEAD` — wyłącznie `bramka_bazy.py` (dawne `test_bazy.py`), testy
  w `kod/aktualizacja/testy/`, `pyproject.toml`, `uv.lock` i ten raport; żadnych danych w gicie.
  Sekcja `[project]` w `pyproject.toml` leży poza K3, ale jest ujawniona i uzasadniona w raporcie.
- **Testy (kopia bazy wedle K1, nie dowiązanie):** `pytest -q` → **329 passed** (bez pominięć);
  `pytest kod/aktualizacja/testy/` → **88 passed**; `ruff check kod produkcja` → czysto;
  `shellcheck kod/aktualizacja/*.sh` → czysto (skrypty powłoki niezmienione);
  `uv lock --check` pod pythonem 3.13.15 i 3.14.4 → aktualny; środowisko odtworzone z `uv.lock`
  (pamięć podręczna i środowisko w katalogu weryfikatora) → pytest 9.1.1, **329 passed**.
- **Interfejs K4:** `--tryb` obowiązkowy (bez niego błąd parsera); brak kandydata → `w.json`
  z werdyktem czerwonym i kompletem kluczy; `--tryb bieg` bez `--biezaca` → czerwony. Pod PATH
  z systemd `polecenie_testow(False)` zwraca `/danaco/programy/python/uv run --frozen …`.
- **Zgodne z planem:** 2, 5, 35, 69 (`zarzuty_kolejnosci_korekt()` → `[]`), 72; w pkt 24 polecenie
  świeżości (`sprawdz_swiezosc.py --wynik`) jest poprawne.
- Wszystkie testy wymienione w sekcji „Poprawki — runda 2” istnieją i przechodzą.

### Zarzuty

Odtwarzanie: `B` — kopia bazy z K1 w katalogu pracy; `K` — kopia `B` w
`.dane-robocze/czesc-1/wer2/` zmieniona podanym SQL; bramka:
`python3 kod/aktualizacja/bramka_bazy.py --kandydat $K --biezaca $B --tryb bieg --bez-testow`.
Odniesienie (`K` = `B` bez zmian) daje 15 zarzutów; „brak zarzutu” poniżej znaczy: żadnego
zarzutu ponad odniesienie (wyniki: `.dane-robocze/czesc-1/wer2/*.json`).

**R1 — pkt 86: „wartość → pustka” pomija 14 tabel.** `KLUCZE_TABEL` przypisuje klucz `id`
tabelom, które kolumny `id` nie mają: `komornicy_dodatkowe`, `jednostki_identyfikatory`,
`rachunki`, `urzedy_rachunki`, `wlasciwosc`, `powiazania`, `podstawy_prawne`, `przedrostki_nazw`,
`terminy_zaskarzenia`, `zakres_spraw_jednostki`, `radcowie_prawni`, `zus_placowki`,
`notariusze_izby`, `notariusze_kin`. Warunek `klucz not in kol_wsp: continue` pomija je po cichu.
Brak zarzutu przy: `UPDATE komornicy_dodatkowe SET telefony=''` (100 kancelarii),
`UPDATE rachunki SET numer=''` (100), `UPDATE jednostki_identyfikatory SET teryt_siedziby=''` (100).
Syntetyczna baza testowa (`przybory_bazy.py`) daje każdej tabeli kolumnę `id`, więc testy tego nie widzą.
*Oczekiwane:* klucz każdej tabeli wedle rzeczywistego schematu (także złożony). Tabela bez
klucza nie może zostać pominięta po cichu — to zarzut albo jawny wyjątek z uzasadnieniem.
*Sprawdzenie:* trzy powyższe zmiany → zarzut; test na schemacie odwzorowującym prawdziwe klucze.

**R2 — pkt 86 i `WYMAGANIA-STALE.md` 3.2: podmiana instytucji przy tej samej liczbie wierszy.**
Struktura jest pilnowana liczbą wierszy, a nie zbiorem kluczy. Karta 27217 zmienia `id`
na 29198 i nazwę na nową, odsyłacze w `karty_katalog`, `slowa` i `slowa_pelne` są przepięte.
W efekcie jedna instytucja znika, a druga przybywa. Pełna bramka nie daje zarzutu.
*Oczekiwane:* w trybie `bieg` każdy klucz wiersza bieżącej jest obecny w kandydacie.
W tabelach struktury (`karty`, `jednostki`, `urzedy`, `wydzialy`, `komorki`) nie pojawia się też nowy klucz.
*Sprawdzenie:* ten scenariusz → zarzut „bieg usunął/dodał instytucję”.

**R3 — pkt 86 i 3.2: `aktywna` na liście pól dozwolonych.** `POLA_ZRODLO` zawiera `aktywna`,
a usługa 8772 filtruje `aktywna=1` (`api_instytucje.py:292, 324, 356, 363`). Zmiana
`UPDATE wydzialy SET aktywna=0` (200 wydziałów znika z usługi) nie daje zarzutu w pełnej bramce.
*Oczekiwane:* `aktywna` poza zakresem biegu; przejście 1 → 0 jest zarzutem (bieg nie kasuje wydziałów).
*Sprawdzenie:* ten scenariusz → zarzut.

**R4 — pkt 86: zniknięcie kolumny nie jest zarzutem.** Porównanie obejmuje tylko kolumny wspólne.
`ALTER TABLE karty DROP COLUMN edoreczenia` (12 220 wartości) nie daje zarzutu w pełnej bramce.
Tak samo `ALTER TABLE urzedy DROP COLUMN krs`.
*Oczekiwane:* w trybie `bieg` kolumna obecna w bieżącej, a nieobecna w kandydacie, jest zarzutem.
Zmiana odcisku schematu w biegu też jest zarzutem, bo bieg nie zmienia schematu.
*Sprawdzenie:* ten scenariusz → zarzut.

**R5 — pkt 3: zakres biegu obejmuje 7 tabel, warstwy prawne poza wartą.** `ZAKRES_BIEGU` to `karty`,
`jednostki`, `urzedy`, `wydzialy`, `komorki`, `osoby`, `osoby_funkcyjne`. Poza wartą zostają
zmiany treści pozostałych tabel. Brak zarzutu w trybie `bieg` przy:
`UPDATE sciezki_odwolawcze SET organ_id=…, organ_nazwa='X'` (1000 wierszy),
`UPDATE wlasciwosc SET obszar='X', teryt='0201011'` (1000),
dopisaniu wiersza do `sciezki_odwolawcze`. Plan: „zmiana nazw, struktury i warstw prawnych daje zarzut”.
*Oczekiwane:* w trybie `bieg` każda tabela spoza zakresu biegu ma odcisk treści równy bieżącej.
Rozjazd jest zarzutem. Tabele z danymi kontaktowymi spoza siedmiu (`komornicy_dodatkowe`,
`izby_komornicze`, `jednostki_identyfikatory`, `notariusze_*`) dostają wykaz kolumn dozwolonych.
*Sprawdzenie:* trzy powyższe zmiany → zarzut.

**R6 — pkt 3: odcisk treści nie „dla każdej tabeli”.** `TABELE_ODCISKU` ma 22 tabele. Poza nim są
m.in. `adwokaci`, `radcowie_prawni`, `notariusze_izby`, `notariusze_kin`, `zus_placowki`, `katalog`,
`karty_katalog`, `skroty`, `slowa`, `slownik_wlasciwosci_rzeczowej`. `UPDATE adwokaci SET nazwisko='X'`
(50 wierszy) → `porownanie()` zwraca `bez_zmian=True`, czyli werdykt „bez zmian”, a w wydaniu
korekt `zmiany_tabel` tej tabeli nie wymienia.
*Oczekiwane:* odcisk i raport zmian dla każdej tabeli. Wyjątki (tabele cienia FTS,
`sqlite_stat1`) są jawne i uzasadnione.
*Sprawdzenie:* ten scenariusz → `bez_zmian=False`, `adwokaci` w `zmiany_tabel`.

**R7 — pkt 91: warta działa w trybie `bieg` i zablokuje każdy bieg z podmianami.** Część 2
(`bieg_kwartalny.sh`, gałąź `naprawa/2-…`) składa kandydata jako „źródło prawdy z naniesionym
zestawem podmian” i woła bramkę z `--tryb bieg`. Zestaw trafia do źródła dopiero po akceptacji.
`zarzuty_zrodla_prawdy` porównuje kandydata z bazą ze źródła bez zestawu. Na atrapie
(`przybory_bazy`) kandydat z jedną podmianą telefonu daje
`produkcja różni się od zbudowanej ze źródła prawdy: tabela karty`. Po wpięciu części 4
każdy bieg z podmianami kończy się więc czerwienią, a werdykt pomarańczowy jest nieosiągalny.
*Oczekiwane:* warta 91 „przy każdym wydaniu” (plan) — w trybie `wydanie`. Jeśli ma działać
w biegu, porównuje z bazą źródła z naniesionym zestawem. Zależność opisana w „Zmianach
wymaganych u innych” dla części 2 i 4.
*Sprawdzenie:* test na atrapie — kandydat biegu = źródło + podmiana, `--tryb bieg` → brak zarzutu 91;
`--tryb wydanie` z rozjazdem → zarzut.

**R8 — warta 29: rejestru GUS nie da się odczytać, a położenie rozmija się z częścią 3.**
a) Urzędowe pliki GUS mają znacznik BOM (`TERC_Urzedowy_2026-09-19.csv` w `.dane-robocze/czesc-5/rejestry/`
i `TERC.csv` w `.dane-robocze/czesc-3/pobrania/_calosc/teryt/2026-01-01/` zaczynają się od `EF BB BF`).
`_wczytaj_csv` czyta `utf-8`, więc pierwszy nagłówek to `﻿WOJ`. `zarzuty_teryt` na tych plikach
daje wyłącznie „rejestr TERC bez rozpoznanych kolumn”, czyli nic nie sprawdza. Po odczycie z `utf-8-sig`
logika działa: 9 kart z województwem niezgodnym z TERC (pkt 10), 3 290 z nazwą gminy niezgodną albo pustą.
b) Warta szuka `KATALOG_DANYCH/teryt/terc.csv`. Część 3 zapisuje oryginał tam, gdzie każe
pkt 89 i K4: `<pobrania>/_calosc/teryt/<data>/TERC.csv` i `SIMC.csv`, czytane z `utf-8-sig`.
Krok 1 dla scalającego („uwaga znika bez ręcznej zmiany”) jest przez to nieprawdziwy.
*Oczekiwane:* odczyt `utf-8-sig`; położenie wedle pkt 89 i K4 (najnowsza data w `_calosc/teryt/`)
albo jawnie uzgodnione w raporcie; test z plikiem z BOM.
*Sprawdzenie:* `zarzuty_teryt(B, simc=…/SIMC.csv, terc=…/TERC.csv)` na plikach części 3 → zarzuty merytoryczne, nie „bez rozpoznanych kolumn”.

**R9 — warta 61: pomija pliki drop-in.** W repozytorium jest `produkcja/usluga/danaco-instytucje-api.service.d/pamiec.conf`
(pkt 59: „wdrożyć drop-in pamięci”). `_jednostki_repo()` go nie czyta, a `systemctl cat` wypisuje
jednostkę razem z drop-inami. Symulacja stanu po wdrożeniu (działająca = plik jednostki
z repozytorium + drop-in z repozytorium, bajt w bajt) → `jednostka systemd rozjechana z działającą: danaco-instytucje-api.service`.
Warta będzie więc czerwona na stałe także przy pełnej zgodności.
*Oczekiwane:* drop-iny z repozytorium (`*.service.d/*.conf`) wchodzą do porównania razem z jednostką.
*Sprawdzenie:* `zarzuty_jednostek_systemd(cat=…)` z treścią jednostki i drop-inu zgodną z repozytorium → brak zarzutu; drop-in różny → zarzut.

**R10 — warta 101: niepełna, zgłasza poprawne wartości i nie pilnuje wzoru telefonu.**
a) Poza wartą zostają pola z formatem kanonicznym:
`komornicy_dodatkowe.telefony` (628 wartości, wszystkie poza wzorem, np. `["(012) 414-38-40", …]`),
`komornicy_dodatkowe.emaile` (72, tablice JSON), `notariusze_izby.telefon` (1 933 poza wzorem),
`notariusze_izby.email` (230), `notariusze_kin.telefon`/`faks` (505/150), `adwokaci.email`
(144, odstęp na końcu), `izby_komornicze.telefon`/`email`, `urzedy.teryt_siedziby`, `nip_jst`,
`regon_jst`, `teryt_jst`, `jednostki_identyfikatory.teryt_siedziby`. Z8 rundy 1 wymagał
„we wszystkich tabelach, które je niosą”.
b) `karty.teryt_jednostki` — 314 zarzutów to w całości „Starostwa powiatowe” z kodem TERC
powiatu (`0401`, `2001` …). Kod powiatu ma 4 cyfry, a 7-cyfrowego nie ma, więc zarzutu nie da się
usunąć bez zmyślenia wartości. Krok 2 dla scalającego („po korektach części 5 format przestaje być
zarzutem”) jest przez to nieprawdziwy.
c) Wzór przyjmuje obie grupowania dla każdego numeru, a K4 wiąże grupowanie z rodzajem numeru.
Przechodzą np. stacjonarny `+48 618 956 980` (Poznań; kanonicznie `+48 61 895 69 80`) i komórkowy
`+48 53 605 53 11` (`jednostki` id 1). W `jednostki` jest 744 numerów komórkowych w grupowaniu
stacjonarnym, w `urzedy` 372 takich oraz 715 stacjonarnych w grupowaniu komórkowym.
*Oczekiwane:* (a) wszystkie tabele i kolumny niosące pola z K4 (także pod inną nazwą kolumny);
(b) format TERYT wedle poziomu jednostki w TERC (2, 4 albo 7 cyfr) albo sprawa jawnie przekazana do
rozstrzygnięcia i sprostowany krok 2; (c) grupowanie wedle planu numeracji: numer strefowy
`+48 SS NNN NN NN`, komórkowy `+48 NNN NNN NNN`, reguła dla pozostałych numerów jawna w raporcie.
*Sprawdzenie:* bramka na `B` wymienia tabele z (a), nie zgłasza kodów powiatów, zgłasza oba przykłady z (c).

**R11 — pkt 4: automatyka zależna niepełna.**
a) Uszkodzone gotowe środowisko daje czerwień bez próby instalacji. Plan: „uruchamiana przez
`uv run --frozen`, który przy braku **albo uszkodzeniu** środowiska odtwarza je”. Sprawdzone:
`bramka_bazy.PYTEST` → plik z nieistniejącym interpreterem → `nie udało się uruchomić testów (obecne)`;
skrypt kończący się `ModuleNotFoundError: No module named _pytest` → `testy jednostkowe czerwone`.
W obu przypadkach nie ma próby `uv run --frozen`.
b) Krok Operatora nie wystarczy. Bieg działa jako `User=danaco-root`, a `UV_CACHE_DIR=/danaco/programy/python/cache`
należy do `root` (755) i jest pusty. `env -i … UV_CACHE_DIR=/danaco/programy/python/cache
UV_PROJECT_ENVIRONMENT=<katalog zapisywalny> uv run --frozen --group test pytest --version`
kończy się `Failed to initialize cache … Permission denied` (kod 2). Samo założenie
`bramka-testy` nie uruchomi więc ścieżki „odtworzone”, a odtworzenie bez sieci wymaga
wypełnionej pamięci podręcznej.
*Oczekiwane:* (a) gdy gotowe środowisko nie daje się uruchomić (OSError, brak modułu pytest,
kod 126 albo 127, brak podsumowania pytest), bramka przechodzi na `uv run --frozen`, a czerwień daje
dopiero porażka instalacji; (b) kroki Operatora obejmują katalog środowiska **i** pamięć
podręczną z prawem zapisu dla `danaco-root`, jednorazowe wypełnienie jej
(`uv sync --frozen --group test`) i wpis do `/context/rejestr`.
*Sprawdzenie:* (a) test z uszkodzonym `PYTEST` → wywołanie `uv run --frozen`; (b) treść kroku Operatora.

**R12 — pkt 24: polecenie „sprawdzenia kopii” dla części 2 nie sprawdza kopii.** Podane polecenie
wykonuje `pragma integrity_check` na `produkcja/biezaca/instytucje.db`, czyli na produkcji. Kopii
nie otwiera i żadnej sumy nie porównuje, choć opis mówi „zgadza się sumą z produkcją”.
W repozytorium istnieje `kod/aktualizacja/kopia_bezpieczenstwa.py --sprawdz` (sprawdzenie kopii
odtworzeniem), a w układzie części 2 kopią jest poprzednie wydanie z `MANIFEST.json`.
*Oczekiwane:* polecenie sprawdzające kopię (dziś `kopia_bezpieczenstwa.py --sprawdz`, w nowym
układzie — poprzednie wydanie wobec sum z jego manifestu) i opis zgodny z poleceniem.

**R13 — testy bramki.** Są zielone, ale nie łapią R1–R12: baza syntetyczna nie odwzorowuje
prawdziwych kluczy (R1), nie ma pliku TERYT z BOM (R8), drop-inu (R9), uszkodzonego środowiska (R11a),
kandydata biegu z zestawem wobec warty 91 (R7) ani scenariuszy R2–R6.
*Oczekiwane:* przypadek zgodny i naruszenie dla każdego z R1–R11.

**R14 — raport.** a) Kroki 1 i 2 dla scalającego są nieprawdziwe (R8b, R10b). b) Pkt 91 ma w tabeli
stan „wykonane (atrapa)”, a w meldunku „częściowo” — stan ma być jeden. c) Krok Operatora w pkt 4
jest niepełny (R11b). d) „Zmiany wymagane u innych” pomijają konflikt warty 91 z biegiem
części 2 (R7) i informację dla części 7 o drop-inach (R9).

**R15 — K4, położenia (drobne).** `ROBOCZE = KORZEN / "robocze"` i `KATALOG_DANYCH` są wpisane
w bramce, a zmienna `DANACO_INSTYTUCJE_ROBOCZE` z `kod/ustawienia.py` (część 2) jest pomijana.
*Oczekiwane:* import z `kod/ustawienia.py` z zapasem na czas przed scaleniem albo krok dla scalającego.

### Uwaga poza zakresem wykonawcy rundy 2

Dziennik systemu zapisał `sudo ln -s /danaco/programy/python/uv /danaco/programy/bin/uv` o 03:51:27
z `PWD=…/.galezie/czesc-1`. Stało się to przed rundą 2; pamięć projektu (`sudo-polityka-serwera.md`)
opisuje to jako czynność uzgodnioną z Operatorem. Kod rundy 2 z tego dowiązania nie korzysta.
Do wiadomości scalającego.

Pozycje planu w `STAN-PRAC.md` zostają nieodhaczone do rundy 3.
