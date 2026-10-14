"""Tożsamość terytorialna jednostek i scalanie kart tej samej instytucji.

Kolumna `karty.teryt_siedziby` niesie identyfikator gminy, na której obszarze
leży miejscowość siedziby, a nie identyfikator samej jednostki. Dla gminy
miejskiej i wiejskiej o wspólnej nazwie oba urzędy dostają ten sam kod, więc
łączenie po TERYT zawodzi. Korekta dopisuje dwie kolumny: `teryt_jednostki`
(TERC jednostki — gmina siedmiocyfrowa, powiat czterocyfrowy) oraz
`teryt_miejscowosci` (identyfikator SIMC miejscowości siedziby). Kolumny
zastanej nie zmienia — jej treść jest poprawna jako TERYT miejscowości, a
zmiana znaczenia istniejącego pola zepsułaby kod, który już je czyta.

Na tak ustalonej tożsamości korekta scala karty tej samej instytucji
pochodzące z dwóch źródeł i z dwóch gałęzi katalogu. Rozstrzyga po TERYT
jednostki, po REGON, a dla sądów rejonowych po nazwie, która jest dla nich
tożsamością ustawową. Karty różniące się TERYT, REGON albo adresem zostają
odrębne.
"""

import collections
import glob
import os
import re
import sqlite3
import unicodedata
# Wykazy TERC i SIMC czyta zwykły ElementTree, bez `defusedxml`. Plik pochodzi
# z eTERYT (GUS) i jest pobierany ręcznie do warstwy roboczej, a narzędzie jest
# ręczne i jednorazowe — nie stoi na żadnej trasie usługi. ElementTree nie
# rozwija encji zewnętrznych, więc zostaje sama „bomba encji”, czyli ryzyko
# wyłącznie ze strony pliku, który Operator sam pobrał z rejestru państwowego.
# Gdyby ten kod miał kiedyś czytać XML z niepewnego źródła — wtedy `defusedxml`.
import xml.etree.ElementTree as ET

KATALOG_WYKAZU = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "kandydat", "pobrania", "teryt",
)
# Nazwa pliku wykazu niesie datę wydania, a wydanie zmienia się co kwartał.
# Wpisana na sztywno sprawiała, że nowsze pobranie było dla modułu niewidoczne
# i trzeba było poprawiać kod, żeby użyć świeższych danych.
WZORZEC_TERC = "TERC_*.xml"
WZORZEC_SIMC = "SIMC_*.xml"


def _najnowszy(katalog, wzorzec):
    """Najświeższy plik wykazu w katalogu albo None, gdy żadnego nie ma."""
    znalezione = sorted(glob.glob(os.path.join(katalog, wzorzec)))
    return znalezione[-1] if znalezione else None

RODZAJE_GMINNE = ("Urzędy gmin", "Urzędy stanu cywilnego")
RODZAJ_POWIATOWY = "Starostwa powiatowe"

# Człon nazwy urzędu wskazujący rodzaj gminy: 1 miejska, 2 wiejska, 3 miejsko-wiejska.
CZLONY_RODZAJU = (
    ("miasta i gminy", "3"),
    ("gminy i miasta", "3"),
    ("miasta", "13"),
    ("miejski", "13"),
    ("miejskiej", "13"),
    ("gminny", "23"),
    ("gminy", "23"),
    ("gminie", "23"),
)
PRZEDROSTEK = re.compile(
    r"^urzad(\s+(stanu cywilnego|miasta i gminy|gminy i miasta|miasta"
    r"|miejskiej|miejski|gminny|gminy|gminie|dzielnicy))?\b"
)
SIEDZIBA = re.compile(r"\s*(z siedziba w|z s w|zs w)\s+.*$")
POLA_TOZSAMOSCI = ("id", "tree", "rodzaj", "nazwa", "nazwa_norm", "nazwa_glowna")


def _bez_ogonkow(tekst):
    tekst = (tekst or "").lower().replace("ł", "l")
    tekst = "".join(
        z for z in unicodedata.normalize("NFD", tekst) if unicodedata.category(z) != "Mn"
    )
    tekst = re.sub(r"[^a-z0-9]+", " ", tekst).strip()
    return re.sub(r"(?<= )sw(?= )", "swietej", tekst)


def _zgodne_pole(pierwsze, drugie):
    """Pola są zgodne, gdy równe albo gdy jedno z nich jest puste."""
    return not pierwsze or not drugie or pierwsze == drugie


def _ta_sama_nazwa(z_wykazu, z_karty):
    """Porównuje nazwę z wykazu z formą z karty, dopuszczając miejscownik."""
    if z_wykazu == z_karty:
        return True
    slowa_wykazu, slowa_karty = z_wykazu.split(), z_karty.split()
    if not slowa_wykazu or len(slowa_wykazu) > len(slowa_karty):
        return False
    for wzor, forma in zip(slowa_wykazu, slowa_karty, strict=False):
        if wzor == forma:
            continue
        wspolne = 0
        while wspolne < len(wzor) and wspolne < len(forma) and wzor[wspolne] == forma[wspolne]:
            wspolne += 1
        prog = 3 if len(wzor) <= 5 else 4
        if wspolne < prog or wspolne < len(wzor) - 3 or wspolne < len(forma) - 3:
            return False
    return True


class Wykaz:
    """Wykaz TERYT wczytany z plików pełnych TERC i SIMC."""

    class Brak(Exception):
        """Wykaz TERYT nie jest na dysku — moduł nie ma z czym porównywać."""

    def __init__(self, katalog=KATALOG_WYKAZU):
        self.wojewodztwa = {}
        self.powiaty = collections.defaultdict(list)
        self.gminy = []
        self.gminy_powiatu = collections.defaultdict(list)
        self.kody = set()
        self.miejscowosci = collections.defaultdict(list)
        # Wykaz GUS bywa niepobrany — waży kilkadziesiąt megabajtów i nie leży
        # w repozytorium. Brak pliku ma zatrzymać ten moduł, a nie cały łańcuch
        # korekt: jedna niepobrana paczka blokowała dotąd wszystkie poprawki.
        terc = _najnowszy(katalog, WZORZEC_TERC)
        simc = _najnowszy(katalog, WZORZEC_SIMC)
        if not terc or not simc:
            raise Wykaz.Brak("%s (%s, %s)" % (katalog, WZORZEC_TERC, WZORZEC_SIMC))
        self._wczytaj_terc(terc)
        self._wczytaj_simc(simc)

    def _wczytaj_terc(self, sciezka):
        for wiersz in ET.parse(sciezka).getroot().iter("row"):
            pole = {z.tag: (z.text or "") for z in wiersz}
            nazwa = _bez_ogonkow(pole["NAZWA"])
            if not pole["POW"]:
                self.wojewodztwa[nazwa] = pole["WOJ"]
                continue
            powiat = pole["WOJ"] + pole["POW"]
            if not pole["GMI"]:
                self.powiaty[nazwa].append(powiat)
                self.kody.add(powiat)
                continue
            if pole["RODZ"] not in "123":
                continue
            kod = powiat + pole["GMI"] + pole["RODZ"]
            self.kody.add(kod)
            self.gminy.append(kod)
            self.gminy_powiatu[powiat].append((kod, nazwa, pole["RODZ"]))

    def _wczytaj_simc(self, sciezka):
        for wiersz in ET.parse(sciezka).getroot().iter("row"):
            pole = {z.tag: (z.text or "") for z in wiersz}
            gmina = pole["WOJ"] + pole["POW"] + pole["GMI"]
            self.miejscowosci[(gmina, _bez_ogonkow(pole["NAZWA"]))].append(pole["SYM"])

    def powiaty_karty(self, karta, nazwa_powiatu, nazwa_wojewodztwa):
        """Kody powiatów wskazane nazwą jednostki albo kolumnami karty."""
        kody = []
        wojewodztwo = self.wojewodztwa.get(
            nazwa_wojewodztwa or _bez_ogonkow(karta["wojewodztwo"])
        )
        for nazwa in (nazwa_powiatu, _bez_ogonkow(karta["powiat"])):
            for kod in self.powiaty.get(nazwa, ()):
                if not wojewodztwo or wojewodztwo == kod[:2]:
                    kody.append(kod)
        return list(dict.fromkeys(kody))


def _rozbior_nazwy(nazwa):
    """Zwraca trzon nazwy, dopuszczalne rodzaje gminy, województwo i powiat."""
    sufiks = re.match(r"^(.*?)\s*\(([^,()]+),\s*([^()]+)\)\s*$", nazwa)
    if sufiks:
        trzon, wojewodztwo, powiat = sufiks.group(1), sufiks.group(2), sufiks.group(3)
    else:
        trzon, wojewodztwo, powiat = nazwa, "", ""
    trzon = SIEDZIBA.sub("", _bez_ogonkow(trzon))
    rodzaje = "123"
    for czlon, dopuszczalne in CZLONY_RODZAJU:
        if re.match(r"^urzad " + czlon + r"\b", trzon):
            rodzaje = dopuszczalne
            break
    trzon = re.sub(r"^we?\s+", "", PRZEDROSTEK.sub("", trzon).strip())
    return trzon, rodzaje, _bez_ogonkow(wojewodztwo), _bez_ogonkow(powiat)


def _teryt_gminy(wykaz, karta):
    """Ustala TERC gminy, której urzędem jest karta."""
    trzon, rodzaje, wojewodztwo, powiat = _rozbior_nazwy(karta["nazwa"])
    # Kolumna `gmina` bywa przepisana z miejscowości siedziby (urząd gminy
    # Bodzechów ma tam wpisany Ostrowiec Świętokrzyski), więc pierwszeństwo
    # ma nazwa własna urzędu.
    formy = [f for f in (trzon, _bez_ogonkow(karta["gmina"]), _bez_ogonkow(karta["miejscowosc"])) if f]
    kody = wykaz.powiaty_karty(karta, powiat, wojewodztwo)
    # Powiat siedziby bierzemy dopiero wtedy, gdy nazwa nie wskazała żadnej gminy:
    # kolumna zastana bywa przepisana z obcego powiatu i sama w sobie nie jest dowodem.
    zapasowy = [karta["teryt_siedziby"][:4]] if karta["teryt_siedziby"] else []
    trafienia = []
    for pula in (kody, zapasowy):
        kandydaci = [g for kod in pula for g in wykaz.gminy_powiatu.get(kod, ())]
        # Formy bierzemy po kolei: nazwa gminy jest mocniejszym tropem niż
        # miejscowość siedziby, która bywa wsią w gminie o zupełnie innej nazwie.
        for forma in formy:
            trafienia = [g for g in kandydaci if g[1] == forma]
            if not trafienia:
                trafienia = [g for g in kandydaci if _ta_sama_nazwa(g[1], forma)]
            if not trafienia:
                czlon = [g for g in kandydaci if _ta_sama_nazwa(g[1].split()[0], forma)]
                trafienia = czlon if len(czlon) == 1 else []
            if trafienia:
                break
        if trafienia:
            break
    if not trafienia:
        return None
    wybor = [g for g in trafienia if g[2] in rodzaje] or trafienia
    if len(wybor) == 1:
        return wybor[0][0]
    siedziba = karta["teryt_siedziby"]
    zawezone = [g for g in wybor if siedziba and g[0][:6] == siedziba[:6]]
    return zawezone[0][0] if len(zawezone) == 1 else None


def _teryt_powiatu(wykaz, karta):
    """Ustala TERC powiatu, którego starostwem jest karta."""
    _, _, wojewodztwo, powiat = _rozbior_nazwy(karta["nazwa"])
    kody = wykaz.powiaty_karty(karta, powiat, wojewodztwo)
    if not kody and karta["teryt_siedziby"]:
        kody = [karta["teryt_siedziby"][:4]]
    kody = [k for k in kody if k in wykaz.kody]
    return kody[0] if len(kody) == 1 else None


def _teryt_miejscowosci(wykaz, karta):
    """Ustala SIMC miejscowości siedziby na podstawie gminy z kolumny zastanej."""
    siedziba = karta["teryt_siedziby"]
    if not siedziba or len(siedziba) != 7:
        return None
    symbole = wykaz.miejscowosci.get((siedziba[:6], _bez_ogonkow(karta["miejscowosc"])), ())
    return symbole[0] if len(set(symbole)) == 1 else None


def _tresc(wartosc):
    """Zwraca zawartość pola jako tekst — kolumny liczbowe też bywają puste."""
    return "" if wartosc is None else str(wartosc).strip()


def _kolumny(baza):
    return [w[1] for w in baza.execute("PRAGMA table_info(karty)")]


def _dopisz_kolumny(baza):
    """Dopisuje kolumny tożsamości terytorialnej, jeśli ich jeszcze nie ma."""
    obecne = _kolumny(baza)
    dopisane = []
    for nazwa in ("teryt_jednostki", "teryt_miejscowosci"):
        if nazwa not in obecne:
            baza.execute("ALTER TABLE karty ADD COLUMN %s TEXT" % nazwa)
            dopisane.append(nazwa)
    return dopisane


def _bogactwo(karta, kolumny):
    return sum(1 for k in kolumny if k not in POLA_TOZSAMOSCI and _tresc(karta[k]))


def _scal_karty(baza, zostaje, znika, kolumny):
    """Przenosi treść i wszystkie wiersze podrzędne, po czym usuwa kartę zbędną."""
    uzupelnienia = {}
    for kolumna in kolumny:
        if kolumna in POLA_TOZSAMOSCI or kolumna == "zrodla":
            continue
        if not _tresc(zostaje[kolumna]) and _tresc(znika[kolumna]):
            uzupelnienia[kolumna] = znika[kolumna]
    zrodla = [z for z in (_tresc(zostaje["zrodla"]), _tresc(znika["zrodla"])) if z]
    polaczone = "; ".join(dict.fromkeys(zrodla))
    if polaczone != (zostaje["zrodla"] or ""):
        uzupelnienia["zrodla"] = polaczone
    if uzupelnienia:
        baza.execute(
            "UPDATE karty SET %s WHERE id=?" % ", ".join("%s=?" % k for k in uzupelnienia),
            list(uzupelnienia.values()) + [zostaje["id"]],
        )
    for tabela in ("komorki", "osoby", "wlasciwosc", "rachunki", "powiazania"):
        baza.execute(
            "UPDATE %s SET instytucja_id=? WHERE instytucja_id=?" % tabela,
            (zostaje["id"], znika["id"]),
        )
    baza.execute("UPDATE powiazania SET cel_id=? WHERE cel_id=?", (zostaje["id"], znika["id"]))
    baza.execute(
        "UPDATE karty SET jednostka_nadrzedna_id=? WHERE jednostka_nadrzedna_id=?",
        (zostaje["id"], znika["id"]),
    )
    baza.execute(
        "UPDATE komorki SET jednostka_odwolawcza_id=? WHERE jednostka_odwolawcza_id=?",
        (zostaje["id"], znika["id"]),
    )
    baza.execute("DELETE FROM karty WHERE id=?", (znika["id"],))
    baza.execute(
        "DELETE FROM powiazania WHERE instytucja_id=cel_id AND instytucja_id=?", (zostaje["id"],)
    )


def _gniazda_do_scalenia(karty):
    """Zwraca gniazda kart tej samej instytucji wraz z podstawą rozstrzygnięcia."""
    gniazda = []
    po_teryt = collections.defaultdict(list)
    po_nazwie = collections.defaultdict(list)
    po_regonie = collections.defaultdict(list)
    po_sadzie = collections.defaultdict(list)
    po_izbie = collections.defaultdict(list)
    po_centrali = collections.defaultdict(list)
    for karta in karty:
        klucz_nazwy = karta["nazwa_norm"] or _bez_ogonkow(karta["nazwa"])
        miejsce = karta["miejscowosc_norm"] or _bez_ogonkow(karta["miejscowosc"])
        gminny = karta["rodzaj"] == "Urzędy gmin" and karta["teryt_jednostki"]
        if gminny and "dzielnic" not in _bez_ogonkow(karta["nazwa"]):
            po_teryt[karta["teryt_jednostki"]].append(karta)
        if karta["rodzaj"] == "Sądy rejonowe":
            po_sadzie[klucz_nazwy].append(karta)
        if karta["rodzaj"] == "Izby komornicze":
            po_izbie[(klucz_nazwy, karta["tree"])].append(karta)
        if karta["regon"]:
            po_regonie[(klucz_nazwy, karta["regon"])].append(karta)
        wlasna = _bez_ogonkow(karta["rodzaj"]) == klucz_nazwy
        if wlasna or karta["rodzaj"] == "Urzędy centralne":
            po_centrali[(klucz_nazwy, miejsce)].append(karta)
        po_nazwie[(karta["rodzaj"], klucz_nazwy, miejsce)].append(karta)
    for klucz, gniazdo in po_teryt.items():
        gniazda.append(("gmina", klucz, gniazdo))
    for klucz, gniazdo in po_sadzie.items():
        gniazda.append(("sąd rejonowy", klucz, gniazdo))
    for klucz, gniazdo in po_izbie.items():
        gniazda.append(("izba komornicza", klucz, gniazdo))
    for klucz, gniazdo in po_regonie.items():
        gniazda.append(("REGON", klucz, gniazdo))
    for klucz, gniazdo in po_centrali.items():
        if any(_bez_ogonkow(k["rodzaj"]) == klucz[0] for k in gniazdo):
            gniazda.append(("urząd centralny", klucz, gniazdo))
    for klucz, gniazdo in po_nazwie.items():
        gniazda.append(("nazwa i adres", klucz, gniazdo))
    return [(p, k, g) for p, k, g in gniazda if len(g) > 1]


def _wolno_scalic(podstawa, gniazdo):
    """Sprawdza, czy karty gniazda na pewno opisują jedną instytucję."""
    if podstawa in ("sąd rejonowy", "izba komornicza"):
        return True
    for numer, pierwsza in enumerate(gniazdo):
        for druga in gniazdo[numer + 1:]:
            # Przy gniazdach gminnych REGON nie rozstrzyga: jedno źródło podaje
            # REGON gminy, drugie REGON urzędu, i są to różne numery.
            if podstawa not in ("REGON", "gmina") and not _zgodne_pole(
                pierwsza["regon"], druga["regon"]
            ):
                return False
            if podstawa != "gmina" and not _zgodne_pole(
                _bez_ogonkow(pierwsza["ulica"]), _bez_ogonkow(druga["ulica"])
            ):
                return False
            if not _zgodne_pole(pierwsza["kod_pocztowy"], druga["kod_pocztowy"]):
                return False
            if not _zgodne_pole(pierwsza["teryt_jednostki"], druga["teryt_jednostki"]):
                return False
            if podstawa == "nazwa i adres":
                if not _zgodne_pole(pierwsza["teryt_siedziby"], druga["teryt_siedziby"]):
                    return False
                # Izby komornicze wiszą świadomie w dwóch gałęziach katalogu.
                if pierwsza["rodzaj"] == "Izby komornicze" and pierwsza["tree"] != druga["tree"]:
                    return False
            # Gmina ma z mocy ustawy jeden urząd, więc zgodny TERYT jednostki wraz
            # ze wspólną miejscowością siedziby wystarczy — zapis ulicy bywa skrócony.
            if podstawa == "gmina":
                miejsce = pierwsza["miejscowosc_norm"] == druga["miejscowosc_norm"]
                kod = pierwsza["kod_pocztowy"] and pierwsza["kod_pocztowy"] == druga["kod_pocztowy"]
                if not miejsce and not kod:
                    return False
    return True


def zastosuj(baza):
    """Nanosi korektę na otwartą bazę. Zwraca słownik liczb do dziennika."""
    baza.row_factory = sqlite3.Row
    dopisane = _dopisz_kolumny(baza)
    try:
        wykaz = Wykaz()
    except Wykaz.Brak as brak:
        return {"pominiety": 1, "powod": "brak wykazu TERYT: %s" % brak}
    kolumny = _kolumny(baza)

    liczby = {
        "dopisane kolumny": dopisane,
        "teryt jednostki — urzędy gmin": 0,
        "teryt jednostki — urzędy stanu cywilnego": 0,
        "teryt jednostki — starostwa": 0,
        "teryt jednostki — nierozstrzygnięte": 0,
        "teryt miejscowości": 0,
        "kolizje przed korektą": 0,
        "kolizje po korekcie": 0,
        "scalone karty": 0,
        "scalenia po podstawie": {},
        "odrzucone gniazda": 0,
        "przeniesione wiersze podrzędne": 0,
    }

    rodzaje = RODZAJE_GMINNE + (RODZAJ_POWIATOWY,)
    karty = list(
        baza.execute(
            "SELECT * FROM karty WHERE rodzaj IN (%s)" % ",".join("?" * len(rodzaje)), rodzaje
        )
    )
    uzyte = collections.Counter(k["teryt_siedziby"] for k in karty if k["teryt_siedziby"])
    liczby["kolizje przed korektą"] = sum(1 for n in uzyte.values() if n > 1)
    etykiety = {
        "Urzędy gmin": "teryt jednostki — urzędy gmin",
        "Urzędy stanu cywilnego": "teryt jednostki — urzędy stanu cywilnego",
        RODZAJ_POWIATOWY: "teryt jednostki — starostwa",
    }
    for karta in karty:
        if karta["rodzaj"] == RODZAJ_POWIATOWY:
            kod = _teryt_powiatu(wykaz, karta)
        else:
            kod = _teryt_gminy(wykaz, karta)
        if not kod:
            liczby["teryt jednostki — nierozstrzygnięte"] += 1
            continue
        baza.execute("UPDATE karty SET teryt_jednostki=? WHERE id=?", (kod, karta["id"]))
        liczby[etykiety[karta["rodzaj"]]] += 1

    for karta in baza.execute(
        "SELECT * FROM karty WHERE teryt_siedziby<>'' AND miejscowosc<>''"
    ).fetchall():
        symbol = _teryt_miejscowosci(wykaz, karta)
        if symbol:
            baza.execute(
                "UPDATE karty SET teryt_miejscowosci=? WHERE id=?", (symbol, karta["id"])
            )
            liczby["teryt miejscowości"] += 1

    wszystkie = list(baza.execute("SELECT * FROM karty"))
    zniknely = set()
    for podstawa, _, gniazdo_pelne in _gniazda_do_scalenia(wszystkie):
        gniazdo = [k for k in gniazdo_pelne if k["id"] not in zniknely]
        if len(gniazdo) < 2:
            continue
        if not _wolno_scalic(podstawa, gniazdo):
            liczby["odrzucone gniazda"] += 1
            continue
        rozmiar = dict(
            baza.execute(
                "SELECT tree, count(*) FROM karty WHERE tree IN (%s) GROUP BY tree"
                % ",".join("?" * len(gniazdo)),
                [k["tree"] for k in gniazdo],
            )
        )
        gniazdo.sort(key=lambda k: (rozmiar.get(k["tree"], 0), -_bogactwo(k, kolumny), k["id"]))
        zostaje = gniazdo[0]
        for znika in gniazdo[1:]:
            liczby["przeniesione wiersze podrzędne"] += _policz_podrzedne(baza, znika["id"])
            _scal_karty(baza, zostaje, znika, kolumny)
            zniknely.add(znika["id"])
            liczby["scalone karty"] += 1
            liczby["scalenia po podstawie"][podstawa] = (
                liczby["scalenia po podstawie"].get(podstawa, 0) + 1
            )

    po = collections.Counter(
        w[0]
        for w in baza.execute(
            "SELECT teryt_jednostki FROM karty WHERE rodzaj='Urzędy gmin' AND teryt_jednostki IS NOT NULL"
        )
    )
    liczby["kolizje po korekcie"] = sum(1 for n in po.values() if n > 1)
    liczby["gminy w wykazie"] = len(set(wykaz.gminy))
    liczby["gminy z kartą urzędu"] = len(po)
    return liczby


def _policz_podrzedne(baza, identyfikator):
    ile = 0
    for tabela in ("komorki", "osoby", "wlasciwosc", "rachunki", "powiazania"):
        ile += baza.execute(
            "SELECT count(*) FROM %s WHERE instytucja_id=?" % tabela, (identyfikator,)
        ).fetchone()[0]
    ile += baza.execute(
        "SELECT count(*) FROM powiazania WHERE cel_id=?", (identyfikator,)
    ).fetchone()[0]
    return ile


def sprawdz(baza):
    """Zwraca wykaz zastrzeżeń pozostałych po korekcie; pusty znaczy czysto."""
    baza.row_factory = sqlite3.Row
    zastrzezenia = []
    if "teryt_jednostki" not in _kolumny(baza):
        return ["brak kolumny teryt_jednostki — korekta nie została nałożona"]

    for tabela in ("komorki", "osoby", "wlasciwosc", "rachunki", "powiazania"):
        ile = baza.execute(
            "SELECT count(*) FROM %s WHERE instytucja_id NOT IN (SELECT id FROM karty)" % tabela
        ).fetchone()[0]
        if ile:
            zastrzezenia.append("%s: %d wierszy bez karty nadrzędnej" % (tabela, ile))
    ile = baza.execute(
        "SELECT count(*) FROM powiazania WHERE cel_id IS NOT NULL AND cel_id NOT IN (SELECT id FROM karty)"
    ).fetchone()[0]
    if ile:
        zastrzezenia.append("powiazania: %d wierszy wskazuje na nieistniejącą kartę celu" % ile)
    ile = baza.execute(
        "SELECT count(*) FROM karty WHERE jednostka_nadrzedna_id IS NOT NULL"
        " AND jednostka_nadrzedna_id NOT IN (SELECT id FROM karty)"
    ).fetchone()[0]
    if ile:
        zastrzezenia.append("karty: %d wskazań jednostki nadrzędnej bez karty" % ile)
    ile = baza.execute("SELECT count(*) FROM powiazania WHERE instytucja_id=cel_id").fetchone()[0]
    if ile:
        zastrzezenia.append("powiazania: %d wierszy wskazuje kartę na samą siebie" % ile)

    kolizje = baza.execute(
        "SELECT count(*) FROM (SELECT teryt_jednostki FROM karty WHERE rodzaj='Urzędy gmin'"
        " AND teryt_jednostki IS NOT NULL GROUP BY teryt_jednostki HAVING count(*)>1)"
    ).fetchone()[0]
    if kolizje:
        zastrzezenia.append("urzędy gmin: %d gmin z więcej niż jedną kartą" % kolizje)
    ile = baza.execute(
        "SELECT count(*) FROM karty WHERE rodzaj='Urzędy gmin' AND teryt_jednostki IS NULL"
    ).fetchone()[0]
    if ile:
        zastrzezenia.append("urzędy gmin: %d kart bez TERYT jednostki" % ile)

    try:
        wykaz = Wykaz()
    except Wykaz.Brak as brak:
        zastrzezenia.append("kontrola wobec wykazu TERYT pominięta: %s" % brak)
        return zastrzezenia
    obce = [
        w[0]
        for w in baza.execute(
            "SELECT DISTINCT teryt_jednostki FROM karty WHERE teryt_jednostki IS NOT NULL"
        )
        if w[0] not in wykaz.kody
    ]
    if obce:
        zastrzezenia.append("TERYT jednostki spoza wykazu: %s" % ", ".join(sorted(obce)[:10]))
    pokryte = {
        w[0]
        for w in baza.execute(
            "SELECT teryt_jednostki FROM karty WHERE rodzaj='Urzędy gmin'"
            " AND teryt_jednostki IS NOT NULL"
        )
    }
    braki = set(wykaz.gminy) - pokryte
    # Miasta na prawach powiatu (numer powiatu od 61 wzwyż) mają urzędy
    # skatalogowane poza rodzajem „Urzędy gmin" — ich brak nie jest wadą.
    ziemskie = [g for g in braki if g[2:4] < "61"]
    if ziemskie:
        zastrzezenia.append("gminy bez karty urzędu: %d" % len(ziemskie))
    if braki and not ziemskie:
        zastrzezenia.append(
            "uwaga: %d miast na prawach powiatu bez karty w rodzaju „Urzędy gmin”" % len(braki)
        )

    gniazda = _gniazda_do_scalenia(list(baza.execute("SELECT * FROM karty")))
    zostalo = sum(len(g) - 1 for p, _, g in gniazda if _wolno_scalic(p, g))
    if zostalo:
        zastrzezenia.append("kart nadal scalalnych: %d" % zostalo)
    return zastrzezenia
