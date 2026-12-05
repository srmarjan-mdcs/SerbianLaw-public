"""Sprečava da Windows ode na spavanje dok proces radi.

Koristi `SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)`: ne menja
podešavanja napajanja, važi samo dok je proces živ i automatski prestaje kad se
proces završi. Ne sprečava spavanje pri zatvaranju poklopca ili ručnom
izboru „Sleep“. Na drugim sistemima ne radi ništa.
"""
from __future__ import annotations

import sys

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def drzi_budnim() -> bool:
    if sys.platform != "win32":
        return False
    import ctypes
    return bool(ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED))


def pusti() -> None:
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
