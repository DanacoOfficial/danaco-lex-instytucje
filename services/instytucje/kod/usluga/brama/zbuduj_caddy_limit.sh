#!/bin/bash
# Budowa Caddy z modułem limitu żądań, OBOK działającego (pkt 58).
#
# Cel: /danaco-server/danaco-services/caddy/app/caddy-limit — drugie binarium w katalogu Caddy,
# NIE podmienia działającego /danaco-server/danaco-services/caddy/app/caddy. Katalog należy do
# danaco-root, więc zapis nie wymaga sudo. Wersja rdzenia zgodna z działającym
# (v2.11.4). Moduł limitu: github.com/mholt/caddy-ratelimit (http.handlers.rate_limit).
#
# Wymaga: go (jest w wykazie), sieć do proxy.golang.org. xcaddy dociągany na
# czas budowy do katalogu roboczego, nie instalowany na stałe.
set -euo pipefail

CADDY_VERSION="${CADDY_VERSION:-v2.11.4}"
MODUL="github.com/mholt/caddy-ratelimit"
KATALOG_CADDY="${KATALOG_CADDY:-/danaco-server/danaco-services/caddy/app}"
CEL="${CEL:-$KATALOG_CADDY/caddy-limit}"
ROBOCZY="$(mktemp -d)"
trap 'rm -rf "$ROBOCZY"' EXIT

export GOBIN="$ROBOCZY/bin"
export GOFLAGS=-mod=mod
mkdir -p "$GOBIN" "$KATALOG_CADDY"

echo "pobieram xcaddy do $GOBIN"
go install github.com/caddyserver/xcaddy/cmd/xcaddy@v0.4.7

echo "buduję caddy $CADDY_VERSION z modułem $MODUL do $CEL"
"$GOBIN/xcaddy" build "$CADDY_VERSION" --with "$MODUL" --output "$CEL"
chmod 755 "$CEL"

echo "sprawdzam moduł limitu"
if "$CEL" list-modules | grep -q '^http.handlers.rate_limit$'; then
	echo "OK: http.handlers.rate_limit obecny"
else
	echo "BŁĄD: brak modułu rate_limit w zbudowanym Caddy" >&2
	exit 1
fi

"$CEL" version
echo "gotowe: $CEL (obok działającego $KATALOG_CADDY/caddy, bez podmiany)"
