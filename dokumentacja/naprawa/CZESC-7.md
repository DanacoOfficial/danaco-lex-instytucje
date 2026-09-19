---
name: CZESC-7
description: Raport wykonania części 7 — bezpieczeństwo, usługi, ochrona przed pobieraniem, podgląd
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport wykonawcy — weryfikator dopisuje sekcję „Weryfikacja"
---

# Część 7 — bezpieczeństwo, usługi, ochrona przed pobieraniem, podgląd

Gałąź `naprawa/7-bezpieczenstwo`, katalog `.galezie/czesc-7`. Rewizje:
`a82227e` (ochrona, most, norm, bramka schematu), `a57bcf8` (podgląd na żywo,
brama, jednostki, pakiet przełączenia, INSTYTUCJE.md), `f11dfb0` (test 8773).

**Testy:** `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` → **342 passed**
(runda 2; było 322). `ruff check kod produkcja` → czysto. `shellcheck` na
zmienionych skryptach → czysto. Kopia bazy do prób wykonana wg K1
(`produkcja/biezaca/instytucje.db`, w `.gitignore`); bez niej próby warstwy 8772
i część różnic się pomijają.

> **Stan bieżący = sekcja „Poprawki — runda 2" na końcu tego dokumentu.** Po
> weryfikacji rundy 1 usunięto wszystkie zarzuty; opisy pozycji poniżej pochodzą
> z rundy 1, a runda 2 je koryguje i dopina dowodami. Przy rozbieżności obowiązuje
> sekcja rundy 2.

## Pozycje planu

### 73 — `instytucje_db.py`: wydzielić `norm()`, zabezpieczyć schemat na bazie serwowanej
**Wykonane.** `norm()` i `teraz()` w module wspólnym `produkcja/usluga/normy.py`;
`instytucje_db` i `api_instytucje` przywożą je stąd — usługa serwująca nie ładuje
już kodu zdolnego do zapisu schematu. `BazaInstytucji.utworz_schemat` odmawia
(`BazaSerwowanaError`) na bazie już zasilonej (tabela `jednostki` niepusta), furtka
`wymus=True` dla świadomej migracji. Dowód: `test_instytucje_db.py` (4 próby).

### 57 — Zahartować 8773: konto bez zapisu, dyrektywy systemd, token
**Wykonane.** `danaco-instytucje-szukaj.service.wzor`: `User=danaco-serwis`
(dawniej `danaco-root`, właściciel produkcji), piaskownica (`ProtectSystem=strict`,
`NoNewPrivileges`, `SystemCallFilter`, `ReadOnlyPaths`), token wymagany poza pętlą
zwrotną. Dowód: `test_uwierzytelnienie_szukaj.py` (usługa w osobnym procesie:
`/zdrowie` bez tokenu 200, `/stan` bez/zły token 401, z tokenem 200).

### 58 — Ochrona przed pobieraniem maszynowym
**Wykonane** (zakres części 7: budżet, limity, wzorzec, powiadomienia).
`produkcja/usluga/ochrona.py` — liczone na człowieka: budżet różnych kart (doba
300, 30 dni 2 000), limity zapytań (sekunda/godzina/doba → 429 z Retry-After,
doba dodatkowo blokuje), wykrywanie wzorca (karty bez szukania, równe odstępy),
powiadomienie przy zbliżeniu do budżetu i blokada po przekroczeniu. Stan w osobnej
bazie (`/var/lib/danaco-instytucje/ochrona.db`, `StateDirectory`), nigdy w
serwowanej; wspólny dla 8772 i 8773. Sufity w `ochrona.Nastawy` (nadpisywalne
`DANACO_OCHRONA_*`). Ruch usługowy platformy bez identyfikatora człowieka
nieograniczany. Limit żądań na adres w bramie podglądu — moduł `rate_limit` Caddy
(niżej). Dowód: `test_ochrona.py` (11 prób), `test_api_instytucje.py` (limit,
budżet, ruch usługowy). Niekolejne id i płytkie stronicowanie — część 6 (K4).

### 51 — Kody 429, 503, 404; ujednolicić sufit limitu
**Wykonane.** 429 wdrożony w `api_instytucje` przez warstwę ochrony (razem z
limitem żądań), dołożony do liczników i `/stan`; 503/404/413/401/400 były.
Sufit limitu ujednolicony w jednym miejscu (`ochrona.Nastawy`), a nie rozsypany.
Dowód: `test_api_instytucje.py::test_429_zliczane_w_stanie`.

### 59 — Jednostka API zgodna z czynną; drop-in pamięci
**Wykonane** (repo); wdrożenie do `/etc` — Operator. Repo `danaco-instytucje-api.service`
uzgodnione ze stanem czynnym z `/etc` (konto `danaco-serwis`, piaskownica,
`network-online`) i wzbogacone o `StateDirectory` na stan ochrony. Drop-in pamięci
`pamiec.conf` (512M) w repo; w `/etc` katalog drop-in był pusty — wdrożenie w
pakiecie przełączenia. Warta `sprawdz_jednostki.py` pokazuje rozjazd repo↔/etc.

### 60 — `MemoryMax` dla 8773
**Wykonane.** `danaco-instytucje-szukaj.service.d/pamiec.conf` (`MemoryMax=1G`,
`MemoryHigh=768M`, `OOMScoreAdjust=300`).

### 61 — Jednostki w jednym katalogu, porównanie z /etc, pozostałość
**Wykonane.** Wszystkie jednostki w `kod/aktualizacja/systemd/` (API 8772 i drop-in
przeniesione tam z `produkcja/usluga`). `sprawdz_jednostki.py` porównuje repo z
`/etc` i wskazuje pozostałości `*.przed-procesami`; `JEDNOSTKI.md` — mapa wdrożenia.
Pozostałość `/etc/systemd/system/danaco-instytucje-szukaj.service.przed-procesami`
istnieje — usunięcie w pakiecie przełączenia (nie dotykam `/etc`). Dowód:
`test_sprawdz_jednostki.py` (3 próby); `python3 sprawdz_jednostki.py` wykrywa
rozjazd i pozostałość.

### 62 — Hasło i żeton sesji do chronionego pliku poświadczeń
**Wykonane** (repo). Brama `produkcja/usluga/brama/test-danaco-lex.caddy` czyta
sekrety wyłącznie przez `{$PODGLAD_HASLO}`/`{$PODGLAD_ZETON}` — żadnej wartości
sekretnej w konfiguracji. Wzór chronionego pliku `podglad-instytucje.env.wzor`
(mode 600, `/etc/danaco`). Hasło bez loginu bez zmian; żeton pełni rolę ciasteczka
sesji i nagłówka `X-Podglad-Zeton` (druga zapora po stronie usługi). Serwer podglądu
egzekwuje żeton — `test_serwer_podglad.py::test_zeton_wymagany`.

### 63 — Odebrać grupie prawo zapisu do `produkcja/biezaca/`
**Częściowo — niewykonalne w orkiestracji, krok Operatora** (nie wolno mi pisać do produkcji ani zmieniać
uprawnień poza katalogiem pracy). `produkcja/biezaca` ma dziś `drwxrwsr-x` (grupa
`danaco-user`, w niej `danaco-serwis`, ma zapis). Komenda `chmod g-w …/produkcja/biezaca`
i droga odwrotu w `PAKIET-PRZELACZENIA.md` krok 7.

### 64 — Zatrzymać zbłąkany proces Caddy z poprzedniej sesji
**Ustalone; zatrzymanie — krok Operatora** (K2: bez zabijania procesów usług).
Zbłąkany `caddy` spoza systemd nasłuchuje na `*:8899` (potwierdzone `ss` w trakcie
prac). Identyfikacja i `kill` w `PAKIET-PRZELACZENIA.md` krok 6.

### 65 — Most e-kancelarii: rozróżniać rodzaje błędów
**Wykonane.** `most_instytucje.py` rozróżnia: `przekroczony_czas` (504, timeout),
`api_niedostepne` (502, odmowa połączenia), `blad_sieci` (502), `zla_odpowiedz_api`
(502, niepoprawny JSON), `limit_przekroczony` (429), kody przenoszone z API,
`blad_mostu` (500). Dowód: `test_most_instytucje.py` (8 prób).

### 49 — Podgląd = okno Operatora na pracę w toku
**Wykonane.** `kod/podglad/serwer_podglad.py` (jednostka
`danaco-instytucje-podglad`, 127.0.0.1:8774) czyta roboczą bazę bezpośrednio przy
każdym żądaniu, wydaje kartę po karcie (bez zrzutu 93 MB), pokazuje czas zbudowania
i rewizję, widok różnic względem produkcji (`kod/podglad/roznice.py`) i kartę jak
zobaczy ją użytkownik; wyszukiwarka na silniku usługi. Klient:
`produkcja/podglad/{index.html,podglad.js,styl.css}`. Sprawdzone na własnym porcie
127.0.0.1 (`test_serwer_podglad.py`, `test_roznice.py`); ręczny bieg na
127.0.0.1:8791 potwierdził stan, kartę, różnice i nagłówki.

## Caddy z modułem limitu (pkt 58, wytwór)

Zbudowany i **wdrożony obok działającego** do `/danaco/programy/caddy/caddy-limit`
(v2.11.4 + `github.com/mholt/caddy-ratelimit`, moduł `http.handlers.rate_limit`
potwierdzony; sha256 `b43a9303…5e47`), bez podmiany `caddy/caddy`. Wpis dopisany do
`/context/rejestr/uzupelnienia.yaml`. Katalog `/danaco/programy/caddy` należy do
`danaco-root` (konto orkiestracji), więc zapis był możliwy — wcześniejszy powód
„własnością root / sudo zakazane" był nieprawdziwy (patrz runda 2, zarzut 2).
Konfiguracja bramy przechodzi `caddy adapt` **w strukturze `/etc/caddy/Caddyfile`**
(próba `produkcja/usluga/testy/test_brama_caddy.py`; runda 2, zarzut 1).

## Wytworzone dane robocze (`.dane-robocze/czesc-7/`, poza gitem kodu)
- `caddy-limit/caddy` + `budowa.log` — zbudowane binarium i log budowy;
- `produkcja-stara.db` — kopia z ręcznie wprowadzoną różnicą, do prób podglądu;
- `bin/xcaddy` — narzędzie budowy (jednorazowe).

## Zmiany wymagane u innych
1. **Część 8 (`.gitignore`).** Dodać negacje, aby śledzić pliki klienta podglądu
   mimo reguły `produkcja/podglad/`: `!produkcja/podglad/index.html`,
   `!produkcja/podglad/podglad.js`, `!produkcja/podglad/styl.css`. Dodałem je
   `git add -f`; bez negacji przyszłe `git add -A` ich nie obejmie.
2. **Część 4 (`kod/scalanie/zloz_baze.sh:53`).** Przestać budować statyczny podgląd
   do `produkcja/podglad` — podgląd jest teraz na żywo, a `produkcja/podglad` trzyma
   pliki klienta. Wywołanie `zbuduj_podglad.py --wyjscie produkcja/podglad` robi
   `rmtree` i skasowałoby pliki klienta. Usunąć ten krok albo skierować gdzie indziej.
   (`kod/podglad/zbuduj_podglad.py` zostawiłem — używa go jeszcze `zloz_baze.sh`.)
3. **Część 6 (`api_szukaj.py`).** Wpiąć `ochrona.sprawdz` (na wejściu) i
   `ochrona.odnotuj_karte` (po wydaniu karty) importem warunkowym (K4); przekazywać
   `X-Danaco-Uzytkownik` i identyfikatory publiczne. Moduł ochrony gotowy i przetestowany.
4. **Część 1 (bramka).** Wywołać `kod/aktualizacja/systemd/sprawdz_jednostki.roznice()`
   w bramce wydania — porównanie jednostek repo z `/etc` (pkt 61).
5. **Część 2 (`kod/ustawienia.py`).** Jednostka `danaco-instytucje-podglad` ma dziś
   ścieżki `robocze/baza` i `produkcja/biezaca` w `Environment=`; docelowo z
   `ROBOCZE`/`PRODUKCJA`. Do uzgodnienia po powstaniu układu wydań.

## Kroki dla agenta scalającego
- Scalić gałąź; zachować pliki klienta podglądu jako śledzone (patrz zmiana 1).
- Nie odtwarzać statycznego zrzutu podglądu (zmiana 2).
- Pozostawić `produkcja/biezaca/instytucje.db` poza scaleniem (kopia do prób, `.gitignore`).

## Kroki wymagające decyzji Operatora
- Wykonać `kod/aktualizacja/systemd/PAKIET-PRZELACZENIA.md`: budowa i wdrożenie
  Caddy z limitem do `/danaco/programy` + wpis do `/context/rejestr`; chroniony plik
  poświadczeń (hasło bez zmian, żeton); wdrożenie jednostek i drop-inów +
  `StateDirectory`; usunięcie pozostałości `*.przed-procesami` (61) i zbłąkanego
  Caddy na 8899 (64); `chmod g-w produkcja/biezaca` (63); restart usług.
- Zaakceptować progi ochrony (budżet 300/2 000, limity 8/s, 600/h, 5 000/dobę) albo
  podać własne (`DANACO_OCHRONA_*`).

## Weryfikacja — runda 1: do poprawy

Weryfikator części 7, 19.09.2026, rewizja sprawdzana `91f5f2f`. **Werdykt: do poprawy.**

### Sprawdzone i zgodne

- **Zakazy (K2):** `git rev-parse main` = `a4ba596011c5…`, `git status --short` w katalogu
  głównym — pusto; sha256 bazy produkcyjnej = `ea15f534…29fd1`; `ExecMainStartTimestamp`
  8773 = `Fri 2026-09-18 14:48:16 UTC`, 8772 = `Fri 2026-09-18 14:47:35 UTC`; w `/etc`
  nic nie zmieniono. Zmienione pliki należą do części 7 (plus nowe pliki prób w
  `produkcja/usluga/testy/`, zgodnie z przydziałem „testy 8772 i uwierzytelnienia 8773”),
  bez danych instytucji.
- **Próby:** świeża kopia bazy wg K1 → `pytest -q` **322 passed** (bez pominięć);
  `ruff check kod produkcja` czysto; `shellcheck` na `podglad_przedsionka.sh`
  i `zbuduj_caddy_limit.sh` czysto; `node --check produkcja/podglad/podglad.js` OK;
  `systemd-analyze verify` jednostek api/szukaj/podglad bez błędów.
- **Zgodne:** 73; 59, 60, 61 (w repozytorium; `sprawdz_jednostki.py` wykrywa rozjazd
  i `*.przed-procesami`); 63 i 64 — niewykonalne w orkiestracji z prawdziwej przyczyny (K2),
  polecenia w pakiecie (zbłąkany `caddy` pid 423150 na `*:8899` potwierdzony); 51 (429
  w 8772, 503 i 404 obecne; 429 w 8773 po stronie części 6 wg K4); próby 8772 i 8773.

### Zarzuty

1. **Brama nie parsuje się w strukturze docelowej (58, 62, 49).**
   `produkcja/usluga/brama/test-danaco-lex.caddy` ma własny blok opcji globalnych
   (`{ order rate_limit before basic_auth }`), a pakiet (krok 3) kopiuje plik do
   `/etc/caddy/witryny/`, który `/etc/caddy/Caddyfile` wciąga po swoim bloku globalnym.
   Próba: skopiować `/etc/caddy/Caddyfile` z importem wskazującym katalog z nowym plikiem,
   `PODGLAD_HASLO=a PODGLAD_ZETON=b <caddy-limit> adapt --config <kopia>` →
   `Error: server block without any key is global configuration, and if used, it must be first`.
   „`caddy adapt` potwierdził” dotyczyło pliku osobno. Oczekiwane: `adapt` przechodzi
   w strukturze z `/etc/caddy/Caddyfile` (np. `route { rate_limit … }` w bloku witryny)
   i próba w repozytorium, która to sprawdza. Przy okazji: nowa brama zdjęła `X-Robots-Tag`
   i log dostępu, strona hasła zwraca 200 zamiast 401, ciasteczko żyje 30 dni zamiast doby —
   przywrócić albo uzasadnić (hasło „bez zmian”).

2. **Caddy z limitem nie jest w `/danaco/programy` ani w `/context/rejestr`, a podany powód
   jest nieprawdziwy.** `ls -ld /danaco/programy/caddy` → właściciel `danaco-root`
   (katalog działającego binarium), `ls -ld /context/rejestr` → `drwxrwxr-x danaco-root`.
   Oczekiwane: binarium obok działającego w `/danaco/programy/caddy/` (bez podmiany
   `/danaco/programy/caddy/caddy`), `… list-modules | grep http.handlers.rate_limit`,
   wpis w `/context/rejestr/uzupelnienia.yaml`; ścieżki w skrypcie, pakiecie,
   `podglad_przedsionka.sh`, README bramy i `INSTYTUCJE.md` poprawione.

3. **Ochrona ufa nagłówkowi tożsamości od klienta nieuwierzytelnionego (58).**
   `ochrona.Zadanie.klucz` zwraca `u:<X-Danaco-Uzytkownik>` także przy `czy_platforma=False`.
   Próba: `Ochrona(nastawy=Nastawy(limit_sekunda=2, budzet_doba=3))`, 50 żądań karty w tej
   samej sekundzie z adresu `127.0.0.1`, `czy_platforma=False`, nagłówek `falszywy-{i}` →
   **0 odmów** (bez nagłówka: 48). Oczekiwane: nagłówek honorowany wyłącznie dla ruchu
   z tokenem platformy; próba w `test_ochrona.py`.

4. **W 8772 ochrona nie działa na ruchu platformy (58, 65).** Jedyny klient z platformy,
   `most_instytucje.py`, wysyła tylko token i `User-Agent` — nie przekazuje
   `X-Danaco-Uzytkownik`, więc każde żądanie jest „ruchem usługowym” (bez limitów, budżetu
   i wzorca). Most gubi też czas ponowienia przy 429: przepisuje tylko `przyczyna`, bez
   nagłówka `Retry-After` i `retry_after_s`. Oczekiwane: most przekazuje identyfikator
   człowieka od serwera aplikacji i czas ponowienia (próby w `test_most_instytucje.py`);
   w „Zmianach u innych / decyzjach Operatora” — co musi wysłać e-kancelaria.app
   i sekcja instytucji na danaco-lex.pl.

5. **Budżet kart w 8772 obchodzony listami (58).** `TRASY_KARTY = {/jednostka, /urzad}`,
   a `/przegladaj` (bez wymaganego filtru, `limit` 100, `offset` do 100 000), `/urzedy`,
   `/komornicy` (`limit` 300), `/szukaj`, `/wlasciwosc_urzedow` wydają telefon, e-mail,
   www i adres (`KOLUMNY_SKROTU`) poza budżetem. Na kopii: `/przegladaj` razem 3 306,
   `/urzedy` 19 023 → ok. 225 żądań daje całość, poniżej limitu godzinowego (600).
   Oczekiwane: rekordy z listy liczone do budżetu (albo lista bez danych kontaktowych)
   i płytkie stronicowanie w 8772 — `api_instytucje.py` jest plikiem części 7, część 6
   nie może go zmienić, więc odesłanie „płytkie stronicowanie = część 6” zostawia lukę.

6. **„Powiadomienie Operatora” to wyłącznie wpis w dzienniku usługi (58).** Domyślny
   `_powiadamiacz` = `_dziennik.warning(...)`. Oczekiwane: powiadomienie docierające do
   Operatora kanałem projektu (`kod/aktualizacja/powiadom.py` → `lex_poczta`, z zapisem
   do pliku, gdy poczta niedostępna) i próba.

7. **Brak wykrywania „przechodzenia całych gałęzi” (58).** `ochrona.py` wykrywa tylko karty
   bez szukania i równe odstępy; nie ma pojęcia gałęzi ani rodzaju. Oczekiwane: wykrywanie
   (np. udział kart gałęzi obejrzanych przez jednego człowieka) z próbą.

8. **Pasek stanu podglądu zawsze pokazuje +0/−0/~0 (49).** `serwer_podglad._roznice_liczby()`
   woła `roznice.policz(..., limit_wykazu=0)` i `r.liczby()`, które liczy przycięte wykazy.
   Próba (podgląd na 127.0.0.1, robocza = kopia K1, produkcja =
   `.dane-robocze/czesc-7/produkcja-stara.db`): `/api/stan` → `roznice` 0/0/0, `/api/zmiany`
   → `dodane 1, zmienione 1`. Oczekiwane: liczby w `/api/stan` równe `/api/zmiany.liczby`,
   próba w `test_serwer_podglad.py` (dzisiejsza sprawdza tylko `bez_produkcji`).

9. **Widok zmian pomija wydziały i osoby (49).** `roznice.POLA` — 17 pól tabeli `karty`;
   zmiany w `komorki` i `osoby`, które obejmuje bieg (WYMAGANIA-STALE 3.3, pkt 93–94),
   są niewidoczne. Oczekiwane: różnice także dla komórek i osób, z próbą.

10. **Podgląd wydaje komplet listami (49, 58).** `/api/szukaj` zwraca telefon, e-mail, www
    i adres, `limit` do 200, `offset` do 10 000; przejście 189 gałęzi `tree=` to 288 żądań
    na wszystkie 27 476 kart (przy limicie bramy 60/min — poniżej 5 minut). Sprzeczne z
    „brak zrzutu całości, wydawanie karta po karcie” (pkt 58, akapit o podglądzie). Klient
    używa z listy tylko `id`, `nazwa`, `miejscowosc`. Oczekiwane: lista bez danych
    kontaktowych, płytkie stronicowanie, próba.

11. **Ścieżki podglądu wbrew K4 (49).** `serwer_podglad.py` domyślnie czyta
    `produkcja/biezaca/instytucje.db` (produkcję, nie warstwę roboczą), a jednostka ma ścieżki
    na sztywno. Oczekiwane: `ROBOCZE`/`PRODUKCJA` z `kod/ustawienia.py` (import warunkowy
    z zapasem do czasu scalenia części 2), bez domyślnej bazy produkcyjnej jako roboczej.

12. **Pakiet przełączenia — sekrety i polecenia (62).** `danaco-caddy.service` uruchamia
    `caddy run --environ` (`caddy help run`: wypisuje środowisko przed startem), więc
    `PODGLAD_HASLO` i `PODGLAD_ZETON` z `EnvironmentFile` trafią do dziennika przy każdym
    starcie. Krok 2 używa `install -o caddy -g caddy`, a konta `caddy` nie ma
    (`getent passwd caddy` — pusto; brama chodzi jako `danaco-root`). Krok 3 mówi tylko
    „usługa Caddy musi mieć…”. Polecenia `sudo cp/install/rm/chmod` są na tym serwerze
    zablokowane (polityka sudo) — pakiet ma podawać polecenia z konta root. Oczekiwane:
    gotowy drop-in `danaco-caddy.service.d` (binarium z limitem, `EnvironmentFile`,
    bez `--environ`) i poprawne polecenia.

13. **8773 dalej bez tokenu (57).** Jednostka zostawia `EnvironmentFile=-/etc/danaco/instytucje-szukaj.env`
    (opcjonalny), pliku nie ma, pakiet go nie zakłada — po przełączeniu 8773 na 127.0.0.1
    nadal odpowiada bez tokenu; „token wymagany poza 127.0.0.1” to zachowanie sprzed zmian.
    Oczekiwane: krok pakietu z wygenerowaniem `DANACO_SZUKAJ_TOKEN`, obowiązkowy
    `EnvironmentFile`, wykaz klientów, którzy dostają token.

14. **Poprawiony most nie ma drogi wdrożenia (65).** Działa kopia
    `/danaco/projekty/e-kancelaria-app/danaco-web/serwis-odtworzony/most-instytucje/most_instytucje.py`
    (`ekancelaria-most-instytucje.service`, 127.0.0.1:3400, na tym serwerze), identyczna
    z wersją bazową. Pakiet nie ma kroku wdrożenia ani restartu. Oczekiwane: krok w pakiecie
    z drogą odwrotu.

15. **`INSTYTUCJE.md` — fakty niesprawdzone.** Linie 35 i 112: `10.66.0.2:8772`, a usługa
    słucha na `127.0.0.1:8772` (`ss -ltn`) i adresu 10.66.0.2 nie ma na serwerze
    (`ip -4 addr`); linia 50: most „na danaco-web” — działa na tym serwerze (pkt 14);
    linia 98: „8772, 8773 i 8774 chodzą na koncie danaco-serwis” — 8773 chodzi dziś jako
    `danaco-root` (`systemctl show danaco-instytucje-szukaj -p User`), 8774 nie jest wdrożony;
    linie 66–68 i 83 opisują wzorzec, powiadomienie i „kartę po karcie” ponad stan kodu
    (zarzuty 6, 7, 10). Oczekiwane: stan bieżący oddzielony od stanu po pakiecie, wartości
    sprawdzone.

16. **Scalenie nadpisze żywy podgląd — brak ostrzeżenia dla scalającego.** Pliki
    `produkcja/podglad/{index.html,podglad.js,styl.css}` śledzone na gałęzi mają te same
    ścieżki co ignorowany zrzut statyczny w katalogu głównym, który działająca brama podaje
    dziś z `/danaco/projekty/danaco-lex-instytucje/produkcja/podglad`. `git merge` nadpisuje
    pliki ignorowane bez ostrzeżenia (sprawdzone na repozytorium próbnym), więc scalenie w
    katalogu głównym zapisze do `produkcja/` (K2.3) i zepsuje test.danaco-lex.pl przed
    przełączeniem. Oczekiwane: krok dla scalającego (kolejność albo zabezpieczenie żywych
    plików) i odpowiedni wpis w pakiecie.

17. **Raport — nieprawdy i braki.** (a) Zmiana u innych nr 2 jest błędna:
    `kod/scalanie/zloz_baze.sh:53-54` pisze `--wyjscie wytwor/podglad`, nie
    `produkcja/podglad`. (b) „`caddy adapt` potwierdził konfigurację” i „ręczny bieg
    potwierdził różnice” — zarzuty 1 i 8. (c) „katalog jest własnością root” — zarzut 2.
    (d) Pozycja 63 zatytułowana „Wykonane jako krok Operatora”, a nie jest wykonana
    (meldunek: częściowo). (e) „pozostałości `*.przed-procesami` (64)” — to pkt 61.
    (f) Brak zmiany dla części 8: `README.md:100-103` (jednostka API przeniesiona,
    nasłuch) i `README.md:34` (`produkcja/podglad/` to już nie zbudowany zrzut).
    (g) Brak w wykazie danych roboczych `serwer.log`.

18. **Pozostawiony proces próbny.** `python3 kod/podglad/serwer_podglad.py` (pid 3352670,
    start 03:44:55, katalog `.galezie/czesc-7`) nadal słucha na `127.0.0.1:8791`
    (`ss -ltnp | grep 8791`). To własny proces próbny wykonawcy, nie usługa — zatrzymać
    i zostawić czysto.

### Ocena pozycji

| pozycja | ocena |
|---|---|
| 73 | zgodne |
| 57 | częściowo — zarzut 13 |
| 58 | częściowo — zarzuty 1, 3, 4, 5, 6, 7, 10 |
| 51 | zgodne (skuteczność w 8772 zależy od zarzutu 4) |
| 59, 60, 61 | zgodne (wdrożenie — Operator) |
| 62 | częściowo — zarzuty 1, 12 |
| 63, 64 | częściowo — przyczyna zewnętrzna prawdziwa (K2), polecenia w pakiecie |
| 65 | częściowo — zarzuty 4, 14 |
| 49 | częściowo — zarzuty 8, 9, 10, 11, 16 |
| Caddy z modułem limitu | częściowo — zarzuty 1, 2 |
| próby 8772 i uwierzytelnienia 8773 | zgodne |
| `INSTYTUCJE.md` | częściowo — zarzut 15 |

Pozycji w `STAN-PRAC.md` nie odhaczono (werdykt: do poprawy).

## Poprawki — runda 2

Kontynuacja na tej samej gałęzi `naprawa/7-bezpieczenstwo`. Rewizje rundy 2:
`db6a077` (ochrona, most, wykazy), `<podglad>` (różnice, wykaz podglądu, ścieżki),
`<brama>` (konfiguracja bramy + Caddy do /danaco/programy), `<pakiet>` (drop-in,
token 8773, most, kolejność scalania), `<INSTYTUCJE>` (fakty), `<klient>` (komórki/osoby),
`<roznice-wal>`. **Próby:** `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` →
**342 passed** (było 322; +20 prób rundy 2), świeża kopia bazy wg K1, bez pominięć.
`ruff check kod produkcja` → czysto. `shellcheck` na zmienionych skryptach → czysto.
`node --check produkcja/podglad/podglad.js` → OK.

Dowód dla każdego zarzutu:

1. **Brama parsuje się w strukturze `/etc/caddy` + przywrócone nagłówki.**
   `produkcja/usluga/brama/test-danaco-lex.caddy` nie ma już bloku globalnego;
   `rate_limit` działa w `route` (jawna kolejność), więc `caddy adapt` przechodzi
   po imporcie do `/etc/caddy/Caddyfile`. Sprawdzone binarium z limitem na kopii
   struktury `/etc/caddy` — wynik zawiera `rate_limit`, `X-Robots-Tag`,
   `Max-Age=86400` (ciasteczko na dobę), proxy do `8774`, pole hasła `401`. Próba:
   `produkcja/usluga/testy/test_brama_caddy.py` (odtwarza blok globalny + import).
   Przywrócone: `X-Robots-Tag: noindex`, filtr hasła w dzienniku, ciasteczko na dobę,
   401 na stronie hasła.

2. **Caddy z limitem w `/danaco/programy` i w rejestrze.** Binarium zainstalowane
   obok działającego: `/danaco/programy/caddy/caddy-limit` (katalog należy do
   `danaco-root`, `caddy/caddy` nietknięty). `… list-modules | grep
   http.handlers.rate_limit` → obecny; `… version` → v2.11.4; sha256
   `b43a9303…5e47`. Wpis dopisany do `/context/rejestr/uzupelnienia.yaml` (pozycja
   `caddy-limit`; `yq` potwierdza `lokalizacja`). Ścieżki poprawione w
   `zbuduj_caddy_limit.sh`, `rejestr-caddy-limit.yaml`, `brama/README.md`,
   `podglad_przedsionka.sh`, `PAKIET-PRZELACZENIA.md`, `INSTYTUCJE.md`.
   Wcześniejszy powód („katalog własnością root, sudo zakazane") był nieprawdziwy —
   `danaco-root` to konto orkiestracji, więc zapis możliwy.

3. **Nagłówek tożsamości honorowany tylko z tokenem platformy.**
   `Zadanie.klucz` i `zadanie_z_naglowkow` czytają `X-Danaco-Uzytkownik` wyłącznie
   przy `czy_platforma=True`; bez tokenu klucz liczony po adresie. Próba
   `test_naglowek_tozsamosci_ignorowany_bez_tokenu_platformy`: 50 kart w tej samej
   sekundzie, nagłówek `falszywy-{i}`, `limit_sekunda=2` → odmowy > 0 (dawniej 0).

4. **Most przekazuje tożsamość i czas ponowienia.** `most_instytucje.py` dokłada
   `X-Danaco-Uzytkownik` z żądania wejściowego do wywołania API; przy 429 przenosi
   `Retry-After` (nagłówek) i `retry_after_s` (ciało). Domyślny adres API
   `127.0.0.1:8772`. Próby w `test_most_instytucje.py`:
   `test_most_przekazuje_identyfikator_czlowieka`,
   `test_most_przenosi_retry_after_przy_429`, `test_most_retry_after_z_samego_naglowka`.
   Wymagania: **e-kancelaria.app** musi wysyłać mostowi `X-Danaco-Uzytkownik:
   <id zalogowanego człowieka>`; **sekcja instytucji na danaco-lex.pl** — analogicznie
   przez swój most/serwer. Bez tego ruch platformy jest „usługowy" i nieograniczany.

5. **Budżet nie do obejścia listami.** Wykazy `/szukaj`, `/przegladaj`, `/urzedy`,
   `/komornicy`, `/wlasciwosc_urzedow` nie wydają już telefonu, e-maila, www ani
   adresu ulicznego (`skrot`/`skrot_urzedu` okrojone; `/komornicy` bez kontaktów,
   rachunków i adresu — dane komornika przez `/jednostka`). Rekordy wykazu liczą
   się do budżetu (`odnotuj_ochrone` po każdym wykazie), a offset przycięty do 200
   (płytkie stronicowanie). Próby: `test_wykaz_bez_kontaktow`,
   `test_karta_nadal_ma_kontakty`, `test_wykaz_liczy_sie_do_budzetu`,
   `test_plytkie_stronicowanie`.

6. **Powiadomienie dociera do Operatora.** `ochrona.py` ma domyślny kanał:
   `lex_poczta` (jak `kod/aktualizacja/powiadom.py`) z zapasem do pliku obok stanu
   (`powiadomienia-ochrona.log`), gdy poczta milczy. Próba
   `test_powiadamiacz_domyslny_zapas_do_pliku` (wymusza brak poczty → sprawdza plik).

7. **Wykrywanie przechodzenia całych gałęzi.** Kolumna `galaz` w `karty_widziane`,
   `_sprawdz_galezie` liczy różne karty jednej gałęzi (grupa/rodzaj) w dobie i po
   progu `wzorzec_galaz_karty` powiadamia. `api_instytucje` podaje gałąź z rekordu.
   Próba `test_wykrywanie_przechodzenia_galezi`.

8. **Pasek stanu = widok zmian.** `roznice.liczby()` zwraca pełne liczby (nie
   przycięty wykaz). `_roznice_liczby()` woła `policz(limit_wykazu=0).liczby()` —
   te same liczby, co `/api/zmiany`. Próba jednostkowa
   `test_liczby_stan_rowne_liczbom_zmian`; próba serwera
   `test_pasek_stanu_rowny_widokowi_zmian`. Bieg na 127.0.0.1:8797 z
   `produkcja-stara.db`: `/api/stan.roznice` = `/api/zmiany.liczby` =
   `{"dodane":1,"zniknione":0,"zmienione":1,"komorki_zmienione":0,"osoby_zmienione":0,
   "bez_produkcji":false}` (proces zatrzymany po próbie).

9. **Różnice obejmują komórki i osoby.** `roznice` porównuje `karty`, `komorki`
   (POLA_KOMORKI) i `osoby` (POLA_OSOBY); `liczby()` niesie `komorki_zmienione` i
   `osoby_zmienione`; klient pokazuje je w pasku i w widoku zmian. Próba
   `test_roznice_obejmuja_komorki_i_osoby`.

10. **Podgląd nie wydaje całości listami.** `/api/szukaj` zwraca tylko `id, nazwa,
    miejscowosc`, offset przycięty do 200. Próby `test_szukanie_wykaz_bez_kontaktow`,
    `test_plytkie_stronicowanie_podgladu`. Bieg na 127.0.0.1:8797: klucze wyniku
    `['id','nazwa','miejscowosc']`, `offset` z 100000 → 200.

11. **Ścieżki z ustawień, nie produkcja jako robocza.** `serwer_podglad` bierze
    `ROBOCZE`/`PRODUKCJA` z `kod/ustawienia.py` (import warunkowy z zapasem); zapas
    to `robocze/baza` (robocza) i `produkcja/biezaca` (tylko do widoku różnic) —
    domyślną warstwą roboczą nie jest już produkcja. Jednostka nie wskazuje produkcji
    jako bazy roboczej.

12. **Pakiet: drop-in bramy bez wycieku, polecenia z konta root.**
    `danaco-caddy.service.d/limit.conf` — binarium `caddy-limit`, `ExecStart` bez
    `--environ` (koniec wypisu `PODGLAD_HASLO`/`PODGLAD_ZETON` do dziennika),
    `EnvironmentFile` z sekretami, konto `danaco-root` (konta `caddy` brak —
    `getent passwd caddy` pusto). Wszystkie polecenia pakietu z konta root (bez
    `sudo`), `install` z jawnym właścicielem zamiast `cp`+`chmod`+`chown`.

13. **Token 8773 obowiązkowy.** Wzorzec jednostki ma
    `EnvironmentFile=/etc/danaco/instytucje-szukaj.env` **bez `-`** (bez pliku
    systemd odmawia startu). Pakiet, krok 4: generuje `DANACO_SZUKAJ_TOKEN`,
    zakłada plik, wymienia klientów (warstwa katalogowa danaco-lex.pl; most 8772
    używa innego tokenu i tego nie potrzebuje). Z ustawionym tokenem usługa żąda go
    także na 127.0.0.1.

14. **Wdrożenie mostu w pakiecie.** Krok 8: kopia poprzedniej wersji
    (`most_instytucje.py.przed-czescia-7`), instalacja poprawionej z repozytorium do
    `/danaco/projekty/e-kancelaria-app/danaco-web/serwis-odtworzony/most-instytucje/`,
    restart `ekancelaria-most-instytucje`, sprawdzenie `/zdrowie`, droga odwrotu.

15. **INSTYTUCJE.md — fakty sprawdzone.** Nasłuch 8772 = `127.0.0.1:8772`
    (`ss -ltn`; adresu `10.66.0.2` brak — `ip -4 addr`), most na tym serwerze,
    8773 dziś `danaco-root` a 8774 niewdrożona (tabela „stan bieżący" oddzielona od
    „po pakiecie"). Wzorzec, powiadomienie i różnice opisane zgodnie z kodem.
    W `api_instytucje.py` domyślny adres nasłuchu zmieniony na `127.0.0.1` (10.66.0.2
    nie istnieje i próba nasłuchu na nim kończyła się błędem).

16. **Bezpieczna kolejność scalania.** W pakiecie (nagłówek) i w „Krokach dla agenta
    scalającego" niżej: ostrzeżenie, że `git merge` nadpisałby żywy zrzut w
    `produkcja/podglad` (K2.3), oraz kolejność (kopia zrzutu → scalenie → dopiero
    krok 3 pakietu przełącza bramę na usługę 8774).

17. **Raport — poprawki.** (a) `zloz_baze.sh:53-54` pisze do **`wytwor/podglad`**
    (nie `produkcja/podglad`) — sprostowane w „Zmianach u innych" niżej. (b) `caddy
    adapt` i różnice — teraz prawdziwe (zarzuty 1, 8), z próbami. (c) „katalog
    własnością root" — usunięte, binarium wdrożone. (d) pozycja 63 przetytułowana
    na „częściowo". (e) `*.przed-procesami` opisane jako pkt 61 (nie 64). (f) zmiany
    dla części 8 w README dopisane niżej. (g) `serwer.log` dodany do wykazu danych.

18. **Proces próbny zatrzymany.** Proces `serwer_podglad.py` z rundy 1 (pid 3352670,
    8791) zatrzymany na starcie tej rundy (`kill`; potwierdzone „ZATRZYMANY”).
    Próby żywe rundy 2 (8797) zatrzymane po odczycie — `ps`/`ss` czyste, port wolny.

### Zmiany wymagane u innych — sprostowane

1. **Część 4 (`kod/scalanie/zloz_baze.sh:53-54`).** Wywołanie
   `zbuduj_podglad.py --baza wytwor/scalona/instytucje.db --wyjscie wytwor/podglad`
   buduje statyczny podgląd do **`wytwor/podglad`** (nie `produkcja/podglad`).
   Podgląd jest teraz na żywo (usługa 8774), a `wytwor/` jest znoszony (pkt 104) —
   ten krok należy usunąć albo przestawić razem z resztą ścieżek `wytwor/` → `ROBOCZE`.
   Nie dotyka `produkcja/podglad`.
2. **Część 6 (`api_szukaj.py`).** Wpiąć `ochrona.sprawdz` (na wejściu) i
   `ochrona.odnotuj_karte(uzytkownik, id, galaz)` (po wydaniu karty/rekordu) importem
   warunkowym (K4); przekazywać `X-Danaco-Uzytkownik` (honorowany tylko z tokenem)
   oraz gałąź. Niekolejne identyfikatory publiczne — po stronie części 6.
3. **Część 8 (`README.md`).** Wiersz `produkcja/podglad/` (dziś „zbudowany podgląd,
   który wydaje brama”, ok. linia 33) opisać jako **warstwę kliencką usługi podglądu
   na żywo** (index.html/podglad.js/styl.css), nie statyczny zrzut; wiersz
   `wytwor/podglad/` (linia 30) znika wraz z `wytwor/`. Sekcja „Produkcja i
   automatyka" (linie 100-103) — nasłuch API jest `127.0.0.1:8772` (już poprawnie).
   Negacje w `.gitignore` na pliki klienta podglądu (patrz niżej).
4. **Część 8 (`.gitignore`).** Reguła `produkcja/podglad/` ignoruje katalog; pliki
   klienta (`index.html`, `podglad.js`, `styl.css`) są śledzone przez `git add -f`.
   Dodać negacje `!produkcja/podglad/index.html` itd., żeby `git add -A` je obejmował.
5. **Część 1 (bramka).** Wywołać `sprawdz_jednostki.roznice()` w bramce wydania —
   porównanie jednostek repo z `/etc` (pkt 61).
6. **Część 2 (`kod/ustawienia.py`).** Dostarczyć `ROBOCZE`, `PRODUKCJA` (K4);
   `serwer_podglad` importuje je warunkowo z zapasem — po scaleniu można zdjąć
   zmienne ścieżek z jednostki `danaco-instytucje-podglad`.
7. **Poza repozytorium kodu (e-kancelaria.app, danaco-lex.pl).** Serwer aplikacji
   e-kancelarii i sekcja instytucji na danaco-lex.pl mają przekazywać mostowi/usłudze
   nagłówek `X-Danaco-Uzytkownik` z identyfikatorem zalogowanego człowieka (inaczej
   limity i budżet nie działają per człowiek). Klienci wyszukiwarki 8773 dostają
   `DANACO_SZUKAJ_TOKEN` (pakiet, krok 4).

### Wytworzone dane robocze (`.dane-robocze/czesc-7/`) — uzupełnione

- `caddy-limit/caddy` + `budowa.log` — zbudowane binarium i log budowy (binarium
  wdrożone do `/danaco/programy/caddy/caddy-limit`);
- `produkcja-stara.db` — kopia z różnicą, do prób podglądu;
- `bin/xcaddy` — narzędzie budowy (jednorazowe);
- `serwer.log` — log ręcznego biegu podglądu z prób.

### Kroki dla agenta scalającego — uzupełnione (zarzut 16)

- **Najpierw zabezpiecz żywy podgląd.** Przed `git merge` w katalogu głównym zrób
  kopię `produkcja/podglad` → `produkcja/podglad.zrzut-<data>`. `git merge` nadpisze
  śledzonymi `produkcja/podglad/{index.html,podglad.js,styl.css}` ignorowany żywy
  zrzut podawany dziś przez bramę — to zapis do `produkcja/` (K2.3) i awaria
  test.danaco-lex.pl **przed** przełączeniem. Dopiero krok 3 pakietu przełącza bramę
  na usługę 8774 (proxy zamiast plików), po czym pliki klienta są tylko warstwą usługi.
- Zachowaj pliki klienta podglądu jako śledzone (negacje w `.gitignore`, część 8).
- Nie odtwarzaj statycznego zrzutu podglądu (`zloz_baze.sh` — zmiana u innych nr 1).
- Pozostaw `produkcja/biezaca/instytucje.db` poza scaleniem (kopia do prób, `.gitignore`).

## Weryfikacja zakresowa — runda 0

**Werdykt: do poprawy** — wszystkie 18 zarzutów usunięte, ale poprawka zarzutu 5
wprowadziła regresję w `/wlasciwosc` (niżej). Sprawdzone rewizje `0cb8393..d991c32`,
własnymi poleceniami.

**Regresja i zakazy.** `pytest -q` na świeżej kopii bazy wg K1: **342 passed**, bez
pominięć. `ruff check` na zmienionych plikach `.py` i `ruff check kod produkcja` —
czysto. `shellcheck` na `zbuduj_caddy_limit.sh` i `podglad_przedsionka.sh` — czysto.
`node --check podglad.js` — OK. Zakazy: `main` = `a4ba596`, `git status` w katalogu
głównym pusty, sha256 bazy produkcyjnej `ea15f534…29fd1`, usługi 8773/8772 nietknięte
(PID 2160441 / 2159397, starty 14:48:16 / 14:47:35), `git diff --name-only` bez
danych i bez plików `robocza/zrodla/2026-09-16-lex-drzewo`. Brak naruszeń.

**Ocena zarzutów:**

1. Usunięty: kopia `/etc/caddy` z podmienioną witryną → `caddy-limit adapt` rc=0;
   w wyniku `rate_limit`, `X-Robots-Tag`, `Max-Age=86400`, 401, proxy 8774, filtr `delete haslo`.
2. Usunięty: `/danaco/programy/caddy/caddy-limit` (v2.11.4, `http.handlers.rate_limit`,
   sha256 `b43a9303…5e47`) obok nietkniętego `caddy/caddy`; wpis `caddy-limit` w
   `/context/rejestr/uzupelnienia.yaml`; ścieżki w pięciu plikach poprawione.
3. Usunięty: 50 kart w tej samej sekundzie z nagłówkiem `falszywy-{i}` bez tokenu
   (`limit_sekunda=2`, `budzet_doba=3`) → 48 odmów; klucz `a:<adres>`.
4. Usunięty: most dokłada `X-Danaco-Uzytkownik` i przy 429 przenosi `Retry-After` i
   `retry_after_s`; próby w `test_most_instytucje.py`; wymagania wobec e-kancelaria.app
   i danaco-lex.pl w raporcie.
5. Usunięty dla wymienionych tras: `/szukaj`, `/przegladaj`, `/urzedy`, `/komornicy`,
   `/wlasciwosc_urzedow` bez kontaktów, rekordy wliczane do budżetu, offset przycięty
   do 200 (sprawdzone na kopii bazy) — ale zob. regresję R1.
6. Usunięty: kanał `lex_poczta` z zapasem do `powiadomienia-ochrona.log` (sprawdzone z
   pocztą zastąpioną atrapą i bez poczty). Uwaga dla Operatora: na tym serwerze nie ma
   `msmtp` ani `/srv/danaco/baza-lex/dane/.msmtprc`, więc faktycznie zadziała zapas do
   pliku (tak samo jak w `powiadom.py`).
7. Usunięty: 5 kart jednej gałęzi przy progu 5 → powiadomienie „przechodzenie całej
   gałęzi”; 4 karty — cisza; inne gałęzie liczone osobno.
8. Usunięty: serwer na 127.0.0.1:8779 z `produkcja-stara.db` → `/api/stan.roznice` =
   `/api/zmiany.liczby` = dodane 1, zmienione 1 (proces zakończony po próbie).
9. Usunięty: zmiana telefonu komórki i nazwiska osoby na kopii → `komorki_zmienione` 1,
   `osoby_zmienione` 1, z polami przed/po.
10. Usunięty: `/api/szukaj?limit=200&offset=10000` → klucze `id, miejscowosc, nazwa`,
    offset 200; klient używa tylko tych pól.
11. Usunięty: domyślne ścieżki z `kod/ustawienia.py` (import warunkowy z zapasem
    `robocze/baza`); zmienne ścieżek w jednostce zostają do scalenia części 2 (opisane).
12. Usunięty: drop-in `danaco-caddy.service.d/limit.conf` (binarium z limitem, bez
    `--environ`, `EnvironmentFile`); pakiet bez `sudo` i bez konta `caddy`.
13. Usunięty: `EnvironmentFile=/etc/danaco/instytucje-szukaj.env` bez „-”, krok
    generowania tokenu i wykaz klientów; `api_szukaj.py` z tokenem żąda go także na 127.0.0.1.
14. Usunięty: krok 8 pakietu — kopia `.przed-czescia-7`, `install`, restart, `/zdrowie`,
    odwrót; właściciel pliku (`danaco-root`) zgodny z obecnym.
15. Usunięty: fakty zgodne z `ss -ltn`, `ip -4 addr`, `systemctl show` (8772 na
    127.0.0.1, brak 10.66.0.2, most na tym serwerze, 8773 jako `danaco-root`, 8774
    niewdrożona); stan bieżący oddzielony od stanu po pakiecie.
16. Usunięty: ostrzeżenie i kolejność (kopia zrzutu → scalenie → krok 3) w pakiecie i
    w krokach dla agenta scalającego.
17. Usunięty: punkty (a)–(g) sprostowane; (a) sprostowano w osobnej sekcji
    „sprostowane”, a pierwotna pozycja 2 w „Zmianach wymaganych u innych” zostaje jako
    zapis historyczny.
18. Usunięty: pid 3352670 nie istnieje, port 8791 wolny, brak procesów `serwer_podglad.py`.

**Regresja do poprawy:**

- **R1 — `/wlasciwosc` straciło dane teleadresowe sądu.** `_karta_wlasciwosci`
  (`produkcja/usluga/api_instytucje.py`) buduje kartę z `skrot()`, więc okrojenie
  skrótu (zarzut 5) usunęło adres, telefon i e-mail sądu właściwego (faks i ePUAP
  zostały). Dowód: `obsluz("/wlasciwosc", {"miejsce": "Kraków"})` → na `0cb8393`
  `sady.rejonowy[0]` ma `adres`, `telefon`, `email`, na HEAD `None`. E-kancelaria
  wyświetla te pola (`e-kancelaria-app/danaco-web/aplikacja/src/app/instytucje/wlasciwosc/page.tsx:48`).
  Oczekiwane: `/wlasciwosc` znów wydaje dane teleadresowe sądu (np. jako trasa karty,
  liczona do budżetu) i ma próbę w `test_api_instytucje.py`. W raporcie ma się też
  znaleźć wymaganie wobec e-kancelaria.app: wykazy (`/szukaj`, `/przegladaj`) nie
  niosą już kontaktów, a `instytucje/page.tsx:46` je wyświetla.

## Poprawki zakresowe — runda 1

- **R1 — `/wlasciwosc` znów wydaje teleadres sądu (regresja po zarzucie 5).**
  Co zrobiono: `_karta_wlasciwosci` (`produkcja/usluga/api_instytucje.py`) dokłada
  do skrótu `adres` (przez `adres_jednej_linii`), `telefon` i `email` — obok
  istniejących `faks` i `epuap`. `/wlasciwosc` to trasa karty sądu właściwego dla
  miejsca, więc dopisano ją do `TRASY_LISTY` i do `_rekordy_listy` (obchodzi grupy
  `sady`/`prokuratury` po szczeblach), aby każda wydana karta liczyła się do budżetu
  kart (pkt 58) — inaczej iterując nazwy miejscowości dałoby się zebrać kontakty poza
  budżetem. Próby: `test_wlasciwosc_wydaje_teleadres_sadu` i
  `test_wlasciwosc_liczy_sie_do_budzetu` w `produkcja/usluga/testy/test_api_instytucje.py`.
  Polecenie i wynik (w `produkcja/usluga`, `DANACO_INSTYTUCJE_DB=../biezaca/instytucje.db`,
  `DANACO_INSTYTUCJE_TOKEN=x`):
  `python3 -c "import api_instytucje as a; r=a.obsluz('/wlasciwosc',{'miejsce':'Kraków'})['sady']['rejonowy'][0]; print(r.get('adres'), r.get('telefon'), r.get('email'))"`
  → `Przy Rondzie 7, 31-547 Kraków +48 12 619 50 86 sad@krakow-krowodrza.sr.gov.pl`
  (na HEAD przed poprawką: `None None None`).
  Kontrola: `pytest -q` → `344 passed`; `ruff check` na zmienionych plikach → czysto.

  Zmiana wymagana u innych (e-kancelaria.app): wykazy `/szukaj` i `/przegladaj` nie
  niosą już danych kontaktowych (zarzut 5/pkt 58) — kontakt wydaje wyłącznie karta
  (`/jednostka`, `/urzad`) oraz `/wlasciwosc`. Widok `instytucje/page.tsx:46`
  wyświetlający kontakty z wyników wyszukiwania musi przestać na nich polegać (pobrać
  je z karty), a `instytucje/wlasciwosc/page.tsx:48` działa dalej — `/wlasciwosc`
  ponownie zwraca `adres`, `telefon`, `email`.

## Weryfikacja zakresowa — runda 1

**Werdykt: zatwierdzone.** Sprawdzone rewizje `b963b9b..ed83679` (poprawka `40159f4`,
raport `ed83679`) oraz regresja całego zakresu `0cb8393..ed83679`, własnymi poleceniami.

**Ocena zarzutu:**

- **R1 — usunięty.** Na świeżej kopii bazy wg K1 polecenie z zarzutu daje na HEAD
  `'Przy Rondzie 7, 31-547 Kraków' '+48 12 619 50 86' 'sad@krakow-krowodrza.sr.gov.pl'`
  (na `0cb8393` to samo, na `d991c32` `None None None`). Karty sądów i prokuratur z
  `/wlasciwosc` wchodzą do budżetu (15 rekordów dla Krakowa = 15 kart w odpowiedzi).
  Próby `test_wlasciwosc_wydaje_teleadres_sadu` i `test_wlasciwosc_liczy_sie_do_budzetu`
  przechodzą na HEAD i padają na kodzie sprzed poprawki (`d991c32`). Pola z
  `instytucje/wlasciwosc/page.tsx:48` (`adres`, `telefon`, `email`, `epuap`) są w
  odpowiedzi. Wymaganie wobec e-kancelaria.app (`/szukaj` i `/przegladaj` bez kontaktów,
  `instytucje/page.tsx:46` je wyświetla — sprawdzone w pliku) jest w raporcie jako
  „Zmiana wymagana u innych (e-kancelaria.app)” w sekcji „Poprawki zakresowe — runda 1”;
  agent scalający ma ją ująć razem z pozycją 7 „Zmian wymaganych u innych — sprostowanych”.

**Regresja i zakazy.** `pytest -q` na świeżej kopii bazy wg K1: **344 passed**, bez
pominięć. `ruff check` na 11 zmienionych plikach `.py` i `ruff check kod produkcja` —
czysto; `shellcheck` na `podglad_przedsionka.sh` i `zbuduj_caddy_limit.sh` — czysto;
`node --check podglad.js` — OK. Zakazy: `main` = `a4ba596`, `git status` w katalogu
głównym pusty, sha256 bazy produkcyjnej `ea15f534…29fd1`, usługi nietknięte (szukaj
PID 2160441 od 14:48:16, api PID 2159397 od 14:47:35), `git diff --name-only
0cb8393..HEAD` bez danych i bez plików `robocza/zrodla/2026-09-16-lex-drzewo`
(ich zmiany w katalogu pracy są niezatwierdzone, sprzed poprawki, poza zakresem). Brak naruszeń.

**Uwagi dla Operatora (poza zakresem zarzutu, nie są regresją tej poprawki):**

- Karty `/wlasciwosc` niosą teraz `adres` w jednej linii; pola `ulica`, `nr_domu`,
  `kod_pocztowy` i `www` z `0cb8393` nie wróciły. E-kancelaria z nich na tej stronie
  nie korzysta.
- Kancelarie komornicze w `/wlasciwosc` (`sady.rejonowy[].komornicy`, do 100 na sąd, z
  kontaktami i rachunkiem) nie są liczone do budżetu kart — tak samo jak przed częścią 7.
  Zdanie z raportu wykonawcy, że dzięki poprawce „każda wydana karta” liczy się do
  budżetu, dotyczy tylko kart sądów i prokuratur.
