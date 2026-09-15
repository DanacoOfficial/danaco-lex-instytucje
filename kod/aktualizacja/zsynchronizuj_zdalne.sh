#!/bin/bash
# Pierwsze i kolejne wypchnięcia repozytorium na GitHub.
#
# `git-lfs` nie leży na domyślnej ścieżce, więc dokładamy ją tutaj — inaczej
# filtr LFS i hook `pre-push` przerwą wypchnięcie komunikatem o braku programu.
#
# Repozytorium musi już istnieć na GitHubie: samo SSH pozwala pchać, ale nie
# zakłada repozytoriów, a `gh` nie jest w tym środowisku zainstalowany.
set -euo pipefail

PATH="/danaco/programy/narzedzia:$PATH"
export PATH

KORZEN="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$KORZEN"

ZDALNE="${1:-git@github.com:DanacoGroup/DanacoLexInstytucje.git}"

if ! git remote get-url origin >/dev/null 2>&1; then
  git remote add origin "$ZDALNE"
else
  git remote set-url origin "$ZDALNE"
fi

echo "zdalne: $(git remote get-url origin)"
if ! git ls-remote origin >/dev/null 2>&1; then
  echo "BŁĄD: repozytorium nie istnieje albo brak dostępu." >&2
  echo "Załóż puste repozytorium na GitHubie (bez README i bez .gitignore)," >&2
  echo "po czym uruchom to polecenie ponownie." >&2
  exit 2
fi

git lfs push --all origin
git push -u origin main
git lfs ls-files | wc -l | xargs echo "plików przez LFS:"
