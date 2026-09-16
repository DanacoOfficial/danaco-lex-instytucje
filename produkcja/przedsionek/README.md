# Przedsionek — kandydat przed wejściem na produkcję

Tu staje baza kandydująca i tu przechodzi test, zanim dotknie produkcji.
Żaden program nie zapisuje wprost do `produkcja/biezaca/`.

| Plik | Co niesie |
|---|---|
| `instytucje.db` | kandydat złożony w biegu |
| `WYNIK-TESTU.json` | werdykt: zielony, pusty albo czerwony, wraz z zarzutami |

Test sprawdza sprawność pliku, komplet tabel obu warstw, brak bytów
osieroconych, spadek liczebności poniżej progu oraz czasy zapytań
odpowiadających trasom API.

Zawartość katalogu jest stanem maszyny i nie idzie do repozytorium — poza tym
opisem.
