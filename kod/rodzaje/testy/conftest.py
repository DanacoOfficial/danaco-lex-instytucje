"""Oprawa testów rejestru rodzajów: sam moduł, bez bazy."""

import os
import sys

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(KORZEN, "kod", "rodzaje"))
