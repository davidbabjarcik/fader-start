"""Vstup pre FaderStart-test.exe (konzola, predvolene testovací režim)."""
import sys

from fader_start.cli import main

if __name__ == "__main__":
    code = 1
    try:
        code = main(default_test=True)
    finally:
        # okno sa po chybe nesmie hneď zavrieť, aby si človek stihol prečítať hlášku
        if code not in (0,) and sys.stdin is not None:
            try:
                input("\nStlač Enter pre zatvorenie...")
            except EOFError:
                pass
    sys.exit(code)
