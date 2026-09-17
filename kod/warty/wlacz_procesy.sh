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
sudo cp "$WZOR" "$CEL" || exit 1
sudo systemctl daemon-reload
sudo systemctl restart danaco-instytucje-szukaj
sleep 4
echo "procesów usługi: $(pgrep -fc api_szukaj.py)"
curl -s http://127.0.0.1:8773/zdrowie | head -c 60
echo
