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

KORZEN="${KORZEN:-/danaco/projekty/danaco-lex-instytucje}"
WLASCICIEL="${WLASCICIEL:-danaco-root}"
GRUPA="${GRUPA:-danaco-user}"
KATALOGI_BRAMKI=(
  /danaco/programy/uv
  /danaco/programy/uv/cache
  /danaco/programy/uv/python
  /danaco/programy/srodowiska/bramka-testy
)
KLUCZ_TYMCZASOWY="${KLUCZ_TYMCZASOWY:-/danaco/uzytkownik/danaco-root/.config/danaco/mapy-google.env}"
KLUCZ_DOCELOWY="${KLUCZ_DOCELOWY:-/etc/danaco/mapy-google.env}"
GFR_KATALOG=/danaco/programy/git-filter-repo
GFR_PLIK="$GFR_KATALOG/git-filter-repo"
GFR_ADRES=https://raw.githubusercontent.com/newren/git-filter-repo/v2.47.0/git-filter-repo
GFR_SHA256=67447413e273fc76809289111748870b6f6072f08b17efe94863a92d810b7d94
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
for k in "${KATALOGI_BRAMKI[@]}"; do
  wykonaj install -d -o "$WLASCICIEL" -g "$GRUPA" -m 2775 "$k"
done
odnotuj "katalogi bramki: ${KATALOGI_BRAMKI[*]}"

echo "Krok 2: klucz Map Google -> $KLUCZ_DOCELOWY (root:$GRUPA, 640)"
if [[ -f "$KLUCZ_TYMCZASOWY" ]]; then
  if ((!PROBA)) && ! grep -q '^GOOGLE_MAPS_EMBED_KEY=.\+' "$KLUCZ_TYMCZASOWY"; then
    echo "  $KLUCZ_TYMCZASOWY nie zawiera GOOGLE_MAPS_EMBED_KEY — przerwane" >&2
    exit 1
  fi
  wykonaj install -d -o root -g "$GRUPA" -m 750 "$(dirname "$KLUCZ_DOCELOWY")"
  wykonaj install -o root -g "$GRUPA" -m 640 "$KLUCZ_TYMCZASOWY" "$KLUCZ_DOCELOWY"
  if ((PROBA)); then
    printf '  [proba] cmp %s %s && rm %s\n' "$KLUCZ_TYMCZASOWY" "$KLUCZ_DOCELOWY" "$KLUCZ_TYMCZASOWY"
  else
    cmp -s "$KLUCZ_TYMCZASOWY" "$KLUCZ_DOCELOWY"
    rm -f -- "$KLUCZ_TYMCZASOWY"
    echo "  plik tymczasowy usunięty po sprawdzeniu zgodności"
  fi
  odnotuj "klucz map: $KLUCZ_DOCELOWY"
elif [[ -f "$KLUCZ_DOCELOWY" ]]; then
  wykonaj chown root:"$GRUPA" "$KLUCZ_DOCELOWY"
  wykonaj chmod 640 "$KLUCZ_DOCELOWY"
  odnotuj "klucz map: już na miejscu, uprawnienia wyrównane"
else
  echo "  brak pliku tymczasowego i docelowego — krok pominięty (przycisk mapy się nie pokaże)"
  odnotuj "klucz map: POMINIĘTY — brak pliku"
fi

echo "Krok 3: git-filter-repo v2.47.0 -> $GFR_PLIK (PODZIAL-KOD-DANE.md)"
if [[ -f "$GFR_PLIK" ]] && [[ "$(sha256sum "$GFR_PLIK" | cut -d' ' -f1)" == "$GFR_SHA256" ]]; then
  echo "  już zainstalowany, suma zgodna"
  odnotuj "git-filter-repo: już był"
else
  wykonaj install -d -o "$WLASCICIEL" -g "$GRUPA" -m 2775 "$GFR_KATALOG"
  wykonaj curl -fsSL -o "$GFR_PLIK.nowy" "$GFR_ADRES"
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
    if ((PROBA)); then
      wykonaj bash "$PAKIET" --proba
    else
      wykonaj bash "$PAKIET"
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
