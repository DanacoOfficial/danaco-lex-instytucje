"""Zapasowa droga wysyłki listu biegu: lokalny SMTP, gdy `lex_poczta` zawiedzie.

Po przeprowadzce katalogów (10.2026) na danaco-server nie ma msmtp, a `lex_poczta`
wskazuje konfigurację pod nieistniejącą ścieżką — list ma mimo to dojść.
"""

from email.message import EmailMessage
from types import SimpleNamespace

from kod.aktualizacja import powiadom


class _SmtpProbny:
    wyslane: list = []

    def __init__(self, host, port, timeout):
        self.adres = (host, port)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def ehlo(self, nazwa):
        pass

    def send_message(self, wiadomosc, to_addrs):
        _SmtpProbny.wyslane.append((self.adres, wiadomosc["Subject"], to_addrs))


def _poczta(wynik_wyslij):
    def zbuduj(**kw):
        w = EmailMessage()
        w["Subject"] = kw["tytul"]
        w.set_content(kw["tekst_alternatywny"])
        return w

    def wyslij(_w, _a):
        if isinstance(wynik_wyslij, Exception):
            raise wynik_wyslij
        return wynik_wyslij

    return SimpleNamespace(INFORMACJA="I", UWAGA="U", AWARIA="A", zbuduj=zbuduj, wyslij=wyslij)


def test_lex_poczta_zawodzi_list_idzie_lokalnym_smtp(monkeypatch):
    monkeypatch.delenv("DANACO_INSTYTUCJE_POCZTA_NA_SUCHO", raising=False)
    monkeypatch.setattr(powiadom, "_lex_poczta", lambda: _poczta(False))
    monkeypatch.setattr(powiadom.smtplib, "SMTP", _SmtpProbny)
    monkeypatch.setattr(powiadom, "SMTP_ZAPASOWY", "127.0.0.1:25")
    _SmtpProbny.wyslane = []
    assert powiadom.wyslij("Uwaga", "tytuł", "pod", ["a"], "tekst") is True
    assert _SmtpProbny.wyslane == [(("127.0.0.1", 25), "tytuł", [powiadom.ADRESAT])]


def test_lex_poczta_dziala_bez_zapasu(monkeypatch):
    monkeypatch.delenv("DANACO_INSTYTUCJE_POCZTA_NA_SUCHO", raising=False)
    monkeypatch.setattr(powiadom, "_lex_poczta", lambda: _poczta(True))
    monkeypatch.setattr(powiadom.smtplib, "SMTP", _SmtpProbny)
    _SmtpProbny.wyslane = []
    assert powiadom.wyslij("Uwaga", "t", "p", [], "x") is True
    assert _SmtpProbny.wyslane == []


def test_pusty_zapas_wylacza(monkeypatch):
    monkeypatch.delenv("DANACO_INSTYTUCJE_POCZTA_NA_SUCHO", raising=False)
    monkeypatch.setattr(powiadom, "_lex_poczta", lambda: _poczta(RuntimeError("brak msmtp")))
    monkeypatch.setattr(powiadom, "SMTP_ZAPASOWY", "")
    assert powiadom.wyslij("Awaria", "t", "p", [], "x") is False


def test_zapas_bez_portu_bierze_port_25(monkeypatch):
    monkeypatch.setattr(powiadom.smtplib, "SMTP", _SmtpProbny)
    monkeypatch.setattr(powiadom, "SMTP_ZAPASOWY", "localhost")
    _SmtpProbny.wyslane = []
    w = EmailMessage()
    w["Subject"] = "s"
    w.set_content("x")
    assert powiadom._wyslij_smtp(w) is True
    assert _SmtpProbny.wyslane == [(("localhost", 25), "s", [powiadom.ADRESAT])]
