---
name: brama
description: Brama podglądu Operatora — Caddy z modułem limitu żądań, sekrety w chronionym pliku
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: wewnętrzny
---

# Brama podglądu (test.danaco-lex.pl)

Konfiguracja bramy dla podglądu Operatora na żywo (pkt 49, 58, 62). Pliki:

| plik | rola |
|---|---|
| `test-danaco-lex.caddy` | konfiguracja witryny: limit żądań na adres, hasło bez loginu przez żeton sesji w ciasteczku, proxy do usługi podglądu 8774; sekrety wyłącznie przez `{$PODGLAD_HASLO}` i `{$PODGLAD_ZETON}` |
| `podglad-instytucje.env.wzor` | wzór chronionego pliku poświadczeń `/etc/danaco/podglad-instytucje.env` (mode 600) — hasło (bez zmian), żeton sesji |
| `zbuduj_caddy_limit.sh` | budowa Caddy z modułem `http.handlers.rate_limit` do `/danaco-server/danaco-services/caddy/app/caddy-limit`, obok działającego |
| `rejestr-caddy-limit.yaml` | wpis do `/context/rejestr/uzupelnienia.yaml` (dopisany wraz z instalacją binarium) |

Wdrożenie i droga odwrotu: `kod/aktualizacja/systemd/PAKIET-PRZELACZENIA.md`.

## Dlaczego osobne Caddy

Działający `/danaco-server/danaco-services/caddy/app/caddy` nie ma modułu limitu żądań. Budujemy drugie
binarium z tym modułem, w wersji rdzenia zgodnej z działającym (v2.11.4), i nie
podmieniamy działającego (pkt 58). Przy aktualizacji rdzenia trzeba powtórzyć
budowę modułu — `zbuduj_caddy_limit.sh`.

## Dlaczego sekrety poza konfiguracją

Hasło i stały żeton sesji stały dawniej w jawnej konfiguracji bramy. Teraz brama
czyta je ze zmiennych środowiskowych podanych z chronionego pliku poświadczeń
(pkt 62); w tym pliku konfiguracji nie ma żadnej wartości sekretnej. Żeton pełni
podwójną rolę: ciasteczko sesji u klienta i nagłówek `X-Podglad-Zeton`, którym
brama uwierzytelnia się przed usługą podglądu (druga zapora na wypadek obejścia
bramy). Hasło pozostaje bez zmian (decyzja 18.09.2026).
