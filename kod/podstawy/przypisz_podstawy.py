"""Powiązanie kart z aktami, które ustalają siedzibę i obszar ich właściwości.

Prawnik ma móc zacytować, dlaczego dany sąd jest właściwy, a nie tylko
zobaczyć, że jest. Wiązanie idzie więc przez treść aktu: z tekstu ogłoszonego
w Dzienniku Ustaw wypisujemy organy, które akt wymienia z nazwy, i wiążemy
kartę tylko wtedy, gdy jej nazwa odpowiada nazwie z aktu. Karta, której akt
nie wymienia, zostaje bez podstawy i trafia do wykazu luk — odesłanie zgadnięte
z rodzaju karty byłoby gorsze niż jego brak.

Akt o statusie innym niż obowiązujący nie wchodzi do bazy w ogóle: karta
odsyłająca do uchylonego rozporządzenia myli mocniej niż karta bez odesłania.
"""

import argparse
import datetime
import json
import os
import re
import sqlite3
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eli  # noqa: E402
import wypis  # noqa: E402

SCHEMAT = """
CREATE TABLE IF NOT EXISTS podstawy_prawne (
    instytucja_id INTEGER NOT NULL,
    eli TEXT NOT NULL,
    jednostka_redakcyjna TEXT NOT NULL DEFAULT '',
    tytul TEXT, adres_publikacyjny TEXT, rocznik INTEGER, pozycja INTEGER,
    data_ogloszenia TEXT, data_wejscia_w_zycie TEXT, zrodlo_daty TEXT,
    status TEXT, w_mocy INTEGER, tekst_jednolity_dla TEXT,
    zakres TEXT, nazwa_w_akcie TEXT, pobrano TEXT,
    PRIMARY KEY (instytucja_id, eli, jednostka_redakcyjna)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS i_podst_inst ON podstawy_prawne(instytucja_id);
"""

SIEDZIBA_I_OBSZAR = "siedziba i obszar właściwości"
OBSZAR = "obszar właściwości"

# Akt, wykaz rodzajów kart, na których go szukamy, parser wykazu i zakres
# powiązania. Rodzaje zawężają dobór, żeby nazwa z aktu nie trafiła w kartę
# z innej gałęzi katalogu o zbieżnym brzmieniu.
AKTY = (
    {
        "eli": "DU/2026/492",
        "rodzaje": ("Sądy apelacyjne", "Sądy okręgowe", "Sądy rejonowe"),
        "wypis": "sady_powszechne",
        "zakres": SIEDZIBA_I_OBSZAR,
    },
    {
        "eli": "DU/2026/351",
        "rodzaje": ("Prokuratury regionalne", "Prokuratury okręgowe", "Prokuratury rejonowe"),
        "wypis": "prokuratury",
        "zakres": SIEDZIBA_I_OBSZAR,
    },
    {
        "eli": "DU/2024/785",
        "rodzaje": ("Sądy Administracyjne",),
        "wypis": "sady_administracyjne",
        "zakres": SIEDZIBA_I_OBSZAR,
    },
    {
        "eli": "DU/2022/361",
        "rodzaje": ("Urzędy skarbowe",),
        "wypis": "urzedy_skarbowe",
        "zakres": SIEDZIBA_I_OBSZAR,
    },
    {
        "eli": "DU/2026/395",
        "rodzaje": ("Urzędy skarbowe",),
        "wypis": "zmiana_urzedu_skarbowego",
        "zakres": OBSZAR,
    },
)

DIAKRYTYKI = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
SKROT_NAD = re.compile(r"\bn\.\s*")


def klucz_nazwy(nazwa):
    """Postać porównawcza nazwy: bez znaków diakrytycznych i niealfanumerycznych.

    Znaki niealfanumeryczne odpadają celowo. Skład Dziennika Ustaw łamie nazwy
    na dywizie („Warszawa-Śródmieście"), a po wydobyciu tekstu z PDF-u nie
    zawsze da się odróżnić dywiz nazwy własnej od znaku przeniesienia wyrazu —
    porównanie bez tych znaków omija to rozstrzygnięcie. Skrót „n." w nazwach
    miejscowości („Nakło n. Notecią") rozwijamy, bo karta niesie pełny zapis.
    """
    tekst = SKROT_NAD.sub("nad ", (nazwa or "").lower())
    tekst = unicodedata.normalize("NFKD", tekst.translate(DIAKRYTYKI))
    return re.sub(r"[^0-9a-z]", "", tekst.encode("ascii", "ignore").decode("ascii"))


def metadane_aktu(eli_id, katalog_pamieci, api=None, odswiez=False):
    """Metadane aktu sprowadzone do pól, które zapisujemy przy karcie."""
    dane = eli.metadane(eli_id, katalog_pamieci, api=api, odswiez=odswiez)
    jednolity = dane.get("references", {}).get("Tekst jednolity dla aktu") or []
    return {
        "eli": eli_id,
        "tytul": dane.get("title"),
        "adres_publikacyjny": dane.get("displayAddress"),
        "rocznik": dane.get("year"),
        "pozycja": dane.get("pos"),
        "data_ogloszenia": dane.get("promulgation"),
        "data_wejscia_w_zycie": dane.get("entryIntoForce"),
        "zrodlo_daty": "API ELI" if dane.get("entryIntoForce") else None,
        "status": dane.get("status"),
        "w_mocy": 1 if dane.get("inForce") == "IN_FORCE" else 0,
        "tekst_jednolity_dla": jednolity[0].get("id") if jednolity else None,
    }


def karty_wedle_rodzaju(baza, rodzaje):
    """Karty wskazanych rodzajów w postaci: klucz nazwy → wykaz identyfikatorów."""
    wykaz = {}
    pytajniki = ",".join("?" * len(rodzaje))
    for ident, nazwa in baza.execute(
        "SELECT id, nazwa FROM karty WHERE rodzaj IN (%s)" % pytajniki, tuple(rodzaje)
    ):
        wykaz.setdefault(klucz_nazwy(nazwa), []).append(ident)
    return wykaz


def przypisz(baza, katalog_pamieci, api=None, tika=None, odswiez=False, pobrano=None):
    """Buduje tabelę `podstawy_prawne` od nowa i zwraca sprawozdanie z przebiegu."""
    pobrano = pobrano or datetime.date.today().isoformat()
    baza.executescript(SCHEMAT)
    baza.execute("DELETE FROM podstawy_prawne")
    sprawozdanie = {"akty": [], "luki": {}}

    for opis in AKTY:
        metryka = metadane_aktu(opis["eli"], katalog_pamieci, api=api, odswiez=odswiez)
        zapis = {
            "eli": opis["eli"],
            "tytul": metryka["tytul"],
            "status": metryka["status"],
            "powiazano": 0,
            "wymieniono": 0,
            "bez_karty": [],
        }
        if not metryka["w_mocy"]:
            zapis["pominieto"] = "akt nie jest w mocy"
            sprawozdanie["akty"].append(zapis)
            continue

        tekst = eli.tekst(opis["eli"], katalog_pamieci, api=api, tika=tika, odswiez=odswiez)
        if not metryka["data_wejscia_w_zycie"]:
            metryka["data_wejscia_w_zycie"] = wypis.wejscie_w_zycie(tekst)
            metryka["zrodlo_daty"] = "treść aktu" if metryka["data_wejscia_w_zycie"] else None

        wymienione = getattr(wypis, opis["wypis"])(tekst)
        zapis["wymieniono"] = len(wymienione)
        karty = karty_wedle_rodzaju(baza, opis["rodzaje"])
        trafione = set()

        for nazwa, jednostka in sorted(wymienione.items()):
            identyfikatory = karty.get(klucz_nazwy(nazwa))
            if not identyfikatory:
                zapis["bez_karty"].append(nazwa)
                continue
            trafione.add(klucz_nazwy(nazwa))
            for ident in identyfikatory:
                baza.execute(
                    """
                    INSERT OR REPLACE INTO podstawy_prawne (
                        instytucja_id, eli, jednostka_redakcyjna, tytul, adres_publikacyjny,
                        rocznik, pozycja, data_ogloszenia, data_wejscia_w_zycie, zrodlo_daty,
                        status, w_mocy, tekst_jednolity_dla, zakres, nazwa_w_akcie, pobrano
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        ident, opis["eli"], jednostka, metryka["tytul"],
                        metryka["adres_publikacyjny"], metryka["rocznik"], metryka["pozycja"],
                        metryka["data_ogloszenia"], metryka["data_wejscia_w_zycie"],
                        metryka["zrodlo_daty"], metryka["status"], metryka["w_mocy"],
                        metryka["tekst_jednolity_dla"], opis["zakres"], nazwa, pobrano,
                    ),
                )
                zapis["powiazano"] += 1

        if opis["wypis"] != "zmiana_urzedu_skarbowego":
            brakujace = [
                _nazwa_karty(baza, wykaz[0])
                for kluczyk, wykaz in karty.items() if kluczyk not in trafione
            ]
            if brakujace:
                sprawozdanie["luki"][opis["eli"]] = sorted(brakujace)
        sprawozdanie["akty"].append(zapis)

    baza.commit()
    return sprawozdanie


def _nazwa_karty(baza, ident):
    wiersz = baza.execute("SELECT nazwa FROM karty WHERE id = ?", (ident,)).fetchone()
    return wiersz[0] if wiersz else str(ident)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baza", help="kopia robocza bazy instytucji")
    parser.add_argument("--pamiec", required=True, help="katalog pamięci podręcznej aktów")
    parser.add_argument("--api", default=None, help="adres API ELI (domyślnie DANACO_ELI_API)")
    parser.add_argument("--tika", default=None, help="ścieżka do tika-app (domyślnie DANACO_TIKA)")
    parser.add_argument("--odswiez", action="store_true", help="pomiń pamięć podręczną")
    parser.add_argument("--sprawozdanie", default=None, help="plik JSON ze sprawozdaniem")
    dane = parser.parse_args()

    baza = sqlite3.connect(dane.baza)
    sprawozdanie = przypisz(
        baza, dane.pamiec, api=dane.api, tika=dane.tika, odswiez=dane.odswiez
    )
    baza.close()

    for akt in sprawozdanie["akty"]:
        print("%-12s wymieniono %4d, powiązano %4d kart%s"
              % (akt["eli"], akt["wymieniono"], akt["powiazano"],
                 "  [%s]" % akt["pominieto"] if akt.get("pominieto") else ""))
        for nazwa in akt["bez_karty"]:
            print("    w akcie, bez karty: %s" % nazwa)
    for eli_id, nazwy in sprawozdanie["luki"].items():
        for nazwa in nazwy:
            print("    karta bez podstawy (%s): %s" % (eli_id, nazwa))
    if dane.sprawozdanie:
        with open(dane.sprawozdanie, "w", encoding="utf-8") as plik:
            json.dump(sprawozdanie, plik, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
