# Rozbudowa zasobu i funkcji — sprawozdania

Katalog trzyma sprawozdania z prac nad rozszerzeniem repozytorium: skąd wzięto
materiał, co się udało zebrać, czego nie i dlaczego. Sprawozdanie jest częścią
wytworu, nie jego opakowaniem — przy następnym biegu kwartalnym pozwala odtworzyć
drogę, a przy sporze o jakość danych pokazuje, na czym każde ustalenie stoi.

| plik | zakres |
|---|---|
| `edoreczenia.md` | adresy do doręczeń elektronicznych z wykazu podmiotów publicznych |
| `lasy_przyroda.md` | nadleśnictwa, parki narodowe i krajobrazowe, straż rybacka |
| `samorzady_zawodowe.md` | izby lekarskie, pielęgniarskie, aptekarskie, techniczne |
| `word_drogi_kultura.md` | ośrodki ruchu drogowego, zarządy dróg, muzea rejestrowe |
| `dyplomacja.md` | placówki RP za granicą i przedstawicielstwa obce w Polsce |
| `wlasciwe.md` | komplet organów właściwych dla miejsca (trasa `/wlasciwe`) |
| `odwolania.md` | ścieżki odwoławcze wraz z podstawą prawną i terminami |
| `pomoc_spoleczna.md` | domy pomocy społecznej, placówki opiekuńczo-wychowawcze, środowiskowe domy samopomocy, ośrodki interwencji kryzysowej i adopcyjne |
| `podstawy_prawne.md` | wiązanie kart z rozporządzeniami przez identyfikator ELI |

Zbiory źródłowe leżą w `robocza/zrodla/2026-09-17-rozbudowa/`, moduły wczytujące
w `kod/zasilanie/`. Wszystkie zbiory wchodzą do bazy jedną drogą —
`kod/zasilanie/wczytaj_zbiory.py`.
