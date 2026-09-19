#!/bin/bash
# Ręczne cofnięcie produkcji na poprzednie sprawne wydanie (plan pkt 30).
#
# Przestawia produkcję na poprzednie sprawne wydanie — kod i baza razem — bez
# kopiowania. Cofnięcie trwa tyle, co przestawienie wskaźnika (wzór Vercela).
#
#   kod/aktualizacja/cofnij.sh --powod "8773 zwraca puste karty"
#   kod/aktualizacja/cofnij.sh --do 2026-09-18-01 --powod "…"
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

python3 kod/aktualizacja/cofniecie.py "$@"
