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


def release() -> None:
    """Uvoľní mutex, aby sa po aktualizácii mohla spustiť nová verzia."""
    global _handle
    if _handle and sys.platform == "win32":
        import ctypes

        ctypes.windll.kernel32.CloseHandle(_handle)
        _handle = None


def ask(title: str, text: str) -> bool:
    """Otázka Áno/Nie; True = Áno."""
    if sys.platform != "win32":
        return False
    import ctypes

    return ctypes.windll.user32.MessageBoxW(None, text, title, 0x04 | 0x20 | 0x1000) == 6  # IDYES


def message_box(title: str, text: str, error: bool = True) -> None:
    """Okno s hláškou (appka beží bez konzoly, tak chyby ukážeme takto)."""
    if sys.platform != "win32":
        print(f"{title}: {text}")
        return
    import ctypes

    icon = 0x10 if error else 0x40  # MB_ICONERROR / MB_ICONINFORMATION
    ctypes.windll.user32.MessageBoxW(None, text, title, icon | 0x1000)  # MB_TOPMOST
