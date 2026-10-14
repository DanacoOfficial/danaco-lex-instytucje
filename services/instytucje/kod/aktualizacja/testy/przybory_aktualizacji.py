"""Przybory wspólne testów tego katalogu.

Wydzielone z `conftest.py`, bo ta nazwa powtarza się w kilku katalogach
i przywóz po nazwie sięgał do cudzej oprawy.
"""

from kod.aktualizacja.testy.conftest import zapisz_zrodla  # noqa: F401
