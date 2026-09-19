#!/bin/bash
# Kwartalny bieg odświeżenia bazy instytucji — układ wydań wzorem Vercela.
#
# Bieg liczy podmiany wobec ŹRÓDŁA PRAWDY (nie wobec kopii produkcji), buduje
# kandydata w warstwie roboczej `robocze/` (dawny `wytwor/` zniesiony, pkt 104)
# i stawia go w przedsionku z werdyktem POMARAŃCZOWYM. Produkcji nie rusza —
# przestawia ją wyłącznie ręczne `zatwierdz_bieg.sh` (pkt 83, 84).
#
# Zakres biegu wedle WYMAGANIA-STALE 3.3: dane kontaktowe, adresowe i identyfikacyjne
# (w tym NIP i REGON) instytucji I wydziałów oraz WSZYSTKIE osoby funkcyjne. Nie nazwy,
# nie struktura, nie warstwy prawne. Instytucji ani wydziałów bieg nie zakłada i nie
# kasuje — nowe albo niezauważone trafiają do wykazu, do decyzji człowieka (3.2).
#
# Kody wyjścia (pkt 1): 0 dla „pomarańczowy” i „bez zmian”, inny niż 0 dla awarii
# i werdyktu czerwonego — systemd nie zgłasza awarii co kwartał, a nieudany bieg
# nie melduje sukcesu.
#
# Wyłącznik awaryjny: plik `STOP` (albo `produkcja/STOP`) wstrzymuje bieg.
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

BIEG="$(date -u +%Y%m%dT%H%M%SZ)"
ROBOCZE="${DANACO_INSTYTUCJE_ROBOCZE:-robocze}"
WYJSCIE_PODMIAN="$ROBOCZE/podmiany-$BIEG"
KANDYDAT="$ROBOCZE/kandydat-$BIEG/instytucje.db"
ZMIANY_POL="$WYJSCIE_PODMIAN/zmiany-pol.jsonl"
ZESTAW="$WYJSCIE_PODMIAN/zestaw-zmian.jsonl"
DZIENNIKI="${DANACO_INSTYTUCJE_DZIENNIKI:-dzienniki}"
DZIENNIK="$DZIENNIKI/bieg-$BIEG.log"

mkdir -p "$DZIENNIKI" "$WYJSCIE_PODMIAN" "$(dirname "$KANDYDAT")"
zapisz() { printf '%s  %s\n' "$(date -u +%H:%M:%S)" "$*" | tee -a "$DZIENNIK"; }

if [ -f STOP ] || [ -f produkcja/STOP ]; then
  zapisz "wyłącznik STOP — bieg wstrzymany"
  exit 0
fi

zapisz "bieg kwartalny $BIEG — podmiany wobec źródła prawdy, stop w przedsionku"

# 1. Pobranie źródeł i policzenie podmian wobec źródła prawdy (część 3).
#    Bieg woła wyłącznie to — pojedyncze pobieracze są wewnątrz przygotuj_podmiany.
if [ ! -f kod/aktualizacja/przygotuj_podmiany.py ]; then
  zapisz "brak kod/aktualizacja/przygotuj_podmiany.py (część 3) — bieg przerwany na kroku 1"
  exit 1
fi
zapisz "liczenie podmian wobec źródła prawdy"
python3 kod/aktualizacja/przygotuj_podmiany.py --bieg "$BIEG" --wyjscie "$WYJSCIE_PODMIAN" \
  >>"$DZIENNIK" 2>&1 \
  || { zapisz "przygotowanie podmian zakończone kodem $? — bieg przerwany"; exit 1; }

# 2. Kandydat: baza zbudowana ze źródła prawdy z naniesionym zestawem podmian
#    (część 4, kod/zrodlo). Podgląd na test.danaco-lex.pl czyta warstwę roboczą.
if [ ! -f kod/zrodlo/zbuduj_kandydata.py ]; then
  zapisz "brak kod/zrodlo/zbuduj_kandydata.py (część 4) — nie ma z czego złożyć kandydata"
  exit 1
fi
zapisz "budowa kandydata ze źródła prawdy z naniesionym zestawem"
python3 kod/zrodlo/zbuduj_kandydata.py --zestaw "$ZESTAW" --cel "$KANDYDAT" \
  >>"$DZIENNIK" 2>&1 \
  || { zapisz "budowa kandydata zakończona kodem $? — bieg przerwany"; exit 1; }

# 3. Przedsionek: bramka i werdykt pomarańczowy. Produkcji bieg nie dotyka.
#    Zestaw zmian idzie do dziennika wydania — zatwierdzenie zapisze z niego
#    podmiany w źródle prawdy (pkt 2.1, 3.7, 96).
zapisz "wejście do przedsionka (werdykt najwyżej pomarańczowy)"
python3 kod/aktualizacja/wejscie_na_produkcje.py --kandydat "$KANDYDAT" --bieg "$BIEG" \
  --tryb bieg --zmiany-pol "$ZMIANY_POL" --zestaw "$ZESTAW" \
  --podglad produkcja/podglad >>"$DZIENNIK" 2>&1
KOD=$?
zapisz "wejście do przedsionka zakończone kodem $KOD"

# 4. Powiadomienie listem — wykaz podmian, werdykt, gotowe polecenie wydania (pkt 85).
python3 kod/aktualizacja/powiadom.py --bieg "$BIEG" --dziennik "$DZIENNIK" --kod "$KOD" \
  >/dev/null 2>&1 || zapisz "powiadomienie zakończone kodem $?"

# 5. Dziennik biegu i list wędrują do dziennika wydania, jeśli bieg je zbudował
#    (pkt 104); dla biegu bez wydania zostają w dzienniki/.
zapisz "bieg kwartalny domknięty — kandydat czeka na ręczne wydanie"
POCZTA="$DZIENNIKI/poczta-$BIEG.txt"
# Ślad biegu (log, list) do dziennika wydania — logika w .py, nie w heredocu (pkt 25).
# Wyjścia slad_biegu.py NIE kierujemy do "$DZIENNIK": ten plik jest właśnie
# przenoszony do wydania, a redirect zostawiłby po nim pusty ogon (SC2094).
python3 kod/aktualizacja/slad_biegu.py "$BIEG" "$DZIENNIK" "$POCZTA" \
  >"$DZIENNIKI/slad-$BIEG.log" 2>&1 || true
exit "$KOD"
