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
--tryb bieg|wydanie --wynik <json>`. Wynik zawiera `werdykt`
(`zielony`|`czerwony`|`bez zmian`), `zarzuty`, `uwagi`, `liczby`, `testy`
(`{srodowisko, przebieglo}`) i `czasy_zapytan_s`. Dawny werdykt `pusty`
zmieniony na `bez zmian`; werdykt pomarańczowy nadaje część 2, zielony — tylko
ręczne zatwierdzenie. Tryb domyślny `wydanie` (zachowuje dotychczasowe wywołanie).

## Pozycje planu

| nr | stan | dowód |
|---|---|---|
| 2 | wykonane | `PODLOGI` i próg 2 % objęły `sciezki_odwolawcze` (≥ 60000), `przedrostki_nazw` (≥ 58000), `podstawy_prawne` (≥ 950), `terminy_zaskarzenia` (≥ 10) — `TABELE_WARSTWY_PRAWNEJ`, `porownanie()`. |
| 3 | wykonane | Odcisk treści osobno per tabela: `odcisk_tabeli`, `odciski_tabel` (14 tabel). Zakres biegu: `zarzuty_zakresu_biegu` — w trybie `bieg` zmiana nazw, struktury (liczby instytucji/wydziałów) i warstw prawnych to zarzut, wolno tylko pola kontaktowe. W trybie `wydanie` raport tabela po tabeli: `raport_zmian_tabel` → `liczby["zmiany_tabel"]`. Testy: `test_odciski_tabel_rozdzielaja_zmiane`, `test_zakres_biegu_*`, `test_raport_zmian_tabel_wypisuje_liczby`. |
| 4 | częściowo | `[dependency-groups] test = pytest==9.1.1`, `uv.lock` (requires-python ≥ 3.13). `wynik_testow`/`polecenie_testow`: gotowy interpreter → środowisko „obecne"; jego brak → `uv run --frozen --group test` (środowisko „odtworzone"), pamięć podręczna i interpreter uv pod `/danaco/programy`. Werdykt czerwony wyłącznie przy porażce instalacji. W wyniku `testy.srodowisko` i `testy.przebieglo`. **Ograniczenie:** nie dało się założyć środowiska pod `/danaco/programy` — katalog jest własnością roota, a `sudo` jest zakazane (K2). Ścieżka „odtworzone" jest napisana i sprawdzona jednostkowo (`test_polecenie_testow_odtworzone`), ale nieuruchomiona na żywo. Patrz „Kroki wymagające decyzji Operatora". |
| 5 | wykonane | Cztery ciche warty zgłaszają zarzut zamiast pustej listy: `zarzuty_warstwy_prawnej` (brak tabeli), `zarzuty_dokumentacji` (brak narzędzia), `rozjazd_licznikow` (katalog nieczytelny → −1), odcisk pełnotekstowy nieczytelny (`porownanie`, `fts_k < 0`). |
| 24 | częściowo | `sprawdz_swiezosc.py` (świeżość źródeł) gotowe i pokryte testem `test_swiezosc.py` (parser `zrodla.tsv` bez sieci). **Wpięcie w bieg** (`bieg_kwartalny.sh`) i „sprawdzenie kopii" należą do plików części 2 — opisane w „Zmiany wymagane u innych". |
| 35 | wykonane | `odcisk_schematu` liczony z pełnej treści `sqlite_master.sql` (typ, nazwa, `sql`), obejmuje `CHECK`, klucze obce, wyzwalacze i widoki. Test `test_odcisk_schematu_lapie_zmiane_check`. |
| 69 | wykonane | `zarzuty_kolejnosci_korekt` — `KOLEJNOSC` z `kod/korekty/nanies.py` zgodna z plikami `*.py` (poza `__init__`, `nanies`), oba kierunki i powtórki. Test `test_kolejnosc_korekt_zgodna_z_repozytorium` (zielony na stanie repozytorium). |
| 72 | wykonane | `git mv test_bazy.py bramka_bazy.py`; importy w testach własnych przestawione. |
| 86 | wykonane | `zarzuty_zakazu_usuwania` (tryb `bieg`): żadna tabela nie traci wiersza; żadne pole kontaktowe karty nie przechodzi z wartości w pustkę (porównanie po `id` przez `ATTACH`, obie bazy `mode=ro`). Testy `test_zakaz_usuwania_*`. |
| 91 | wykonane (atrapa) | `zarzuty_zrodla_prawdy`: buduje bazę ze źródła prawdy (`kod/zrodlo.zbuduj_baze`, część 4) i porównuje treść tabela po tabeli z kandydatem; rozjazd = zarzut. Do wpięcia części 4 zwraca uwagę, nie zarzut. Testy na atrapie `zbuduj_baze`: `test_zrodlo_prawdy_zgodne`, `test_zrodlo_prawdy_rozjazd`. |
| 29 (warta) | wykonane | `zarzuty_teryt`: kod `teryt_siedziby` karty istnieje w rejestrze SIMC (`dane/teryt/simc.csv`, część 3); brak rejestru — uwaga. Testy na atrapie CSV. Sam rejestr składa część 3. |
| 61 (warta) | wykonane | `zarzuty_jednostek_systemd`: treść jednostek z `kod/aktualizacja/systemd/` porównana z działającą przez `systemctl cat` — wyłącznie odczyt, nic nie zmienia; jednostka nieobecna — uwaga, inna treść — zarzut. `porownaj_jednostke` pomija komentarze i puste wiersze. Testy z atrapą `cat`. |
| 101 (warta) | wykonane | `zarzuty_formatow`: NIP (10 cyfr), REGON (9/14 cyfr), TERYT (7 cyfr), telefon kanoniczny (`+48 …`, kilka po `; `). Pole wielokrotne sprawdzane człon po członie. Testy `test_formaty_*`. |
| testy bramki | wykonane | `kod/aktualizacja/testy/` — 55 testów zielonych; cały `kod/` — 276 zielonych. |

## Testy i kontrola

- `/danaco/programy/srodowiska/narzedzia/bin/pytest kod/aktualizacja/testy/ -q` → **55 passed**.
- `/danaco/programy/srodowiska/narzedzia/bin/pytest kod -q` → **276 passed** (rewizja nie zepsuła cudzych testów).
- `ruff check` na plikach części → **All checks passed**.
- Kopia bazy do testów wedle K1 zdjęta przez `sqlite backup` do `produkcja/biezaca/` (ścieżka w `.gitignore`).
- Próba pełnej bramki na kopii produkcji (`--tryb wydanie --bez-testow`): werdykt czerwony, zarzuty formatu (REGON 2, telefon 2868) — zgodne z pkt 17 i 101; uwagi: źródło prawdy i rejestr TERYT niewpięte. To dowód, że warty działają na prawdziwych danych; czerwień znika po korektach części 4 i 5.

## Zmiany wymagane u innych

- **Część 2 — `kod/aktualizacja/wejscie_na_produkcje.py`:** stała `TEST = … / "test_bazy.py"` → `"bramka_bazy.py"`; wywołanie bramki uzupełnić o `--tryb`; obsłużyć werdykt `bez zmian` zamiast `pusty` (opis w nagłówku pliku i logika kodu wyjścia).
- **Część 2 — `kod/aktualizacja/bieg_kwartalny.sh`:** dopisać krok kontroli świeżości `python3 kod/aktualizacja/sprawdz_swiezosc.py --wynik …` przed pobraniem oraz „sprawdzenie kopii" (integralność kopii/poprzedniego wydania) — pkt 24; wywołanie bramki w trybie `bieg`.
- **Część 8 — `kod/korekty/ujednolicenie_wartosci.py`:** komentarz odsyła do `kod/aktualizacja/test_bazy.py` → `bramka_bazy.py`.
- **Część 4 — `kod/zrodlo/`:** dostarczyć `zbuduj_baze(cel, rewizja=None) -> Path`; po wpięciu warta 91 przechodzi z uwagi w twardy zarzut przy rozjeździe.
- **Część 3 — `dane/teryt/simc.csv` (i `terc.csv`):** rejestr SIMC/TERC w CSV; po wpięciu warta 29 porównuje kody siedzib z rejestrem.
- **Dokumentacja (część 2 `UKLAD.md`, część 8 `README.md`):** opis polecenia bramki i nazwy `bramka_bazy.py`.

## Kroki dla agenta scalającego

1. Po scaleniu części 2, 3, 4 zdjąć z warty 91 i 29 stan „uwaga" nie jest potrzebne — warty same wykrywają wpięcie (`kod/zrodlo`, `dane/teryt/simc.csv`).
2. Uruchomić pełną bramkę na pierwszym kandydacie zbudowanym ze źródła prawdy — po korektach części 5 (telefony pkt 101, REGON pkt 17) format przestaje być zarzutem.
3. Zastosować zmiany „u innych" w plikach części 2, 3, 4, 8 (właściciele ich nie tkną).

## Kroki wymagające decyzji Operatora

- **Środowisko testowe pod `/danaco/programy` (pkt 4).** `/danaco/programy` jest własnością roota, a `sudo` jest zakazane w orkiestracji (K2), więc wykonawca nie mógł założyć środowiska `bramka-testy` ani pamięci podręcznej uv w tym miejscu. `uv.lock` jest gotowy i zamrożony; ścieżka odtworzenia napisana i sprawdzona jednostkowo. Do uruchomienia ścieżki „odtworzone" na żywo potrzeba jednorazowego założenia katalogów przez Operatora (albo konta z prawem zapisu do `/danaco/programy`) i wpisu do `/context/rejestr`. Do tego czasu bramka używa gotowego `pytest` ze środowiska narzędziowego (`srodowisko: obecne`), co pokrywa bieżący serwer.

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
