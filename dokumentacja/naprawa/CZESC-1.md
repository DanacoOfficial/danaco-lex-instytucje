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
