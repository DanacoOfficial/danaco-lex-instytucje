# Korekty bazy

Korekty to jednorazowe naprawy nanoszone na bazę **po scaleniu**, w ramach
składania wydania. Każda naprawia jedną rodzinę wad wykrytych w audycie —
sklejone adresy, dublety kart, urwane ścieżki odwoławcze, brakujące
identyfikatory. Korekty nie są częścią biegu kwartalnego: bieg odświeża
wyłącznie treść pól i niczego nie naprawia.

Modułów korekt: <!--liczba:moduly-korekt-->29<!--/liczba-->.
Testów korekt: <!--liczba:testy-korekt-->130<!--/liczba-->.
Liczby wstawia `kod/dokumentacja/odswiez_liczby.py` z drzewa plików — nie
wpisuj ich ręcznie.

## Kontrakt modułu

Każdy moduł korekty wystawia dwie funkcje o stałych sygnaturach:

```python
def zastosuj(baza) -> dict:
    """Nanosi poprawkę na otwartą bazę i zwraca liczby do dziennika."""

def sprawdz(baza) -> list[str]:
    """Zwraca wykaz zastrzeżeń pozostałych po korekcie; pusty, gdy czysto."""
```

- **`baza`** to otwarte połączenie `sqlite3` do bazy składanej. Moduł operuje
  na niej wprost; commit i zamknięcie należą do wołającego (`nanies.py`).
- **`zastosuj` zwraca słownik** {nazwa liczby → wartość}: ile wierszy zmieniono,
  ile pól uzupełniono, ile pominięto. Klucze trafiają do dziennika wydania, więc
  nazywaj je zwięźle i po polsku.
- **`sprawdz` zwraca listę zastrzeżeń** — krótkich zdań opisujących, co po
  korekcie nadal jest nie tak (np. „rodzaj bez przypisanej grupy: … (12 kart)").
  Pusta lista znaczy: czysto. `sprawdz` niczego nie zmienia w bazie.
- **Naprawiać, nie usuwać** (`WYMAGANIA-STALE.md` 1.1). Zła wartość jest
  ustalana ze źródła i wpisywana poprawna; pustka nie jest wynikiem naprawy.
  Wartości niepotwierdzonej moduł nie zgaduje — zostawia ją do weryfikacji.
- **Bieg powtarzalny.** Drugie `zastosuj` na już poprawionej bazie nie może
  psuć wyniku ani przerywać łańcucha — stąd wstawki `INSERT OR REPLACE`
  i klucze jednoznaczności.

## Kolejność

Korekty wiążą się zależnościami (scalanie porównuje nazwy uporządkowane
wcześniej, ścieżki odwoławcze czytają TERYT ustalony wcześniej), więc kolejność
ma znaczenie. Jedynym źródłem kolejności jest krotka `KOLEJNOSC` w `nanies.py`;
warta części 1 pilnuje, żeby zgadzała się z plikami w tym katalogu (pkt 69).
`nanies.py` jest orkiestratorem — sam nie ma `zastosuj`/`sprawdz`.

## Wspólny rejestr

Atrybuty rodzaju (grupa katalogowa, typ w Katalogu Podmiotów Publicznych)
moduły biorą z rejestru rodzajów `kod/rodzaje/rejestr.py`, nie z własnych kopii
(pkt 74). Nowy rodzaj albo zmianę grupy wpisuje się tam, raz.

## Jak dodać moduł

1. Nowy plik `kod/korekty/<nazwa>.py` z `zastosuj` i `sprawdz`.
2. Wpis w `KOLEJNOSC` w `nanies.py` we właściwym miejscu zależności.
3. Test w `kod/korekty/testy/` na bazie syntetycznej z `conftest.py`.
4. `odswiez_liczby.py` przeliczy liczby modułów i testów w tym pliku.
