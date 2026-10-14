#!/usr/bin/env bash
# Pakiet przełączenia produkcji na pierwsze wydanie w układzie wydań (pkt 104, 105).
#
# Uruchamia Operator jako root, po ręcznej weryfikacji i zatwierdzeniu wydania:
#   pakiet_przelaczenia.sh --wydanie <nr> --zatwierdzajacy <kto> --zatwierdzam [--z-token-8773] [--bez-bramy] [--proba]
#   pakiet_przelaczenia.sh --cofnij <katalog-kopii> [--proba]
#
# Zatwierdzenie (pkt 84, 96): zestaw zmian kandydata zapisany w źródle prawdy
# (rewizja w dane/ z opisem kto/kiedy/dlaczego), baza zbudowana ze źródła prawdy
# porównana z bazą kandydata — przy niezgodności dane/ wraca i nic się nie zmienia.
# Przełączenie (jedno polecenie): kopia stanu → zatrzymanie 8772/8773 → main na
# gałąź scalenia (fast-forward) → dawny katalog produkcja/ do archiwum
# stan-dawny-produkcja-<czas> → wydanie przenosi się z przedsionek/<nr> pod nazwę
# produkcja/ → baza API na produkcja/baza/instytucje.db → nowe jednostki systemd →
# start → kontrola zdrowia. Gdy kontrola zawiedzie, pakiet sam cofa wszystko do
# stanu z kopii: wydanie wraca do przedsionka, dawna produkcja na swoje miejsce.
#
# Układ katalogów (Operator, 21.09.2026): przedsionek/ to bazy w weryfikacji,
# produkcja/ to baza najnowsza, wydania/ to bazy już zastąpione na produkcji —
# trzy ostatnie, jako droga cofnięcia. Wydanie wędruje tylko w tę stronę i zawsze
# przeniesieniem katalogu, nigdy kopią.
# Cofnięcie (jedno polecenie): --cofnij <katalog-kopii> przywraca jednostki, plik
# środowiska, bramę, katalog produkcja/, main i dane/ sprzed przełączenia.
# Brama (domyślnie; --bez-bramy pomija): podgląd na żywo 8774, witryna
# test.danaco-lex.pl jako proxy z limitem żądań, Caddy z modułem limitu bez
# --environ, hasło podglądu bez zmian (przeniesione do /etc/danaco), zbłąkany
# Caddy z :8899 zatrzymany. Walidacja przed restartem; porażka bramy przywraca
# poprzednią bramę i nie cofa przełączenia usług.
# Kolejne przełączenia między wydaniami: python3 -m kod.aktualizacja.przelaczanie.
set -euo pipefail

KORZEN="${KORZEN:-/danaco-server/danaco-projects/danaco-lex-instytucje}"
ETC_SYSTEMD="${ETC_SYSTEMD:-/etc/systemd/system}"
ETC_DANACO="${ETC_DANACO:-/etc/danaco}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
WLASCICIEL="${WLASCICIEL:-admin}"
# Git i pliki w katalogu projektu zmienia właściciel, nie root (inaczej pliki
# robocze zmieniłyby właściciela). W piaskownicy testu: JAKO_WLASCICIEL=-
JAKO_WLASCICIEL="${JAKO_WLASCICIEL:-runuser -u $WLASCICIEL --}"
WYMAGAJ_ROOTA="${WYMAGAJ_ROOTA:-1}"
CZAS="${CZAS:-$(date +%Y%m%d-%H%M%S)}"
# Gałąź, na którą przełączenie przestawia main. Domyślnie `main` — od scalenia
# wszystkich prac (Operator: „ma być jedno repozytorium”) nie ma osobnej gałęzi
# i fast-forward jest wtedy pustą operacją. `--galaz <nazwa>` zostaje dla sytuacji,
# gdy prace znów idą obok main.
GALAZ="${GALAZ:-main}"
KONTROLA_ZDROWIA="${KONTROLA_ZDROWIA:-}"
# Usuwanie przez kosz serwera (danaco-rm przenosi do kosza zamiast kasować).
USUN="${USUN:-/danaco-server/danaco-services/trash-fs/app/bin/rm}"
[[ -x "$USUN" ]] || USUN="rm"
export PATH="/danaco-server/danaco-projects/danaco-console/environments/production/app/programs/dev-tools/app/bin:$PATH"

USLUGI=(danaco-instytucje-szukaj danaco-instytucje-api)
JEDNOSTKI_NOWE=(
  "kod/aktualizacja/systemd/danaco-instytucje-api.service:danaco-instytucje-api.service"
  "kod/aktualizacja/systemd/danaco-instytucje-szukaj.service.wzor:danaco-instytucje-szukaj.service"
  "kod/aktualizacja/systemd/danaco-instytucje-api.service.d/pamiec.conf:danaco-instytucje-api.service.d/pamiec.conf"
  "kod/aktualizacja/systemd/danaco-instytucje-szukaj.service.d/pamiec.conf:danaco-instytucje-szukaj.service.d/pamiec.conf"
)
POZOSTALOSCI=(danaco-instytucje-szukaj.service.przed-procesami)

PROBA=0
WYDANIE=""
ZATWIERDZAJACY=""
COFNIJ=""
Z_TOKENEM=0
ZATWIERDZAM=0
POWOD="${POWOD:-ręczne wydanie po weryfikacji przedsionka}"
ZAPIS_ZRODLA="${ZAPIS_ZRODLA:-}"
Z_BRAMA="${Z_BRAMA:-1}"
ETC_CADDY="${ETC_CADDY:-/etc/caddy}"
CADDY_LIMIT="${CADDY_LIMIT:-/danaco-server/danaco-services/caddy/app/caddy-limit}"
KONTROLA_BRAMY="${KONTROLA_BRAMY:-}"
SPRZATAJ_ZBLAKANY="${SPRZATAJ_ZBLAKANY:-1}"

pomoc() { sed -n '2,16p' "$0"; }

while (($#)); do
  case "$1" in
    --wydanie) WYDANIE="${2:?}"; shift 2 ;;
    --zatwierdzajacy) ZATWIERDZAJACY="${2:?}"; shift 2 ;;
    --cofnij) COFNIJ="${2:?}"; shift 2 ;;
    --galaz) GALAZ="${2:?}"; shift 2 ;;
    --z-token-8773) Z_TOKENEM=1; shift ;;
    --zatwierdzam) ZATWIERDZAM=1; shift ;;
    --powod) POWOD="${2:?}"; shift 2 ;;
    --bez-bramy) Z_BRAMA=0; shift ;;
    --proba) PROBA=1; shift ;;
    -h | --help) pomoc; exit 0 ;;
    *) echo "nieznany argument: $1" >&2; exit 2 ;;
  esac
done

blad() { echo "BŁĄD: $*" >&2; exit 1; }
krok() { printf '\n== %s\n' "$*"; }
wykonaj() {
  if ((PROBA)); then printf '  [proba] %s\n' "$*"; else printf '  + %s\n' "$*"; "$@"; fi
}
jako_wlasciciel() {
  if [[ "$JAKO_WLASCICIEL" == "-" ]]; then wykonaj "$@"; else
    # shellcheck disable=SC2086  # prefiks to kilka słów (runuser -u … --)
    wykonaj $JAKO_WLASCICIEL "$@"
  fi
}
# Zapis treści pliku bez zmiany właściciela i praw (nadpisanie w miejscu).
nadpisz_z() {
  local zrodlo="$1" cel="$2"
  if ((PROBA)); then printf '  [proba] nadpisz %s treścią %s\n' "$cel" "$zrodlo"; else cat -- "$zrodlo" >"$cel"; fi
}

if ((WYMAGAJ_ROOTA)) && ((!PROBA)) && [[ "$(id -u)" -ne 0 ]]; then
  blad "pakiet wymaga roota (tryb --proba działa bez roota)"
fi

kontrola_zdrowia() {
  if [[ -n "$KONTROLA_ZDROWIA" ]]; then "$KONTROLA_ZDROWIA"; return; fi
  local tok stok
  for _ in $(seq 1 20); do
    if "$SYSTEMCTL" is-active --quiet "${USLUGI[@]}"; then break; fi
    sleep 1
  done
  "$SYSTEMCTL" is-active --quiet "${USLUGI[@]}" || { echo "  usługi nieaktywne" >&2; return 1; }
  tok=$(grep -oP '^DANACO_INSTYTUCJE_TOKEN=\K.*' "$ETC_DANACO/instytucje-api.env" || true)
  stok=$(grep -oP '^DANACO_SZUKAJ_TOKEN=\K.*' "$ETC_DANACO/instytucje-szukaj.env" 2>/dev/null || true)
  for _ in $(seq 1 20); do
    if curl -fsS -m 5 -o /dev/null -H "X-Danaco-Instytucje-Token: $tok" http://127.0.0.1:8772/zdrowie &&
      curl -fsS -m 5 -o /dev/null ${stok:+-H "X-Danaco-Szukaj-Token: $stok"} http://127.0.0.1:8773/stan; then
      echo "  8772 /zdrowie i 8773 /stan odpowiadają"
      return 0
    fi
    sleep 2
  done
  echo "  usługi nie odpowiadają na /zdrowie albo /stan" >&2
  return 1
}


# --- Brama i podgląd na żywo (pkt 49, 58, 62, 64) ---------------------------
SITE_PODGLADU="test-danaco-lex.caddy"
DROPIN_BRAMY="danaco-caddy.service.d/limit.conf"

kontrola_bramy() {
  if [[ -n "$KONTROLA_BRAMY" ]]; then "$KONTROLA_BRAMY"; return; fi
  local kod_testu kod_lex
  "$SYSTEMCTL" is-active --quiet danaco-caddy || return 1
  kod_testu=$(curl -s -o /dev/null -w '%{http_code}' -m 10 --resolve test.danaco-lex.pl:443:127.0.0.1 https://test.danaco-lex.pl/ || true)
  kod_lex=$(curl -s -o /dev/null -w '%{http_code}' -m 10 --resolve danaco-lex.pl:443:127.0.0.1 https://danaco-lex.pl/ || true)
  echo "  test.danaco-lex.pl: $kod_testu, danaco-lex.pl: $kod_lex"
  [[ "$kod_testu" == 200 && "$kod_lex" =~ ^[23] ]]
}

przywroc_brame() {
  local kopia="$1"
  echo "  przywracam poprzednią bramę z $kopia/brama" >&2
  if [[ -f "$kopia/brama/$SITE_PODGLADU" ]]; then
    nadpisz_z "$kopia/brama/$SITE_PODGLADU" "$ETC_CADDY/witryny/$SITE_PODGLADU"
  fi
  if [[ -e "$ETC_SYSTEMD/$DROPIN_BRAMY" && ! -e "$kopia/brama/limit.conf" ]]; then
    wykonaj mv -f -- "$ETC_SYSTEMD/$DROPIN_BRAMY" "$kopia/brama/limit.conf.zdjety"
    wykonaj rmdir --ignore-fail-on-non-empty "$ETC_SYSTEMD/danaco-caddy.service.d"
  fi
  wykonaj "$SYSTEMCTL" daemon-reload
  wykonaj "$SYSTEMCTL" restart danaco-caddy || true
  if [[ -e "$ETC_SYSTEMD/danaco-instytucje-podglad.service" && ! -e "$kopia/brama/podglad.service.byl" ]]; then
    wykonaj "$SYSTEMCTL" stop danaco-instytucje-podglad || true
    wykonaj mv -f -- "$ETC_SYSTEMD/danaco-instytucje-podglad.service" "$kopia/brama/podglad.service.zdjety"
    wykonaj "$SYSTEMCTL" daemon-reload
  fi
}

wdroz_brame() {
  local site="$ETC_CADDY/witryny/$SITE_PODGLADU" env_podgladu="$ETC_DANACO/podglad-instytucje.env"
  krok "Brama: poświadczenia podglądu (hasło bez zmian) → $env_podgladu"
  wykonaj install -d -m 700 "$KOPIA/brama"
  [[ -f "$site" ]] || { echo "  brak $site — brama pominięta" >&2; return 1; }
  wykonaj install -m 600 "$site" "$KOPIA/brama/$SITE_PODGLADU"
  if [[ -e "$ETC_SYSTEMD/danaco-instytucje-podglad.service" ]]; then
    wykonaj touch "$KOPIA/brama/podglad.service.byl"
  fi
  if [[ ! -e "$env_podgladu" ]]; then
    if ((PROBA)); then
      printf '  [proba] hasło i żeton z %s → %s (600)\n' "$site" "$env_podgladu"
    else
      (
        umask 077
        python3 - "$site" >"$env_podgladu" <<'EOF'
import re, secrets, sys
tresc = open(sys.argv[1], encoding="utf-8").read()
haslo = re.search(r"query haslo=(\S+)", tresc)
zeton = re.search(r'Set-Cookie "podglad=([^;"\s]+)', tresc)
if not haslo or "{$" in haslo.group(1):
    sys.exit("nie znaleziono jawnego hasła podglądu w pliku witryny")
z = zeton.group(1) if zeton and "{$" not in zeton.group(1) else secrets.token_hex(16)
print("PODGLAD_HASLO=" + haslo.group(1))
print("PODGLAD_ZETON=" + z)
print("DANACO_PREVIEW_TOKEN=" + z)
EOF
      ) || { rm -f -- "$env_podgladu"; echo "  nie da się przenieść hasła — brama pominięta" >&2; return 1; }
      wykonaj touch "$KOPIA/brama/podglad.env.zalozony"
    fi
  fi

  krok "Podgląd na żywo 127.0.0.1:8774"
  if ((PROBA)); then
    printf '  [proba] git show %s:kod/aktualizacja/systemd/danaco-instytucje-podglad.service.wzor > %s\n' "$GALAZ" "$ETC_SYSTEMD/danaco-instytucje-podglad.service"
  else
    git -C "$KORZEN" show "$GALAZ:kod/aktualizacja/systemd/danaco-instytucje-podglad.service.wzor" >"$KOPIA/nowe/danaco-instytucje-podglad.service"
    install -m 644 "$KOPIA/nowe/danaco-instytucje-podglad.service" "$ETC_SYSTEMD/danaco-instytucje-podglad.service"
  fi
  wykonaj "$SYSTEMCTL" daemon-reload
  wykonaj "$SYSTEMCTL" enable --now danaco-instytucje-podglad

  krok "Witryna test.danaco-lex.pl (proxy do 8774, limit żądań) i Caddy z modułem limitu"
  if ((PROBA)); then
    printf '  [proba] %s → %s; %s → %s; validate; restart danaco-caddy\n' \
      "kod/usluga/brama/$SITE_PODGLADU" "$site" "$DROPIN_BRAMY" "$ETC_SYSTEMD/$DROPIN_BRAMY"
    return 0
  fi
  git -C "$KORZEN" show "$GALAZ:kod/usluga/brama/$SITE_PODGLADU" >"$KOPIA/nowe/$SITE_PODGLADU"
  git -C "$KORZEN" show "$GALAZ:kod/aktualizacja/systemd/$DROPIN_BRAMY" >"$KOPIA/nowe/limit.conf"
  nadpisz_z "$KOPIA/nowe/$SITE_PODGLADU" "$site"
  install -D -m 644 "$KOPIA/nowe/limit.conf" "$ETC_SYSTEMD/$DROPIN_BRAMY"
  # shellcheck disable=SC1090  # plik poświadczeń podglądu, ścieżka z konfiguracji
  if ! (set -a; . "$env_podgladu"; set +a; "$CADDY_LIMIT" validate --config "$ETC_CADDY/Caddyfile" >/dev/null 2>&1); then
    echo "  walidacja konfiguracji bramy nie przeszła" >&2
    przywroc_brame "$KOPIA"
    return 1
  fi
  wykonaj "$SYSTEMCTL" daemon-reload
  wykonaj "$SYSTEMCTL" restart danaco-caddy
  if ! kontrola_bramy; then
    echo "  brama po restarcie nie odpowiada poprawnie" >&2
    przywroc_brame "$KOPIA"
    return 1
  fi

  krok "Zbłąkany Caddy spoza systemd na :8899 (pkt 64)"
  local pid=""
  ((SPRZATAJ_ZBLAKANY)) && pid=$(ss -ltnHp 'sport = :8899' 2>/dev/null | grep -oP 'pid=\K[0-9]+' | head -1 || true)
  if [[ -n "$pid" ]] && tr '\0' ' ' <"/proc/$pid/cmdline" 2>/dev/null | grep -q 'proba.caddyfile'; then
    wykonaj kill "$pid"
  else
    echo "  brak (albo nie jest to zbłąkany Caddy próby — nie ruszam)"
  fi
  if journalctl -u danaco-caddy -n 50 --no-pager 2>/dev/null | grep -q 'PODGLAD_'; then
    echo "  UWAGA: w dzienniku bramy widać nazwy zmiennych podglądu — sprawdź" >&2
  fi
  return 0
}

# --- Cofnięcie ------------------------------------------------------------
cofnij() {
  local kopia="$1"
  [[ -f "$kopia/stan.env" ]] || blad "brak $kopia/stan.env — to nie jest katalog kopii pakietu"
  # shellcheck disable=SC1091
  . "$kopia/stan.env"
  krok "Cofnięcie przełączenia z $CZAS_PRZELACZENIA (main → $MAIN_PRZED)"
  wykonaj "$SYSTEMCTL" stop "${USLUGI[@]}" || true

  krok "Jednostki systemd — stan sprzed przełączenia"
  local wpis cel
  for wpis in "${JEDNOSTKI_NOWE[@]}"; do
    cel="$ETC_SYSTEMD/${wpis#*:}"
    if [[ -e "$kopia/systemd/${wpis#*:}" ]]; then
      wykonaj install -D -m 644 "$kopia/systemd/${wpis#*:}" "$cel"
    elif [[ -e "$cel" ]]; then
      wykonaj install -d -m 700 "$(dirname "$kopia/systemd-zdjete/${wpis#*:}")"
      wykonaj mv -f -- "$cel" "$kopia/systemd-zdjete/${wpis#*:}"
      if [[ "$(dirname "$cel")" != "$ETC_SYSTEMD" ]]; then
        wykonaj rmdir --ignore-fail-on-non-empty "$(dirname "$cel")"
      fi
    fi
  done
  for wpis in "${POZOSTALOSCI[@]}"; do
    if [[ -e "$kopia/systemd/$wpis" ]]; then wykonaj install -m 644 "$kopia/systemd/$wpis" "$ETC_SYSTEMD/$wpis"; fi
  done
  wykonaj "$SYSTEMCTL" daemon-reload

  krok "Plik środowiska API"
  if [[ -f "$kopia/etc/instytucje-api.env" ]]; then nadpisz_z "$kopia/etc/instytucje-api.env" "$ETC_DANACO/instytucje-api.env"; fi
  if [[ "$SZUKAJ_ENV_BYL" == "0" && -e "$ETC_DANACO/instytucje-szukaj.env" ]]; then
    wykonaj mv -f -- "$ETC_DANACO/instytucje-szukaj.env" "$kopia/etc/instytucje-szukaj.env.zalozony"
  fi

  if [[ -d "$kopia/brama" ]]; then
    krok "Brama — stan sprzed przełączenia"
    przywroc_brame "$kopia"
    if [[ -e "$kopia/brama/podglad.env.zalozony" && -e "$ETC_DANACO/podglad-instytucje.env" ]]; then
      wykonaj mv -f -- "$ETC_DANACO/podglad-instytucje.env" "$kopia/brama/podglad-instytucje.env.zdjety"
    fi
  fi

  krok "Katalog produkcja/ i gałąź main"
  # Wydanie wraca tam, skąd przyszło — do przedsionka; nie do wydań, bo skoro
  # cofamy, to znaczy, że nigdy nie zostało zastąpione, tylko odwołane.
  if [[ -f "$KORZEN/produkcja/MANIFEST.json" ]]; then
    jako_wlasciciel mkdir -p -- "$KORZEN/przedsionek"
    jako_wlasciciel mv -- "$KORZEN/produkcja" "$KORZEN/przedsionek/$WYDANIE"
  elif [[ -L "$KORZEN/produkcja" ]]; then
    jako_wlasciciel "$USUN" -f -- "$KORZEN/produkcja"
  fi
  if [[ -d "$KORZEN/stan-dawny-produkcja-$CZAS_PRZELACZENIA" ]]; then
    jako_wlasciciel mv -- "$KORZEN/stan-dawny-produkcja-$CZAS_PRZELACZENIA" "$KORZEN/produkcja"
  fi
  jako_wlasciciel git -C "$KORZEN" checkout -q main
  jako_wlasciciel git -C "$KORZEN" reset -q --hard "$MAIN_PRZED"

  krok "Źródło prawdy dane/ → $DANE_PRZED; manifest wydania $WYDANIE"
  if [[ -n "${DANE_PRZED:-}" && -d "$KORZEN/dane/.git" ]]; then
    jako_wlasciciel git -C "$KORZEN/dane" reset -q --hard "$DANE_PRZED"
  fi
  if [[ -f "$kopia/MANIFEST.json" ]]; then
    nadpisz_z "$kopia/MANIFEST.json" "$KORZEN/przedsionek/$WYDANIE/MANIFEST.json"
  fi

  krok "Start usług"
  wykonaj "$SYSTEMCTL" start "${USLUGI[@]}"
  if ((!PROBA)); then kontrola_zdrowia || blad "po cofnięciu usługi nie odpowiadają — sprawdź journalctl"; fi
  echo
  echo "Cofnięte do stanu sprzed $CZAS_PRZELACZENIA. Kopia zostaje w $kopia."
}

if [[ -n "$COFNIJ" ]]; then
  cofnij "$COFNIJ"
  exit 0
fi

# --- Przełączenie ----------------------------------------------------------
[[ -n "$WYDANIE" && -n "$ZATWIERDZAJACY" ]] || { pomoc; blad "podaj --wydanie i --zatwierdzajacy"; }
# Kandydat czeka w przedsionku — jedynym miejscu, gdzie składa bieg aktualizacji.
W="$KORZEN/przedsionek/$WYDANIE"

krok "Warunki wstępne"
[[ -f "$KORZEN/produkcja/MANIFEST.json" ]] && blad "produkcja jest już katalogiem wydania — kolejne przełączenia: python3 -m kod.aktualizacja.przelaczanie"
[[ -L "$KORZEN/produkcja" ]] && blad "produkcja jest dowiązaniem z poprzedniego układu — zdejmij je przed przełączeniem"
[[ -d "$W" ]] || blad "nie ma kandydata $WYDANIE w przedsionku ($W)"
for p in MANIFEST.json baza/instytucje.db kod/usluga/api_instytucje.py kod/usluga/api_szukaj.py; do
  [[ -e "$W/$p" ]] || blad "wydanie $WYDANIE nie ma $p"
done
python3 - "$W/MANIFEST.json" "$ZATWIERDZAM" <<'EOF' || blad "wydanie niezatwierdzone — po weryfikacji przedsionka dodaj --zatwierdzam (pkt 84)"
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
w = m.get("werdykt")
zatwierdzam = sys.argv[2] == "1"
ok = w == "zielony" or (w in ("pomaranczowy", "zatwierdzony") and (m.get("zatwierdzone") is True or zatwierdzam))
print(f"  werdykt: {w}, zatwierdzone: {bool(m.get('zatwierdzone'))}, rewizja kodu: {m.get('rewizja_kodu')}, "
      f"rewizja źródła prawdy: {m.get('rewizja_zrodla_prawdy')}")
sys.exit(0 if ok else 1)
EOF
[[ -f "$W/dziennik/zestaw-zmian.jsonl" ]] || blad "wydanie $WYDANIE nie ma dziennik/zestaw-zmian.jsonl"
[[ -d "$KORZEN/dane/.git" ]] || blad "brak repozytorium danych $KORZEN/dane"
[[ -z "$(git -C "$KORZEN/dane" status --porcelain --untracked-files=no)" ]] || blad "repozytorium danych ma niezatwierdzone zmiany"
DANE_PRZED=$(git -C "$KORZEN/dane" rev-parse HEAD)
REW_KANDYDATA=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("rewizja_zrodla_prawdy") or "")' "$W/MANIFEST.json")
# Porównujemy drzewo zrodlo-prawdy/, nie całą rewizję — zmiany poza źródłem prawdy
# (np. zdjęcie surowych pobrań) nie unieważniają kandydata.
DRZEWO_TERAZ=$(git -C "$KORZEN/dane" rev-parse "HEAD:zrodlo-prawdy" 2>/dev/null || true)
DRZEWO_KANDYDATA=$(git -C "$KORZEN/dane" rev-parse "${REW_KANDYDATA:-brak}:zrodlo-prawdy" 2>/dev/null || true)
[[ -n "$DRZEWO_TERAZ" && "$DRZEWO_TERAZ" == "$DRZEWO_KANDYDATA" ]] ||
  blad "kandydat zbudowany na rewizji źródła prawdy ${REW_KANDYDATA:-?}, a źródło prawdy w dane/ ($DANE_PRZED) jest inne — zbuduj kandydata ponownie"
[[ -d "$KORZEN/produkcja" ]] || blad "brak katalogu $KORZEN/produkcja"
[[ "$(git -C "$KORZEN" rev-parse --abbrev-ref HEAD)" == "main" ]] || blad "w $KORZEN nie jest wybrana gałąź main"
[[ -z "$(git -C "$KORZEN" status --porcelain --untracked-files=no)" ]] || blad "drzewo robocze main ma niezatwierdzone zmiany"
git -C "$KORZEN" merge-base --is-ancestor main "$GALAZ" || blad "main nie jest przodkiem $GALAZ — fast-forward niemożliwy"
MAIN_PRZED=$(git -C "$KORZEN" rev-parse main)
echo "  main: $MAIN_PRZED → $(git -C "$KORZEN" rev-parse --short "$GALAZ") ($GALAZ)"

# Kopia do cofnięcia idzie do dzienników, nie do katalogu roboczego orkiestracji:
# `dzienniki/` leży poza katalogiem produkcji i nie znika przy podmianie ani sprzątaniu.
KOPIA="$KORZEN/dzienniki/przelaczenia/$CZAS"
krok "Kopia stanu do cofnięcia: $KOPIA"
wykonaj install -d -m 700 "$KOPIA" "$KOPIA/systemd" "$KOPIA/etc" "$KOPIA/nowe"
SZUKAJ_ENV_BYL=0
[[ -e "$ETC_DANACO/instytucje-szukaj.env" ]] && SZUKAJ_ENV_BYL=1
if ((!PROBA)); then
  printf 'CZAS_PRZELACZENIA=%q\nMAIN_PRZED=%q\nWYDANIE=%q\nGALAZ=%q\nZATWIERDZAJACY=%q\nSZUKAJ_ENV_BYL=%q\nDANE_PRZED=%q\n' \
    "$CZAS" "$MAIN_PRZED" "$WYDANIE" "$GALAZ" "$ZATWIERDZAJACY" "$SZUKAJ_ENV_BYL" "$DANE_PRZED" >"$KOPIA/stan.env"
  install -m 600 "$W/MANIFEST.json" "$KOPIA/MANIFEST.json"
fi
for wpis in "${JEDNOSTKI_NOWE[@]}" "${POZOSTALOSCI[@]/#/:}"; do
  plik="${wpis#*:}"
  if [[ -e "$ETC_SYSTEMD/$plik" ]]; then wykonaj install -D -m 644 "$ETC_SYSTEMD/$plik" "$KOPIA/systemd/$plik"; fi
done
wykonaj install -m 600 "$ETC_DANACO/instytucje-api.env" "$KOPIA/etc/instytucje-api.env"
for wpis in "${JEDNOSTKI_NOWE[@]}"; do
  if ((PROBA)); then
    printf '  [proba] git show %s:%s > nowe/%s\n' "$GALAZ" "${wpis%%:*}" "${wpis#*:}"
  else
    install -d -m 700 "$(dirname "$KOPIA/nowe/${wpis#*:}")"
    git -C "$KORZEN" show "$GALAZ:${wpis%%:*}" >"$KOPIA/nowe/${wpis#*:}"
  fi
done

zatwierdz() {
  krok "Zatwierdzenie: zestaw kandydata → źródło prawdy dane/ (pkt 84, 96)"
  if ((PROBA)); then
    printf '  [proba] zastosuj_zestaw(%s) w %s jako %s; zbuduj bazę ze źródła prawdy i porównaj z %s\n' \
      "$W/dziennik/zestaw-zmian.jsonl" "$KORZEN/dane" "$ZATWIERDZAJACY" "$W/baza/instytucje.db"
    return 0
  fi
  if [[ -n "$ZAPIS_ZRODLA" ]]; then
    jako_wlasciciel "$ZAPIS_ZRODLA" "$W" "$ZATWIERDZAJACY" "$KOPIA" || return 1
  else
    # Kod gałęzi scalenia (moduł kod/zrodlo) — ten sam, którym zbudowano kandydata.
    # Katalog roboczy właściciela — osobno od kopii /etc (ta zostaje tylko dla roota).
    local robocze="$KOPIA/zatwierdzenie"
    install -d -m 700 -o "$WLASCICIEL" "$robocze" "$robocze/kod-galezi"
    git -C "$KORZEN" archive "$GALAZ" kod | tar -x -C "$robocze/kod-galezi"
    chown -R "$WLASCICIEL" "$robocze"
    jako_wlasciciel env -C "$robocze/kod-galezi" DANACO_INSTYTUCJE_DANE="$KORZEN/dane" \
      python3 - "$KORZEN/dane/zrodlo-prawdy" "$W" "$ZATWIERDZAJACY" "$POWOD" "$robocze/baza-ze-zrodla.db" <<'EOF' || return 1
import hashlib, sqlite3, sys
from kod.zrodlo.zestaw import zastosuj_zestaw
from kod.zrodlo.buduj import zbuduj_baze
zp, w, kto, powod, cel = sys.argv[1:6]
rewizja, raport = zastosuj_zestaw(zp, w + "/dziennik/zestaw-zmian.jsonl", kto, powod, w_git=True)
print(f"  zestaw zapisany: {raport['naniesione']} zmian, odrzucone regułami {len(raport['odrzucone'])}, rewizja {rewizja}")
zbuduj_baze(zp, cel)
POMIJANE = {"metryka", "biegi_aktualizacji"}  # czas budowy i dziennik biegów różnią się zawsze
def odciski(sciezka):
    c = sqlite3.connect(f"file:{sciezka}?mode=ro", uri=True)
    wirt = {r[0] for r in c.execute("select name from sqlite_master where type='table' and sql like 'CREATE VIRTUAL TABLE%'")}
    wynik = {}
    for (t,) in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
        if t in POMIJANE or t in wirt or any(t.startswith(v + "_") for v in wirt):
            continue
        h = hashlib.sha256()
        for r in sorted(repr(x) for x in c.execute(f'select * from "{t}"')):
            h.update(r.encode())
        wynik[t] = h.hexdigest()
    return wynik
a, b = odciski(cel), odciski(w + "/baza/instytucje.db")
rozne = sorted(t for t in set(a) | set(b) if a.get(t) != b.get(t))
if rozne:
    sys.exit(f"  baza ze źródła prawdy różni się od kandydata w tabelach: {', '.join(rozne)}")
print(f"  baza ze źródła prawdy = baza kandydata ({len(a)} tabel treści)")
EOF
  fi
  DANE_PO=$(git -C "$KORZEN/dane" rev-parse HEAD)
  jako_wlasciciel python3 - "$W/MANIFEST.json" "$ZATWIERDZAJACY" "$POWOD" "$DANE_PO" "$CZAS" <<'EOF'
import json, os, stat, sys
p, kto, powod, rew, czas = sys.argv[1:6]
m = json.load(open(p, encoding="utf-8"))
m.update({"zatwierdzone": True, "zatwierdzajacy": kto, "powod": powod, "zatwierdzono": czas,
          "zrodlo_zastosowane": {"rewizja": rew, "o": czas}})
tryb = os.stat(p).st_mode
os.chmod(p, tryb | stat.S_IWUSR)
open(p, "w", encoding="utf-8").write(json.dumps(m, ensure_ascii=False, indent=1) + "\n")
os.chmod(p, tryb)
EOF
  echo "  źródło prawdy: $DANE_PRZED → $DANE_PO; wydanie $WYDANIE zatwierdzone przez $ZATWIERDZAJACY"
}

przelacz() {
  krok "Zatrzymanie usług 8773 i 8772"
  wykonaj "$SYSTEMCTL" stop "${USLUGI[@]}"

  krok "Kod: main → $GALAZ (fast-forward)"
  # Pliki ukryte przed gitem (skip-worktree, zakładane w trakcie
  # orkiestracji) — ich aktualna treść jest na gałęzi; bez tego fast-forward odmówi.
  local ukryty
  while read -r ukryty; do
    [[ -n "$ukryty" ]] || continue
    jako_wlasciciel git -C "$KORZEN" update-index --no-skip-worktree -- "$ukryty"
    jako_wlasciciel git -C "$KORZEN" checkout -q -- "$ukryty"
  done < <(git -C "$KORZEN" ls-files -v | sed -n 's/^S //p')
  jako_wlasciciel git -C "$KORZEN" merge -q --ff-only "$GALAZ"

  krok "Pozostałości dawnego katalogu robocza/ (śledzone pliki zdjął fast-forward)"
  if [[ -d "$KORZEN/robocza" ]]; then
    jako_wlasciciel "$USUN" -rf -- "$KORZEN/robocza"
  fi

  krok "Układ: produkcja/ → stan-dawny-produkcja-$CZAS, przedsionek/$WYDANIE → produkcja/"
  jako_wlasciciel mv -- "$KORZEN/produkcja" "$KORZEN/stan-dawny-produkcja-$CZAS"
  # Przeniesienie, nie dowiązanie i nie kopia: wydanie opuszcza przedsionek i staje
  # się produkcją. Katalog wydań zostaje nietknięty — trafi tam dopiero to, co
  # zejdzie z produkcji przy następnej podmianie.
  jako_wlasciciel mv -- "$W" "$KORZEN/produkcja"

  krok "Środowisko: baza API z katalogu produkcji; plik środowiska 8773"
  if ((PROBA)); then
    printf '  [proba] DANACO_INSTYTUCJE_DB=%s w %s\n' "$KORZEN/produkcja/baza/instytucje.db" "$ETC_DANACO/instytucje-api.env"
  else
    python3 - "$KOPIA/etc/instytucje-api.env" "$KOPIA/etc/instytucje-api.env.nowy" "$KORZEN/produkcja/baza/instytucje.db" <<'EOF'
import sys
zrodlo, cel, baza = sys.argv[1:4]
wiersze = open(zrodlo, encoding="utf-8").read().splitlines()
wiersze = [w for w in wiersze if not w.startswith("DANACO_INSTYTUCJE_DB=")]
wiersze.append("DANACO_INSTYTUCJE_DB=" + baza)
open(cel, "w", encoding="utf-8").write("\n".join(wiersze) + "\n")
EOF
    nadpisz_z "$KOPIA/etc/instytucje-api.env.nowy" "$ETC_DANACO/instytucje-api.env"
    rm -f -- "$KOPIA/etc/instytucje-api.env.nowy"
  fi
  if ((!SZUKAJ_ENV_BYL)); then
    if ((PROBA)); then
      printf '  [proba] załóż %s (640)%s\n' "$ETC_DANACO/instytucje-szukaj.env" "$( ((Z_TOKENEM)) && echo ' z nowym tokenem 8773')"
    else
      (
        umask 077
        {
          echo "# Wyszukiwarka 8773 (pkt 57). Token włącza uwierzytelnienie także na 127.0.0.1 —"
          echo "# ustawiać razem z klientami (nagłówek X-Danaco-Szukaj-Token)."
          if ((Z_TOKENEM)); then
            printf 'DANACO_SZUKAJ_TOKEN=%s\n' "$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
          fi
        } >"$ETC_DANACO/instytucje-szukaj.env"
      )
      chmod 640 "$ETC_DANACO/instytucje-szukaj.env"
    fi
  fi

  krok "Jednostki systemd z gałęzi $GALAZ"
  for wpis in "${JEDNOSTKI_NOWE[@]}"; do
    wykonaj install -D -m 644 "$KOPIA/nowe/${wpis#*:}" "$ETC_SYSTEMD/${wpis#*:}"
  done
  for plik in "${POZOSTALOSCI[@]}"; do
    if [[ -e "$ETC_SYSTEMD/$plik" ]]; then
      wykonaj install -d -m 700 "$KOPIA/systemd-zdjete"
      wykonaj mv -f -- "$ETC_SYSTEMD/$plik" "$KOPIA/systemd-zdjete/$plik"
    fi
  done
  wykonaj "$SYSTEMCTL" daemon-reload

  krok "Start usług z wydania $WYDANIE"
  wykonaj "$SYSTEMCTL" start "${USLUGI[@]}"
}

if ((PROBA)); then
  zatwierdz
  przelacz
  if ((Z_BRAMA)); then wdroz_brame || true; fi
  echo
  echo "Próba — nic nie zmieniono. Cofnięcie po przełączeniu: bash $KORZEN/kod/aktualizacja/systemd/pakiet_przelaczenia.sh --cofnij $KOPIA"
  exit 0
fi

if ! zatwierdz; then
  echo "Zatwierdzenie nie przeszło — dane/ wraca do $DANE_PRZED, produkcja nietknięta" >&2
  jako_wlasciciel git -C "$KORZEN/dane" reset -q --hard "$DANE_PRZED"
  nadpisz_z "$KOPIA/MANIFEST.json" "$W/MANIFEST.json"
  exit 1
fi

# Błąd w trakcie albo nieudana kontrola zdrowia → cofnięcie z kopii.
trap 'echo; echo "Przełączenie przerwane — cofam z kopii $KOPIA" >&2; trap - ERR; cofnij "$KOPIA"; exit 1' ERR
przelacz
krok "Kontrola zdrowia"
if ! kontrola_zdrowia; then
  trap - ERR
  echo "Kontrola zdrowia nie przeszła — cofam z kopii $KOPIA" >&2
  cofnij "$KOPIA"
  exit 1
fi
trap - ERR
# Wydanie nie leży już w przedsionku: przełączenie przeniosło jego katalog pod
# nazwę `produkcja`, więc werdykt nadajemy na nowym miejscu.
jako_wlasciciel python3 - "$KORZEN/produkcja/MANIFEST.json" <<'EOF'
import json, os, stat, sys
p = sys.argv[1]
m = json.load(open(p, encoding="utf-8"))
m["werdykt"] = "zielony"
tryb = os.stat(p).st_mode
os.chmod(p, tryb | stat.S_IWUSR)
open(p, "w", encoding="utf-8").write(json.dumps(m, ensure_ascii=False, indent=1) + "\n")
os.chmod(p, tryb)
EOF
BRAMA="pominięta (--bez-bramy)"
if ((Z_BRAMA)); then
  if wdroz_brame; then BRAMA="wdrożona"; else BRAMA="NIEWDROŻONA — poprzednia brama przywrócona"; fi
fi
printf '{"czas": "%s", "wydanie": "%s", "zatwierdzajacy": "%s", "main_przed": "%s", "main_po": "%s", "kopia": "%s"}\n' \
  "$CZAS" "$WYDANIE" "$ZATWIERDZAJACY" "$MAIN_PRZED" "$(git -C "$KORZEN" rev-parse HEAD)" "$KOPIA" >>"$KOPIA/przelaczenie.jsonl"
echo
echo "Produkcja przełączona na wydanie $WYDANIE (zatwierdził: $ZATWIERDZAJACY). Brama: $BRAMA."
echo "Cofnięcie jednym poleceniem: bash $KORZEN/kod/aktualizacja/systemd/pakiet_przelaczenia.sh --cofnij $KOPIA"
