"""Oprawa testów geokodowania — moduł bez sieci, na wstrzykniętym pobieraniu.

Ani jeden test nie dotyka usługi GUGiK-a: odpowiedzi są zapisane w teście
wprost. Test zależny od cudzego serwera przestaje mówić o naszym kodzie
w dniu, w którym tamten serwer ma przerwę.
"""

import os
import sys

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(KORZEN, "kod", "szukaj"))
sys.path.insert(0, os.path.join(KORZEN, "kod", "scalanie"))
sys.path.insert(0, os.path.join(KORZEN, "kod", "geokodowanie"))
