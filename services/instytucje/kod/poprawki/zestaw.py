"""Zapis zestawu zmian w formacie z WYMAGANIA-STALE.md (rozdz. 7).

Część 5 wytwarza poprawki danych jako zestawy zmian, nie zmienia bazy wprost.
Zestaw stosuje część 4 w źródle prawdy. Jeden wiersz JSONL to jedna zmiana
jednego pola jednej pozycji:

    {"id_zmiany","tabela","klucz","pole","przed","po",
     "zrodlo_domena","dowod","ustalono","autor","uwagi"}

* `klucz`  — wartość klucza głównego wiersza (dla `karty` to `id`).
* `przed`  — wartość zastana (pusta dozwolona tylko przy dopisaniu nowego
             wiersza, np. nowy tryb w `terminy_zaskarzenia`).
* `po`     — wartość docelowa; nigdy pusta (zakaz podmian na pustkę).
* `dowod`  — cytat i adres źródła, z którego wartość ustalono.

Reguła Operatora: naprawiać, nie usuwać; nie zgadywać. Wartości niepewne nie
trafiają do zestawu, tylko do wykazu do weryfikacji (`wykaz`).
"""

import datetime
import json
import os

AUTOR = "czesc-5"


def _teraz():
    return datetime.date.today().isoformat()


class Zestaw:
    """Bufor zmian jednej pozycji planu, zapisywany jako plik JSONL."""

    def __init__(self, pozycja, autor=AUTOR):
        self.pozycja = pozycja
        self.autor = autor
        self.wiersze = []
        self._licznik = 0

    def dodaj(self, tabela, klucz, pole, przed, po, zrodlo_domena, dowod,
              ustalono=None, uwagi=""):
        """Dopisuje jedną zmianę pola. Pusta wartość `po` jest zabroniona."""
        if po is None or str(po).strip() == "":
            raise ValueError(
                f"pozycja {self.pozycja}: pusta wartość docelowa dla "
                f"{tabela}.{pole} klucz {klucz} — zakaz podmian na pustkę")
        self._licznik += 1
        self.wiersze.append({
            "id_zmiany": f"p{self.pozycja}-{self._licznik:06d}",
            "tabela": tabela,
            "klucz": str(klucz),
            "pole": pole,
            "przed": "" if przed is None else str(przed),
            "po": str(po),
            "zrodlo_domena": zrodlo_domena,
            "dowod": dowod,
            "ustalono": ustalono or _teraz(),
            "autor": self.autor,
            "uwagi": uwagi,
        })

    def zapisz(self, katalog):
        """Zapisuje zestaw do `<katalog>/zestaw-p<pozycja>.jsonl`. Zwraca ścieżkę."""
        os.makedirs(katalog, exist_ok=True)
        sciezka = os.path.join(katalog, f"zestaw-p{self.pozycja}.jsonl")
        with open(sciezka, "w", encoding="utf-8") as f:
            for w in self.wiersze:
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
        return sciezka

    def __len__(self):
        return len(self.wiersze)


class Wykaz:
    """Pozycje do ręcznej weryfikacji — czego nie dało się ustalić i czego szukano."""

    def __init__(self, pozycja):
        self.pozycja = pozycja
        self.wiersze = []

    def dodaj(self, tabela, klucz, pole, wartosc_zastana, czego_szukano, uwagi=""):
        self.wiersze.append({
            "tabela": tabela,
            "klucz": str(klucz),
            "pole": pole,
            "wartosc_zastana": "" if wartosc_zastana is None else str(wartosc_zastana),
            "czego_szukano": czego_szukano,
            "uwagi": uwagi,
        })

    def zapisz(self, katalog):
        os.makedirs(katalog, exist_ok=True)
        sciezka = os.path.join(katalog, f"wykaz-p{self.pozycja}.jsonl")
        with open(sciezka, "w", encoding="utf-8") as f:
            for w in self.wiersze:
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
        return sciezka

    def __len__(self):
        return len(self.wiersze)
