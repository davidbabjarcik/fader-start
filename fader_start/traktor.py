"""Spustenie Traktora až keď existuje MIDI port (inak by mapovanie nefungovalo)."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

CREATE_NO_WINDOW = 0x08000000


def is_running(exe_path: str) -> bool:
    name = Path(exe_path).name
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {name}", "/NH"],
            capture_output=True, text=True, creationflags=CREATE_NO_WINDOW, timeout=10,
        ).stdout
    except Exception:
        return False
    return name.lower() in out.lower()


def launch(exe_path: str) -> None:
    exe = Path(exe_path)
    subprocess.Popen([str(exe)], cwd=str(exe.parent))


def exists(exe_path: str) -> bool:
    return bool(exe_path) and os.path.isfile(exe_path)
