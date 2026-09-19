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
luźne obiekty Gita. **Nie wpinać** (pkt 82): dotyczy wyłącznie repozytorium
danych, a po podziale kod/dane (pkt 75) w repozytorium kodu nie ma danych do
sprzątania. W repozytorium danych nie wolno kasować obiektów LFS bez
potwierdzonej kopii poza serwerem — starsze pokolenia pobrań istnieją tylko
w `.git/lfs/objects`. Skrypt uruchamia się wyłącznie ręcznie, żąda **jawnego
celu** (`--repo <dane/>`) i jawnego potwierdzenia
(`--rozumiem-ryzyko-kopia-jest`). Celu nie wylicza z własnego położenia, więc
nie ruszy repozytorium kodu, w którym leży; odmawia pracy (kod ≠ 0) dla katalogu
bez `.git` albo z podkatalogiem `kod/`. Nie ma go w pre-commit, w CI
ani w potoku. Pobrania źródeł idą przez LFS, więc po kilku odświeżeniach katalog
`.git` trzyma wszystkie pokolenia plików — po jednym dniu pracy urosło to do
4,6 GB przy 357 MB faktycznie potrzebnych.

`wlacz_procesy.sh` — przenosi wzorzec jednostki usługi wyszukiwania na miejsce
i wznawia ją w postaci wieloprocesowej. Zmierzone: 86 → 205 zadań na sekundę
przy trzech procesach, mediana 367 → 120 ms. Jednostka leży poza katalogiem
projektu, więc wzorzec jest w `kod/aktualizacja/systemd/`, a to polecenie
wykonuje przeniesienie. Wymaga uprawnień administratora.
