#!/bin/bash
# Wdrożenie pełnego złożenia z warstwy roboczej — przez przedsionek i ręczne wydanie.
#
# `kod/scalanie/zloz_baze.sh` kończy bazę w warstwie roboczej `kandydat/` (dawny
# `wytwor/` zniesiony, pkt 104). Ten krok stawia ją w przedsionku tą samą bramą
# co bieg kwartalny (werdykt pomarańczowy), a przy `--zatwierdzam` wydaje ją na
# produkcję ręcznym poleceniem (pkt 84) — bo pełne złożenie ZAKŁADA I KASUJE
# karty, więc wymaga świadomej zgody, nie wchodzi z automatu.
#
#   kod/aktualizacja/wdroz_wytwor.sh --na-sucho
#   kod/aktualizacja/wdroz_wytwor.sh --zatwierdzam --zatwierdzajacy jan --zmiana-skladu "scalenie dubletów"
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

KATALOG_KANDYDATA="${DANACO_INSTYTUCJE_KANDYDAT:-kandydat}"
BAZA="$KATALOG_KANDYDATA/baza/instytucje.db"
TRYB=""
ZMIANA_SKLADU=""
POWOD_SKLADU=""
# Zatwierdzający: z argumentu albo ze zmiennej; wydanie na produkcję wymaga go
# wprost (pkt 83), inaczej zatwierdzenie.py kończy się kodem 2 (zarzut 5b).
ZATWIERDZAJACY="${DANACO_ZATWIERDZAJACY:-}"

while [ $# -gt 0 ]; do
  case "$1" in
    --na-sucho) TRYB="na-sucho" ;;
    --zatwierdzam) TRYB="zatwierdzam" ;;
    --baza) shift; BAZA="${1:-$BAZA}" ;;
    --zatwierdzajacy) shift; ZATWIERDZAJACY="${1:-}" ;;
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
  echo "Wdrożenie pełnego złożenia zmienia skład kart. Uruchom świadomie:" >&2
  echo "  --na-sucho                 bramka w przedsionku, produkcji się nie dotyka" >&2
  echo "  --zatwierdzam              postaw w przedsionku i wydaj na produkcję ręcznym poleceniem" >&2
  echo "  --zatwierdzajacy <ty>      kto zatwierdza (wymagane przy --zatwierdzam; albo DANACO_ZATWIERDZAJACY)" >&2
  echo "  --zmiana-skladu '<powód>'  świadoma zgoda na zmianę składu kart" >&2
  exit 2
fi

if [ "$TRYB" = "zatwierdzam" ] && [ -z "$ZATWIERDZAJACY" ]; then
  echo "--zatwierdzam wymaga --zatwierdzajacy <ty> (albo DANACO_ZATWIERDZAJACY) — wydanie na"\
       "produkcję to ręczna decyzja człowieka (pkt 83)" >&2
  exit 2
fi

if [ -f STOP ] || [ -f produkcja/STOP ]; then
  echo "wyłącznik STOP — wdrożenie wstrzymane" >&2
  exit 3
fi

if [ ! -f "$BAZA" ]; then
  echo "nie ma bazy $BAZA — uruchom najpierw kod/scalanie/zloz_baze.sh" >&2
  exit 1
fi

BIEG="$(date -u +%Y%m%dT%H%M%SZ)"
DZIENNIKI="${DANACO_INSTYTUCJE_DZIENNIKI:-dzienniki}"
DZIENNIK="$DZIENNIKI/wdrozenie-$BIEG.log"
mkdir -p "$DZIENNIKI"

# Rejestr TERYT dla warty bramki (pkt 29) — ten sam krok co w biegu kwartalnym:
# wersja bieżąca, pobierana, gdy jej brak (automatyka zależna). Bez rejestru warta
# TERYT byłaby pominięta, więc awaria pobrania przerywa wdrożenie.
if ! python3 -m kod.zrodla_otwarte.teryt --zapewnij >>"$DZIENNIK" 2>&1; then
  echo "rejestr TERYT niedostępny — wdrożenie przerwane (szczegóły: $DZIENNIK)" >&2
  exit 1
fi

if [ "$TRYB" = "na-sucho" ]; then
  python3 -m kod.aktualizacja.wejscie_na_produkcje --kandydat "$BAZA" --na-sucho \
    --tryb wydanie "${ZGODA[@]}" 2>&1 | tee -a "$DZIENNIK"
  exit "${PIPESTATUS[0]}"
fi

# Postawienie kandydata w przedsionku (werdykt pomarańczowy).
python3 -m kod.aktualizacja.wejscie_na_produkcje --kandydat "$BAZA" --bieg "$BIEG" \
  --tryb wydanie "${ZGODA[@]}" 2>&1 | tee -a "$DZIENNIK"
KOD="${PIPESTATUS[0]}"
if [ "$KOD" -ne 0 ]; then
  echo "kandydat nie stanął w przedsionku (kod $KOD) — wydania nie ma" | tee -a "$DZIENNIK"
  exit "$KOD"
fi

# Ręczne wydanie na produkcję (pkt 84) — z zatwierdzającym (zarzut 5b).
python3 -m kod.aktualizacja.zatwierdzenie --bieg "$BIEG" --zatwierdzajacy "$ZATWIERDZAJACY" \
  --powod "wdrożenie pełnego złożenia z warstwy roboczej" 2>&1 | tee -a "$DZIENNIK"
KOD="${PIPESTATUS[0]}"
echo "zatwierdzenie zakończone kodem $KOD" | tee -a "$DZIENNIK"

python3 -m kod.aktualizacja.powiadom --bieg "$BIEG" --kod "$KOD" >>"$DZIENNIK" 2>&1 \
  || echo "powiadomienie zakończone kodem $?" | tee -a "$DZIENNIK"

exit "$KOD"
