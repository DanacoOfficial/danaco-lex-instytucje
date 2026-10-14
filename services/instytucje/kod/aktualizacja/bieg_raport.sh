#!/bin/bash
# Kwartalny raport o powstaniu i zniknięciu jednostek.
#
# Bieg wyłącznie czyta i opisuje: zestawia wykaz jednostek ze źródła otwartego
# z kartami w bazie i wypisuje, co przybyło, a czego już nie ma. Do bazy nie pisze
# ani jednego wiersza — zakładanie i wykreślanie kart należy do człowieka.
#
# Wynik trafia do warstwy roboczej (KATALOG_KANDYDATA), następcy katalogu `wytwor/`
# (Operator 19.09.2026, plan pkt 104). Położenie pochodzi z `kod/ustawienia.py`
# (część 2) przez `polozenia.robocze()` — nie z samej zmiennej środowiskowej
# (zarzut Z16); zmienna DANACO_INSTYTUCJE_KANDYDAT nadal ma pierwszeństwo, bo tak
# działa `polozenia.robocze()`.
#
# Wykaz jednostek do porównania pochodzi z Katalogu Podmiotów Publicznych
# (pkt 103). Katalog pobrania wskazuje się pierwszym argumentem; bez argumentu
# bieg bierze NAJNOWSZE pobranie KPP z warstwy roboczej. Dawne źródło domyślne
# (drzewo z serwisu komercyjnego) zdjęte 21.09.2026 — pod nieistniejącą ścieżkę
# bieg nie sięga.
#
# Gdy pobrania nie ma w ogóle, bieg kończy się kodem 0 z wyraźnym wpisem
# w dzienniku: nie ma czego porównywać, a to nie jest awaria. Jednostka z zegara
# woła ten skrypt bez argumentu, więc odmowa kodem różnym od zera meldowałaby
# co tydzień awarię usługi tam, gdzie po prostu nie było czego zrobić.
#
# Inaczej, gdy katalog pobrania JEST, ale nie ma w nim wykazów: to pobranie
# nieudane albo niepełne i kod różny od zera jest wtedy na miejscu — jest co
# naprawiać.
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

DZIEN="$(date -u +%Y-%m-%d)"
# KATALOG_KANDYDATA z kod/ustawienia.py (K4), nie wprost ze zmiennej — jedno źródło ścieżek.
KATALOG_KANDYDATA="$(python3 -c 'from kod.zrodla_otwarte import polozenia; print(polozenia.robocze())')"
RAPORTY="$KATALOG_KANDYDATA/raporty"
mkdir -p "$RAPORTY"

ZRODLA="${1:-}"
if [ -z "$ZRODLA" ]; then
  # Najnowsze pobranie KPP w warstwie roboczej. Katalogi pobrań noszą datę
  # w nazwie, więc porządek nazwy jest porządkiem czasu; rozwinięcie wzorca
  # powłoki zamiast `ls`, bo `ls` gubi nazwy ze znakami specjalnymi.
  for katalog in "$KATALOG_KANDYDATA"/pobrania/kpp/*/; do
    [ -d "$katalog" ] && ZRODLA="$katalog"
  done
fi
if [ -z "$ZRODLA" ]; then
  echo "nie ma pobrania Katalogu Podmiotów Publicznych w $KATALOG_KANDYDATA/pobrania/kpp" \
       "— nie ma czego porównać; raport pominięty"
  exit 0
fi

if [ ! -d "$ZRODLA" ]; then
  echo "brak pobrania $ZRODLA — uruchom najpierw bieg kwartalny albo wskaż katalog źródeł" >&2
  exit 1
fi

# Baza produkcyjna z kod/ustawienia.py — po migracji `produkcja/baza/instytucje.db`,
# w układzie sprzed niej `produkcja/biezaca/instytucje.db`. Nigdy wpisana na sztywno.
BAZA_PRODUKCJI="$(python3 -c '
from kod import ustawienia as ust
baza = ust.baza_produkcji()
print(baza if baza.exists() else ust.PRODUKCJA / "biezaca" / ust.NAZWA_BAZY)')"

python3 -m kod.aktualizacja.raport_zmian \
  --baza "$BAZA_PRODUKCJI" \
  --zrodla "$ZRODLA" \
  --raport "$RAPORTY/RAPORT-ZMIAN-$DZIEN.md" \
  --wykaz "$RAPORTY/zmiany-wykazu-$DZIEN.jsonl"
