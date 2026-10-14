---
name: JEDNOSTKI
description: Jednostki systemd repozytorium instytucji w jednym katalogu — mapa wdrożenia do /etc i warta porównująca
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: wewnętrzny
---

# Jednostki systemd — jeden katalog, porównanie z /etc

Wszystkie jednostki usług i biegów repozytorium leżą tutaj (pkt 61). Plik czynny
każdej z nich leży w `/etc/systemd/system` — poza katalogiem projektu, więc tutaj
trzymamy kopie wersjonowane. `sprawdz_jednostki.py` mówi, gdzie repo rozjechało
się z `/etc`; woła ją bramka (część 1) oraz pakiet przełączenia.

| plik wersjonowany (tu) | plik czynny w /etc/systemd/system |
|---|---|
| `danaco-instytucje-api.service` | `danaco-instytucje-api.service` |
| `danaco-instytucje-api.service.d/pamiec.conf` | `danaco-instytucje-api.service.d/pamiec.conf` |
| `danaco-instytucje-szukaj.service.wzor` | `danaco-instytucje-szukaj.service` |
| `danaco-instytucje-szukaj.service.d/pamiec.conf` | `danaco-instytucje-szukaj.service.d/pamiec.conf` |
| `danaco-instytucje-szukaj.service.d/sciezka-pakietu.conf` | `danaco-instytucje-szukaj.service.d/sciezka-pakietu.conf` (do pakietu przełączenia) |
| `danaco-instytucje-szukaj.service.d/piaskownica.conf` | `danaco-instytucje-szukaj.service.d/piaskownica.conf` (do pakietu przełączenia) |
| `danaco-instytucje-podglad.service.wzor` | `danaco-instytucje-podglad.service` |
| `danaco-instytucje-raport.service` | `danaco-instytucje-raport.service` |
| `danaco-instytucje-raport.timer` | `danaco-instytucje-raport.timer` |
| `danaco-instytucje-aktualizacja.service` | `danaco-instytucje-aktualizacja.service` |
| `danaco-instytucje-aktualizacja.timer` | `danaco-instytucje-aktualizacja.timer` |

## Co zmieniono w tej części (7)

- **API 8772** — jednostka uzgodniona ze stanem czynnym (pkt 59): konto usługowe
  `danaco-serwis` bez powłoki, sieć po `network-online`, twarda piaskownica,
  `StateDirectory=danaco-instytucje` na stan ochrony. Drop-in pamięci
  (`pamiec.conf`, `MemoryMax=512M`) — wdrożony do `/etc` 07.10.2026 (audyt po
  przeprowadzce katalogów), razem z `pamiec.conf` wyszukiwarki (1G).
- **Wyszukiwarka 8773** — zahartowana (pkt 57): `danaco-serwis` bez prawa zapisu,
  piaskownica, token wymagany poza pętlą zwrotną. Drop-in pamięci `MemoryMax=1G`
  (pkt 60).
  Do czasu pakietu przełączenia czynna jednostka ma stary układ; od 07.10.2026
  drop-in `piaskownica.conf` przenosi ją z konta `admin` na `danaco-serwis`
  z piaskownicą wzorca (sprawdzone: wszystkie trasy 200, 80 zapytań równolegle).
- **Wspólny stan ochrony** — obie usługi wskazują
  `/var/lib/danaco-instytucje/ochrona.db` (`StateDirectory=danaco-instytucje`),
  żeby budżet kart liczył się na człowieka niezależnie od usługi.
- **raport.service** — opis odklejony od nieistniejącego `wytwor/` (pkt 104).

## Wdrożenie (robi Operator, nie orkiestracja)

Kroki wdrożenia jednostek do `/etc`, utworzenia katalogu stanu i usunięcia
pozostałości `*.przed-procesami` są w pakiecie przełączenia:
`kod/aktualizacja/systemd/PAKIET-PRZELACZENIA.md`.
