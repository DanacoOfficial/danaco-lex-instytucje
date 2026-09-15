---
name: DANACO-LEX-INSTYTUCJE
description: Baza instytucji publicznych Danaco — źródła, składanie, podgląd do klikania, baza odpytywana i usługa produkcyjna z przedsionkiem
product: Danaco LEX — instytucje
version: 1.0.0
date: 15.09.2026
mark: projekt samodzielny, obok danaco-lex
---

# Danaco LEX — instytucje

Projekt samodzielny, stojący obok `danaco-lex`. Baza prawa korzysta z instytucji
przez usługę, ale nic z tego projektu nie leży w katalogu tamtego i nic tam nie
jest wysyłane.

## Układ

| Katalog | Zawartość | W repozytorium |
|---|---|---|
| `kod/skladanie/` | scalanie sekcji, budowa podglądu, budowa bazy SQLite | tak |
| `kod/kontrola/` | kontrola podglądu, pokrycie pól, stan sekcji | tak |
| `kod/domykanie/` | spinanie komórek z jednostką nadrzędną, dublety, dobór z katalogu | tak |
| `kod/aktualizacja/` | bieg cotygodniowy, test, synchronizacja, cofanie | tak |
| `dokumentacja/` | opis pakietu, metryka, umowa sekcji, zasady składania | tak |
| `robocza/zrodla/` | materiał źródłowy, katalog na dzień pobrania | tak (Git LFS) |
| `robocza/etapy/` | wyjście dziewięciu sekcji weryfikacji S1–S9 | tak (Git LFS) |
| `robocza/zaniechane/` | pokolenia, do których nie sięga żadne narzędzie | tak |
| `wytwor/baza/` | TSV, SQLite, dziennik zmian, kontrola pokrycia | nie — odtwarzalne |
| `wytwor/podglad/` | podgląd HTML do klikania | nie — odtwarzalny |
| `produkcja/usluga/` | `api_instytucje.py`, most, bieg aktualizacji, schemat | tak |
| `produkcja/przedsionek/` | baza kandydująca i wynik testu, przed wejściem | nie — stan |
| `produkcja/biezaca/` | `instytucje.db` serwowana przez usługę | nie — stan |
| `produkcja/aktualizacje/` | źródła aktualizacji przyjętych i cofniętych, dziennik | nie — stan |
| `produkcja/kopia-bezpieczenstwa/` | kopia gotowego produktu do cofnięcia | nie — stan |

## Stan

22 329 instytucji w 81 rodzajach, 7 209 osób funkcyjnych, 0 zerwanych powiązań.
Podgląd: 22 340 kart, 0 sierot, 0 zerwanych odnośników. Baza odpytywana: 58,9 MB,
indeks pełnotekstowy bez znaków diakrytycznych.

Pokrycie pól: `wytwor/baza/KONTROLA-BAZY.md`.

## Jak odtworzyć wytwór

```
cd /danaco/projekty/danaco-lex-instytucje
robocza/etapy/S9/zbuduj_s9.sh
python3 kod/skladanie/scal_sekcje.py         --wykazy robocza/zrodla/2026-09-14-wykazy --sekcje robocza/etapy --wyjscie wytwor/baza
python3 kod/skladanie/zbuduj_repozytorium.py --wykazy wytwor/baza --zawody robocza/zrodla/2026-09-14-uzupelnienia --wyjscie wytwor/podglad
python3 kod/kontrola/sprawdz_repozytorium.py --repo wytwor/podglad          # kod 0 = gotowe
python3 kod/skladanie/zbuduj_sqlite.py       --baza wytwor/baza --zawody robocza/zrodla/2026-09-14-uzupelnienia --plik wytwor/baza/instytucje-20260915.db
python3 kod/kontrola/kontrola_bazy.py        --przed robocza/zrodla/2026-09-14-wykazy --po wytwor/baza --raport wytwor/baza/KONTROLA-BAZY.md
```

## Produkcja

Usługa `danaco-instytucje-api.service` czyta `produkcja/biezaca/instytucje.db`
(127.0.0.1:8772, token w `/etc/danaco/instytucje-api.env`). Klienci: most
e-kancelarii i sekcja repozytorium instytucji na danaco-lex.pl.

Wejście na produkcję prowadzi przez przedsionek: baza kandydująca trafia do
`produkcja/przedsionek/`, przechodzi test, dopiero potem podmienia bieżącą.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group
