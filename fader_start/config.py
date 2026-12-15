"""Načítanie a kontrola konfigurácie (config.json)."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path


class ConfigError(Exception):
    """Chyba v config.json (správa je po slovensky, určená človeku)."""


@dataclass
class Channel:
    name: str
    enabled: bool
    deck: str
    start_io: int
    stop_io: int
    midi_cc: int


@dataclass
class Config:
    numato_port: str = "auto"
    numato_vid: int = 0x2A19
    baudrate: int = 115200
    midi_port_name: str = "FaderStart"
    midi_channel: int = 1  # 1-16
    active_level: str = "low"  # "low" = zopnutie je 0 V (optočlen), "high" = zopnutie je 1
    polling_ms: int = 30
    debounce_ms: int = 80
    traktor_exe: str = ""
    traktor_start_delay_s: float = 3.0
    channels: list[Channel] = field(default_factory=list)

    @property
    def active_channels(self) -> list[Channel]:
        return [c for c in self.channels if c.enabled]


def app_dir() -> Path:
    """Priečinok s .exe (alebo so skriptom), tam leží config.json a log."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def default_config_path() -> Path:
    return app_dir() / "config.json"


def _int(value, what: str, lo: int, hi: int) -> int:
    try:
        n = int(value, 0) if isinstance(value, str) else int(value)
    except (TypeError, ValueError):
        raise ConfigError(f"{what}: „{value}“ nie je číslo.")
    if not lo <= n <= hi:
        raise ConfigError(f"{what}: {n} je mimo rozsahu {lo}–{hi}.")
    return n


def _level(value) -> str:
    v = str(value).strip().lower()
    if v not in ("low", "high"):
        raise ConfigError(f"active_level: musí byť \"low\" alebo \"high\" (je „{value}“).")
    return v


def parse(data: dict) -> Config:
    numato = data.get("numato", {})
    midi = data.get("midi", {})
    traktor = data.get("traktor", {})

    cfg = Config(
        numato_port=str(numato.get("port", "auto")),
        numato_vid=_int(numato.get("vid", "0x2A19"), "numato.vid", 0, 0xFFFF),
        baudrate=_int(numato.get("baudrate", 115200), "numato.baudrate", 1200, 4_000_000),
        midi_port_name=str(midi.get("port_name", "FaderStart")),
        midi_channel=_int(midi.get("channel", 1), "midi.channel", 1, 16),
        active_level=_level(data.get("active_level", "low")),
        polling_ms=_int(data.get("polling_ms", 30), "polling_ms", 5, 1000),
        debounce_ms=_int(data.get("debounce_ms", 80), "debounce_ms", 0, 2000),
        traktor_exe=str(traktor.get("exe", "")),
        traktor_start_delay_s=float(traktor.get("start_delay_s", 3)),
    )

    raw_channels = data.get("channels")
    if not isinstance(raw_channels, list) or not raw_channels:
        raise ConfigError("channels: chýba zoznam kanálov.")

    for i, ch in enumerate(raw_channels, start=1):
        label = f"channels[{i}]"
        deck = str(ch.get("deck", "")).upper()
        if deck not in ("A", "B", "C", "D"):
            raise ConfigError(f"{label}.deck: musí byť A, B, C alebo D (je „{deck}“).")
        cfg.channels.append(
            Channel(
                name=str(ch.get("name", f"Kanál {i}")),
                enabled=bool(ch.get("enabled", True)),
                deck=deck,
                start_io=_int(ch.get("start_io"), f"{label}.start_io", 0, 7),
                stop_io=_int(ch.get("stop_io"), f"{label}.stop_io", 0, 7),
                midi_cc=_int(ch.get("midi_cc"), f"{label}.midi_cc", 0, 127),
            )
        )

    _check_conflicts(cfg.active_channels)
    return cfg


def _check_conflicts(channels: list[Channel]) -> None:
    used_io: dict[int, str] = {}
    used_cc: dict[int, str] = {}
    used_deck: dict[str, str] = {}
    for c in channels:
        if c.start_io == c.stop_io:
            raise ConfigError(f"{c.name}: START a STOP nemôžu byť na tom istom IO ({c.start_io}).")
        for io in (c.start_io, c.stop_io):
            if io in used_io:
                raise ConfigError(f"IO{io} používa „{used_io[io]}“ aj „{c.name}“.")
            used_io[io] = c.name
        if c.midi_cc in used_cc:
            raise ConfigError(f"MIDI CC {c.midi_cc} používa „{used_cc[c.midi_cc]}“ aj „{c.name}“.")
        used_cc[c.midi_cc] = c.name
        if c.deck in used_deck:
            raise ConfigError(f"Deck {c.deck} je pridelený kanálom „{used_deck[c.deck]}“ aj „{c.name}“.")
        used_deck[c.deck] = c.name


def load(path: Path | None = None) -> Config:
    path = path or default_config_path()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ConfigError(f"Nenašiel som {path}.")
    except json.JSONDecodeError as e:
        raise ConfigError(f"{path.name}: chyba v JSON na riadku {e.lineno} ({e.msg}).")
    return parse(data)


if __name__ == "__main__":
    try:
        c = load()
    except ConfigError as e:
        print(f"CHYBA: {e}")
        sys.exit(1)
    print(f"Config OK ({default_config_path()})")
    print(f"  Numato: port={c.numato_port}, VID=0x{c.numato_vid:04X}")
    print(f"  MIDI: port „{c.midi_port_name}“, kanál {c.midi_channel}")
    print(f"  Aktívna úroveň: {c.active_level}")
    print(f"  Polling {c.polling_ms} ms, debounce {c.debounce_ms} ms")
    for ch in c.channels:
        state = "zapnutý" if ch.enabled else "VYPNUTÝ"
        print(f"  {ch.name}: deck {ch.deck}, START=IO{ch.start_io}, STOP=IO{ch.stop_io}, CC {ch.midi_cc} [{state}]")
