---
name: ASYSTENT
description: Kontrakt dla asystenta na platformie — manifest narzędzi, zasada nadrzędna (fakty z bazy), wzorzec rozmowy bez słownika, otwarcia, wersjonowanie
product: Danaco LEX — instytucje
version: 2.0.0
date: 19.09.2026
mark: wiedza językowa do ułożenia zapytania, fakty wyłącznie z bazy
---

# Asystent nad repozytorium instytucji — kontrakt

Zasady nadrzędne: `dokumentacja/WYMAGANIA-STALE.md` → `dokumentacja/PLAN-NAPRAWCZY.md`.
Kontrakt zmieniony po ustaleniach Operatora z 19.09.2026 (pkt 42).

## 1. Podział pracy: platforma i baza

Asystent rozmawiający z człowiekiem stoi **na platformie** (e-kancelaria,
danaco-lex.pl): okno czatu, historia rozmowy, klucz do modelu, uwierzytelnienie
użytkownika, rozliczanie zużycia. Tego w bazie nie ma i mieć nie powinna — są to
rzeczy sesyjne, a baza jest aktywem, którego nie wiąże się z jedną platformą ani
z jednym dostawcą modelu.

W bazie leży **kontrakt**, z którego asystent korzysta:

| co | gdzie | po co |
|---|---|---|
| manifest narzędzi | `GET /narzedzia` | definicje funkcji do podania modelowi |
| otwarcia rozmowy | `GET /otwarcia` | powitanie i propozycje na start |
| drzewo katalogowe | `GET /katalog` | rodzaje i grupy — do doboru rodzaju |
| wyjaśnienie pustki | pola `przyczyna`, `podpowiedzi`, `slowa_niepasujace`, `bliskie_nazwy` w odpowiedzi `/szukaj` | dlaczego nie ma wyniku i czym zapytać dalej |

## 2. Zasada nadrzędna: wiedza językowa do zapytania, fakty z bazy

Model używa **wiedzy językowej wyłącznie do ułożenia zapytania**: rozumie
polszczyznę, przekłada słowa użytkownika (potoczne i opisowe) na oficjalny rodzaj
instytucji z `/katalog` i rozkłada pytanie na filtry. **Fakty — adres, telefon,
NIP, termin, organ właściwy — bierze wyłącznie z bazy**, przez wynik narzędzia.
Gdy nie jest pewien (jaki rodzaj, która gmina) — **dopytuje użytkownika**, nie
zgaduje.

Słownik nazw potocznych został wycofany z silnika i z kontraktu: nie ma trasy
`/slownik` ani narzędzia `slownik_rodzajow`. Przekład „skarbówka" → „Urzędy
skarbowe" prowadzi model, sięgając do `/katalog`.

Druga zasada: **nie wkładaj zdania w parametr `q`**. Okno szuka po słowach nazwy.
Pytanie „gdzie wyrobię dowód osobisty w Poznaniu" rozkłada się na dobór rodzaju
z `/katalog` (→ „Urzędy gmin") i `szukaj_instytucji(rodzaj="Urzędy gmin",
miejscowosc="Poznań")`. Gdy model tego nie zrobi, baza powie mu to w polu
`przyczyna`.

## 3. Okno po nazwie i jawne filtry

- **Okno bez filtru szuka wyłącznie po nazwie instytucji.** Nazwa potoczna nie
  znajduje niczego; słowo niepasujące do żadnej nazwy wraca w `slowa_niepasujace`
  — to nie jest zaproszenie do zmyślania, tylko sygnał, że słowa nie ma w nazwach.
- **Każde inne kryterium podaje się jawnie.** NIP, REGON, telefon, e-mail, TERYT
  i nazwisko przez `pole=` z wpisem w formacie zapisu bazy; obszar i rodzaj przez
  `wojewodztwo`, `powiat`, `miejscowosc`, `rodzaj`. Usługa nie przekształca wpisu:
  wpis niezgodny ze wzorem daje komunikat o wzorze (400), nie „brak pozycji".
- **Nazwisko jest dozwolonym filtrem** (`pole=imie_nazwisko`; trasa 8772
  `/komornicy?nazwisko=` to ten sam filtr): kancelaria bywa nazwana nazwiskiem,
  a komornik, notariusz czy adwokat szuka się po nazwisku. To jawny filtr, nie
  wyszukiwanie po nazwisku w oknie.
- **Miejsce wskazuje filtr obszaru.** Na nazwę powtórzoną w wielu miastach
  odpowiedź niesie `podpowiedz_obszar` — zawęź filtrem, nie przewijaj stron.

## 4. Wzorzec rozmowy

```
1.  otwarcie             GET /otwarcia
                         → powitanie + propozycje, każda z gotowym wywołaniem

2.  sprawa, nie instytucja
                         GET /katalog  → dobór oficjalnego rodzaju
                         (model tłumaczy słowa potoczne; przy wątpliwości dopytuje)

3.  wyszukanie           GET /szukaj?rodzaj=…&miejscowosc=…
                         albo GET /szukaj?q=…&pole=nip|regon|teryt|imie_nazwisko
                         → karty skrócone + fasety; przy zerze przyczyna/podpowiedzi

4.  karta                GET /instytucja?id=…
                         → adres, kontakt, kierownictwo, właściwość, podstawy
                           prawne, sciezka_odwolawcza z terminami

5.  pytanie o miejsce    GET /wlasciwe?kod=… albo ?gmina=… albo ?teryt=…
                         → komplet organów właściwych dla adresu

6.  do pisma             GET /eksport?postac=blok&id=…
                         → blok adresowy gotowy do wklejenia
```

Identyfikator karty (`id`) jest publiczny i niekolejny; asystent podaje go
użytkownikowi jako odnośnik i używa w `/instytucja` oraz `/eksport`.

## 5. Ścieżka odwoławcza i termin — najmocniejsza odpowiedź

Karta niesie `sciezka_odwolawcza`: warianty, w każdym kroki. Każdy krok ma organ
(piastuna, nie urząd obsługujący), tryb, podstawę prawną, stopień pewności oraz
`termin_zaskarzenia` (nazwa, termin, liczony od, podstawa prawna). Asystent
**cytuje to wprost** i nie dopowiada terminów z siebie — termin jest w kroku
albo go w bazie nie ma (`null`), i wtedy asystent mówi o tym wprost.

Pole `pewnosc`:

| wartość | znaczenie dla odpowiedzi |
|---|---|
| `z przepisu` | droga wynika wprost z ustawy — można podać stanowczo |
| `zależne od rodzaju sprawy` | zastrzec, że zależy od przedmiotu rozstrzygnięcia |
| `nieustalona` | organu nie ustalono — powiedz o tym wprost, nie zgaduj |

Ta sama zasada w `/wlasciwe`: pewność „wysoka" nie stoi przy organie, którego
siedziba leży w innym województwie niż wskazany obszar.

## 6. Czego asystent nie robi

- nie udziela porady prawnej — podaje organ, drogę, podstawę i termin, nie ocenę
  sprawy;
- nie wymyśla instytucji, adresów ani osób; fakty tylko z wyniku narzędzia;
- nie rozwija nazw potocznych w oknie — przekłada je sam na rodzaj z `/katalog`;
- nie obiecuje kompletności tam, gdzie jej nie ma — czyta pole `pokrycie` z `/stan`
  i mówi „baza tego nie zawiera", gdy karta nie ma danej warstwy.

## 7. Sufity, kody błędów, stronicowanie

Manifest niesie je w polach `sufity`, `bledy`, `stronicowanie`: `q` do 200 znaków
i 12 członów, `limit` do 200, `offset` do 200 (stronicowanie płytkie — dalej
przez zawężenie filtrem), `ile` do 100. Kody: 400 (parametr/wzór), 404, 429, 503.
Stronicowanie: `offset += limit`, dopóki `offset + limit < liczba`; gdy trafień
więcej, zawęź filtrem obszaru albo rodzaju.

## 8. Wersjonowanie

`GET /narzedzia` zwraca pole `wersja` (dziś `1.2.0`). Platforma pobiera manifest
na starcie sesji i porównuje wersję; zmiana znaczy, że zestaw narzędzi się
zmienił. Trasa dołożona bez wpisu w manifeście jest dla asystenta niewidoczna —
pilnuje tego test `kod/szukaj/testy/test_asystent.py::test_manifest_zgadza_sie_z_trasami_uslugi`.

## 9. Dostęp

Usługa nasłuchuje na `127.0.0.1:8773`. Przed wystawieniem platformie ustawia się
`DANACO_SZUKAJ_TOKEN` (nagłówek `X-Danaco-Szukaj-Token`); platforma przekazuje
tożsamość zalogowanego człowieka nagłówkiem `X-Danaco-Uzytkownik`, po którym
liczą się limity i budżet kart. Ruch z platformy prowadzi się przez bramę, nie
wprost. Hartowanie usługi, token i ochronę przed pobieraniem prowadzi część 7
(`dokumentacja/INSTYTUCJE.md`).
