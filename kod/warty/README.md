# Warty repozytorium

`pre-commit` — sprawdza przed każdym zapisem do historii dwie rzeczy, których
`.gitattributes` sam nie zatrzyma:

- **duży plik poza Git LFS.** `git-lfs` nie zawsze jest na ścieżce powłoki,
  a wtedy commit zapisuje surowy plik zamiast wskaźnika i nikt tego nie zauważa,
  dopóki repozytorium nie spuchnie. Warta dokłada właściwą ścieżkę i zatrzymuje
  commit, gdy plik ponad 5 MB nie jest objęty regułą LFS.
- **sekret w zmianach.** `gitleaks protect --staged`. Ten sam powód: narzędzie
  jest na serwerze, ale poza ścieżką, więc kontrola nie uruchamiała się z żadnego
  skryptu.

Instalacja w świeżym klonie:

```
cp kod/warty/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
```

Katalog `.git/hooks` nie jest częścią repozytorium, więc wzorzec warty leży tutaj.

`sprzatanie.sh` — kasuje obiekty LFS, do których nic już nie sięga, i pakuje
luźne obiekty Gita. Pobrania źródeł idą przez LFS, więc po kilku odświeżeniach
katalog `.git` trzyma wszystkie pokolenia plików — po jednym dniu pracy urosło
to do 4,6 GB przy 357 MB faktycznie potrzebnych. Uruchamiaj po większej serii
pobrań.
