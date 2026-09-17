#!/bin/bash
# Wdrożenie wytworu na produkcję — przez przedsionek, z tym samym testem i cofaniem.
#
# `kod/scalanie/zloz_baze.sh` kończy na `wytwor/scalona/instytucje.db` i dotąd
# dalszą drogę pokonywało ręczne `cp` pod działającą usługą. Ten krok domyka
# potok: wytwór idzie tą samą bramą co bieg kwartalny, więc podlega temu samemu
# testowi, tej samej kopii bezpieczeństwa i temu samemu cofnięciu.
#
# Wytwór ze składania **zakłada i kasuje karty** — to pełne złożenie, nie
# odświeżenie pól. Dlatego wdrożenie wymaga albo zgody z wiersza poleceń
# (`--zatwierdzam`), albo przebiegu na sucho. Bieg kwartalny nie woła tego
# skryptu i wołać nie ma prawa.
#
#     kod/aktualizacja/wdroz_wytwor.sh --na-sucho
#     kod/aktualizacja/wdroz_wytwor.sh --zatwierdzam
#     kod/aktualizacja/wdroz_wytwor.sh --zatwierdzam --zmiana-skladu "scalenie dubletów"
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

WYTWOR="wytwor/scalona/instytucje.db"
TRYB=""
# Zgoda na zmianę składu kart jest decyzją człowieka, nie własnością skryptu.
# Do 17.09.2026 flaga stała tu na sztywno, więc próg spadku 2 % nie obowiązywał
# na żadnym wdrożeniu: baza okrojona do 19 001 kart przeszłaby jako zielona.
ZMIANA_SKLADU=""
POWOD_SKLADU=""

while [ $# -gt 0 ]; do
  case "$1" in
    --na-sucho) TRYB="--na-sucho" ;;
    --zatwierdzam) TRYB="zatwierdzone" ;;
    --wytwor) shift; WYTWOR="${1:-$WYTWOR}" ;;
    --zmiana-skladu)
      shift
      POWOD_SKLADU="${1:-}"
      if [ -z "$POWOD_SKLADU" ]; then
        echo "--zmiana-skladu wymaga powodu, np. --zmiana-skladu 'scalenie 173 par dubletów'" >&2
        exit 2
      fi
      ZMIANA_SKLADU="tak"
      ;;
    *) echo "nieznany argument: $1" >&2; exit 2 ;;
  esac
  shift
done

ZGODA=()
if [ -n "$ZMIANA_SKLADU" ]; then
  ZGODA=(--zmiana-skladu --powod-skladu "$POWOD_SKLADU")
fi

if [ -z "$TRYB" ]; then
  cat >&2 <<'KONIEC'
Wdrożenie wytworu zmienia skład kart na produkcji — zakłada nowe i kasuje te,
których w wytworze nie ma. Uruchom świadomie:

  --na-sucho      test w przedsionku, produkcji się nie dotyka
  --zatwierdzam   pełne wdrożenie z kopią bezpieczeństwa i cofaniem
KONIEC
  exit 2
fi

if [ ! -f "$WYTWOR" ]; then
  echo "nie ma wytworu $WYTWOR — uruchom najpierw kod/scalanie/zloz_baze.sh" >&2
  exit 1
fi

BIEG="$(date -u +%Y%m%dT%H%M%SZ)"
DZIENNIK="produkcja/aktualizacje/wdrozenie-$BIEG.log"
mkdir -p produkcja/aktualizacje

if [ -f produkcja/STOP ]; then
  # Kod różny od zera: wołający z automatu odczytywał wstrzymanie jako
  # powodzenie i szedł dalej, jakby wdrożenie weszło.
  echo "wyłącznik produkcja/STOP — wdrożenie wstrzymane" | tee -a "$DZIENNIK"
  exit 3
fi

echo "wdrożenie wytworu $WYTWOR ($BIEG)" | tee -a "$DZIENNIK"

if [ "$TRYB" = "--na-sucho" ]; then
  python3 kod/aktualizacja/wejscie_na_produkcje.py --kandydat "$WYTWOR" --na-sucho \
    "${ZGODA[@]}" 2>&1 | tee -a "$DZIENNIK"
  exit "${PIPESTATUS[0]}"
fi

python3 kod/aktualizacja/wejscie_na_produkcje.py --kandydat "$WYTWOR" --bieg "$BIEG" \
  "${ZGODA[@]}" 2>&1 | tee -a "$DZIENNIK"
KOD="${PIPESTATUS[0]}"
echo "wejście zakończone kodem $KOD" | tee -a "$DZIENNIK"

python3 kod/aktualizacja/powiadom.py --bieg "$BIEG" --kod "$KOD" >>"$DZIENNIK" 2>&1 \
  || echo "powiadomienie zakończone kodem $?" | tee -a "$DZIENNIK"

exit "$KOD"
