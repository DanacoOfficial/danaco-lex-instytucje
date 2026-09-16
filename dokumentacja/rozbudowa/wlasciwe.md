# Raport — „komplet organów dla mojego adresu" (klucz: `wlasciwe`)

Data: 2026-09-16 · Zadanie 2.1 · Baza czytana wyłącznie do odczytu
(`file:...?mode=ro` przez `silnik.polacz`), nic do niej nie zapisano.

## Co zbudowane

| Wytwór | Ścieżka |
|---|---|
| Moduł doboru organów | `kod/szukaj/wlasciwosc.py` |
| Trasa `/wlasciwe` | `produkcja/usluga/api_szukaj.py` |
| Rozszerzenie roli „właściwa dla siedziby" | `kod/scalanie/scal_bazy.py` (`rodzaje_wlasciwe`) |
| Testy silnika (14 prób) | `kod/szukaj/testy/test_wlasciwosc.py`, oprawa w `kod/szukaj/testy/conftest.py` |
| Testy scalenia (2 próby) | `kod/scalanie/testy/test_zwiaz_obszary.py` |
| Opis trasy | `dokumentacja/WYSZUKIWARKA.md` |

`pytest kod` — 44 próby, wszystkie zielone. `ruff check --select F,E9,B` — czysto.

## Na czym to stoi

`wlasciwe(baza, teryt)` składa odpowiedź z trzech torów o malejącej pewności.
Podstawa i pewność są przy każdej karcie, nie w przypisie do całości.

| Podstawa | Skąd | Pewność | Czego dotyczy |
|---|---|---|---|
| `właściwość miejscowa` | wpis w `wlasciwosc` o kodzie gminy, powiatu albo województwa | `wysoka` | sądy i prokuratury wszystkich szczebli, US, USC, urząd gminy, starostwo, WSA, RDOŚ, urząd wojewódzki, marszałkowski, IAS, UCS, NFZ, kuratorium, WINB, WSSE |
| `powiązanie` | rola `właściwa dla obszaru` / `właściwa dla siedziby` przy karcie gminy; komornicy przez `jednostka_nadrzedna_id` sądu rejonowego | `średnia` | organy dochodzące odesłaniem, komornicy rewiru |
| `zgodność TERYT` | człon powiatowy kodu siedziby | `niska` | PINB, PSSE, PUP, ZUS, KRUS |

Rozkład na próbie 300 losowych gmin: 5 925 przypisań o pewności wysokiej,
2 375 średniej, 1 168 niskiej.

Tor trzeci ma **zamknięty** wykaz rodzajów (`RODZAJE_POWIATOWE`). To jedyne
organy, dla których obszarem właściwości jest z ustawy powiat ich siedziby —
dopuszczenie do tego toru czegokolwiek innego zamieniłoby go w dobór po
odległości, czyli dokładnie to, czego zlecenie zabrania.

### Odwzorowanie kodu TERYT części gminy

Siódma cyfra kodu nazywa rodzaj jednostki. Adresy instytucji bywają zapisane
kodem części gminy, a wpisy o właściwości — kodem gminy. `sprowadz_do_gminy`
sprowadza 4 i 5 (miasto i obszar wiejski gminy miejsko-wiejskiej) do 3, a 8 i 9
(dzielnica, delegatura) do jedynej gminy swojego powiatu. To odwzorowanie
z budowy kodu, nie domysł. Bez niego warszawski kod pocztowy wskazywał dziewięć
„różnych gmin", a 261 kodów gminnych z adresów nie trafiało w żaden obszar.

## Zadanie 3 — zasięg roli „właściwa dla siedziby"

Zapytanie kontrolne: rodzajów, które mają w `wlasciwosc` obszar gminny, jest
**jedenaście**, a rola prowadziła do **sześciu**. Przyczyną był zamknięty wykaz
`RODZAJE_WLASCIWE` w `scal_bazy.py`. Zastąpiła go funkcja `rodzaje_wlasciwe`,
która czyta wykaz z bazy i dokłada rodzaje spoza wykazu porządkującego na
koniec. Doszło pięć rodzajów: **sądy okręgowe, prokuratury okręgowe,
prokuratury regionalne, sądy apelacyjne, urzędy dzielnic**. Sufit odesłań na
kartę podniesiony z 12 do 24 (`SUFIT_ODESLAN`) — dawny ucinał wykaz w dużym
mieście dokładnie na rodzajach, które właśnie doszły.

**To zmiana w warstwie scalenia, nie w bazie wydanej.** Nowe odesłania pojawią
się przy najbliższym przebiegu `zloz_baze.sh`; zlecenie zabrania wdrożeń, więc
go nie uruchamiałem. Trasa `/wlasciwe` działa na bazie bieżącej niezależnie od
tego — tor pierwszy czyta `wlasciwosc` wprost, z pominięciem roli.

## Zadanie 4 — kod pocztowy → TERYT

**Wiarygodnego źródła nie znalazłem.** `dane.gov.pl` nie ma zbioru kodów
pocztowych (sprawdzone przez API katalogu); rejestr TERYT/SIMC nie niesie
kodów pocztowych, bo podział pocztowy jest niezależny od podziału
terytorialnego, a urzędowy spis PNA Poczty Polskiej nie jest zbiorem otwartym.
Zgodnie z zapisem zlecenia mapowanie powstaje z bazy: `karty.kod_pocztowy`
zestawione z `teryt_jednostki`, a w jego braku z `teryt_siedziby`.

Pokrycie i niepewność:

- **4 768 kodów pocztowych** — wobec około 26 tysięcy kodów w obiegu, czyli
  rzędu 18 %. Zna wyłącznie kody, pod którymi jakaś instytucja ma siedzibę.
- **2 480 z 2 481 gmin** obecnych w `wlasciwosc` jest osiągalnych którymś
  kodem. Luka dotyczy kodów, nie gmin.
- **273 kody (5,7 %) prowadzą do więcej niż jednej gminy.** Takie zapytanie
  wraca z `niejednoznaczne: true` i samym wykazem kandydatów — bez organów.
- **Niepewność główna: kod nierozpoznany to nie kod nieistniejący.** Odpowiedź
  mówi wtedy „nie odnaleziono gminy", a nie „nie ma takiego kodu".
- **Niepewność druga: jednoznaczność bywa pozorna.** Kod, pod którym baza zna
  jedną instytucję, dostaje jedną gminę, choć w rzeczywistości może sięgać
  sąsiedniej. Mapowanie z 4 768 adresów nie ma jak tego zobaczyć. Dlatego
  odpowiedź zawsze podaje, której gminy użyto — użytkownik ma szansę
  zaprzeczyć.

Zalecenie: wykaz PNA wprowadzić osobnym zasileniem, gdy będzie źródło. Moduł
jest na to gotowy — wymieni się samo ciało `gminy_wedle_kodu`.

## Czego świadomie nie zrobiłem

- **Nie zgaduję właściwości po odległości ani po nazwie miasta.** Rodzaj bez
  podstawy wraca w `brak_danych` z przyczyną.
- **Samorządowe kolegia odwoławcze — pustka dla każdej gminy w kraju.** Baza ma
  49 kart SKO i zero wpisów o ich obszarze. Właściwość SKO wynika
  z rozporządzenia Prezesa Rady Ministrów, którego w bazie nie ma. Wiązanie ich
  po województwie byłoby fałszem: granice okręgów SKO nie pokrywają się
  z granicami województw.
- **Nie rozstrzygam podziału wewnątrz dużego miasta.** Gdy gminie odpowiada
  kilka sądów rejonowych albo urzędów skarbowych, wszystkie dostają uwagę
  `UWAGA_PODZIAL`: podział idzie wedle dzielnic i ulic, a baza granicy nie zna.
  Wskazanie jednego byłoby zgadnięciem o cenie terminu.
- **Nie ruszałem obszaru `zakres spraw`** (377 wpisów) ani obszaru `kraj`
  (1 wpis, wyspecjalizowany urząd skarbowy) — to właściwość rzeczowa, nie
  miejscowa, i miesza się z pytaniem „co jest właściwe dla mojego adresu".
- **Nie uruchamiałem scalenia ani wdrożenia.**

## Granice poprawności wyniku

1. **Pewność `wysoka` znaczy „zgodnie z tym, co baza przepisała z wykazów", nie
   „zgodnie z rozporządzeniem".** Wpisy w `wlasciwosc` pochodzą z warstwy
   zastanej; jeżeli tam jest błąd albo wykaz jest sprzed nowelizacji, tor
   pierwszy go powtórzy. Metryka bazy podaje `stan_na` i jest w każdej
   odpowiedzi.
2. **Pewność `niska` nie zastępuje sprawdzenia.** Przypisanie z członu
   powiatowego kodu siedziby opiera się na tym, że organ powiatowy siedzi we
   własnym powiecie. Zwykle tak jest, ale zdarzają się inspektoraty wspólne dla
   dwóch powiatów i takiego przypadku ten tor nie rozpozna.
3. **ZUS jest szczególnie zawodny.** Wykaz obejmuje jednostki ZUS z powiatu,
   a oddział właściwy dla sprawy bywa w innym powiecie — właściwość ZUS idzie
   za miejscem zamieszkania ubezpieczonego wedle rozporządzenia, którego baza
   nie ma. Stosowna uwaga jest przy każdej karcie ZUS.
4. **Komornik: rewir to obszar sądu rejonowego, przy którym działa.** Wierzyciel
   ma prawo wyboru komornika poza rewirem (art. 10 u.k.s.), więc wykaz jest
   podpowiedzią, nie ograniczeniem. Uwaga przy karcie.
5. **Braki są nierówne.** Na próbie 300 gmin: USC brak dla 35, prokuratura
   okręgowa dla 17, PUP dla 59, PSSE dla 72, KRUS dla 91. Wykaz braków wraca
   z każdą odpowiedzią — użytkownik widzi, czego mu nie podano.

## Trasa `/wlasciwe`

```
GET /wlasciwe?teryt=0201022      komplet dla gminy o tym kodzie
GET /wlasciwe?gmina=Bolesławiec  wykaz gmin tej nazwy albo komplet, gdy jedna
GET /wlasciwe?kod=59-700         jak wyżej, po kodzie pocztowym
```

Zachowuje się jak pozostałe trasy: nieznany parametr to 400 z jego nazwą, brak
wszystkich trzech wskazań to 400 z komunikatem, znak wydawcy dokładany do
odpowiedzi, ETag i gzip jak wszędzie. Zły kod TERYT kończy się 400 z podaniem
otrzymanej wartości. Sprawdzone na bieżącej bazie przez osobny proces na porcie
8799 — usługi produkcyjnej nie dotykałem.
