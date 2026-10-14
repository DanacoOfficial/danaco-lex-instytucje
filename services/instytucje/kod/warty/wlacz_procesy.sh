#!/bin/bash
# Włączenie wieloprocesowej usługi wyszukiwania.
#
# Praca silnika jest w całości pythonowa, więc blokada interpretera szereguje ją
# w obrębie procesu — zmierzone: przepustowość nie rośnie z liczbą wątków.
# Rośnie z liczbą procesów: 86 → 205 zadań na sekundę przy trzech, mediana
# 367 → 120 ms. Rozdziału połączeń pilnuje jądro przez SO_REUSEPORT.
#
# Jednostka systemd leży poza katalogiem projektu, więc wzorzec trzymamy tutaj,
# a to polecenie przenosi go na miejsce. Wymaga uprawnień administratora.
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WZOR="$KORZEN/kod/aktualizacja/systemd/danaco-instytucje-szukaj.service.wzor"
CEL=/etc/systemd/system/danaco-instytucje-szukaj.service

[ -f "$WZOR" ] || { echo "brak wzorca: $WZOR" >&2; exit 1; }
# Wzorzec opisuje układ PO pakiecie przełączenia (moduł kod.usluga.api_szukaj, baza
# produkcja/baza, wymagany /etc/danaco/instytucje-szukaj.env). Na układzie sprzed
# pakietu (produkcja/biezaca + produkcja/usluga) skopiowany wzorzec zatrzymałby usługę
# — wtedy odmawiamy i odsyłamy do pakiet_przelaczenia.sh (audyt 07.10.2026).
BAZA_WZORU="$(sed -n 's/^Environment=DANACO_SEARCH_DB=//p' "$WZOR")"
if [ ! -f "$BAZA_WZORU" ] || ! sudo test -f /etc/danaco/instytucje-szukaj.env; then
  echo "układ produkcji sprzed pakietu przełączenia (brak $BAZA_WZORU albo" \
       "/etc/danaco/instytucje-szukaj.env) — wzorca nie przenoszę;" \
       "użyj kod/aktualizacja/systemd/pakiet_przelaczenia.sh" >&2
  exit 1
fi
sudo cp "$WZOR" "$CEL" || exit 1
sudo systemctl daemon-reload
sudo systemctl restart danaco-instytucje-szukaj
sleep 4
echo "procesów usługi: $(pgrep -fc api_szukaj.py)"
curl -s http://127.0.0.1:8773/zdrowie | head -c 60
echo
