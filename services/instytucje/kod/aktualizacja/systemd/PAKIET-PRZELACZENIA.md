---

> **Uwaga po przeprowadzce katalogów (10.2026):** kont `danaco-root` i grupy `danaco-users` już nie ma.
> Właścicielem projektu i kontem bramy Caddy jest `admin` (sudo bez hasła — dawna blokada `sudo`
> nie obowiązuje), grupą projektu `danaco-projekty`; konto usługowe `danaco-serwis` zostaje.
> W poleceniach niżej czytaj `danaco-root` jako `admin`, a `danaco-users` jako `danaco-projekty`.
name: PAKIET-PRZELACZENIA
description: Kroki przełączenia produkcji dla części 7 (bezpieczeństwo, usługi, brama, podgląd) — wykonuje Operator ręcznie
product: Danaco LEX — instytucje
version: 2.0.0
date: 19.09.2026
mark: do wykonania ręcznie przez Operatora — nie uruchamia orkiestracja
---

# Pakiet przełączenia

## Jedno polecenie (pkt 105)

Po ręcznej weryfikacji kandydata w przedsionku i zatwierdzeniu go
(`python3 -m kod.aktualizacja.zatwierdzenie …`, pkt 84) Operator uruchamia jako root:

```bash
bash /danaco-server/danaco-projects/danaco-lex-instytucje/kod/aktualizacja/systemd/pakiet_przelaczenia.sh \
  --wydanie <nr> --zatwierdzajacy <kto> --proba     # najpierw próba — nic nie zmienia
bash /danaco-server/danaco-projects/danaco-lex-instytucje/kod/aktualizacja/systemd/pakiet_przelaczenia.sh \
  --wydanie <nr> --zatwierdzajacy <kto>
```

Pakiet: kopia stanu → zatrzymanie 8772/8773 → main na gałąź scalenia → dawny
`produkcja/` do `stan-dawny-produkcja-<czas>` → **przeniesienie** wydania
`przedsionek/<nr>` pod nazwę `produkcja/` → baza API na `produkcja/baza/instytucje.db`
→ nowe jednostki → start → kontrola zdrowia
(przy porażce samoczynne cofnięcie) → brama (podgląd na żywo 8774, witryna z
limitem, Caddy z modułem limitu, hasło podglądu bez zmian, zbłąkany Caddy z :8899);
porażka bramy przywraca poprzednią bramę i nie cofa usług. `--bez-bramy` pomija
bramę, `--z-token-8773` zakłada token wyszukiwarki (wtedy klienci 8773 muszą go
dostać). Cofnięcie jednym poleceniem — ścieżkę kopii pakiet wypisuje na końcu:

```bash
bash …/pakiet_przelaczenia.sh --cofnij /danaco-server/danaco-projects/danaco-lex-instytucje/dzienniki/przelaczenia/<czas>
```

Próba przełączenia i cofnięcia na piaskownicy: `kod/aktualizacja/systemd/testy/test_pakiet_przelaczenia.py`.
`stan-dawny-produkcja-<czas>` usuwa się dopiero, gdy nowa produkcja działa, istnieją
2 wydania i cofnięcie między nimi jest sprawdzone (pkt 105). Poza pakietem zostają:
most e-kancelarii (krok 8 niżej — inny projekt) i zmiany po stronie e-kancelaria.app.

Kroki szczegółowe poniżej opisują, co pakiet robi, i służą do wykonania ręcznego.

# Kroki szczegółowe — część 7

Orkiestracja **nic nie zmienia** w `/etc`, w działających usługach ani w
`produkcja/`. Poniższe kroki wykonuje Operator po decyzji o wdrożeniu.

**Polecenia z prawami roota — bez `sudo`.** Na tym serwerze `sudo` (w tym
`sudo cp/install/rm/chmod`) jest zablokowane politykę. Kroki poniżej podane są
tak, jakby wykonywał je **root** (np. w powłoce roota). Tam, gdzie trzeba, użyto
`install` z jawnym właścicielem zamiast `cp`+`chmod`+`chown`. Konta `caddy` na
serwerze **nie ma** — brama i usługi chodzą jako `danaco-root` / `danaco-serwis`.

Każdy krok ma drogę odwrotu. Sprawdzenie rozjazdu jednostek:
`python3 sprawdz_jednostki.py` w tym katalogu.

> **UWAGA dla agenta scalającego — kolejność, żeby nie zepsuć podglądu (K2.3).**
> Śledzone pliki `kod/podglad/statyczne/{index.html,podglad.js,styl.css}` mają te
> same ścieżki, co żywy zrzut podawany dziś przez bramę z katalogu głównego
> `kod/podglad/statyczne`. `git merge` w katalogu głównym **nadpisze** ten żywy zrzut
> (to zapis do `produkcja/`, K2.3, i awaria test.danaco-lex.pl przed
> przełączeniem). Dlatego: (1) przed scaleniem zrób kopię
> `kod/podglad/statyczne` → `kod/podglad/statyczne.zrzut-<data>`; (2) scalaj; (3) do
> chwili wykonania kroku 3 (przełączenie bramy na usługę 8774) skieruj bramę na
> kopię albo utrzymaj zrzut. Po kroku 3 brama nie serwuje już plików statycznych
> (proxy do 8774), więc pliki klienta w `kod/podglad/statyczne` są tylko warstwą
> kliencką usługi.

## 1. Caddy z modułem limitu żądań (pkt 58)

Binarium jest już zbudowane obok działającego i wpisane do rejestru w trakcie
orkiestracji: `/danaco-server/danaco-services/caddy/app/caddy-limit` (katalog należy do
`danaco-root`, bez podmiany `caddy/caddy`). Sprawdzenie:

```bash
/danaco-server/danaco-services/caddy/app/caddy-limit list-modules | grep http.handlers.rate_limit
/danaco-server/danaco-services/caddy/app/caddy-limit version        # v2.11.4
```

Budowa od zera (gdyby trzeba było powtórzyć, np. po aktualizacji rdzenia):

```bash
cd /danaco-server/danaco-projects/danaco-lex-instytucje
kod/usluga/brama/zbuduj_caddy_limit.sh      # → /danaco-server/danaco-services/caddy/app/caddy-limit
```

Wpis w rejestrze: `/context/rejestr/uzupelnienia.yaml`, pozycja `caddy-limit`
(dopisana; źródło w `kod/usluga/brama/rejestr-caddy-limit.yaml`).

Odwrót: `rm /danaco-server/danaco-services/caddy/app/caddy-limit` i usuń pozycję z rejestru.

## 2. Chroniony plik poświadczeń podglądu (pkt 62)

Hasło **bez zmian** — przenieś obecną wartość z dotychczasowej jawnej konfiguracji
bramy (`/etc/caddy/witryny/test-danaco-lex.caddy`, pola `haslo=` i ciasteczko
`podglad=`). Żeton generujemy nowy i wpisujemy w dwóch zmiennych (brama i usługa
muszą mieć ten sam):

```bash
install -d -m 750 -o danaco-root -g danaco-root /etc/danaco
install -m 600 -o danaco-root -g danaco-root \
  /danaco-server/danaco-projects/danaco-lex-instytucje/kod/usluga/brama/podglad-instytucje.env.wzor \
  /etc/danaco/podglad-instytucje.env
zeton=$(python3 -c 'import secrets; print(secrets.token_hex(16))')
# Wpisz ręcznie do /etc/danaco/podglad-instytucje.env:
#   PODGLAD_HASLO=<obecne hasło, bez zmian>
#   PODGLAD_ZETON=<$zeton>            (brama: ciasteczko + nagłówek)
#   DANACO_PREVIEW_TOKEN=<ten sam $zeton>   (usługa 8774: druga zapora)
echo "wygenerowany żeton: $zeton"
```

Odwrót: przywróć poprzednią konfigurację bramy z sekretami (kopia sprzed zmiany).

## 3. Brama: konfiguracja witryny i drop-in bez wycieku sekretów (pkt 49, 58, 62)

Działająca jednostka `danaco-caddy.service` uruchamia
`caddy run --environ` — `--environ` wypisuje całe środowisko (w tym
`PODGLAD_HASLO`, `PODGLAD_ZETON`) do dziennika. Drop-in przełącza binarium na to
z modułem limitu, **usuwa `--environ`** i wciąga plik poświadczeń:

```bash
S=/danaco-server/danaco-projects/danaco-lex-instytucje/kod/aktualizacja/systemd
# a) witryna (proxy do usługi podglądu 8774, limit żądań, hasło→żeton)
install -m 664 -o danaco-root -g danaco-root \
  /danaco-server/danaco-projects/danaco-lex-instytucje/kod/usluga/brama/test-danaco-lex.caddy \
  /etc/caddy/witryny/test-danaco-lex.caddy
# b) drop-in bramy: binarium z limitem, bez --environ, EnvironmentFile
install -d -m 755 /etc/systemd/system/danaco-caddy.service.d
install -m 644 "$S/danaco-caddy.service.d/limit.conf" \
  /etc/systemd/system/danaco-caddy.service.d/limit.conf
# c) sprawdzenie konfiguracji binarium z limitem (sekrety ze środowiska pliku)
set -a; . /etc/danaco/podglad-instytucje.env; set +a
/danaco-server/danaco-services/caddy/app/caddy-limit validate --config /etc/caddy/Caddyfile
systemctl daemon-reload
systemctl restart danaco-caddy
# d) potwierdź, że w dzienniku NIE ma już wypisu środowiska
journalctl -u danaco-caddy -n 50 | grep -i PODGLAD_ && echo "UWAGA: sekret w dzienniku" || echo "OK: brak sekretu"
```

Odwrót: `rm /etc/systemd/system/danaco-caddy.service.d/limit.conf`,
`mv /etc/caddy/witryny/test-danaco-lex.caddy{,.wylaczony}`, `systemctl daemon-reload`,
`systemctl restart danaco-caddy`.

## 4. Jednostki systemd usług (pkt 57, 59, 60, 61) i token 8773

```bash
S=/danaco-server/danaco-projects/danaco-lex-instytucje/kod/aktualizacja/systemd
# API 8772 + drop-in pamięci
install -m 644 "$S/danaco-instytucje-api.service" /etc/systemd/system/
install -d -m 755 /etc/systemd/system/danaco-instytucje-api.service.d
install -m 644 "$S/danaco-instytucje-api.service.d/pamiec.conf" \
  /etc/systemd/system/danaco-instytucje-api.service.d/
# Wyszukiwarka 8773 + drop-in pamięci (MemoryMax, pkt 60)
install -m 644 "$S/danaco-instytucje-szukaj.service.wzor" \
  /etc/systemd/system/danaco-instytucje-szukaj.service
install -d -m 755 /etc/systemd/system/danaco-instytucje-szukaj.service.d
install -m 644 "$S/danaco-instytucje-szukaj.service.d/pamiec.conf" \
  /etc/systemd/system/danaco-instytucje-szukaj.service.d/
# Podgląd 8774
install -m 644 "$S/danaco-instytucje-podglad.service.wzor" \
  /etc/systemd/system/danaco-instytucje-podglad.service
systemctl daemon-reload
```

**Token wyszukiwarki 8773 (pkt 57) — obowiązkowy.** Jednostka ma teraz
`EnvironmentFile=/etc/danaco/instytucje-szukaj.env` **bez `-`**: bez tego pliku
systemd odmówi startu, a z tokenem usługa żąda go także na 127.0.0.1 (koniec
„trybu otwartego" na pętli zwrotnej). Załóż plik z wygenerowanym tokenem:

```bash
tok=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
umask 077
printf 'DANACO_SZUKAJ_TOKEN=%s\n' "$tok" > /etc/danaco/instytucje-szukaj.env
chown root:danaco-lex-api-service /etc/danaco/instytucje-szukaj.env
chmod 640 /etc/danaco/instytucje-szukaj.env
echo "token 8773: $tok  — przekaż klientom (niżej)"
```

**Klienci, którym trzeba przekazać `DANACO_SZUKAJ_TOKEN`** (nagłówek
`X-Danaco-Szukaj-Token`): każdy klient katalogowej wyszukiwarki 8773 — dziś
warstwa katalogowa serwisu (wi.lex.pl → sekcja instytucji na danaco-lex.pl) i
ewentualny osobny most wyszukiwarki. `most_instytucje.py` (8772) używa **innego**
tokenu (`X-Danaco-Instytucje-Token`) i tokenu 8773 nie potrzebuje. Po ustawieniu
tokenu bez przekazania go klientom wyszukiwarka odpowie im 401 — to celowe.

Sprawdzenie po wdrożeniu: `python3 sprawdz_jednostki.py` — ma nie pokazać różnic.

## 5. Pozostałość jednostki (pkt 61)

```bash
rm -f /etc/systemd/system/danaco-instytucje-szukaj.service.przed-procesami
systemctl daemon-reload
```

## 6. Zbłąkany proces Caddy z poprzedniej sesji (pkt 64)

Osobny proces `caddy` z dawnej sesji nasłuchuje poza systemd (potwierdzony
`*:8899`, uruchomiony z `--config proba.caddyfile`). Nie jest zarządzany
jednostką i trzyma port. Zidentyfikuj i zatrzymaj (to nie usługa systemd, więc
`systemctl` go nie zna):

```bash
ss -ltnp 'sport = :8899'                 # potwierdź, że to caddy spoza systemd
pid=$(ss -ltnHp 'sport = :8899' | grep -oP 'pid=\K[0-9]+' | head -1)
[ -n "$pid" ] && kill "$pid"
```

## 7. Prawo zapisu do bazy serwowanej (pkt 63)

Grupa `danaco-users` (w niej konto usługowe `danaco-serwis`) ma dziś prawo zapisu
do katalogu bazy produkcyjnej (dziś `produkcja/biezaca/`, po migracji
`produkcja/baza/`). Usługi otwierają bazę tylko do odczytu, więc prawo
zapisu grupie jest zbędne — odbierz je:

```bash
chmod g-w /danaco-server/danaco-projects/danaco-lex-instytucje/produkcja/biezaca
```

Odwrót: `chmod g+w …/produkcja/biezaca`. Podmianę bazy robi właściciel
(`danaco-root`) przez przedsionek, nie grupa.

## 8. Wdrożenie poprawionego mostu e-kancelarii (pkt 65)

Działający most `ekancelaria-most-instytucje.service`
(`/danaco-server/danaco-projects/e-kancelaria-app/repozytorium-aplikacja/infrastruktura/most-instytucje/most_instytucje.py`,
127.0.0.1:3400) jest wersją bazową — nie przekazuje tożsamości człowieka i gubi
`Retry-After` przy 429. Poprawiona wersja jest w repozytorium części 7. Ścieżka
mostu leży **poza katalogiem projektu**, więc orkiestracja jej nie tyka — kopiuje
Operator:

```bash
D=/danaco-server/danaco-projects/e-kancelaria-app/repozytorium-aplikacja/infrastruktura/most-instytucje
cp "$D/most_instytucje.py" "$D/most_instytucje.py.przed-czescia-7"   # droga odwrotu
install -m 664 -o danaco-root -g danaco-root \
  /danaco-server/danaco-projects/danaco-lex-instytucje/kod/usluga/most_instytucje.py \
  "$D/most_instytucje.py"
systemctl restart ekancelaria-most-instytucje
curl -s http://127.0.0.1:3400/zdrowie                                 # most żyje
```

Po stronie e-kancelaria.app: serwer aplikacji, uwierzytelniwszy użytkownika,
przekazuje mostowi nagłówek `X-Danaco-Uzytkownik: <id człowieka>` — inaczej ruch
platformy jest „usługowy" i nieograniczany (limity i budżet nie działają per
człowiek). Odwrót: `cp most_instytucje.py.przed-czescia-7 most_instytucje.py` i
restart.

## 9. Restart usług i sprawdzenie

```bash
systemctl restart danaco-instytucje-api danaco-instytucje-szukaj danaco-instytucje-podglad
systemctl is-active danaco-instytucje-api danaco-instytucje-szukaj danaco-instytucje-podglad
TOK=$(grep -oP '^DANACO_INSTYTUCJE_TOKEN=\K.*' /etc/danaco/instytucje-api.env)
curl -s -H "X-Danaco-Instytucje-Token: $TOK" http://127.0.0.1:8772/zdrowie | grep 429  # licznik 429 obecny
STOK=$(grep -oP '^DANACO_SZUKAJ_TOKEN=\K.*' /etc/danaco/instytucje-szukaj.env)
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8773/stan                    # 401 bez tokenu
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Danaco-Szukaj-Token: $STOK" http://127.0.0.1:8773/stan  # 200 z tokenem
curl -s http://127.0.0.1:8774/api/zdrowie                                              # podgląd żyje
```

## Uwaga o katalogu bazy podglądu

Serwer podglądu sam odnajduje kandydata stojącego w `przedsionek/<nr>/baza/instytucje.db`
(a gdy przedsionka nie ma — bazę z warstwy roboczej) i porównuje go z produkcją
(`produkcja/baza/instytucje.db`); położenia bierze z `kod/ustawienia.py`, więc jednostka
nie ustawia zmiennych ścieżek. Sprawdza to na bieżąco, więc nowe wydanie w przedsionku
widać bez restartu usługi. Jawne `DANACO_PODGLAD_DB=<ścieżka>` w jednostce wyłącza
odnajdywanie i wiąże podgląd ze wskazaną bazą — przydatne, dopóki przedsionek jest pusty.

## Uruchamianie usług jako modułów (pkt 66)

Po scaleniu kod jest pakietem: wzorce jednostek mają `WorkingDirectory` równy
katalogowi projektu i `ExecStart=/usr/bin/python3 -u -m kod.usluga.api_instytucje`
(`…api_szukaj`, `kod.podglad.serwer_podglad`). Jednostki czynne w `/etc` wskazują
jeszcze pliki `kod/usluga/api_*.py` — ich wymiana (krok z wdrożeniem jednostek)
musi iść razem z przejściem `main` na wynik scalenia, inaczej po restarcie usługa
nie znajdzie pakietu `kod`.
