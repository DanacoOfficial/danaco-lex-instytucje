#!/bin/bash
# Sprzątanie repozytorium: obiekty LFS bez odniesienia i luźne obiekty Gita.
#
# Powód: pobrania źródeł idą przez LFS i po kilku odświeżeniach katalog `.git`
# trzyma wszystkie pokolenia plików, także te, do których nic już nie sięga.
# Po jednym dniu pracy urosło to do 4,6 GB przy 357 MB faktycznie potrzebnych.
#
# Uruchamiaj po większej serii pobrań albo gdy katalog projektu zaczyna ciążyć.
set -uo pipefail
export PATH="/danaco/programy/narzedzia:$PATH"
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

echo "przed: $(du -sh .git | cut -f1)"
git lfs prune --verify-remote=false
git gc --quiet --prune=now
echo "po:    $(du -sh .git | cut -f1)"
