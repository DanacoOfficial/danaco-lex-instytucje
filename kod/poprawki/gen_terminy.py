"""Generator zestawu zmian dla pkt 15 — brakujące tryby w `terminy_zaskarzenia`.

Tabela `terminy_zaskarzenia` opisuje termin i podstawę prawną każdego środka
zaskarżenia, po `tryb`. Ścieżki odwoławcze (`sciezki_odwolawcze`) posługują się
11 trybami, których w tabeli terminów nie ma — usługa nie wyda dla nich terminu,
a asystent bierze fakty wyłącznie z bazy (pkt 42), więc nie odpowie o termin.

To dane referencyjne prawa, nie dane instytucji: termin i podstawa wynikają z
ustaw i rozporządzeń (źródło: isap.sejm.gov.pl — teksty jednolite). Każdy wiersz
niesie cytat przepisu jako dowód. Nowy wiersz zapisany jako zestaw zmian keyowany
po `tryb`; część 4 zakłada wiersz w źródle prawdy.

Uruchomienie:
    python3 kod/poprawki/gen_terminy.py <katalog_wyjscia>
"""

import sys

from zestaw import Zestaw

ISAP = "isap.sejm.gov.pl"

# tryb -> (nazwa, termin, liczony_od, podstawa_prawna, uwaga, dowod)
TRYBY = {
    "apelacja": (
        "apelacja",
        "2 tygodnie",
        "od doręczenia stronie skarżącej wyroku z uzasadnieniem",
        "art. 369 § 1 k.p.c.",
        "termin biegnie od doręczenia wyroku z uzasadnieniem; przy przedłużeniu "
        "terminu sporządzenia uzasadnienia wynosi trzy tygodnie (art. 369 § 1[1] k.p.c.)",
        "art. 369 § 1 k.p.c.: „Apelację wnosi się (…) w terminie dwutygodniowym "
        "od doręczenia stronie skarżącej wyroku z uzasadnieniem.”",
    ),
    "odwolanie_do_sadu_ubezpieczen": (
        "odwołanie od decyzji organu rentowego do sądu",
        "miesiąc",
        "od dnia doręczenia decyzji organu rentowego",
        "art. 477[9] § 1 k.p.c.",
        "odwołanie wnosi się za pośrednictwem organu rentowego, który wydał decyzję",
        "art. 477[9] § 1 k.p.c.: „Odwołania od decyzji organów rentowych (…) wnosi "
        "się (…) w terminie miesiąca od dnia doręczenia (…) decyzji.”",
    ),
    "odwolanie_ordynacja": (
        "odwołanie od decyzji organu podatkowego",
        "14 dni",
        "od dnia doręczenia decyzji stronie",
        "art. 223 § 2 pkt 1 Ordynacji podatkowej",
        "odwołanie wnosi się za pośrednictwem organu, który wydał decyzję (art. 223 § 1 O.p.)",
        "art. 223 § 2 pkt 1 O.p.: „Odwołanie wnosi się w terminie 14 dni od dnia "
        "doręczenia (…) decyzji stronie.”",
    ),
    "odwolanie_zespol_wojewodzki": (
        "odwołanie od orzeczenia powiatowego zespołu do spraw orzekania o niepełnosprawności",
        "14 dni",
        "od dnia doręczenia orzeczenia",
        "§ 16 ust. 1 rozporządzenia z 15.07.2003 w sprawie orzekania o "
        "niepełnosprawności i stopniu niepełnosprawności",
        "odwołanie wnosi się do wojewódzkiego zespołu za pośrednictwem zespołu "
        "powiatowego, który wydał orzeczenie",
        "§ 16 ust. 1 rozporządzenia z 15.07.2003 (Dz.U. 2021 poz. 857): odwołanie "
        "od orzeczenia wnosi się w terminie 14 dni od dnia jego doręczenia.",
    ),
    "skarga_do_sadu_penitencjarnego": (
        "skarga do sądu penitencjarnego",
        "7 dni",
        "od dnia ogłoszenia lub doręczenia decyzji",
        "art. 7 § 2 k.k.w.",
        "sądem penitencjarnym jest sąd okręgowy, w którego okręgu przebywa skazany "
        "(art. 3 § 2 k.k.w.)",
        "art. 7 § 2 k.k.w.: „Skargę wnosi się w terminie 7 dni od dnia ogłoszenia "
        "lub doręczenia decyzji (…).”",
    ),
    "skarga_na_komornika": (
        "skarga na czynność komornika",
        "tydzień",
        "od dnia dokonania czynności, gdy strona była przy niej obecna albo była o "
        "jej terminie zawiadomiona; w innym wypadku od dnia zawiadomienia o czynności",
        "art. 767 § 4 k.p.c.",
        "skargę wnosi się do komornika, który dokonał zaskarżonej czynności "
        "(art. 767 § 5 k.p.c.)",
        "art. 767 § 4 k.p.c.: „Skargę wnosi się w terminie tygodniowym od dnia "
        "dokonania czynności (…) albo od dnia zawiadomienia (…).”",
    ),
    "zadanie_skierowania_wniosku_o_ukaranie": (
        "odmowa przyjęcia mandatu / nieuiszczenie grzywny mandatem zaocznym",
        "7 dni",
        "od dnia wystawienia mandatu zaocznego (termin uiszczenia grzywny)",
        "art. 98 § 3 i art. 99 k.p.w.",
        "przy odmowie przyjęcia mandatu sprawa trafia do sądu z wniosku organu bez "
        "terminu dla obwinionego; termin 7 dni dotyczy uiszczenia grzywny nałożonej "
        "mandatem zaocznym — po jego bezskutecznym upływie organ kieruje wniosek o "
        "ukaranie (art. 99 k.p.w.)",
        "art. 98 § 3 k.p.w.: grzywnę nałożoną mandatem zaocznym należy uiścić w "
        "terminie 7 dni; art. 99 k.p.w.: w razie odmowy przyjęcia mandatu albo "
        "nieuiszczenia grzywny organ występuje do sądu z wnioskiem o ukaranie.",
    ),
    "zazalenie_do_sadu": (
        "zażalenie do sądu na postanowienie prokuratora",
        "7 dni",
        "od daty doręczenia postanowienia",
        "art. 460 k.p.k.",
        "zażalenie na postanowienie o odmowie wszczęcia lub o umorzeniu śledztwa "
        "wnosi się za pośrednictwem prokuratora (art. 306 k.p.k.)",
        "art. 460 k.p.k.: „Zażalenie wnosi się w terminie 7 dni od daty ogłoszenia "
        "postanowienia, a jeżeli ustawa nakazuje doręczenie postanowienia — od daty "
        "doręczenia.”",
    ),
    "zazalenie_notariusz": (
        "zażalenie na odmowę dokonania czynności notarialnej",
        "tydzień",
        "od dnia doręczenia zawiadomienia o odmowie i przyczynach",
        "art. 83 § 1 ustawy — Prawo o notariacie w zw. z art. 394 § 2 k.p.c.",
        "zażalenie wnosi się za pośrednictwem notariusza, który odmówił dokonania "
        "czynności",
        "art. 83 § 1 Prawa o notariacie: na odmowę służy zażalenie; termin tygodniowy "
        "wynika z odpowiednio stosowanego art. 394 § 2 k.p.c.",
    ),
    "zazalenie_prokurator_nadrzedny": (
        "zażalenie do prokuratora nadrzędnego",
        "7 dni",
        "od daty doręczenia postanowienia",
        "art. 302 § 3 w zw. z art. 465 § 1 i art. 460 k.p.k.",
        "na postanowienia i zarządzenia prokuratora zażalenie rozpoznaje prokurator "
        "bezpośrednio przełożony (art. 465 § 3 k.p.k.)",
        "art. 460 k.p.k. (termin 7 dni) w zw. z art. 302 § 3 k.p.k. (zażalenie na "
        "czynności prokuratora) i art. 465 § 1 k.p.k. (odpowiednie stosowanie przepisów).",
    ),
    "zazalenie_sad_okregowy": (
        "zażalenie do sądu okręgowego w postępowaniu egzekucyjnym",
        "tydzień",
        "od dnia doręczenia postanowienia z uzasadnieniem, a gdy uzasadnienia nie "
        "sporządzono — od dnia ogłoszenia albo doręczenia postanowienia",
        "art. 394 § 2 k.p.c.",
        "zażalenie w postępowaniu egzekucyjnym służy w wypadkach wskazanych w ustawie "
        "(art. 767[4] k.p.c.)",
        "art. 394 § 2 k.p.c.: „Termin do wniesienia zażalenia wynosi tydzień od dnia "
        "doręczenia postanowienia z uzasadnieniem (…).”",
    ),
}

POLA = ("nazwa", "termin", "liczony_od", "podstawa_prawna", "uwaga")


def generuj(katalog):
    z = Zestaw(15)
    for tryb, (nazwa, termin, liczony_od, podstawa, uwaga, dowod) in TRYBY.items():
        wartosci = {
            "nazwa": nazwa, "termin": termin, "liczony_od": liczony_od,
            "podstawa_prawna": podstawa, "uwaga": uwaga,
        }
        for pole in POLA:
            z.dodaj("terminy_zaskarzenia", tryb, pole, "", wartosci[pole],
                    ISAP, dowod,
                    uwagi="nowy wiersz keyowany po tryb (pkt 15)")
    return z


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    z = generuj(sys.argv[1])
    sz = z.zapisz(sys.argv[1])
    print(f"pkt 15: {len(z)} zmian ({len(TRYBY)} nowych trybów) → {sz}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
