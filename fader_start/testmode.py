"""Testovací režim: živý výpis stavu všetkých 8 IO, MIDI sa NEPOSIELA."""
from __future__ import annotations

import sys
import threading
import time

from .config import Config
from .core import Runner

_lock = threading.Lock()
_width = 0


def _render(bits: list[int]) -> str:
    # [#] = vstup je AKTÍVNY (pri active_level "low" je to 0 V), [ ] = pokoj (pull-up)
    return "  ".join(f"IO{i} [{'#' if b == 0 else ' '}]" for i, b in enumerate(bits))


def _status(text: str) -> None:
    global _width
    with _lock:
        pad = " " * max(0, _width - len(text))
        sys.stdout.write("\r" + text + pad)
        sys.stdout.flush()
        _width = len(text)


def _line(text: str) -> None:
    global _width
    with _lock:
        sys.stdout.write("\r" + " " * _width + "\r" + text + "\n")
        sys.stdout.flush()
        _width = 0


def run(cfg: Config, simulate: bool = False) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    labels: dict[int, str] = {}
    for ch in cfg.active_channels:
        labels[ch.start_io] = f"{ch.name} START (Deck {ch.deck})"
        labels[ch.stop_io] = f"{ch.name} STOP  (Deck {ch.deck})"

    print("=" * 70)
    print(" Fader Start – TESTOVACÍ REŽIM (MIDI sa neposiela, Traktor sa nespúšťa)")
    print("=" * 70)
    lvl = "0 V / log. 0" if cfg.active_level == "low" else "log. 1"
    print(f" [#] = vstup AKTÍVNY ({lvl}, active_level \"{cfg.active_level}\")    [ ] = pokoj")
    print(" Vytiahni fader a stlač ON – má sa rozsvietiť práve ten IO nižšie:")
    for io in range(8):
        print(f"   IO{io}: {labels.get(io, '(nepoužité)')}")
    print(" Koniec: Ctrl+C                          Made by Lampa for Radio9 2026")
    print("-" * 70)

    def on_io(io: int, a: int, b: int) -> None:
        stamp = time.strftime("%H:%M:%S")
        who = labels.get(io, "(nepoužité)")
        _line(f"{stamp}  IO{io}: {a} -> {b}   {who}")

    def on_event(text: str) -> None:
        _line(f"{time.strftime('%H:%M:%S')}  >>> {text}")

    runner = Runner(
        cfg,
        send_midi=False,
        simulate=simulate,
        on_bits=lambda bits: _status(_render(bits)),
        on_io=on_io,
        on_event=on_event,
    )
    runner.start()
    try:
        while runner.is_alive():
            time.sleep(0.2)
            if not runner.numato_ok:
                _status("Čakám na Numato (pripoj USB kábel)...")
    except KeyboardInterrupt:
        pass
    finally:
        runner.stop()
        runner.join(timeout=2)
    print("\nTest ukončený.")
    return 0
