"""Test wypisu stanu układu — co leży w przedsionku, na produkcji i w wydaniach."""
from __future__ import annotations

from kod.aktualizacja.testy.przybory_wydania import mala_baza, srodowisko  # noqa: F401

from kod.aktualizacja import stan
from kod.aktualizacja import wydania


def test_stan_pokazuje_droge_bazy(srodowisko, tmp_path, capsys):  # noqa: F811
    """Trzy przystanki, każdy z własną zawartością i własnym opisem."""
    baza = mala_baza(tmp_path / "b.db")
    pierwsze = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-10",
                                      zatwierdzajacy="operator")
    wydania.ustaw_produkcje(pierwsze)
    drugie = wydania.zbuduj_wydanie(baza, werdykt="zielony", data="2026-09-11",
                                    zatwierdzajacy="operator")
    wydania.ustaw_produkcje(drugie)
    wydania.zbuduj_wydanie(baza, werdykt="pomaranczowy", bieg="B1", data="2026-09-12")

    zebrane = stan.zbierz()
    assert zebrane["przedsionek"]["czeka_na_czlowieka"] == "2026-09-12-01"
    assert zebrane["produkcja"]["wydanie"]["numer"] == "2026-09-11-01"
    assert [w["numer"] for w in zebrane["wydania"]["wydania"]] == ["2026-09-10-01"]
    assert zebrane["wydania"]["cel_cofniecia"] == "2026-09-10-01"

    assert stan.main([]) == 0
    wypis = capsys.readouterr().out
    assert "przedsionek/" in wypis and "produkcja/" in wypis and "wydania/" in wypis
    assert "2026-09-12-01" in wypis and "cofnięcie wróci na 2026-09-10-01" in wypis


def test_stan_na_pustym_ukladzie_mowi_ze_pusto(srodowisko, capsys):  # noqa: F811
    assert stan.main([]) == 0
    wypis = capsys.readouterr().out
    assert "nic nie czeka na weryfikację" in wypis
    assert "nic jeszcze nie zeszło z produkcji" in wypis
