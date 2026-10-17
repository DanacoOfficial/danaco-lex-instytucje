#!/usr/bin/env bash
# Jedno polecenie roota dla Operatora (pkt 111 planu naprawczego).
# Uruchamia Operator, raz, jako prawdziwy root. Idempotentny.
#   przygotuj_serwer.sh --proba            wypisuje kroki, niczego nie zmienia
#   przygotuj_serwer.sh                    wykonuje kroki 1-3
#   przygotuj_serwer.sh --z-pakietem       dodatkowo krok 4: pakiet przełączenia (pkt 105)
set -euo pipefail

PROBA=0
Z_PAKIETEM=0
for arg in "$@"; do
  case "$arg" in
    --proba) PROBA=1 ;;
    --z-pakietem) Z_PAKIETEM=1 ;;
    -h | --help)
      sed -n '2,7p' "$0"
      exit 0
      ;;
    *)
      echo "nieznany argument: $arg" >&2
      exit 2
      ;;
  esac
done

KORZEN="${KORZEN:-/danaco-server/danaco-projects/danaco-lex-instytucje}"
# Po przeprowadzce katalogów (10.2026) kont danaco-root i grupy danaco-users już nie ma:
# właścicielem projektu jest admin, grupą danaco-projekty.
WLASCICIEL="${WLASCICIEL:-admin}"
GRUPA="${GRUPA:-danaco-projekty}"
# Dawne katalogi uv pod /danaco/programy nie istnieją: programy narzędziowe stoją
# wyłącznie na danaco-nexus, a bramka liczy testy tam (kod/aktualizacja/testy_zdalne.sh).
# Zmienna zostaje dla ewentualnego środowiska lokalnego (KATALOGI_BRAMKI="a b").
read -r -a KATALOGI_BRAMKI <<<"${KATALOGI_BRAMKI:-}"
KLUCZ_TYMCZASOWY="${KLUCZ_TYMCZASOWY:-/etc/danaco/secrets/api/google-maps.env}"
KLUCZ_DOCELOWY="${KLUCZ_DOCELOWY:-/etc/danaco/mapy-google.env}"
# Grupa pliku klucza: usługa 8773 działa jako admin; podgląd 8774 dostaje klucz przez
# EnvironmentFile (czyta systemd). Katalogu /etc/danaco nie zmieniamy.
GRUPA_KLUCZA="${GRUPA_KLUCZA:-admin}"
# git-filter-repo to program narzędziowy — na danaco-server się ich nie instaluje
# (są na danaco-nexus). Krok 3 działa tylko przy jawnie podanym GFR_KATALOG.
GFR_KATALOG="${GFR_KATALOG:-}"
GFR_PLIK="$GFR_KATALOG/git-filter-repo"
GFR_ADRES=https://raw.githubusercontent.com/newren/git-filter-repo/v2.47.0/git-filter-repo
GFR_SHA256=67447413e273fc76809289111748870b6f6072f08b17efe94863a92d810b7d94
# Kopia lokalna wskazywana zmienną; bez niej skrypt pobiera plik z adresu wyżej
# i sprawdza sumę. Domyślna kopia leżała w katalogu roboczym orkiestracji, który
# nie jest trwały — po jego sprzątnięciu instalacja padała na brak pliku.
GFR_ZRODLO="${GFR_ZRODLO:-}"
PAKIET="${PAKIET_PRZELACZENIA:-$KORZEN/kod/aktualizacja/systemd/pakiet_przelaczenia.sh}"

PODSUMOWANIE=()

wykonaj() {
  if ((PROBA)); then
    printf '  [proba] %s\n' "$*"
  else
    printf '  + %s\n' "$*"
    "$@"
  fi
}

odnotuj() {
  PODSUMOWANIE+=("$1")
}

if ((!PROBA)) && [[ "$(id -u)" -ne 0 ]]; then
  echo "Skrypt wymaga prawdziwego roota (nie sudo z konta agenta). Tryb --proba działa bez roota." >&2
  exit 1
fi

echo "Krok 1: katalogi środowiska testowego bramki ($WLASCICIEL:$GRUPA, 2775)"
((${#KATALOGI_BRAMKI[@]})) || echo "  pominięty — testy bramki liczą się na danaco-nexus (testy_zdalne.sh)"
for k in "${KATALOGI_BRAMKI[@]}"; do
  wykonaj install -d -o "$WLASCICIEL" -g "$GRUPA" -m 2775 "$k"
done
odnotuj "katalogi bramki: ${KATALOGI_BRAMKI[*]:-pominięte (danaco-nexus)}"

echo "Krok 2: klucz Map Google -> $KLUCZ_DOCELOWY (root:$GRUPA_KLUCZA, 640)"
if [[ -f "$KLUCZ_TYMCZASOWY" ]]; then
  if ((!PROBA)) && ! grep -q '^GOOGLE_MAPS_EMBED_KEY=.\+' "$KLUCZ_TYMCZASOWY"; then
    echo "  $KLUCZ_TYMCZASOWY nie zawiera GOOGLE_MAPS_EMBED_KEY — przerwane" >&2
    exit 1
  fi
  if [[ ! -d "$(dirname "$KLUCZ_DOCELOWY")" ]]; then
    if ((PROBA)); then
      printf '  [proba] katalog %s musi istnieć (skrypt go nie zakłada ani nie zmienia)\n' "$(dirname "$KLUCZ_DOCELOWY")"
    else
      echo "  brak katalogu $(dirname "$KLUCZ_DOCELOWY") — przerwane (katalogu nie zakładamy ani nie zmieniamy)" >&2
      exit 1
    fi
  fi
  wykonaj install -o root -g "$GRUPA_KLUCZA" -m 640 "$KLUCZ_TYMCZASOWY" "$KLUCZ_DOCELOWY"
  if ((PROBA)); then
    printf '  [proba] cmp %s %s\n' "$KLUCZ_TYMCZASOWY" "$KLUCZ_DOCELOWY"
  else
    cmp -s "$KLUCZ_TYMCZASOWY" "$KLUCZ_DOCELOWY"
    echo "  zgodność z plikiem źródłowym sprawdzona (plik źródłowy, 600, zostaje)"
  fi
  odnotuj "klucz map: $KLUCZ_DOCELOWY"
elif [[ -f "$KLUCZ_DOCELOWY" ]]; then
  wykonaj chown root:"$GRUPA_KLUCZA" "$KLUCZ_DOCELOWY"
  wykonaj chmod 640 "$KLUCZ_DOCELOWY"
  odnotuj "klucz map: już na miejscu, uprawnienia wyrównane"
else
  echo "  brak pliku tymczasowego i docelowego — krok pominięty (przycisk mapy się nie pokaże)"
  odnotuj "klucz map: POMINIĘTY — brak pliku"
fi

echo "Krok 3: git-filter-repo v2.47.0 -> ${GFR_KATALOG:+$GFR_PLIK} (PODZIAL-KOD-DANE.md)"
if [[ -z "$GFR_KATALOG" ]]; then
  echo "  pominięty — program narzędziowy jest na danaco-nexus (ssh danaco-nexus git-filter-repo …)"
  odnotuj "git-filter-repo: pominięty (danaco-nexus)"
elif [[ -f "$GFR_PLIK" ]] && [[ "$(sha256sum "$GFR_PLIK" | cut -d' ' -f1)" == "$GFR_SHA256" ]]; then
  echo "  już zainstalowany, suma zgodna"
  odnotuj "git-filter-repo: już był"
else
  wykonaj install -d -o "$WLASCICIEL" -g "$GRUPA" -m 2775 "$GFR_KATALOG"
  if [[ -f "$GFR_ZRODLO" ]] && [[ "$(sha256sum "$GFR_ZRODLO" | cut -d' ' -f1)" == "$GFR_SHA256" ]]; then
    wykonaj install -o "$WLASCICIEL" -g "$GRUPA" -m 664 "$GFR_ZRODLO" "$GFR_PLIK.nowy"
  else
    wykonaj curl -fsSL -o "$GFR_PLIK.nowy" "$GFR_ADRES"
  fi
  if ((PROBA)); then
    printf '  [proba] sprawdzenie sha256 = %s, potem mv na %s\n' "$GFR_SHA256" "$GFR_PLIK"
  else
    if [[ "$(sha256sum "$GFR_PLIK.nowy" | cut -d' ' -f1)" != "$GFR_SHA256" ]]; then
      rm -f -- "$GFR_PLIK.nowy"
      echo "  suma SHA-256 niezgodna — przerwane" >&2
      exit 1
    fi
    mv -f -- "$GFR_PLIK.nowy" "$GFR_PLIK"
    chown "$WLASCICIEL:$GRUPA" "$GFR_PLIK"
    chmod 664 "$GFR_PLIK"
  fi
  odnotuj "git-filter-repo: $GFR_PLIK (wywołanie: python3 $GFR_PLIK)"
fi

echo "Krok 4: kroki roota pakietu przełączenia (pkt 105)"
if ((Z_PAKIETEM)); then
  if [[ -f "$PAKIET" ]]; then
    # Argumenty pakietu (--wydanie <nr> --zatwierdzajacy <kto>) z PAKIET_ARGUMENTY.
    read -r -a argumenty_pakietu <<<"${PAKIET_ARGUMENTY:-}"
    if ((PROBA)); then
      wykonaj bash "$PAKIET" "${argumenty_pakietu[@]}" --proba
    elif ((${#argumenty_pakietu[@]} == 0)); then
      echo "  podaj PAKIET_ARGUMENTY=\"--wydanie <nr> --zatwierdzajacy <kto>\"" >&2
      exit 1
    else
      wykonaj bash "$PAKIET" "${argumenty_pakietu[@]}"
    fi
    odnotuj "pakiet przełączenia: $PAKIET"
  else
    echo "  brak skryptu pakietu $PAKIET — wykonaj kroki z kod/aktualizacja/systemd/PAKIET-PRZELACZENIA.md" >&2
    odnotuj "pakiet przełączenia: BRAK SKRYPTU"
    ((PROBA)) || exit 1
  fi
else
  echo "  pominięty (uruchom z --z-pakietem, gdy Operator przełącza produkcję)"
  odnotuj "pakiet przełączenia: pominięty"
fi

echo
if ((PROBA)); then echo "Podsumowanie (próba, nic nie zmieniono):"; else echo "Podsumowanie:"; fi
for p in "${PODSUMOWANIE[@]}"; do printf '  - %s\n' "$p"; done
