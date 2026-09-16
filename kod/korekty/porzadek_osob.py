"""Porządek w wykazie osób funkcyjnych: odpad parsera, dublety, rozdarte imiona.

Parser czytał kierownictwo ze stron jednostek i brał czasem nie to, co trzeba —
zamiast osoby wpisywał element nawigacji strony. W wykazie 10 021 osób siedzą
przez to byty w rodzaju „Prezes Sądu Rejonowego Samodzielna Sekcja
Administracyjna", „Starosta Udostępnij Stopka" i „Starosta Archiwum Aktualne".

Trzy rodzaje usterek, trzy osobne sposoby postępowania:

* **Sam odpad** — imię i nazwisko to elementy strony („Archiwum Aktualne",
  „Udostępnij Stopka"). Rekord znika: nie opisuje żadnej osoby.
* **Odpad przed nazwiskiem** — imię jest elementem nawigacji, a nazwisko niesie
  prawdziwe imię i nazwisko („Pokój" + „Szarlip Andrzej", „Zamknij" + „Paweł
  Cieśliński"). Rekord zostaje, imię i nazwisko wracają na swoje miejsca.
* **Ta sama osoba dwa razy w jednej jednostce** — raz jako „Prezes Sądu
  Rejonowego", raz jako „Prezes Sądu". Zostaje jeden rekord, ten z pełniejszym
  zapisem funkcji.

Czego ten moduł nie robi: nie rusza nazwisk dwuczłonowych („Żmuda
Trzebiatowski", „Frączek Padoł") ani drugiego imienia w polu nazwiska — to
zapis prawidłowy, a nie odpad. Nie rozstrzyga też, który z dwóch różnych
prezesów jednego sądu jest właściwy; zgłasza to zastrzeżeniem do ręcznego
sprawdzenia, bo takiego pytania nie wolno rozstrzygać zgadywaniem.
"""

import re

# Słowa, które nie są imieniem: elementy nawigacji, nagłówki sekcji BIP,
# etykiety przycisków. Zebrane z faktycznych wartości pola `imie`.
NIE_IMIE = {
    "archiwum", "udostepnij", "udostępnij", "zamknij", "szukaj", "metryka",
    "pokoj", "pokój", "schemat", "zespolu", "zespołu", "close", "inwestycje",
    "samodzielna", "karkonoska", "drukuj", "wstecz", "menu", "strona",
    "kontakt", "aktualnosci", "aktualności", "bip", "deklaracja",
}
# Słowa, po których wiadomo, że i nazwisko jest odpadem.
NIE_NAZWISKO = {
    "zakladowe", "zakładowe", "aktualne", "stopka", "organizacyjny",
    "administracyjna", "inwestycje", "sekcja", "zakladowe starostwa",
    "zakładowe starostwa", "organizacyjny starostwa",
}

ROZDZIELACZ = re.compile(r"\s+")


def _bez_znakow(tekst):
    przeklad = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
    return (tekst or "").translate(przeklad).lower().strip()


def _odpad(imie, nazwisko):
    """Czy rekord w całości jest odpadem po parserze."""
    if _bez_znakow(imie) not in NIE_IMIE:
        return False
    czlony = ROZDZIELACZ.split((nazwisko or "").strip())
    if not czlony or not czlony[0]:
        return True
    # „Archiwum Zakładowe Starostwa" — całe nazwisko z wykazu odpadu.
    if _bez_znakow(nazwisko) in NIE_NAZWISKO:
        return True
    # Człon bywa odpadem z obu wykazów: „Close Inwestycje" to „close" z wykazu
    # nawigacji i „inwestycje" z wykazu nagłówków.
    return all(_bez_znakow(c) in NIE_NAZWISKO or _bez_znakow(c) in NIE_IMIE
               for c in czlony)


def _przesuniete(imie, nazwisko):
    """„Pokój" + „Szarlip Andrzej" → („Andrzej", „Szarlip”).

    Zwraca None, gdy przesunięcia nie da się wykonać pewnie.
    """
    if _bez_znakow(imie) not in NIE_IMIE:
        return None
    czlony = [c for c in ROZDZIELACZ.split((nazwisko or "").strip()) if c]
    if len(czlony) != 2:
        return None
    if any(_bez_znakow(c) in NIE_NAZWISKO or _bez_znakow(c) in NIE_IMIE for c in czlony):
        return None
    pierwszy, drugi = czlony
    # Zapis bywa w obie strony: „Szarlip Andrzej" i „Paweł Cieśliński".
    # Imię polskie kończy się samogłoską albo jest męskie na spółgłoskę —
    # rozstrzygamy po tym, które z dwóch słów występuje w bazie jako imię.
    return pierwszy, drugi


def _wybierz_rekord(wiersze):
    """Z dubletów zostaje ten z najpełniejszym opisem funkcji i największą treścią."""
    return max(wiersze, key=lambda w: (len(w["funkcja"] or ""), -w["id"]))


def zastosuj(baza):
    baza.row_factory = None
    liczby = {"odpad_usuniety": 0, "imie_przywrocone": 0, "dublet_osoby_scalony": 0}

    imiona = {
        _bez_znakow(w[0])
        for w in baza.execute("SELECT imie FROM osoby WHERE imie <> ''")
        if _bez_znakow(w[0]) not in NIE_IMIE
    }

    wiersze = baza.execute(
        "SELECT id, imie, nazwisko FROM osoby WHERE imie <> '' OR nazwisko <> ''"
    ).fetchall()
    for osoba_id, imie, nazwisko in wiersze:
        if _odpad(imie, nazwisko):
            baza.execute("DELETE FROM osoby WHERE id = ?", (osoba_id,))
            liczby["odpad_usuniety"] += 1
            continue
        przesuniete = _przesuniete(imie, nazwisko)
        if not przesuniete:
            continue
        pierwszy, drugi = przesuniete
        # Imieniem jest to słowo, które w bazie występuje jako imię innych osób.
        if _bez_znakow(drugi) in imiona and _bez_znakow(pierwszy) not in imiona:
            nowe_imie, nowe_nazwisko = drugi, pierwszy
        elif _bez_znakow(pierwszy) in imiona and _bez_znakow(drugi) not in imiona:
            nowe_imie, nowe_nazwisko = pierwszy, drugi
        else:
            continue
        baza.execute(
            "UPDATE osoby SET imie = ?, nazwisko = ? WHERE id = ?",
            (nowe_imie, nowe_nazwisko, osoba_id),
        )
        liczby["imie_przywrocone"] += 1

    baza.row_factory = _slownik
    dublety = baza.execute(
        "SELECT instytucja_id, imie, nazwisko FROM osoby"
        " WHERE imie <> '' AND nazwisko <> ''"
        " GROUP BY instytucja_id, imie, nazwisko HAVING COUNT(*) > 1"
    ).fetchall()
    for grupa in dublety:
        rekordy = baza.execute(
            "SELECT * FROM osoby WHERE instytucja_id = ? AND imie = ? AND nazwisko = ?",
            (grupa["instytucja_id"], grupa["imie"], grupa["nazwisko"]),
        ).fetchall()
        zostaje = _wybierz_rekord(rekordy)
        for rekord in rekordy:
            if rekord["id"] != zostaje["id"]:
                baza.execute("DELETE FROM osoby WHERE id = ?", (rekord["id"],))
                liczby["dublet_osoby_scalony"] += 1
    baza.row_factory = None
    return liczby


def _slownik(kursor, wiersz):
    return {opis[0]: wiersz[numer] for numer, opis in enumerate(kursor.description)}


def sprawdz(baza):
    baza.row_factory = None
    uwagi = []
    pozostaly = baza.execute(
        "SELECT COUNT(*) FROM osoby WHERE lower(imie) IN (%s)"
        % ",".join("?" * len(NIE_IMIE)),
        tuple(NIE_IMIE),
    ).fetchone()[0]
    if pozostaly:
        uwagi.append("osoby z odpadem w polu imienia: %d" % pozostaly)

    # Dwóch różnych ludzi jako prezes jednego sądu — do ręcznego rozstrzygnięcia.
    sporne = baza.execute(
        "SELECT k.nazwa, GROUP_CONCAT(o.imie || ' ' || o.nazwisko, ' / ')"
        "  FROM osoby o JOIN karty k ON k.id = o.instytucja_id"
        " WHERE o.funkcja LIKE 'Prezes%'"
        " GROUP BY o.instytucja_id HAVING COUNT(DISTINCT o.imie || o.nazwisko) > 1"
    ).fetchall()
    for nazwa, kto in sporne:
        uwagi.append("dwóch prezesów w jednej jednostce: %s — %s" % (nazwa, kto))
    return uwagi
