---
name: UMOWA-WERYFIKACJI-INSTYTUCJI
description: Wspólna umowa dla 8 sekcji kontrolujących bazę instytucji i dla agenta składającego repozytorium — zakres, postać wyjścia, reguły uprzejmości wobec źródeł
product: Danaco — baza instytucji (osobna od LEX)
version: 1.0.0
date: 15.09.2026
mark: umowa robocza — wiąże sekcje S1–S8 i składanie S9
---

# Umowa weryfikacji bazy instytucji

Baza instytucji jest **osobna od bazy LEX** i taka zostaje. Celem jest baza sprawdzona co do
danych kontaktowych i kierownictwa, uzupełniona o brakujące instytucje, oraz **repozytorium do
ręcznego klikania** — drzewo zakładek rozwijane do szczegółów, z wyszukiwaniem po mieście,
nazwie, ulicy.

## Materiał wejściowy (tylko do odczytu — nie zmieniać)

| Plik | Zawartość |
|---|---|
| `wykazy-20260914/jednostki.tsv` | 3 302: sądy 405, prokuratury 416, kancelarie komornicze 2 481 |
| `wykazy-20260914/urzedy.tsv` | 18 949 w 78 rodzajach |
| `wykazy-20260914/osoby_funkcyjne.tsv` | 2 732 — wyłącznie do jednostek (sądy/prokuratury) |
| `wykazy-20260914/wydzialy.tsv`, `wlasciwosc_miejscowa.tsv`, `urzedy_rachunki.tsv`, `komornicy_dodatkowe.tsv` | warstwy uzupełniające |
| `wykazy-20260914/braki.tsv` | 6 344 znane luki |
| `wykazy-20260914-uzupelnienia/*.jsonl` | materiał **pobrany, ale niescalony** — patrz niżej |
| `dane-zrodlowe-20260914/teryt/TERC_…zip`, `SIMC_…zip` | urzędowy rejestr podziału terytorialnego i miejscowości — **lokalnie, bez sieci** |
| `dane-zrodlowe-20260914/<źródło>/` | surowe pobrania per źródło |

**Niescalony materiał leżący na dysku** (darmowy zysk, sprawdzić PRZED pobieraniem czegokolwiek):
`emaile_z_bip.jsonl` 6 921 rekordów / 3 683 z adresem e-mail · `notariusze-izby.jsonl` 2 021 kancelarii
z adresem, telefonem i e-mailem · `adwokaci.jsonl` (rośnie, docelowo 23 928) · `radcowie_prawni.jsonl`
57 517 · `zus_placowki.jsonl` 316.

## Kolejność pracy — obowiązkowa

1. **Scalenie tego, co już pobrane.** Najpierw wyczerp pliki z `wykazy-20260914-uzupelnienia/`
   i `dane-zrodlowe-20260914/`. Dopiero potem sieć.
2. **Kontrola bez sieci.** Tania i pełna, robi się na wszystkich rekordach sekcji:
   - kod pocztowy — postać `NN-NNN`; miejscowość i gmina zgodne z TERYT (SIMC/TERC);
   - `teryt_siedziby` zgodny z `wojewodztwo`/`powiat`/`gmina`;
   - numer kierunkowy telefonu zgodny z województwem (lista kierunkowych w sekcji S9 — kto zrobi
     pierwszy, kładzie ją w `weryfikacja-20260915/wspolne/kierunkowe.tsv`);
   - NIP — suma kontrolna; REGON — suma kontrolna 9- i 14-znakowa;
   - e-mail — postać, oraz **domena e-maila wobec domeny `www`** (rozjazd to sygnał, nie wyrok);
   - `www` — postać URL, znaki diakrytyczne w domenie, oczywiste literówki TLD (`.ue`, `.gov` bez `.pl`);
   - duplikaty: ten sam `regon`/`nip`/`email` pod różnymi `id`; ta sama nazwa i adres.
3. **Sieć — tylko do luk i do rozstrzygnięć.** Priorytet: brak e-maila → brak telefonu → brak
   kierownika → brak `www` → rozbieżność wykryta w pkt 2.

## Reguły wobec źródeł — twarde

- **Maksymalnie 4 równoległe żądania na sekcję i przerwa ≥ 0,3 s** między żądaniami do tego samego
  hosta. Nagłówek `User-Agent` ma być prawdziwy i stały.
- `403`/`429` → odczekaj ≥ 10 min i zwolnij tempo. **Blokady nie wolno obchodzić** — ani z innego
  serwera, ani przez proxy, ani przez zmianę adresu. Blokadę odnotuj w raporcie i idź dalej.
- `robots.txt` hosta obowiązuje.
- Pobieramy wyłącznie dane teleadresowe instytucji publicznych i osób pełniących w nich funkcje
  **z oficjalnych stron i BIP-ów tych instytucji**. Żadnych danych prywatnych.
- Nic nie kasujemy w `wykazy-20260914/` ani w `dane-zrodlowe-20260914/`.

## Postać wyjścia — identyczna dla każdej sekcji

Katalog sekcji: `weryfikacja-20260915/S<N>/`. Pliki JSONL, jeden obiekt na wiersz, UTF-8.

**`poprawki.jsonl`** — pole miało wartość i jest ona zła:
```json
{"plik":"urzedy.tsv","id":112908,"klucz":"gops-godziesze-wielkie","pole":"www",
 "bylo":"mokotow.um.warszawa.pl/...","jest":"https://gops.godzieszewielkie.pl",
 "zrodlo":"https://godzieszewielkie.pl/bip/","metoda":"strona-bip","pewnosc":"wysoka",
 "sprawdzono":"2026-09-15T13:02:00Z"}
```
**`uzupelnienia.jsonl`** — pole było puste, ta sama postać (`"bylo":""`).

**`nowe.jsonl`** — instytucja, której w wykazie nie ma; **pełny zestaw kolumn `urzedy.tsv`**
(`rodzaj`, `szczebel`, `nazwa`, `ulica`, `nr_domu`, `kod_pocztowy`, `miejscowosc`, `wojewodztwo`,
`powiat`, `gmina`, `teryt_siedziby`, `telefon`, `faks`, `email`, `www`, `nip`, `regon`, `epuap`,
`ade`, `jednostka_nadrzedna_id`, `zrodlo_url`, `pobrano`) + `"powod_dodania"`.

**`osoby.jsonl`** — kierownictwo:
```json
{"plik":"urzedy.tsv","id":4711,"funkcja":"Kierownik","imie":"Anna","nazwisko":"Kowalska",
 "tytul":"mgr","od_kiedy":null,"telefon":null,"email":null,
 "zrodlo_url":"https://…/bip/kierownictwo","pobrano":"2026-09-15T13:02:00Z"}
```
Funkcję zapisuj **tak, jak nazywa ją instytucja** (Wójt, Burmistrz, Prezydent Miasta, Starosta,
Kierownik USC, Dyrektor OPS, Komendant Powiatowy, Naczelnik Urzędu Skarbowego, Prezes, Dziekan).

**`watpliwe.jsonl`** — rozbieżność, której nie umiesz rozstrzygnąć; te same pola co `poprawki`,
plus `"dlaczego"`. Lepszy wiersz w `watpliwe` niż zgadywanie w `poprawki`.

**`METRYKA.json`** — `{"sekcja","rekordow","sprawdzonych","poprawek","uzupelnien","nowych","osob","watpliwych","niesprawdzalnych","bez_sieci_procent","zrodla":[…]}`.

**`RAPORT.md`** — metryka wg standardu redakcyjnego + co sprawdzono, jakimi źródłami, **jaki
odsetek został niesprawdzalny i dlaczego**, najczęstsze typy błędów z przykładami.

## Czego nie wolno

- Wpisywać wartości „z rozsądku”, bez źródła. Każdy wiersz w `poprawki`/`uzupelnienia` ma `zrodlo`.
- Podnosić `pewnosc` na `wysoka`, gdy dowodem jest samo wystąpienie ciągu na stronie zbiorczej.
  Kod pocztowy w stopce serwisu gminy nie potwierdza adresu OPS-u.
- Uznawać „wartość występuje na stronie” za potwierdzenie pola, którego strona w ogóle nie podaje.
  Wtedy werdykt brzmi `niesprawdzalne`, nie `zgodne`.
- Zmieniać plików innej sekcji ani wykazów wejściowych.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
