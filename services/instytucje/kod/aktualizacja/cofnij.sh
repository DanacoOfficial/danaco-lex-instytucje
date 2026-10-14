#!/bin/bash
# Ręczne cofnięcie produkcji na poprzednie sprawne wydanie (plan pkt 30).
#
# Wprowadza z katalogu `wydania/` poprzednie sprawne wydanie — kod i baza razem,
# bez kopiowania. Cofnięcie trwa tyle, co przeniesienie dwóch katalogów: wydanie,
# które zawiodło, wjeżdża do `wydania/`, a poprzednie wraca pod nazwę `produkcja`.
# `wydania/` trzyma zawsze trzy ostatnie zastąpione bazy — to jest droga powrotu.
#
#   kod/aktualizacja/cofnij.sh --powod "8773 zwraca puste karty"
#   kod/aktualizacja/cofnij.sh --do 2026-09-18-01 --powod "…"
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

python3 -m kod.aktualizacja.cofniecie "$@"
