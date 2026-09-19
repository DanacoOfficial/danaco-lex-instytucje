# Kopia bezpieczeństwa — punkt odtworzenia

Katalog trzyma **ostatnią wersję produkcyjną, która przeszła test i działała** —
wraz z manifestem `KOPIA.json`: data zdjęcia, powód, rozmiar, skrót SHA-256,
wynik `integrity_check` i liczebność tabel obu warstw.

Kopia jest **jedna i nadpisywana**: trzymamy stan, do którego wolno wrócić,
nie archiwum pokoleń.

Zdejmowana wyłącznie przy werdykcie **zielonym**, tuż przed podmianą bazy —
nigdy z bazy niesprawdzonej. Bieg, który nic nie wniósł, kopii nie rusza.

**Stan dotychczasowy, do zdjęcia w pakiecie przełączenia (pkt 105).** W układzie
wydań (pkt 104) kopią jest poprzednie wydanie, a cofnięcie przestawia wskaźnik
`produkcja` na poprzednie sprawne wydanie — kod i baza razem (pkt 30):

```
kod/aktualizacja/cofnij.sh --powod "<dlaczego>"
```

Zawartość katalogu jest stanem maszyny i nie idzie do repozytorium — poza tym
opisem.
