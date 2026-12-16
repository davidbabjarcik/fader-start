"""Hlavná slučka: číta Numato, rozpoznáva hrany a posiela MIDI do Traktora."""
from __future__ import annotations

import threading
import time
from typing import Callable

from . import traktor
from .config import Channel, Config
from .engine import EdgeDetector
from .logsetup import get as get_log
from .midi_out import MidiError, MidiOut, NullMidi
from .numato import Numato, NumatoError, find_port
from .simulate import FakeNumato

RECONNECT_S = 2.0
CC_PLAY = 127
CC_PAUSE = 0


class Runner(threading.Thread):
    """Beží na pozadí. Stav (numato_ok, midi_ok, decks) číta tray alebo testovací režim."""

    def __init__(
        self,
        cfg: Config,
        *,
        send_midi: bool = True,
        simulate: bool = False,
        on_bits: Callable[[list[int]], None] | None = None,
        on_io: Callable[[int, int, int], None] | None = None,
        on_event: Callable[[str], None] | None = None,
        on_change: Callable[[], None] | None = None,
    ):
        super().__init__(name="fader-runner", daemon=True)
        self.cfg = cfg
        self.send_midi = send_midi
        self.simulate = simulate
        self.on_bits = on_bits
        self.on_io = on_io
        self.on_event = on_event
        self.on_change = on_change

        self.stop_evt = threading.Event()
        self.enabled = True  # False = hrany sa čítajú, ale nič sa nespúšťa ani neposiela
        self.numato_ok = False
        self.numato_info = "nepripojené"
        self.midi_ok = False
        self.midi_info = "nepripojené"
        self.decks: dict[str, bool] = {c.deck: False for c in cfg.active_channels}
        self.last_bits: list[int] = []

        self._io_map: dict[int, tuple[Channel, str]] = {}
        for ch in cfg.active_channels:
            self._io_map[ch.start_io] = (ch, "start")
            self._io_map[ch.stop_io] = (ch, "stop")
        self._numato = None
        self._midi = None
        self._det = EdgeDetector(cfg.debounce_ms)
        self._last_err: dict[str, str] = {}
        self._traktor_done = False
        self.log = get_log()

    # ---- ovládanie ------------------------------------------------------
    def stop(self) -> None:
        self.stop_evt.set()

    def _changed(self) -> None:
        if self.on_change:
            try:
                self.on_change()
            except Exception:
                self.log.exception("Chyba v on_change")

    def _event(self, text: str) -> None:
        self.log.info(text)
        if self.on_event:
            self.on_event(text)

    def _err_once(self, key: str, text: str) -> None:
        """Chybu zaloguje len pri zmene, aby sa log nezaplnil opakovaním každé 2 s."""
        if self._last_err.get(key) != text:
            self._last_err[key] = text
            self.log.warning(text)

    def set_enabled(self, value: bool) -> None:
        if value != self.enabled:
            self.enabled = value
            self.log.info("Fader start %s.", "ZAPNUTÝ" if value else "VYPNUTÝ (hrany sa ignorujú, do Traktora sa nič neposiela)")
            self._changed()

    # ---- Numato ---------------------------------------------------------
    def _connect_numato(self) -> None:
        try:
            if self.simulate:
                dev = FakeNumato()
            else:
                dev = Numato(find_port(self.cfg.numato_vid, self.cfg.numato_port), self.cfg.baudrate)
            dev.open()
        except NumatoError as e:
            self._err_once("numato", str(e))
            if self.numato_info != "nepripojené":
                self.numato_info = "nepripojené"
                self._changed()
            return
        self._numato = dev
        self._det.reset()
        self.numato_ok = True
        self.numato_info = dev.describe()
        self._last_err.pop("numato", None)
        self.log.info("Numato pripojené: %s", self.numato_info)
        self._changed()

    def _numato_lost(self, why: str) -> None:
        self.log.warning("Numato odpojené: %s", why)
        if self._numato is not None:
            self._numato.close()
        self._numato = None
        self.numato_ok = False
        self.numato_info = "nepripojené"
        self._changed()

    # ---- MIDI -----------------------------------------------------------
    def _connect_midi(self) -> None:
        try:
            dev = NullMidi() if self.simulate else MidiOut(self.cfg.midi_port_name, self.cfg.midi_channel)
            dev.open()
        except MidiError as e:
            self._err_once("midi", str(e))
            return
        self._midi = dev
        self.midi_ok = True
        self.midi_info = dev.name
        self._last_err.pop("midi", None)
        self.log.info("MIDI port otvorený: %s (kanál %d)", dev.name, self.cfg.midi_channel)
        self._changed()
        self._maybe_launch_traktor()

    def _midi_lost(self, why: str) -> None:
        self.log.warning("MIDI port stratený: %s", why)
        if self._midi is not None:
            self._midi.close()
        self._midi = None
        self.midi_ok = False
        self.midi_info = "nepripojené"
        self._changed()

    def _maybe_launch_traktor(self) -> None:
        exe = self.cfg.traktor_exe
        if self._traktor_done or not exe or self.simulate or not self.send_midi:
            return
        self._traktor_done = True
        if not traktor.exists(exe):
            self.log.warning("Cesta k Traktoru v configu neexistuje: %s", exe)
            return

        def go() -> None:
            if self.stop_evt.wait(self.cfg.traktor_start_delay_s):
                return
            if traktor.is_running(exe):
                self.log.info("Traktor už beží, nespúšťam ho znova.")
                return
            self.log.info("Spúšťam Traktor: %s", exe)
            try:
                traktor.launch(exe)
            except OSError as e:
                self.log.error("Traktor sa nepodarilo spustiť: %s", e)

        threading.Thread(target=go, name="traktor-launch", daemon=True).start()

    # ---- spracovanie hrán ----------------------------------------------
    def _process(self, bits: list[int], now: float) -> None:
        if self.cfg.active_level == "high":
            bits = [1 - b for b in bits]  # ďalej platí vždy „0 = aktívne“
        self.last_bits = bits
        falls, changes = self._det.update(bits, now)
        if self.on_io:
            for io, a, b in changes:
                self.on_io(io, a, b)
        if self.on_bits:
            self.on_bits(bits)
        for io in falls:
            if not self.enabled:
                self.log.debug("Fader start je vypnutý, hrana na IO%d sa ignoruje", io)
                continue
            hit = self._io_map.get(io)
            if hit is None:
                self.log.debug("Hrana na nepriradenom IO%d", io)
                continue
            self._action(*hit)

    def _action(self, ch: Channel, kind: str) -> None:
        play = kind == "start"
        value = CC_PLAY if play else CC_PAUSE
        what = "START → PLAY" if play else "STOP → PAUSE"
        head = f"{ch.name} (Deck {ch.deck}): {what}"

        if not self.send_midi:
            self.decks[ch.deck] = play
            self._event(f"{head}   [TEST – MIDI sa neposiela, bolo by CC {ch.midi_cc} = {value}]")
            self._changed()
            return
        if self._midi is None:
            self.log.warning("%s – MIDI port nie je pripojený, príkaz sa NEPOSLAL.", head)
            return
        try:
            self._midi.send_cc(ch.midi_cc, value)
        except MidiError as e:
            self._midi_lost(str(e))
            self.log.warning("%s – príkaz sa NEPOSLAL.", head)
            return
        self.decks[ch.deck] = play
        self._event(f"{head}   [MIDI CC {ch.midi_cc} = {value}, kanál {self.cfg.midi_channel}]")
        self._changed()

    def _tick(self, period: float, nxt: dict[str, float]) -> None:
        t0 = time.monotonic()
        if not self.numato_ok and t0 >= nxt["numato"]:
            self._connect_numato()
            nxt["numato"] = t0 + RECONNECT_S
        if self.send_midi and not self.midi_ok and t0 >= nxt["midi"]:
            self._connect_midi()
            nxt["midi"] = t0 + RECONNECT_S

        if self.numato_ok:
            try:
                bits = self._numato.read_all()
            except NumatoError as e:
                self._numato_lost(str(e))
                return
            self._process(bits, time.monotonic())

        wait = period - (time.monotonic() - t0)
        self.stop_evt.wait(max(wait, 0.005 if self.numato_ok else 0.2))

    # ---- hlavná slučka --------------------------------------------------
    def run(self) -> None:
        self.log.info("Štart (kanály: %s)", ", ".join(f"{c.name}→Deck {c.deck}" for c in self.cfg.active_channels))
        period = self.cfg.polling_ms / 1000.0
        next_times = {"numato": 0.0, "midi": 0.0}
        try:
            while not self.stop_evt.is_set():
                try:
                    self._tick(period, next_times)
                except Exception:
                    self.log.exception("Neočakávaná chyba v hlavnej slučke (pokračujem)")
                    self.stop_evt.wait(1.0)
        finally:
            if self._numato is not None:
                self._numato.close()
            if self._midi is not None:
                self._midi.close()
            self.log.info("Zastavené.")
