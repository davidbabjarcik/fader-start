"""Ochrana pred dvojitým spustením (Windows mutex)."""
from __future__ import annotations

import sys

ERROR_ALREADY_EXISTS = 183
_handle = None  # držíme, aby mutex žil do konca procesu


def acquire(name: str = "Local\\FaderStart-Radio9") -> bool:
    """True = sme jediná inštancia. Mimo Windows vždy True."""
    global _handle
    if sys.platform != "win32":
        return True
    import ctypes

    kernel32 = ctypes.windll.kernel32
    _handle = kernel32.CreateMutexW(None, False, name)
    return kernel32.GetLastError() != ERROR_ALREADY_EXISTS


def message_box(title: str, text: str) -> None:
    """Okno s hláškou (appka beží bez konzoly, tak chyby ukážeme takto)."""
    if sys.platform != "win32":
        print(f"{title}: {text}")
        return
    import ctypes

    ctypes.windll.user32.MessageBoxW(None, text, title, 0x10 | 0x1000)  # MB_ICONERROR | MB_TOPMOST
