# Danaco LEX Institutions: Przegląd architektury

Schemat pokazuje główne części produktu i kierunek żądań. Pomija hosty, adresy i szczegóły realizacji. Opis części zawiera [wersja angielska](architecture.md).

```mermaid
flowchart LR
    U([Użytkownik])
    C0["Pobieranie"]
    C1["Składanie"]
    C2["Aktualizacja"]
    C3["Usługa"]
    U --> C0
    C0 --> C1
    C0 --> C2
    C0 --> C3
```

Części produktu:

- Pobieranie
- Składanie
- Aktualizacja
- Usługa
