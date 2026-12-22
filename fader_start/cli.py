"""Vstupný bod: tray (predvolene), --test, --simulate, --midi-test, --list-ports."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import __version__, updater
from .config import ConfigError, app_dir, default_config_path, load
from .logsetup import setup as setup_log
from .singleton import acquire, message_box


def _list_ports() -> int:
    from serial.tools import list_ports

    from .midi_out import MidiError, list_outputs

    print("Sériové porty (COM):")
    ports = list(list_ports.comports())
    for p in ports:
        vid = f"0x{p.vid:04X}" if p.vid else "-"
        mark = "   <-- Numato (VID 0x2A19)" if p.vid == 0x2A19 else ""
        print(f"  {p.device:8} VID {vid:7} {p.description}{mark}")
    if not ports:
        print("  (žiadne)")
    print("MIDI výstupy:")
    try:
        names = list_outputs()
        for n in names:
            print(f"  {n}")
        if not names:
            print("  (žiadne – spusti loopMIDI a vytvor port)")
    except MidiError as e:
        print(f"  CHYBA: {e}")
    return 0


def _check_update() -> int:
    from . import updater

    try:
        upd = updater.check(__version__)
    except updater.UpdateError as e:
        print(f"CHYBA: {e}")
        return 1
    print(f"Je dostupná verzia {upd.version} (máš {__version__})." if upd else f"Máš najnovšiu verziu ({__version__}).")
    return 0


def _midi_test(cfg, deck: str) -> int:
    from .midi_out import MidiError, MidiOut

    ch = next((c for c in cfg.channels if c.deck == deck.upper()), None)
    if ch is None:
        print(f"V configu nie je deck {deck}.")
        return 2
    m = MidiOut(cfg.midi_port_name, cfg.midi_channel)
    try:
        m.open()
    except MidiError as e:
        print(f"CHYBA: {e}")
        return 1
    print(f"MIDI test: Deck {ch.deck} = CC {ch.midi_cc}, kanál {cfg.midi_channel}, port {m.name}")
    print("Každé 2 s sa pošle 127 (PLAY) a 0 (PAUSE). V Traktore na mapovaní klikni „Learn“,")
    print("potom už deck sám začne/prestane hrať. Koniec: Ctrl+C")
    try:
        while True:
            for v, what in ((127, "PLAY "), (0, "PAUSE")):
                m.send_cc(ch.midi_cc, v)
                print(f"  {time.strftime('%H:%M:%S')}  CC {ch.midi_cc} = {v:3}  ({what})")
                time.sleep(2)
    except KeyboardInterrupt:
        pass
    except MidiError as e:
        print(f"CHYBA: {e}")
        return 1
    finally:
        m.close()
    return 0


def main(argv: list[str] | None = None, *, default_test: bool = False) -> int:
    ap = argparse.ArgumentParser(prog="FaderStart", description="Fader start: Sonifex S2 → Numato → MIDI → Traktor")
    ap.add_argument("--test", action="store_true", default=default_test, help="testovací režim (IO naživo, bez MIDI)")
    ap.add_argument("--simulate", action="store_true", help="simulované Numato bez hardvéru")
    ap.add_argument("--midi-test", metavar="DECK", help="pošle PLAY/PAUSE pre deck (A–D), na učenie v Traktore")
    ap.add_argument("--list-ports", action="store_true", help="vypíše COM a MIDI porty")
    ap.add_argument("--check-update", action="store_true", help="zistí, či je na GitHube novšia verzia (nič neinštaluje)")
    ap.add_argument("--config", metavar="CESTA", help="iný config.json")
    ap.add_argument("--version", action="version", version=f"Fader Start {__version__}")
    args = ap.parse_args(argv)

    if args.list_ports:
        return _list_ports()

    if args.check_update:
        return _check_update()

    cfg_path = Path(args.config) if args.config else default_config_path()
    try:
        cfg = load(cfg_path)
    except ConfigError as e:
        msg = f"Problém s konfiguráciou:\n\n{e}\n\nSúbor: {cfg_path}"
        if args.test or args.midi_test or sys.stdout is not None:
            print(msg)
        if not (args.test or args.midi_test):
            message_box("Fader Start", msg)
        return 1

    if args.midi_test:
        return _midi_test(cfg, args.midi_test)

    if not acquire():
        msg = "Fader Start už beží (ikona pri hodinách). Ukonči ho cez pravé tlačidlo → Koniec a skús znova."
        if args.test:
            print(msg)
        else:
            message_box("Fader Start", msg)
        return 3

    if args.test:
        setup_log(console=False)
        from . import testmode

        return testmode.run(cfg, simulate=args.simulate)

    log = setup_log(console=False)
    log.info("=== Fader Start %s ===", __version__)
    if getattr(sys, "frozen", False):
        updater.cleanup(app_dir())
    from .tray import TrayApp

    TrayApp(cfg, simulate=args.simulate).run()
    return 0
