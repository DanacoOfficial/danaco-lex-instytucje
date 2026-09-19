---
name: INSTYTUCJE
description: Repozytorium Instytucji — usługi, bezpieczeństwo, ochrona przed pobieraniem, podgląd Operatora; stan i sposób sprawdzenia
product: Danaco LEX — instytucje
version: 2.0.0
date: 19.09.2026
mark: wewnętrzny — opis stanu bieżącego usług i bezpieczeństwa
---

# Repozytorium Instytucji — usługi i bezpieczeństwo

Druga baza obok bazy prawa Danaco LEX: sądy powszechne z wydziałami, prokuratury,
kancelarie komornicze oraz urzędy i pozostałe instytucje publiczne (78 rodzajów),
z właściwością miejscową i rzeczową. Katalog projektu:
`/danaco/projekty/danaco-lex-instytucje`. Baza serwowana:
`produkcja/biezaca/instytucje.db` (SQLite, WAL), **otwierana przez usługi wyłącznie
do odczytu**. Wymagania wiążące: `dokumentacja/WYMAGANIA-STALE.md`; zakres prac:
`dokumentacja/PLAN-NAPRAWCZY.md`. Ten opis dotyczy usług, bezpieczeństwa i podglądu
(część 7 planu) — nie powtarza reguł biegu ani źródła prawdy.

## 1. Dwie warstwy, dwie usługi, jeden silnik

| warstwa | tabele | usługa | port |
|---|---|---|---|
| zastana | `jednostki`, `wydzialy`, `osoby_funkcyjne`, `wlasciwosc_miejscowa`, `urzedy`, `urzedy_*` | API repozytorium `api_instytucje.py` | 8772 |
| scalona (karty) | `karty`, `komorki`, `osoby`, `wlasciwosc`, `powiazania`, `rachunki`, `podstawy_prawne`, `sciezki_odwolawcze` | wyszukiwarka `api_szukaj.py`, podgląd `serwer_podglad.py` | 8773, 8774 |

Wyszukiwarka i podgląd korzystają z **tego samego silnika** (`kod/szukaj/silnik.py`),
więc odpowiadają tak samo. Normalizacja nazw jest w jednym module wspólnym
(`produkcja/usluga/normy.py`, `norm()`), przywożonym przez API i warstwę zapisu —
usługa serwująca nie ładuje kodu zdolnego do zapisu schematu.

## 2. API repozytorium (8772)

`api_instytucje.py`, jednostka `danaco-instytucje-api`, nasłuch `10.66.0.2:8772`
(łącze prywatne), token w nagłówku `X-Danaco-Instytucje-Token`
(`/etc/danaco/instytucje-api.env`), `MemoryMax=512M`.

Trasy: `GET /zdrowie`, `/stan`, `/szukaj`, `/jednostka?id=`, `/wydzialy`,
`/wlasciwosc?miejsce=`, `/komornicy`, `/przegladaj`, `/slowniki`,
`/urzedy`, `/urzad?id=`, `/wlasciwosc_urzedow`. Te same pola przez `POST` z JSON.

Kody: 200; 400 (wejście); 401 (token); 404 (ścieżka/rekord); 413 (za duże ciało);
**429 (limit ochrony)**; 503 (sufit wątków, baza zajęta); 500 (zamaskowany błąd).
Nagłówki ochronne (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`)
na każdej odpowiedzi.

## 3. Most e-kancelarii

`most_instytucje.py` na `danaco-web`, `127.0.0.1:3400` → `10.66.0.2:8772`, biała
lista czynności (sam odczyt), bramka równoległości, token w nagłówku. Rozróżnia
rodzaje błędów: `przekroczony_czas` (504), `api_niedostepne` (502, odmowa
połączenia), `blad_sieci` (502), `zla_odpowiedz_api` (502), `limit_przekroczony`
(429), `nie_znaleziono`/`zle_zapytanie` (z API), `blad_mostu` (500).

## 4. Ochrona przed pobieraniem maszynowym

`produkcja/usluga/ochrona.py` — warstwowa, liczona **na człowieka** (platforma
przekazuje identyfikator zalogowanego użytkownika w nagłówku `X-Danaco-Uzytkownik`;
ruch usługowy platformy bez identyfikatora nie jest ograniczany):

- **budżet różnych kart** — na dobę i na 30 dni (domyślnie 300 / 2 000); główna
  obrona przed pobieraniem powolnym rozłożonym na dni;
- **limity zapytań** — sekunda / godzina / doba; po przekroczeniu **429** z czasem
  ponowienia, doba dodatkowo blokuje na dłużej;
- **wykrywanie wzorca** — karty bez wcześniejszego wyszukiwania, równe odstępy
  między żądaniami;
- **powiadomienie Operatora** przy zbliżeniu do budżetu i blokada po przekroczeniu.

Stan (liczniki, budżet, blokady) trzymany w osobnej, zapisywalnej bazie
(`/var/lib/danaco-instytucje/ochrona.db`, `StateDirectory`), **nigdy w bazie
serwowanej**; wspólny dla 8772 i 8773, więc budżet liczy się na człowieka
niezależnie od usługi. Sufity w jednym miejscu (`ochrona.Nastawy`), nadpisywalne
zmiennymi `DANACO_OCHRONA_*`. Identyfikatory kart niekolejne i płytkie
stronicowanie — po stronie wyszukiwarki (część 6). Interfejs (K4):
`sprawdz(zadanie)` na wejściu żądania, `odnotuj_karte(uzytkownik, id)` po wydaniu karty.

## 5. Podgląd Operatora na żywo (test.danaco-lex.pl)

Wyłącznie dla Operatora. `serwer_podglad.py`, jednostka `danaco-instytucje-podglad`,
`127.0.0.1:8774`. Czyta najnowszą roboczą wersję bazy **bezpośrednio przy każdym
żądaniu** — praca w toku widoczna od razu, bez zrzutu i bez udziału agenta. Wydaje
**kartę po karcie**, nigdy kompletu (dawny zrzut 93 MB zniesiony). U góry: czas
zbudowania i rewizja; widok **różnic względem produkcji** (`/api/zmiany`: dodane,
zniknione, zmienione z polami przed/po); karta pokazana tak, jak zobaczy ją
użytkownik; wyszukiwarka na silniku usługi.

Brama `test-danaco-lex.caddy` (Caddy z modułem `rate_limit`,
`/danaco/programy/caddy-limit`, obok działającego): **limit żądań na adres**, hasło
bez loginu przez żeton sesji w ciasteczku, proxy do 8774 z nagłówkiem
`X-Podglad-Zeton` (druga zapora). Hasło i żeton — w chronionym pliku poświadczeń
`/etc/danaco/podglad-instytucje.env`, nie w konfiguracji bramy; hasło bez zmian.

## 6. Jednostki systemd i konto usługowe

Wszystkie jednostki w jednym katalogu: `kod/aktualizacja/systemd/` (mapa i warta
porównania z `/etc`: `JEDNOSTKI.md`, `sprawdz_jednostki.py` — woła ją bramka).
Usługi 8772, 8773 i 8774 chodzą na koncie `danaco-serwis` (bez powłoki, bez prawa
zapisu do danych) z twardą piaskownicą (`ProtectSystem=strict`, `NoNewPrivileges`,
filtr wywołań systemowych). Sufity pamięci: 8772 — 512M, 8773 — 1G (drop-iny
`pamiec.conf`). Wdrożenie do `/etc`, budowa Caddy, plik poświadczeń, sprzątnięcie
pozostałości i zbłąkanego procesu oraz odebranie grupie prawa zapisu do
`produkcja/biezaca/` — `kod/aktualizacja/systemd/PAKIET-PRZELACZENIA.md`
(wykonuje Operator ręcznie; orkiestracja nie dotyka `/etc` ani działających usług).

## 7. Jak sprawdzić

```bash
systemctl status danaco-instytucje-api danaco-instytucje-szukaj danaco-instytucje-podglad
python3 kod/aktualizacja/systemd/sprawdz_jednostki.py        # repo ↔ /etc
TOK=$(sudo grep -oP '^DANACO_INSTYTUCJE_TOKEN=\K.*' /etc/danaco/instytucje-api.env)
curl -s -H "X-Danaco-Instytucje-Token: $TOK" http://10.66.0.2:8772/zdrowie
curl -s http://127.0.0.1:8774/api/zdrowie
```

Próby: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` (ochrona, warstwa HTTP
8772, most, podgląd, różnice, warta jednostek). Część prób wymaga kopii bazy
produkcyjnej do `produkcja/biezaca/` (wykonanej wg `KONTRAKTY.md` K1); bez niej się
pomija — to nie jest zielony wynik.
