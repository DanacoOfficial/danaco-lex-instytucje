#!/bin/bash
# Kwartalny bieg odświeżenia bazy instytucji.
#
# Bieg odświeża WYŁĄCZNIE treść pól: adres, telefon, faks, pocztę elektroniczną,
# stronę, skrytkę ePUAP, adres do e-Doręczeń i obsadę stanowisk kierowniczych.
# Nie zakłada kart i nie kasuje kart — jednostki dodaje i wykreśla człowiek.
# Materiał do tej decyzji daje osobny bieg `bieg_raport.sh`, który niczego nie zapisuje.
#
# Wyłącznik awaryjny: plik `produkcja/STOP` wstrzymuje bieg przed pobraniem.
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

DZIEN="$(date -u +%Y-%m-%d)"
BIEG="$(date -u +%Y%m%dT%H%M%SZ)"
DZIENNIK="produkcja/aktualizacje/bieg-$BIEG.log"
ZRODLA="robocza/zrodla/$DZIEN-lex-drzewo"
KIEROWNICTWO="robocza/zrodla/$DZIEN-kierownictwo"
KANDYDAT="produkcja/przedsionek/instytucje.db"

mkdir -p produkcja/aktualizacje produkcja/przedsionek wytwor/raporty
zapisz() { printf '%s  %s\n' "$(date -u +%H:%M:%S)" "$*" | tee -a "$DZIENNIK"; }

if [ -f produkcja/STOP ]; then
  zapisz "wyłącznik produkcja/STOP — bieg wstrzymany"
  exit 0
fi

zapisz "bieg kwartalny $BIEG — odświeżenie pól, bez zakładania i wykreślania kart"

# 1. Pobranie źródeł. Wykazy i karty wydawcy, wznawialne.
zapisz "pobieranie drzewa katalogowego"
python3 kod/pobieranie/pobierz_drzewo.py --wyjscie "$ZRODLA" --odstep 0.2 >>"$DZIENNIK" 2>&1 \
  || { zapisz "pobranie drzewa zakończone kodem $? — bieg przerwany"; exit 1; }

zapisz "odczyt kierownictwa sądów"
python3 kod/pobieranie/pobierz_prezesow.py --baza produkcja/biezaca/instytucje.db \
  --wyjscie "$KIEROWNICTWO/sady.jsonl" --odstep 0.2 >>"$DZIENNIK" 2>&1 \
  || zapisz "odczyt kierownictwa zakończony kodem $? — bieg idzie dalej bez niego"

# 2. Kandydat powstaje z bazy serwowanej, nie z pustego miejsca. Dzięki temu
#    bieg nie może zgubić niczego, czego nie dotknął.
zapisz "kopia bazy serwowanej do przedsionka"
cp produkcja/biezaca/instytucje.db "$KANDYDAT" || exit 1

# 3. Odświeżenie pól i przebudowa indeksu na kandydacie.
zapisz "odświeżenie pól"
python3 kod/aktualizacja/odswiez_pola.py --baza "$KANDYDAT" --zrodla "$ZRODLA" \
  --kierownictwo "$KIEROWNICTWO" \
  --dziennik "produkcja/aktualizacje/zmiany-pol-$BIEG.jsonl" >>"$DZIENNIK" 2>&1 \
  || { zapisz "odświeżenie zakończone kodem $? — bieg przerwany"; exit 1; }

# 4. Wejście przez przedsionek. Tu i tylko tu produkcja może się zmienić.
zapisz "wejście na produkcję przez przedsionek"
python3 kod/aktualizacja/wejscie_na_produkcje.py --kandydat "$KANDYDAT" --bieg "$BIEG" \
  --zmiany-pol "produkcja/aktualizacje/zmiany-pol-$BIEG.jsonl" >>"$DZIENNIK" 2>&1
KOD=$?
zapisz "wejście zakończone kodem $KOD"

# 5. Powiadomienie listem — zakres zmian i decyzja. Numer biegu musi się zgadzać
#    z tym, którym `wejscie_na_produkcje.py` podpisało wiersz w dzienniku biegów.
python3 kod/aktualizacja/powiadom.py --bieg "$BIEG" --dziennik "$DZIENNIK" --kod "$KOD" \
  >/dev/null 2>&1 || zapisz "powiadomienie zakończone kodem $?"

zapisz "bieg kwartalny domknięty"
