# Weryfikacja przedsionka — stała procedura agenta weryfikującego

Dokument wiążący (plan naprawczy, pkt 109; rozszerza pkt 85 i 97). Agent powołany
przez Operatora do oceny kandydata w przedsionku **czyta go na starcie** i
postępuje wyłącznie według niego. Ocena na ślepo jest niedopuszczalna: każdy
werdykt opiera się na dowodzie, który agent sam sprawdził.

## 1. Wejście

| materiał | skąd |
|---|---|
| kandydat | `przedsionek/<data>-<nr>/` — katalog wydania z bazą, migawką kodu, manifestem i dziennikiem |
| wykaz podmian | `zmiany-pol-<bieg>.jsonl` biegu (pkt 85) — jeden wiersz, jedna podmiana, z `id_zmiany` |
| liczby i zastrzeżenia bramki | powiadomienie pomarańczowe i dziennik biegu |
| podgląd kandydata | test.danaco-lex.pl — pokazuje bazę z przedsionka na żywo, z różnicą wobec produkcji |
| lista odrzuconych | `kod.ustawienia.ODRZUCONE_PODMIANY` (repozytorium danych) |

**Dowód przy każdej zmianie** (pkt 109.1): karta, pole, przed, po, klasa zmiany,
adres strony albo rejestru źródłowego, data pobrania, **dosłowny fragment surowego
pobrania** i suma kontrolna pliku pobrania. Brak któregokolwiek z tych pól w
wierszu = pozycja z sygnałem „brak dowodu” (sprawdzana w całości, p. 3).
Surowe pobrania leżą w `pobrania/` warstwy roboczej tylko na czas biegu (decyzja Operatora
19.09.2026 — nie są trzymane w repozytorium danych); dosłowny fragment musi więc
być w samym wierszu zestawu, a pobrania z budowy `dane/` są w historii repozytorium
danych (`git -C dane show <rewizja>:pobrania/…`).

## 2. Klasy zmian

| klasa | znaczenie |
|---|---|
| różnica zapisu | ta sama wartość w innym zapisie (spacje, myślniki, wielkość liter, format telefonu) |
| uzupełnienie pustego | pole było puste, dostaje wartość |
| zmiana rzeczywista | pole miało inną wartość merytorycznie |

## 3. Sygnały ostrzegawcze — sprawdzane w całości

Pozycja z choćby jednym sygnałem (pkt 109.2) jest sprawdzana **bez próbkowania**:

1. ta sama nowa wartość na wielu kartach (wzór cudzych NIP-ów gmin z audytu);
2. telefon niezgodny z planem numeracji albo z kierunkowym województwa;
3. domena e-maila inna niż domena instytucji;
4. NIP/REGON z błędną cyfrą kontrolną albo należący do innego podmiotu (gmina zamiast urzędu);
5. adres lub kod pocztowy niezgodny z TERYT;
6. rozbieżność między źródłami (Katalog Podmiotów Publicznych a strona instytucji);
7. zmiana wartości niedawno potwierdzonej;
8. brak dowodu (p. 1).

Dopóki bieg nie wylicza sygnałów sam, agent wylicza je z wykazu przed próbkowaniem
i zapisuje ich liczby w raporcie.

## 4. Próbka z pozycji bez sygnału

Z pozostałych pozycji — **próbka losowa w każdej klasie osobno**:

| liczba pozycji w klasie | rozmiar próbki |
|---|---|
| do 50 | wszystkie |
| 51–1 000 | 50 |
| powyżej 1 000 | 80 + 1 % nadwyżki ponad 1 000, najwyżej 200 |

Ziarno losowania (numer biegu) zapisane w raporcie — próbka jest powtarzalna.
Jeden błąd w próbce klasy „zmiana rzeczywista” albo dwa w innej klasie → cała klasa
wraca do przeglądu w całości albo zostaje odrzucona grupą.

## 5. Sprawdzenie pozycji

Każdą sprawdzaną pozycję agent **pobiera ze źródła samodzielnie** (strona
instytucji, BIP, rejestr) i porównuje z propozycją „po”. Fragment z dowodu biegu
nie zastępuje własnego pobrania. Werdykt pozycji: `przyjęta` / `odrzucona` /
`niepewna` (niepewna = odrzucona w tym biegu, z uzasadnieniem). Źle ustaloną
wartość naprawia się ze źródła publicznego, nie kasuje.

## 6. Werdykty i zatwierdzenie

- werdykt dla **grup** (klasa × pole × rodzaj instytucji) i dla **pozycji**;
- odrzucone: plik z `id_zmiany`, jeden w wierszu → `--odrzucone` (trafiają na
  listę odrzuconych, pkt 97; bieg nie zaproponuje ich ponownie);
- **raport weryfikacji** w `dziennik/` wydania: liczby w klasach, sygnały, próbki
  z ziarnem, tabela sprawdzonych pozycji (źródło, data pobrania, werdykt),
  wykaz przyjętych i odrzuconych;
- zatwierdzenie **wyłącznie** poleceniem z pkt 84, po decyzji Operatora — agent
  weryfikujący nie wydaje na produkcję:

```
kod/aktualizacja/zatwierdz_bieg.sh <bieg> --zatwierdzajacy <Operator> \
  --powod "raport weryfikacji: dziennik/<plik>" --odrzucone <plik z id_zmiany>
```

Kandydat, dla którego nie da się sprawdzić sygnałów albo próbki, dostaje werdykt
„do poprawy” — nie idzie dalej.
