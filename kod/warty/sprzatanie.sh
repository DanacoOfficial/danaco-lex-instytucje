#!/bin/bash
# Sprzątanie repozytorium DANYCH: obiekty LFS bez odniesienia i luźne obiekty
# Gita. NIE dotyczy repozytorium kodu — po podziale kod/dane (pkt 75) w repo
# kodu nie ma danych do sprzątania.
#
# NIE WPINAĆ (pkt 82). Ten skrypt kasuje obiekty LFS przez `git lfs prune`
# i `git gc --prune=now`. W repozytorium danych nie wolno kasować obiektów bez
# potwierdzonej kopii poza serwerem — starsze pokolenia pobrań istnieją
# wyłącznie w `.git/lfs/objects`, a plan (pkt 75, 82) zakazuje `prune` przed
# potwierdzeniem kopii. Dlatego skrypt nie jest w pre-commit, w CI ani w potoku,
# a uruchamia się wyłącznie ręcznie i z jawnym potwierdzeniem ryzyka.
#
# Powód istnienia: pobrania źródeł idą przez LFS i po kilku odświeżeniach
# katalog `.git` trzyma wszystkie pokolenia plików. Po jednym dniu pracy urosło
# to do 4,6 GB przy 357 MB faktycznie potrzebnych. Uruchamiaj po większej serii
# pobrań i dopiero wtedy, gdy kopia obiektów LFS leży poza tym serwerem.
set -uo pipefail
export PATH="/danaco/programy/narzedzia:$PATH"

if [ "${1:-}" != "--rozumiem-ryzyko-kopia-jest" ]; then
    echo "sprzatanie.sh kasuje obiekty LFS bezpowrotnie." >&2
    echo "Uruchom dopiero po potwierdzeniu kopii poza serwerem:" >&2
    echo "  $0 --rozumiem-ryzyko-kopia-jest" >&2
    exit 2
fi

KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

echo "przed: $(du -sh .git | cut -f1)"
git lfs prune --verify-remote=false
git gc --quiet --prune=now
echo "po:    $(du -sh .git | cut -f1)"
