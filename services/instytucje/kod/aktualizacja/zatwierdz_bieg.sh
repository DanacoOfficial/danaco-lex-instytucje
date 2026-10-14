#!/bin/bash
# Ręczne wydanie kandydata z przedsionka na produkcję (plan pkt 84).
#
# Jedno polecenie po weryfikacji: ponowny bieg bramki, werdykt zielony, zapis
# zatwierdzonych podmian w źródle prawdy i wprowadzenie na produkcję wydania
# zbudowanego z nowego stanu; dotychczasowa produkcja idzie wtedy do `wydania/`.
# Zielony werdykt nadaje wyłącznie ta droga — bieg z zegara nigdy (pkt 83).
#
# Wydanie na produkcję to ręczna decyzja człowieka — WYMAGA --zatwierdzajacy
# (albo zmiennej DANACO_ZATWIERDZAJACY); bez niego zatwierdzenie kończy się kodem 2.
#
#   kod/aktualizacja/zatwierdz_bieg.sh 20260927 --zatwierdzajacy jan
#   kod/aktualizacja/zatwierdz_bieg.sh 20260927 --zatwierdzajacy jan --powod "…" --odrzucone lista.txt
#   kod/aktualizacja/zatwierdz_bieg.sh --wydanie 2026-12-27-01 --zatwierdzajacy jan --powod "…"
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
  echo "użycie: zatwierdz_bieg.sh <numer biegu> --zatwierdzajacy <ty> [--powod …] [--zestaw …] [--odrzucone …]" >&2
  echo "   albo: zatwierdz_bieg.sh --wydanie <nazwa> --zatwierdzajacy <ty> [--powod …]" >&2
  exit 2
fi

python3 -m kod.aktualizacja.zatwierdzenie "${ARGS[@]}"
KOD=$?

# List po zatwierdzeniu — ten sam głos, co po biegu. Bez numeru biegu pomijamy.
if [ -n "$BIEG" ]; then
  python3 -m kod.aktualizacja.powiadom --bieg "$BIEG" --kod "$KOD" >/dev/null 2>&1 \
    || echo "powiadomienie zakończone kodem $?" >&2
fi
exit "$KOD"
