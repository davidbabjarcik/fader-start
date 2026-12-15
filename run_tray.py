"""Vstup pre FaderStart.exe (bez konzoly, ikona v tray)."""
import sys

from fader_start.cli import main

if __name__ == "__main__":
    sys.exit(main())
