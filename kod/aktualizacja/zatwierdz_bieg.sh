#!/bin/bash
# Ręczne wydanie kandydata z przedsionka na produkcję (plan pkt 84).
#
# Jedno polecenie po weryfikacji: ponowny bieg bramki, werdykt zielony, zapis
# zatwierdzonych podmian w źródle prawdy i przestawienie produkcji na wydanie
# zbudowane z nowego stanu. Zielony werdykt nadaje wyłącznie ta droga — bieg
# z zegara nigdy (pkt 83).
#
#   kod/aktualizacja/zatwierdz_bieg.sh 20260927
#   kod/aktualizacja/zatwierdz_bieg.sh 20260927 --powod "…" --odrzucone lista.txt
#   kod/aktualizacja/zatwierdz_bieg.sh --wydanie 2026-12-27-01 --powod "…"
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

ARGS=()
BIEG=""
# Pierwszy argument bez myślnika to numer biegu; resztę przekazujemy wprost.
if [ $# -gt 0 ] && [[ "$1" != -* ]]; then
  BIEG="$1"
  ARGS+=(--bieg "$1")
  shift
fi
ARGS+=("$@")

if [ ${#ARGS[@]} -eq 0 ]; then
  echo "użycie: zatwierdz_bieg.sh <numer biegu> [--powod …] [--zestaw …] [--odrzucone …]" >&2
  echo "   albo: zatwierdz_bieg.sh --wydanie <nazwa> [--powod …]" >&2
  exit 2
fi

python3 kod/aktualizacja/zatwierdzenie.py "${ARGS[@]}"
KOD=$?

# List po zatwierdzeniu — ten sam głos, co po biegu. Bez numeru biegu pomijamy.
if [ -n "$BIEG" ]; then
  python3 kod/aktualizacja/powiadom.py --bieg "$BIEG" --kod "$KOD" >/dev/null 2>&1 \
    || echo "powiadomienie zakończone kodem $?" >&2
fi
exit "$KOD"
