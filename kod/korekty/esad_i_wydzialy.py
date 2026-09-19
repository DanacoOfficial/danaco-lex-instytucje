"""Korekta dwóch wad adresowych sądów: powielonego e-Sądu i sklejonych adresów zamiejscowych.

Wada pierwsza: wydawca podaje przy każdym sądzie rejonowym VI Wydział Cywilny (e-Sąd)
jako wydział właściwy dla obywatela, a importer zapisał go jako wydział własny sądu.
Elektroniczne postępowanie upominawcze prowadzi jeden wydział w kraju — przy Sądzie
Rejonowym Lublin-Zachód w Lublinie. Pozostałe kopie niosą lubelski adres pod nazwą
obcego sądu, więc pismo idzie pod zły adres. Zostaje jedna komórka, reszta znika.

Wada druga: karty sądów z wydziałami zamiejscowymi mają w polu `ulica` kilka adresów
po przecinku, a w `miejscowosc` kilka miejscowości. Karta ma nieść adres siedziby;
adres zamiejscowy należy do komórki. Gdy komórki wskazanej w nawiasie nie ma albo ma
już własny adres, adres zamiejscowy trafia do `uwagi` karty — nie wolno go zgubić.
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))
from normalizacja import bez_znakow

NAZWA_ESAD = "VI Wydział Cywilny (e-Sąd)"
SIEDZIBA_ESAD = "Sąd Rejonowy Lublin-Zachód w Lublinie"
ULICA_ESAD = "Boczna Lubomelskiej 13"

# Adres wielokrotny poznajemy po przecinku rozdzielającym całe adresy, nie po przecinku
# wewnątrz nazwy ulicy („Piłsudskiego Józefa, aleja 66”). Rozstrzyga dopisek o wydziale.
RE_DOPISEK = re.compile(r"\((?:[^()]*\b[Ww]ydzia[^()]*)\)")
# Numer domu doklejony przez wydawcę na sam koniec pola, za zamkniętym nawiasem dopisku.
RE_NUMER_ZA_NAWIASEM = re.compile(r"\)\s+\d+\w*(?:[-/]\w+)?$")


def _rozdziel_na_poziomie(tekst):
    """Dzieli pole na adresy, pomijając przecinki wewnątrz nawiasu z nazwami wydziałów.

    Gdy wydawca użył średnika, przecinek jest już tylko wyliczeniem wewnątrz jednego
    adresu — dlatego średnik ma pierwszeństwo.
    """
    znak = ";" if ";" in _poza_nawiasami(tekst) else ","
    czlony, biezacy, glebokosc = [], "", 0
    for litera in tekst:
        if litera == "(":
            glebokosc += 1
        elif litera == ")":
            glebokosc = max(0, glebokosc - 1)
        if litera == znak and glebokosc == 0:
            czlony.append(biezacy)
            biezacy = ""
        else:
            biezacy += litera
    czlony.append(biezacy)
    return [c.strip() for c in czlony if c.strip()]


def _poza_nawiasami(tekst):
    """Zwraca tekst z wyciętą zawartością nawiasów — do szukania separatora adresów."""
    return re.sub(r"\([^()]*\)", "", tekst or "")


def _adres_wielokrotny(ulica, miejscowosc):
    """Karta niesie dwa adresy, gdy ma dwie miejscowości albo adres z dopiskiem o wydziale."""
    if len(_rozdziel_na_poziomie(miejscowosc or "")) > 1:
        return True
    return len(_rozdziel_na_poziomie(ulica or "")) > 1 and bool(RE_DOPISEK.search(ulica or ""))


def _rozdziel_ulice(ulica):
    """Zwraca adres siedziby i listę adresów zamiejscowych.

    Wydawca dokleja numer domu z osobnej kolumny na koniec całego pola, za ostatnim
    adresem zamiejscowym — ten numer odcinamy, żeby nie wszedł do adresu komórki.
    """
    czlony = _rozdziel_na_poziomie(ulica)
    if not czlony:
        return ulica, []
    zamiejscowe = czlony[1:]
    if zamiejscowe:
        zamiejscowe[-1] = RE_NUMER_ZA_NAWIASEM.sub(")", zamiejscowe[-1]).strip()
    return czlony[0], [c for c in zamiejscowe if c]


def _przypisz_miasta(zamiejscowe, miasta):
    """Łączy adresy zamiejscowe z miejscowościami; zwraca przypisania i miasta bez adresu.

    Pewne jest tylko przypisanie po nazwie miasta wpisanej w sam adres. Poza tym
    wiążemy w kolejności zapisu, ale wyłącznie gdy adresów i miast jest tyle samo —
    przy nierównej liczbie zgadywanie podstawiłoby wydziałowi cudzą miejscowość.
    """
    przypisane = [""] * len(zamiejscowe)
    wolne = list(miasta)
    for i, czlon in enumerate(zamiejscowe):
        tresc = bez_znakow(czlon)
        for miasto in list(wolne):
            if bez_znakow(miasto) in tresc:
                przypisane[i] = miasto
                wolne.remove(miasto)
                break
    reszta = [i for i, m in enumerate(przypisane) if not m]
    if len(reszta) == len(wolne):
        for i, miasto in zip(reszta, wolne, strict=True):
            przypisane[i] = miasto
        wolne = []
    return przypisane, wolne


def _rozdziel_adres(czlon):
    """Oddziela dopisek z nazwą wydziału od samego adresu."""
    dopisek = RE_DOPISEK.search(czlon)
    nazwa_komorki = dopisek.group(0)[1:-1].strip() if dopisek else ""
    adres = RE_DOPISEK.sub("", czlon).strip().strip(",").strip()
    return adres, nazwa_komorki


def _komorka_dla_dopisku(baza, instytucja_id, nazwa_komorki):
    """Znajduje komórkę wskazaną w nawiasie; zwraca None, gdy nie ma pewnego dopasowania."""
    if not nazwa_komorki or "wydzia" not in bez_znakow(nazwa_komorki):
        return None
    szukana = bez_znakow(nazwa_komorki)
    wiersze = baza.execute(
        "SELECT id, nazwa_norm, ulica FROM komorki WHERE instytucja_id = ?", (instytucja_id,)
    ).fetchall()
    trafienia = [w for w in wiersze if (w[1] or "") == szukana]
    if len(trafienia) != 1:
        return None
    return trafienia[0]


def zastosuj(baza):
    """Nanosi korektę na otwartą bazę. Zwraca słownik liczb do dziennika."""
    liczby = {
        "esad_usuniete": 0,
        "esad_zostawione": 0,
        "karty_rozdzielone": 0,
        "adresy_do_komorek": 0,
        "adresy_do_uwag": 0,
    }

    wlasciwa = baza.execute(
        "SELECT id FROM karty WHERE nazwa = ? AND rodzaj = 'Sądy rejonowe'", (SIEDZIBA_ESAD,)
    ).fetchone()
    if wlasciwa:
        kursor = baza.execute(
            "DELETE FROM komorki WHERE nazwa = ? AND instytucja_id <> ?", (NAZWA_ESAD, wlasciwa[0])
        )
        liczby["esad_usuniete"] = kursor.rowcount
        liczby["esad_zostawione"] = baza.execute(
            "SELECT count(*) FROM komorki WHERE nazwa = ?", (NAZWA_ESAD,)
        ).fetchone()[0]

    karty = baza.execute(
        "SELECT id, ulica, miejscowosc, uwagi FROM karty "
        "WHERE miejscowosc LIKE '%,%' OR ulica LIKE '%,%'"
    ).fetchall()
    for karta_id, ulica, miejscowosc, uwagi in karty:
        if not _adres_wielokrotny(ulica, miejscowosc):
            continue
        siedziba, zamiejscowe = _rozdziel_ulice(ulica or "")
        # Przy adresie siedziby wydawca wylicza w nawiasie wydziały, które tam urzędują —
        # to nie jest część adresu, a wykaz wydziałów niesie już tabela komórek.
        siedziba = _rozdziel_adres(siedziba)[0] or siedziba
        miasta = _rozdziel_na_poziomie(miejscowosc or "")
        miasto_siedziby = miasta[0] if miasta else (miejscowosc or "")
        przypisane, wolne = _przypisz_miasta(zamiejscowe, miasta[1:])

        do_uwag = []
        for i, czlon in enumerate(zamiejscowe):
            adres, nazwa_komorki = _rozdziel_adres(czlon)
            miasto = przypisane[i]
            if miasto and adres.endswith(miasto):
                adres = adres[: -len(miasto)].strip().rstrip(",")
            komorka = _komorka_dla_dopisku(baza, karta_id, nazwa_komorki)
            if komorka and not (komorka[2] or "").strip() and adres:
                baza.execute(
                    "UPDATE komorki SET ulica = ?, miejscowosc = ? WHERE id = ?",
                    (adres, miasto, komorka[0]),
                )
                liczby["adresy_do_komorek"] += 1
            elif adres:
                opis = f"{nazwa_komorki}: {adres}" if nazwa_komorki else adres
                do_uwag.append(f"{opis}, {miasto}" if miasto else opis)

        if wolne:
            do_uwag.append("miejscowości zamiejscowe bez przypisanego adresu: " + ", ".join(wolne))
        uwagi_do_zapisu = uwagi
        if do_uwag:
            wpis = "Adresy zamiejscowe z karty wydawcy: " + "; ".join(do_uwag)
            uwagi_do_zapisu = f"{uwagi.strip()} {wpis}".strip() if (uwagi or "").strip() else wpis
            liczby["adresy_do_uwag"] += len(do_uwag)
        baza.execute(
            "UPDATE karty SET ulica = ?, miejscowosc = ?, miejscowosc_norm = ?, uwagi = ? WHERE id = ?",
            (siedziba, miasto_siedziby, bez_znakow(miasto_siedziby), uwagi_do_zapisu or "", karta_id),
        )
        liczby["karty_rozdzielone"] += 1

    return liczby


def sprawdz(baza):
    """Zwraca wykaz zastrzeżeń pozostałych po korekcie; pusty znaczy czysto."""
    zastrzezenia = []

    esady = baza.execute(
        "SELECT k.id, i.nazwa FROM komorki k LEFT JOIN karty i ON i.id = k.instytucja_id "
        "WHERE k.nazwa = ?", (NAZWA_ESAD,)
    ).fetchall()
    if len(esady) != 1:
        zastrzezenia.append(f"e-Sąd występuje {len(esady)} razy zamiast raz")
    for _, nazwa_sadu in esady:
        if nazwa_sadu != SIEDZIBA_ESAD:
            zastrzezenia.append(f"e-Sąd wisi przy obcym sądzie: {nazwa_sadu}")

    obce = baza.execute(
        "SELECT count(*) FROM komorki k JOIN karty i ON i.id = k.instytucja_id "
        "WHERE k.ulica = ? AND i.nazwa <> ?", (ULICA_ESAD, SIEDZIBA_ESAD)
    ).fetchone()[0]
    if obce:
        zastrzezenia.append(f"lubelski adres e-Sądu przy {obce} obcych sądach")

    for karta_id, nazwa, ulica, miejscowosc, norm in baza.execute(
        "SELECT id, nazwa, ulica, miejscowosc, miejscowosc_norm FROM karty "
        "WHERE miejscowosc LIKE '%,%' OR ulica LIKE '%,%'"
    ):
        if _adres_wielokrotny(ulica, miejscowosc):
            zastrzezenia.append(f"karta {karta_id} ({nazwa}) nadal niesie dwa adresy")
        if (norm or "") != bez_znakow(miejscowosc or ""):
            zastrzezenia.append(f"karta {karta_id} ({nazwa}) ma nieaktualne miejscowosc_norm")

    return zastrzezenia
