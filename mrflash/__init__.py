import os
import sys

__version__ = "1.0.2"

# pyusb va incluido en mrflash/_vendor: no depende de paquetes externos
_VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_vendor")
if _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)
