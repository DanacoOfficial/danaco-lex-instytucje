"""Ścieżki odwoławcze służb, inspekcji i jednostek podległych organom wojewódzkim.

Wzór jest w tych rodzajach jeden: organ powiatowy albo równorzędny wydaje
decyzję, a organem wyższego stopnia jest jego odpowiednik wojewódzki
(art. 127 § 2 k.p.a.), po czym otwiera się droga sądowoadministracyjna —
skarga do wojewódzkiego sądu administracyjnego i skarga kasacyjna do NSA.
Poprzednia warstwa tych rodzajów nie objęła, bo organu wojewódzkiego nie dało
się wskazać hierarchią zapisaną w bazie: pole `jednostka_nadrzedna_id` niesie
tam organ prowadzący albo krajowy, a nie organ odwoławczy — komenda powiatowa
PSP ma wpisane starostwo, powiatowy inspektorat weterynarii od razu Główny
Inspektorat. Dlatego odpowiednik wojewódzki dobieramy sami, po kodzie TERYT
województwa.

Straż gminna stoi osobno: nie wydaje decyzji administracyjnych, a jej
zasadniczym rozstrzygnięciem jest mandat karny. Odmowa przyjęcia mandatu
przenosi sprawę do sądu rejonowego (art. 99 k.p.w.) — i tylko to wpisujemy,
bo droga administracyjna tu nie biegnie.
"""

from typing import Any

from kod.korekty.sciezki_odwolawcze import RODZAJ_NSA, RODZAJ_WSA, _organ_krajowy, _organy_wojewodzkie

PEWNOSC_PRZEPIS = "z przepisu"
PEWNOSC_ZALEZNA = "zależne od rodzaju sprawy"

PODSTAWA_WSA = "art. 3 § 2 pkt 1 i art. 13 § 2 p.p.s.a."
PODSTAWA_NSA = "art. 173 § 1 p.p.s.a."
PODSTAWA_MANDAT = "art. 99 k.p.w."

# rodzaj karty → (wzorzec nazwy organu wojewódzkiego, wzorce nazw kart, które
# same są organem wojewódzkim albo krajowym i ścieżki nie dostają, podstawa,
# tryb, pewność)
REGULY: tuple[dict[str, Any], ...] = (
    {
        "rodzaj": "Inspektoraty weterynarii",
        "wojewodzki": "Wojewódzki Inspektorat Weterynarii%",
        "pomijane": ("Wojewódzki", "Graniczny"),
        "podstawa": "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 2"
                    " ustawy o Inspekcji Weterynaryjnej",
        "tryb": "odwolanie_kpa",
        "pewnosc": PEWNOSC_PRZEPIS,
    },
    {
        "rodzaj": "Komendy Państwowej Straży Pożarnej",
        "wojewodzki": "Komenda Wojewódzka Państwowej Straży Pożarnej%",
        "pomijane": ("Wojewódzka",),
        "podstawa": "art. 127 § 2 k.p.a. w związku z art. 11a ust. 1"
                    " ustawy o Państwowej Straży Pożarnej",
        "tryb": "odwolanie_kpa",
        "pewnosc": PEWNOSC_PRZEPIS,
    },
    {
        "rodzaj": "Jednostki Policji — komendy powiatowe i komisariaty",
        "wojewodzki": "Komenda Wojewódzka Policji%",
        "pomijane": ("Wojewódzka", "Stołeczna"),
        "podstawa": "art. 127 § 2 k.p.a. w związku z art. 6 ust. 1"
                    " ustawy o Policji",
        "tryb": "odwolanie_kpa",
        "pewnosc": PEWNOSC_ZALEZNA,
    },
    {
        # Nadleśnictwo wskazuje swoją dyrekcję regionalną wprost w polu
        # jednostki nadrzędnej, a dyrekcje nie mają w bazie kodu TERYT —
        # zasięg dyrekcji i tak nie pokrywa się z województwem.
        "rodzaj": "Nadleśnictwa",
        "wojewodzki": None,
        "nadrzedna": "Regionalne Dyrekcje Lasów Państwowych",
        "pomijane": (),
        "podstawa": "art. 127 § 2 k.p.a. w związku z art. 35 ust. 2"
                    " ustawy o lasach",
        "tryb": "odwolanie_kpa",
        "pewnosc": PEWNOSC_ZALEZNA,
    },
)

# Szczebel wojewódzki sam też rozstrzyga, a organem wyższego stopnia jest wtedy
# organ krajowy. Wzorzec nazwy wskazuje karty, których reguła dotyczy, i kartę
# organu krajowego.
REGULY_KRAJOWE: tuple[dict[str, Any], ...] = (
    {
        "rodzaj": "Inspektoraty weterynarii",
        "wzorzec": "Wojewódzki Inspektorat Weterynarii%",
        "krajowy": "Główny Inspektorat Weterynarii%",
        "podstawa": "art. 127 § 2 k.p.a. w związku z art. 5 ust. 1 pkt 1"
                    " ustawy o Inspekcji Weterynaryjnej",
        "pewnosc": PEWNOSC_PRZEPIS,
    },
    {
        "rodzaj": "Inspektoraty ochrony roślin i nasiennictwa",
        "wzorzec": "Wojewódzki Inspektorat Ochrony Roślin%",
        "krajowy": "Główny Inspektorat Ochrony Roślin%",
        "podstawa": "art. 127 § 2 k.p.a. w związku z art. 78 ust. 1 ustawy"
                    " o ochronie roślin przed agrofagami",
        "pewnosc": PEWNOSC_PRZEPIS,
    },
)

RODZAJ_STRAZ = "Straże gminne i miejskie"
RODZAJ_SR = "Sądy rejonowe"


def _wojewodzkie(baza, wzorzec):
    """Dwie pierwsze cyfry TERYT → karta organu wojewódzkiego o tej nazwie."""
    wynik = {}
    for kartoteka, nazwa, teryt_j, teryt_s in baza.execute(
        "SELECT id, nazwa, teryt_jednostki, teryt_siedziby FROM karty"
        " WHERE nazwa LIKE ?", (wzorzec,)
    ):
        kod = ((teryt_j or teryt_s) or "").strip()[:2]
        if len(kod) == 2 and kod not in wynik:
            wynik[kod] = (kartoteka, nazwa)
    return wynik


def _sady_rejonowe(baza):
    """TERYT obszaru właściwości → karta sądu rejonowego, z kluczem skróconym."""
    wynik = {}
    for teryt, kartoteka, nazwa in baza.execute(
        "SELECT w.teryt, k.id, k.nazwa FROM wlasciwosc AS w"
        " JOIN karty AS k ON k.id = w.instytucja_id"
        " WHERE k.rodzaj = ? AND w.teryt <> ''", (RODZAJ_SR,)
    ):
        pelny = (teryt or "").strip()
        for dlugosc in (7, 6, 4):
            klucz = pelny[:dlugosc]
            if len(klucz) == dlugosc and klucz not in wynik:
                wynik[klucz] = (kartoteka, nazwa)
    return wynik


def _dobierz(tablica, teryt, dlugosci):
    kod = (teryt or "").strip()
    for dlugosc in dlugosci:
        trafienie = tablica.get(kod[:dlugosc])
        if trafienie:
            return trafienie
    return None


def _kroki(baza):
    sady_administracyjne = _organy_wojewodzkie(baza, RODZAJ_WSA)
    nsa = _organ_krajowy(baza, RODZAJ_NSA)
    rejonowe = _sady_rejonowe(baza)

    wiersze: list = []
    bez_organu: dict = {}

    for regula in REGULY:
        wojewodzkie = _wojewodzkie(baza, regula["wojewodzki"]) if regula["wojewodzki"] else {}
        for kartoteka, nazwa, teryt_j, teryt_s, nadrzedna_id, nadrzedna_nazwa, \
                nadrzedna_rodzaj in baza.execute(
            "SELECT k.id, k.nazwa, k.teryt_jednostki, k.teryt_siedziby,"
            " n.id, n.nazwa, n.rodzaj FROM karty AS k"
            " LEFT JOIN karty AS n ON n.id = k.jednostka_nadrzedna_id"
            " WHERE k.rodzaj = ?", (regula["rodzaj"],)
        ).fetchall():
            if any(slowo in (nazwa or "") for slowo in regula["pomijane"]):
                continue
            teryt = teryt_j or teryt_s
            if regula.get("nadrzedna"):
                organ = (nadrzedna_id, nadrzedna_nazwa) \
                    if nadrzedna_rodzaj == regula["nadrzedna"] else None
            else:
                organ = _dobierz(wojewodzkie, teryt, (2,))
            if organ is None:
                bez_organu[regula["rodzaj"]] = bez_organu.get(regula["rodzaj"], 0) + 1
                continue
            wiersze.append((kartoteka, 1, 1, None, regula["tryb"], organ[0], organ[1],
                            regula["podstawa"], regula["pewnosc"], None))
            sad = _dobierz(sady_administracyjne, teryt, (2,))
            if sad is None:
                continue
            wiersze.append((kartoteka, 1, 2, None, "skarga_wsa", sad[0], sad[1],
                            PODSTAWA_WSA, regula["pewnosc"], None))
            if nsa:
                wiersze.append((kartoteka, 1, 3, None, "skarga_kasacyjna_nsa", nsa[0],
                                nsa[1], PODSTAWA_NSA, regula["pewnosc"], None))

    for regula in REGULY_KRAJOWE:
        krajowy = baza.execute(
            "SELECT id, nazwa FROM karty WHERE nazwa LIKE ? LIMIT 1",
            (regula["krajowy"],)).fetchone()
        if krajowy is None:
            continue
        for kartoteka, teryt_j, teryt_s in baza.execute(
            "SELECT id, teryt_jednostki, teryt_siedziby FROM karty"
            " WHERE rodzaj = ? AND nazwa LIKE ?",
            (regula["rodzaj"], regula["wzorzec"])
        ).fetchall():
            wiersze.append((kartoteka, 1, 1, None, "odwolanie_kpa", krajowy[0],
                            krajowy[1], regula["podstawa"], regula["pewnosc"], None))
            sad = _dobierz(sady_administracyjne, teryt_j or teryt_s, (2,))
            if sad is None:
                continue
            wiersze.append((kartoteka, 1, 2, None, "skarga_wsa", sad[0], sad[1],
                            PODSTAWA_WSA, regula["pewnosc"], None))
            if nsa:
                wiersze.append((kartoteka, 1, 3, None, "skarga_kasacyjna_nsa", nsa[0],
                                nsa[1], PODSTAWA_NSA, regula["pewnosc"], None))

    for kartoteka, _nazwa, teryt_j, teryt_s in baza.execute(
        "SELECT id, nazwa, teryt_jednostki, teryt_siedziby FROM karty WHERE rodzaj = ?",
        (RODZAJ_STRAZ,),
    ).fetchall():
        sad = _dobierz(rejonowe, teryt_j or teryt_s, (7, 6, 4))
        if sad is None:
            bez_organu[RODZAJ_STRAZ] = bez_organu.get(RODZAJ_STRAZ, 0) + 1
            continue
        wiersze.append((kartoteka, 1, 1, "odmowa przyjęcia mandatu karnego",
                        "zadanie_skierowania_wniosku_o_ukaranie", sad[0], sad[1],
                        PODSTAWA_MANDAT, PEWNOSC_PRZEPIS,
                        "straż kieruje wtedy wniosek o ukaranie do sądu"))
    return wiersze, bez_organu


def zastosuj(baza):
    wiersze, bez_organu = _kroki(baza)
    baza.executemany(
        "INSERT OR REPLACE INTO sciezki_odwolawcze"
        " (instytucja_id, wariant, krok, warunek, tryb, organ_id, organ_nazwa,"
        "  podstawa_prawna, pewnosc, uwaga)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", wiersze)
    liczby = {"krokow": len(wiersze), "kart": len({w[0] for w in wiersze})}
    liczby.update({"bez_organu_" + r.split()[0].lower(): n for r, n in bez_organu.items()})
    return liczby


def sprawdz(baza):
    uwagi = []
    rodzaje = dict.fromkeys(
        [r["rodzaj"] for r in REGULY]
        + [r["rodzaj"] for r in REGULY_KRAJOWE] + [RODZAJ_STRAZ])
    for rodzaj in rodzaje:
        bez = baza.execute(
            "SELECT COUNT(*) FROM karty k WHERE k.rodzaj = ? AND NOT EXISTS"
            " (SELECT 1 FROM sciezki_odwolawcze s WHERE s.instytucja_id = k.id)",
            (rodzaj,)).fetchone()[0]
        if bez:
            uwagi.append("%s bez ścieżki: %d" % (rodzaj, bez))
    return uwagi
