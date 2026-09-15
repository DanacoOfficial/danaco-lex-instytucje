#!/bin/bash
# Cotygodniowy bieg aktualizacji bazy instytucji.
#
# Kolejność: odświeżenie źródeł → złożenie wytworu → kontrola podglądu →
# budowa bazy odpytywanej → wejście przez przedsionek → powiadomienie.
#
# Bieg nie dotyka produkcji sam z siebie: podmianę wykonuje wyłącznie
# `wejscie_na_produkcje.py`, i tylko po zielonym werdykcie testu. Przy biegu,
# który nic nie wniósł, nie powstaje ani kopia bezpieczeństwa, ani zmiana
# na produkcji — to wprost wymaganie Operatora.
#
# Wyłącznik awaryjny: plik `produkcja/STOP` wstrzymuje bieg przed pobraniem.
set -uo pipefail

KORZEN="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$KORZEN" || exit 1

BIEG="$(date +%Y%m%dT%H%M%S)"
DZIENNIK="produkcja/aktualizacje/bieg-${BIEG}.log"
mkdir -p produkcja/aktualizacje

zapisz() { printf '%s  %s\n' "$(date +%H:%M:%S)" "$*" | tee -a "$DZIENNIK"; }

if [ -e produkcja/STOP ]; then
  zapisz "wyłącznik awaryjny produkcja/STOP — bieg wstrzymany"
  exit 0
fi

WYKAZY="robocza/zrodla/2026-09-14-wykazy"
ZAWODY="robocza/zrodla/2026-09-14-uzupelnienia"

zapisz "bieg $BIEG — start"

# 1. Odświeżenie źródeł. Bieg zastany obejmuje trzy rodzaje z 81; pozostałe
#    czekają na rozszerzenie potoku i dopóki go nie ma, nie udajemy, że są.
if [ -x produkcja/usluga/aktualizuj_instytucje.py ] || [ -f produkcja/usluga/aktualizuj_instytucje.py ]; then
  zapisz "odświeżenie źródeł (sądy, prokuratury, komornicy)"
  python3 produkcja/usluga/aktualizuj_instytucje.py >>"$DZIENNIK" 2>&1
  zapisz "odświeżenie zakończone kodem $?"
fi

# 1a. Świeżość źródeł pozostałych 78 rodzajów — tylko odczyt dat wydawców, bez
#     pobierania danych. Wynik idzie do listu, kod wyjścia biegu się nie zmienia.
zapisz "świeżość źródeł urzędów (dane.gov.pl)"
python3 kod/aktualizacja/sprawdz_swiezosc.py \
        --wynik "produkcja/aktualizacje/swiezosc-${BIEG}.json" >>"$DZIENNIK" 2>&1 \
  || zapisz "sprawdzenie świeżości zakończone kodem $?"

# 2. Złożenie wytworu od nowa — sekcje, scalenie, podgląd, baza odpytywana.
zapisz "składanie sekcji S9"
robocza/etapy/S9/zbuduj_s9.sh >>"$DZIENNIK" 2>&1 || zapisz "S9 zakończone kodem $?"

zapisz "scalanie sekcji"
python3 kod/skladanie/scal_sekcje.py --wykazy "$WYKAZY" --sekcje robocza/etapy \
        --wyjscie wytwor/baza >>"$DZIENNIK" 2>&1 || { zapisz "scalanie NIEUDANE"; exit 2; }

zapisz "budowa podglądu"
python3 kod/skladanie/zbuduj_repozytorium.py --wykazy wytwor/baza --zawody "$ZAWODY" \
        --wyjscie wytwor/podglad >>"$DZIENNIK" 2>&1 || { zapisz "podgląd NIEUDANY"; exit 2; }

zapisz "kontrola podglądu"
if ! python3 kod/kontrola/sprawdz_repozytorium.py --repo wytwor/podglad >>"$DZIENNIK" 2>&1; then
  zapisz "podgląd ma zerwane odnośniki albo sieroty — bieg zatrzymany przed produkcją"
  exit 2
fi

zapisz "budowa bazy odpytywanej"
python3 kod/skladanie/zbuduj_sqlite.py --baza wytwor/baza --zawody "$ZAWODY" \
        --plik wytwor/baza/instytucje.db >>"$DZIENNIK" 2>&1 || { zapisz "baza NIEUDANA"; exit 2; }

zapisz "kontrola pokrycia pól"
python3 kod/kontrola/kontrola_bazy.py --przed "$WYKAZY" --po wytwor/baza \
        --raport wytwor/baza/KONTROLA-BAZY.md >>"$DZIENNIK" 2>&1

# 3. Wejście przez przedsionek. Tu i tylko tu produkcja może się zmienić.
zapisz "wejście przez przedsionek"
python3 kod/aktualizacja/wejscie_na_produkcje.py --kandydat wytwor/baza/instytucje.db \
        >>"$DZIENNIK" 2>&1
KOD=$?
zapisz "wejście zakończone kodem $KOD"

# 4. Powiadomienie listem — zakres aktualizacji i decyzja. Dziennik biegu jest
#    wejściem powiadomienia, więc wyjście idzie osobno, nie z powrotem do niego.
if python3 kod/aktualizacja/powiadom.py --bieg "$BIEG" --dziennik "$DZIENNIK" \
        --kod "$KOD" >"produkcja/aktualizacje/poczta-${BIEG}.log" 2>&1; then
  zapisz "powiadomienie wysłane"
else
  zapisz "powiadomienie niewysłane — patrz poczta-${BIEG}.log"
fi

zapisz "bieg $BIEG — koniec"
exit "$KOD"
