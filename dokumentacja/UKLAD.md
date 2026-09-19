---
name: UKLAD
description: Układ katalogów projektu i droga wydania na produkcję — model wydań wzorem Vercela
product: Danaco LEX — instytucje
version: 2.0.0
date: 19.09.2026
mark: obowiązujący
---

# Układ projektu i droga wydania

Układ odwzorowuje model Vercela (plan pkt 104, wymaganie stałe Operatora): kod
i dane osobno, **wydania nienaruszalne po zbudowaniu**, a `przedsionek`
i `produkcja` to wskaźniki na wydania. Zatwierdzenie przestawia wskaźnik
produkcji, cofnięcie — natychmiast na poprzednie działające wydanie, bez
kopiowania. Kopią bezpieczeństwa jest poprzednie wydanie, nie osobny plik.

```
danaco-lex-instytucje/
  kod/  dokumentacja/  pyproject.toml  README.md      repozytorium kodu (GitHub, prywatne)
  dane/                                               repozytorium danych (tylko serwer)
    pobrania/<grupa>/[<podgrupa>/]<rodzaj>/<źródło>/<data>/
    pobrania/_calosc/<źródło>/<data>/                 oryginały ogólnokrajowe (dowód)
    zrodlo-prawdy/<grupa>/[<podgrupa>/]<rodzaj>/instytucje.jsonl
  robocze/                                            tu powstaje wydanie; to pokazuje podgląd
  wydania/
    2026-12-27-01/  kod/  baza/  podglad/  MANIFEST.json  dziennik/
    2026-09-18-01/  …
  przedsionek  →  wydania/2026-12-27-01               pomarańczowy, czeka na Operatora
  produkcja    →  wydania/2026-09-18-01               obowiązuje; usługi czytają przez wskaźnik
  dzienniki/                                          dziennik biegów i artefakty (poza wskaźnikiem)
```

Nikt nie wpisuje ścieżek na sztywno — wszystkie położenia bierze się
z `kod/ustawienia.py` (`KORZEN`, `KATALOG_DANYCH`, `KATALOG_POBRAN`,
`ZRODLO_PRAWDY`, `ROBOCZE`, `WYDANIA`, `PRZEDSIONEK`, `PRODUKCJA`).

## Wydanie = kod + baza + podgląd

Wydanie to jeden katalog `wydania/<data>-<nr>/` z jednym numerem, **nienaruszalny
po zbudowaniu** (baza dostaje atrybut tylko-do-odczytu):

| Element | Zawartość |
|---|---|
| `kod/` | migawka kodu usług — usługa wydania biegnie z niej, nie z bieżącego `kod/` |
| `baza/instytucje.db` | baza zdjęta przez `VACUUM INTO` — zwarta, bez plików pobocznych |
| `podglad/` | podgląd do klikania złożony z tej bazy |
| `MANIFEST.json` | numer, rewizja kodu, rewizja źródła prawdy, SHA-256, liczby tabel, `integrity_check`, wersja schematu, werdykt |
| `dziennik/` | wynik bramki, wykaz podmian, ślad przełączeń i cofnięć |

Działanie usługi wynika jednocześnie z kodu i z bazy, więc jedno i drugie idzie
razem: w przedsionku (bramka testuje je łącznie), na produkcji i przy cofnięciu.

## Trzy stany werdyktu i stop w przedsionku

Bieg z zegara pracuje w warstwie roboczej, buduje wydanie i **stawia je w
przedsionku z werdyktem pomarańczowym** — produkcji nie dotyka:

- **czerwony** — bramka znalazła wadę; kandydat zapisany jako wydanie odrzucone
  (manifest i dziennik na zawsze), produkcja bez zmian;
- **pomarańczowy — do weryfikacji** — bramka nie znalazła wady; kandydat czeka
  w przedsionku; najwyższy werdykt, jaki może dać bieg z zegara;
- **zielony** — wyłącznie po ręcznej weryfikacji i ręcznym wydaniu; automat tego
  stanu nie nadaje nigdy.

Wymuszone mechanizmem, nie skryptem: kod podmiany produkcji odmawia pracy bez
ręcznego zatwierdzającego, więc przeróbka `bieg_kwartalny.sh` nie otworzy drogi
na produkcję.

## Droga wydania

```
robocze/  →  bramka  →  przedsionek (pomarańczowy)  →  ręczna weryfikacja
   →  zatwierdzenie: zapis w źródle prawdy (do tyłu) + produkcja (do przodu)
```

### Bieg kwartalny (automat, do przedsionka)

```
kod/aktualizacja/bieg_kwartalny.sh
```

Liczy podmiany wobec źródła prawdy (część 3), składa kandydata (część 4), stawia
go w przedsionku i wysyła list z wykazem podmian oraz gotowym poleceniem wydania.
Kod wyjścia: 0 dla „pomarańczowy” i „bez zmian”, różny od zera dla „czerwony”
i awarii.

### Ręczne wydanie na produkcję

```
kod/aktualizacja/zatwierdz_bieg.sh <numer biegu>
```

Ponowny bieg bramki, werdykt zielony, zapis zatwierdzonych podmian w źródle
prawdy, baza zbudowana z nowego stanu, przestawienie wskaźnika produkcji, restart
usług, potwierdzenie zdrowia, znacznik wydania. Odmawia, jeżeli produkcja
zmieniła się od postawienia kandydata (wydanie cofnęłoby zmiany z międzyczasu).
Odrzucone podmiany trafiają na listę, żeby automat nie proponował ich co kwartał.

### Wdrożenie pełnego złożenia

```
kod/aktualizacja/wdroz_wytwor.sh --na-sucho
kod/aktualizacja/wdroz_wytwor.sh --zatwierdzam --zmiana-skladu "…"
```

Pełne złożenie zmienia skład kart, więc wchodzi tylko świadomie: staje
w przedsionku i przy `--zatwierdzam` jest wydawane ręcznym poleceniem.

### Cofnięcie

```
kod/aktualizacja/cofnij.sh --powod "…"
kod/aktualizacja/cofnij.sh --do 2026-09-18-01 --powod "…"
```

Przestawia produkcję na poprzednie sprawne wydanie — kod i baza razem — sprawdza,
że usługi stanęły, restartuje je, potwierdza zdrowie, zapisuje w dzienniku.
Nic nie jest kopiowane; cofnięcie trwa tyle, co przestawienie wskaźnika.
Automatyczne cofnięcie po nieudanej podmianie przywraca tę samą parę.

## Kopia bezpieczeństwa i przechowywanie

Kopią bezpieczeństwa jest **poprzednie wydanie** — nie ma osobnego kopiowania
bazy przed podmianą. Trzy ostatnie sprawne wydania trzymają swoją bazę gotową do
natychmiastowego przełączenia; ze starszych i z odrzuconych na zawsze zostają
`MANIFEST.json` i `dziennik/`, a ciężka baza — odtwarzalna z rewizji kodu
i źródła prawdy — może zejść. Sprawdzenie wydania wobec jego manifestu:

```
kod/aktualizacja/kopia_bezpieczenstwa.py --wydanie 2026-09-18-01
kod/aktualizacja/kopia_bezpieczenstwa.py --wszystkie
```

## Zgodność kodu z bazą przy starcie

Usługa przy starcie porównuje wersję schematu, z którą zbudowano jej kod
(`MANIFEST.json` wydania), z wersją bazy, którą ma serwować, i przy niezgodności
odmawia startu — kod zestawiony z niewłaściwą bazą nie podaje błędnych wyników
(`kod/aktualizacja/zgodnosc.py`).

## Podgląd Operatora

Podgląd na **test.danaco-lex.pl** pokazuje warstwę roboczą (`robocze/`) na żywo —
pracę w toku widać od razu, bez udziału agenta. Zabezpieczenie i witryna: część 7.

## Przejście na nowy układ

Żywy układ (dawne `produkcja/biezaca`, `produkcja/kopia-bezpieczenstwa`, luźne
pliki w `produkcja/aktualizacje`, zniesiony `wytwor/`) przenosi na ten układ
skrypt `kod/aktualizacja/migracja_ukladu.py` — **przygotowany, uruchamiany
wyłącznie na kopii, nigdy na żywej produkcji**. Domyślnie wypisuje plan; `--wykonaj`
wymaga potwierdzenia i odmawia pracy na głównym katalogu projektu.

## Czego w projekcie nie ma i być nie powinno

Katalogu `wytwor/` (zniesiony w całości — jego rolę przejęło `robocze/`; nie
odtwarzać). Plików roboczych, skryptów jednorazowych, pamięci podręcznych
narzędzi, pokoleń zaniechanych. Praca doraźna należy do katalogu tymczasowego
sesji, nie do repozytorium.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group
