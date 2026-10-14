#!/bin/bash
# Pierwsze i kolejne wypchnięcia repozytorium na GitHub.
#
# `git-lfs` nie leży na domyślnej ścieżce, więc dokładamy ją tutaj — inaczej
# filtr LFS i hook `pre-push` przerwą wypchnięcie komunikatem o braku programu.
#
# Repozytorium musi już istnieć na GitHubie: samo SSH pozwala pchać, ale nie
# zakłada repozytoriów, a `gh` nie jest zalogowany do konta.
set -euo pipefail

PATH="/danaco-server/danaco-projects/danaco-console/environments/production/app/programs/dev-tools/app/bin:$PATH"
export PATH

KORZEN="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$KORZEN"

ZDALNE="${1:-https://github.com/DanacoGroup/danaco-lex-instytucje.git}"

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

# Po podziale kod/dane (pkt 75) repozytorium kodu nie niesie danych ani obiektów
# LFS — wypychamy wyłącznie gałąź kodu. Dane zostają na serwerze (dane/, bez zdalnego).
git push -u origin main
