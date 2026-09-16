# Kopia bezpieczeństwa — punkt odtworzenia

Katalog trzyma **ostatnią wersję produkcyjną, która przeszła test i działała** —
wraz z manifestem `KOPIA.json`: data zdjęcia, powód, rozmiar, skrót SHA-256,
wynik `integrity_check` i liczebność tabel obu warstw.

Kopia jest **jedna i nadpisywana**: trzymamy stan, do którego wolno wrócić,
nie archiwum pokoleń.

Zdejmowana wyłącznie przy werdykcie **zielonym**, tuż przed podmianą bazy —
nigdy z bazy niesprawdzonej. Bieg, który nic nie wniósł, kopii nie rusza.

Cofnięcie trwa tyle, co skopiowanie pliku:

```
kod/aktualizacja/wejscie_na_produkcje.py --cofnij
```

Zawartość katalogu jest stanem maszyny i nie idzie do repozytorium — poza tym
opisem.
