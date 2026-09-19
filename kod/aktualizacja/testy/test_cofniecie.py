"""Test cofnięcia z wiersza poleceń — powrót do poprzedniego sprawnego wydania (pkt 30)."""
from __future__ import annotations

from kod.aktualizacja.testy.przybory_wydania import mala_baza, srodowisko  # noqa: F401

from kod.aktualizacja import cofniecie
from kod.aktualizacja import przelaczanie
from kod.aktualizacja import wydania


def test_cofnij_main(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    w1 = wydania.zbuduj_wydanie(mala_baza(tmp_path / "b1.db"), werdykt="zielony", zatwierdzajacy="op",
                                data="2026-09-18")
    przelaczanie.podmien_produkcje(w1, zatwierdzajacy="op", powod="1", restartuj=False)
    w2 = wydania.zbuduj_wydanie(mala_baza(tmp_path / "b2.db"), werdykt="zielony", zatwierdzajacy="op",
                                data="2026-09-19")
    przelaczanie.podmien_produkcje(w2, zatwierdzajacy="op", powod="2", restartuj=False)
    monkeypatch.setattr("sys.argv",
                        ["cofnij", "--powod", "regres 8773", "--zatwierdzajacy", "op",
                         "--bez-restartu", "--bez-powiadomienia"])
    kod = cofniecie.main()
    assert kod == 0
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w1.resolve()


def test_cofnij_do_wskazanego(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    w1 = wydania.zbuduj_wydanie(mala_baza(tmp_path / "b1.db"), werdykt="zielony", zatwierdzajacy="op",
                                data="2026-09-18")
    w2 = wydania.zbuduj_wydanie(mala_baza(tmp_path / "b2.db"), werdykt="zielony", zatwierdzajacy="op",
                                data="2026-09-19")
    przelaczanie.podmien_produkcje(w2, zatwierdzajacy="op", powod="2", restartuj=False)
    monkeypatch.setattr("sys.argv",
                        ["cofnij", "--powod", "ręczny wybór", "--do", w1.name,
                         "--zatwierdzajacy", "op", "--bez-restartu", "--bez-powiadomienia"])
    assert cofniecie.main() == 0
    assert wydania.wskazywane(srodowisko.PRODUKCJA).resolve() == w1.resolve()


def test_cofniecie_wysyla_powiadomienie(srodowisko, tmp_path, monkeypatch):  # noqa: F811
    """Cofnięcie zostawia list o zdarzeniu (Z7, pkt 30)."""
    w1 = wydania.zbuduj_wydanie(mala_baza(tmp_path / "b1.db"), werdykt="zielony",
                                zatwierdzajacy="op", data="2026-09-18")
    przelaczanie.podmien_produkcje(w1, zatwierdzajacy="op", powod="1", restartuj=False)
    w2 = wydania.zbuduj_wydanie(mala_baza(tmp_path / "b2.db"), werdykt="zielony",
                                zatwierdzajacy="op", data="2026-09-19")
    przelaczanie.podmien_produkcje(w2, zatwierdzajacy="op", powod="2", restartuj=False)
    monkeypatch.setattr("sys.argv",
                        ["cofnij", "--powod", "regres", "--zatwierdzajacy", "op", "--bez-restartu"])
    assert cofniecie.main() == 0
    listy = list(srodowisko.DZIENNIKI.glob("poczta-cofniecie-*.txt"))
    assert listy and "cofnięcie produkcji" in listy[0].read_text(encoding="utf-8")
