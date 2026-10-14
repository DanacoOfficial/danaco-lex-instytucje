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
# a uruchamia się wyłącznie ręcznie: z jawnym celem (repozytorium danych)
# i z jawnym potwierdzeniem ryzyka.
#
# Cel jest jawny i sprawdzany. Skrypt NIE wylicza katalogu z własnego położenia
# — inaczej czyściłby repozytorium kodu, w którym leży. Odmawia pracy dla
# katalogu z podkatalogiem `kod/` (to repozytorium kodu, nie danych).
#
# Powód istnienia: pobrania źródeł idą przez LFS i po kilku odświeżeniach
# katalog `.git` trzyma wszystkie pokolenia plików. Po jednym dniu pracy urosło
# to do 4,6 GB przy 357 MB faktycznie potrzebnych. Uruchamiaj po większej serii
# pobrań i dopiero wtedy, gdy kopia obiektów LFS leży poza tym serwerem.
#
# Użycie:
#   sprzatanie.sh --repo <katalog repozytorium danych> --rozumiem-ryzyko-kopia-jest
set -uo pipefail
export PATH="/danaco-server/danaco-projects/danaco-console/environments/production/app/programs/dev-tools/app/bin:$PATH"

CEL=""
RYZYKO=""
while [ $# -gt 0 ]; do
    case "$1" in
        --repo)
            CEL="${2:-}"
            shift 2 || { echo "--repo wymaga ścieżki" >&2; exit 2; }
            ;;
        --rozumiem-ryzyko-kopia-jest)
            RYZYKO="tak"
            shift
            ;;
        *)
            echo "nieznany argument: $1" >&2
            exit 2
            ;;
    esac
done

if [ -z "$CEL" ]; then
    echo "sprzatanie.sh wymaga jawnego celu — repozytorium danych." >&2
    echo "  sprzatanie.sh --repo <dane/> --rozumiem-ryzyko-kopia-jest" >&2
    exit 2
fi

if [ ! -d "$CEL/.git" ] && [ ! -f "$CEL/.git" ]; then
    echo "cel nie jest repozytorium git: $CEL" >&2
    exit 3
fi

if [ -d "$CEL/kod" ]; then
    echo "cel zawiera katalog kod/ — to repozytorium kodu, nie danych. Odmawiam." >&2
    echo "sprzatanie.sh działa wyłącznie na repozytorium danych (pkt 82)." >&2
    exit 4
fi

if [ "$RYZYKO" != "tak" ]; then
    echo "sprzatanie.sh kasuje obiekty LFS bezpowrotnie." >&2
    echo "Uruchom dopiero po potwierdzeniu kopii poza serwerem:" >&2
    echo "  sprzatanie.sh --repo $CEL --rozumiem-ryzyko-kopia-jest" >&2
    exit 2
fi

cd "$CEL" || exit 1

echo "przed: $(du -sh .git | cut -f1)"
git lfs prune --verify-remote=false
git gc --quiet --prune=now
echo "po:    $(du -sh .git | cut -f1)"
