#!/bin/bash
# Budowa Caddy z modułem limitu żądań, OBOK działającego (pkt 58).
#
# Cel: /danaco/programy/caddy-limit/caddy — nie podmienia /danaco/programy/caddy.
# Wersja rdzenia trzymana zgodnie z działającym (v2.11.4). Moduł limitu:
# github.com/mholt/caddy-ratelimit (http.handlers.rate_limit).
#
# Wymaga: go (jest w wykazie), sieć do proxy.golang.org. xcaddy dociągany na
# czas budowy do katalogu roboczego, nie instalowany na stałe.
#
# Uruchamia Operator (zapis do /danaco/programy wymaga właściwych praw). Bieg
# orkiestracji zbudował binarium do .dane-robocze/czesc-7/caddy-limit/ i sprawdził
# moduł — patrz raport CZESC-7 i pakiet przełączenia.
set -euo pipefail

CADDY_VERSION="${CADDY_VERSION:-v2.11.4}"
MODUL="github.com/mholt/caddy-ratelimit"
CEL="${CEL:-/danaco/programy/caddy-limit}"
ROBOCZY="$(mktemp -d)"
trap 'rm -rf "$ROBOCZY"' EXIT

export GOBIN="$ROBOCZY/bin"
export GOFLAGS=-mod=mod
mkdir -p "$GOBIN" "$CEL"

echo "pobieram xcaddy do $GOBIN"
go install github.com/caddyserver/xcaddy/cmd/xcaddy@v0.4.7

echo "buduję caddy $CADDY_VERSION z modułem $MODUL"
"$GOBIN/xcaddy" build "$CADDY_VERSION" --with "$MODUL" --output "$CEL/caddy"

echo "sprawdzam moduł limitu"
if "$CEL/caddy" list-modules | grep -q '^http.handlers.rate_limit$'; then
	echo "OK: http.handlers.rate_limit obecny"
else
	echo "BŁĄD: brak modułu rate_limit w zbudowanym Caddy" >&2
	exit 1
fi

"$CEL/caddy" version
echo "gotowe: $CEL/caddy (obok działającego /danaco/programy/caddy)"
