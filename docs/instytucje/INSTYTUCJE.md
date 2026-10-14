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
`/danaco-server/danaco-projects/danaco-lex-instytucje`. Baza serwowana:
`produkcja/biezaca/instytucje.db` (SQLite, WAL), **otwierana przez usługi wyłącznie
do odczytu**. Wymagania wiążące: `dokumentacja/WYMAGANIA-STALE.md`. Ten opis dotyczy usług,
bezpieczeństwa i podglądu — nie powtarza reguł biegu ani źródła prawdy.

## 1. Dwie warstwy, dwie usługi, jeden silnik

| warstwa | tabele | usługa | port |
|---|---|---|---|
| zastana | `jednostki`, `wydzialy`, `osoby_funkcyjne`, `wlasciwosc_miejscowa`, `urzedy`, `urzedy_*` | API repozytorium `api_instytucje.py` | 8772 |
| scalona (karty) | `karty`, `komorki`, `osoby`, `wlasciwosc`, `powiazania`, `rachunki`, `podstawy_prawne`, `sciezki_odwolawcze` | wyszukiwarka `api_szukaj.py`, podgląd `serwer_podglad.py` | 8773, 8774 |

Wyszukiwarka i podgląd korzystają z **tego samego silnika** (`kod/szukaj/silnik.py`),
więc odpowiadają tak samo. Normalizacja nazw jest w jednym module wspólnym
(`kod/usluga/normy.py`, `norm()`), przywożonym przez API i warstwę zapisu —
usługa serwująca nie ładuje kodu zdolnego do zapisu schematu.

## 2. API repozytorium (8772)

`api_instytucje.py`, jednostka `danaco-instytucje-api`, nasłuch **`127.0.0.1:8772`**
(pętla zwrotna — sprawdzone `ss -ltn`; adresu `10.66.0.2` na serwerze nie ma),
token w nagłówku `X-Danaco-Instytucje-Token` (`/etc/danaco/instytucje-api.env`),
konto `danaco-lex-api-service`, `MemoryMax=512M`. Ruch z platformy wchodzi przez most na
tym samym serwerze (niżej).

Trasy: `GET /zdrowie`, `/stan`, `/szukaj`, `/jednostka?id=`, `/wydzialy`,
`/wlasciwosc?miejsce=`, `/komornicy`, `/przegladaj`, `/slowniki`,
`/urzedy`, `/urzad?id=`, `/wlasciwosc_urzedow`. Te same pola przez `POST` z JSON.
**Wykazy** (`/szukaj`, `/przegladaj`, `/urzedy`, `/komornicy`, `/wlasciwosc_urzedow`)
wydają wyłącznie pola nawigacyjne (bez telefonu, e-maila, www i adresu ulicznego);
kontakty niesie tylko **karta** pojedynczej instytucji (`/jednostka`, `/urzad`),
liczona do budżetu kart. Rekordy wykazu również wliczają się do budżetu, a offset
jest płytki (do 200) — pobranie całości listami jest zamknięte (pkt 58).

Kody: 200; 400 (wejście); 401 (token); 404 (ścieżka/rekord); 413 (za duże ciało);
**429 (limit ochrony)**; 503 (sufit wątków, baza zajęta); 500 (zamaskowany błąd).
Nagłówki ochronne (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`)
na każdej odpowiedzi.

## 3. Most e-kancelarii

`most_instytucje.py` działa **na tym serwerze** (jednostka
`ekancelaria-most-instytucje.service`, konto `danaco-e-kancelaria-site`), nasłuch
`127.0.0.1:3400` → `127.0.0.1:8772`, biała lista czynności (sam odczyt), bramka
równoległości, token w nagłówku. **Przekazuje `X-Danaco-Uzytkownik`** (identyfikator
zalogowanego człowieka od serwera aplikacji) do API — bez tego ruch platformy
byłby „usługowy" i nieograniczany. Rozróżnia rodzaje błędów: `przekroczony_czas`
(504), `api_niedostepne` (502, odmowa połączenia), `blad_sieci` (502),
`zla_odpowiedz_api` (502), `limit_przekroczony` (429, z przeniesionym
`Retry-After` i `retry_after_s`), `nie_znaleziono`/`zle_zapytanie` (z API),
`blad_mostu` (500).

> **Stan bieżący (przed pakietem):** działa wersja bazowa mostu (bez przekazywania
> tożsamości i bez `Retry-After`). Poprawioną wersję wdraża krok 8 pakietu
> przełączenia; wymaga też, by e-kancelaria.app wysyłała `X-Danaco-Uzytkownik`.

## 4. Ochrona przed pobieraniem maszynowym

`kod/usluga/ochrona.py` — warstwowa, liczona **na człowieka**. Identyfikator
człowieka (`X-Danaco-Uzytkownik`) honorujemy **wyłącznie w ruchu z tokenem
platformy** — bez tokenu klucz liczony jest po adresie, więc podmiana nagłówka co
żądanie nie rozsypuje liczników. Ruch usługowy platformy (token, brak identyfikatora
człowieka) nie jest ograniczany.

- **budżet różnych kart** — na dobę i na 30 dni (domyślnie 300 / 2 000); główna
  obrona przed pobieraniem powolnym rozłożonym na dni. **Obejmuje też wykazy**:
  każdy rekord listy wlicza się do budżetu, więc listami nie da się obejść limitu;
- **limity zapytań** — sekunda / godzina / doba; po przekroczeniu **429** z czasem
  ponowienia, doba dodatkowo blokuje na dłużej;
- **wykrywanie wzorca** — karty bez wcześniejszego wyszukiwania, równe odstępy
  między żądaniami oraz **przechodzenie całych gałęzi** (za dużo różnych kart jednej
  gałęzi grupa/rodzaj u jednego człowieka w dobie);
- **powiadomienie Operatora** — kanałem `lex_poczta` (jak bieg aktualizacji), a gdy
  poczta milczy, z zapasem do pliku obok stanu (`powiadomienia-ochrona.log`); blokada
  po przekroczeniu.

Stan (liczniki, budżet, blokady) trzymany w osobnej, zapisywalnej bazie
(`/var/lib/danaco-instytucje/ochrona.db`, `StateDirectory`), **nigdy w bazie
serwowanej**; wspólny dla 8772 i 8773, więc budżet liczy się na człowieka
niezależnie od usługi. Sufity w jednym miejscu (`ochrona.Nastawy`), nadpisywalne
zmiennymi `DANACO_OCHRONA_*`. Kontakty tylko kartą (nie listą) i płytkie
stronicowanie w 8772 są w tym pliku; niekolejne identyfikatory kart — po stronie
wyszukiwarki (część 6). Interfejs (K4): `sprawdz(zadanie)` na wejściu żądania,
`odnotuj_karte(uzytkownik, id, galaz=None)` po wydaniu karty lub rekordu wykazu.

## 5. Podgląd Operatora na żywo (test.danaco-lex.pl)

Wyłącznie dla Operatora. `serwer_podglad.py`, jednostka `danaco-instytucje-podglad`,
`127.0.0.1:8774`. Czyta najnowszą roboczą wersję bazy **bezpośrednio przy każdym
żądaniu** — praca w toku widoczna od razu, bez zrzutu i bez udziału agenta. Wydaje
**kartę po karcie**, nigdy kompletu (dawny zrzut 93 MB zniesiony). U góry: czas
zbudowania i rewizja; widok **różnic względem produkcji** (`/api/zmiany`: dodane,
zniknione, zmienione z polami przed/po — **także dla komórek/wydziałów i osób**,
które zmienia bieg). Pasek stanu (`/api/stan`) pokazuje **te same liczby**, co
`/api/zmiany` (nie zera). Karta pokazana tak, jak zobaczy ją użytkownik — przez
białą listę pól usługi 8773 (`kod/szukaj/wydawane.py`, pkt 54) i pod identyfikatorem
publicznym (pkt 58); dopiski numerów i zakres spraw widać osobno.
Wyszukiwarka na silniku usługi, z panelem **„Filtry zaawansowane”** (pkt 39: jawne
pole — nazwa, NIP, REGON, TERYT, telefon, e-mail, imię i nazwisko; wpis wymuszony
wzorem zapisu w bazie, wpis spoza wzoru daje komunikat o wzorze), a jej **wykaz
wydaje tylko id, nazwę i miejscowość** (kontakty osobnym żądaniem karty), z płytkim
stronicowaniem — na wypadek wycieku hasła Operatora podgląd nie oddaje całości listami.

Brama `test-danaco-lex.caddy` (Caddy z modułem `rate_limit`,
`/danaco-server/danaco-services/caddy/app/caddy-limit`, obok działającego, bez podmiany): **limit
żądań na adres**, hasło bez loginu przez żeton sesji w ciasteczku (na dobę), pole
hasła zwraca 401, `X-Robots-Tag: noindex`, hasło wycięte z dziennika, proxy do
usługi 8774 z nagłówkiem `X-Podglad-Zeton` (druga zapora). Konfiguracja jest
witryną wciąganą przez `/etc/caddy/Caddyfile` — bez własnego bloku globalnego;
`rate_limit` działa w `route`, więc `caddy adapt` przechodzi w tej strukturze
(próba `kod/usluga/testy/test_brama_caddy.py`). Hasło i żeton — w chronionym
pliku poświadczeń `/etc/danaco/podglad-instytucje.env`, nie w konfiguracji; hasło
bez zmian.

## 6. Jednostki systemd i konto usługowe

Wszystkie **wzorce** jednostek w jednym katalogu: `kod/aktualizacja/systemd/`
(mapa i warta porównania z `/etc`: `JEDNOSTKI.md`, `sprawdz_jednostki.py` — woła
ją bramka). Wzorce dają usługom konto `danaco-lex-api-service` (bez powłoki, bez prawa
zapisu do danych) z twardą piaskownicą (`ProtectSystem=strict`, `NoNewPrivileges`,
filtr wywołań systemowych). Sufity pamięci: 8772 — 512M, 8773 — 1G (drop-iny
`pamiec.conf`).

**Stan bieżący (audyt 07.10.2026, `systemctl show` / `ss -ltn`):**

| usługa | port | konto dziś | uwaga |
|---|---|---|---|
| `danaco-instytucje-api` | 127.0.0.1:8772 | `danaco-serwis` | kod z `produkcja/usluga`, drop-in `pamiec.conf` (512M) wdrożony; piaskownica i `StateDirectory` wzorca czekają na pakiet |
| `danaco-instytucje-szukaj` | 127.0.0.1:8773 | **`admin`** | drop-in `pamiec.conf` (1G) wdrożony; zahartowanie (konto `danaco-lex-api-service`, token) wchodzi z pakietem |
| `danaco-instytucje-podglad` | 127.0.0.1:8774 | `danaco-serwis` | wdrożona ze wzorca 07.10.2026; brama `test.danaco-lex.pl` kieruje do niej po ciasteczku; bez żetonu (`/etc/danaco/podglad-instytucje.env` bez `DANACO_PREVIEW_TOKEN`), bez `rate_limit` |

**Po pakiecie:** 8773 na koncie `danaco-serwis` z obowiązkowym tokenem, 8774
wdrożona. Wdrożenie do `/etc`, budowa Caddy, plik poświadczeń, drop-in bramy bez
`--environ`, token 8773, sprzątnięcie pozostałości i zbłąkanego procesu Caddy,
odebranie grupie prawa zapisu do `produkcja/biezaca/` oraz wdrożenie poprawionego
mostu — `kod/aktualizacja/systemd/PAKIET-PRZELACZENIA.md` (wykonuje Operator
ręcznie; orkiestracja nie dotyka `/etc` ani działających usług).

## 7. Jak sprawdzić

```bash
systemctl status danaco-instytucje-api danaco-instytucje-szukaj danaco-instytucje-podglad
python3 -m kod.aktualizacja.systemd.sprawdz_jednostki        # repo ↔ /etc
# (jako root albo przez sudo — plik poświadczeń 0640 root:danaco-lex-api-service)
TOK=$(grep -oP '^DANACO_INSTYTUCJE_TOKEN=\K.*' /etc/danaco/instytucje-api.env)
curl -s -H "X-Danaco-Instytucje-Token: $TOK" http://127.0.0.1:8772/zdrowie
curl -s http://127.0.0.1:8774/api/zdrowie        # po wdrożeniu podglądu (pakiet)
```

Próby: `kod/aktualizacja/testy_zdalne.sh danaco-nexus kod -q` (ochrona, warstwa HTTP
8772, most, podgląd, różnice, warta jednostek). Część prób wymaga kopii bazy
produkcyjnej — dziś `produkcja/biezaca/`, po migracji układu
`produkcja/baza/instytucje.db` (zawsze kopia, nigdy dowiązanie); bez niej próby
się pomijają, a pominięcie nie jest zielonym wynikiem.
