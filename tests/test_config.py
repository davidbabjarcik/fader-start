import copy
import json
from pathlib import Path

import pytest

from fader_start import config

ROOT = Path(__file__).resolve().parent.parent


def base():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def test_default_config_loads():
    cfg = config.load(ROOT / "config.json")
    assert [c.deck for c in cfg.active_channels] == ["A", "B", "C", "D"]
    assert [(c.start_io, c.stop_io) for c in cfg.channels] == [(0, 1), (2, 3), (4, 5), (6, 7)]
    assert cfg.numato_vid == 0x2A19


def test_duplicate_io_rejected():
    d = base()
    d["channels"][1]["start_io"] = 0
    with pytest.raises(config.ConfigError, match="IO0"):
        config.parse(d)


def test_duplicate_cc_rejected():
    d = base()
    d["channels"][1]["midi_cc"] = 20
    with pytest.raises(config.ConfigError, match="CC 20"):
        config.parse(d)


def test_disabled_channel_does_not_conflict():
    d = base()
    d["channels"][1]["start_io"] = 0
    d["channels"][1]["enabled"] = False
    cfg = config.parse(copy.deepcopy(d))
    assert len(cfg.active_channels) == 3


def test_bad_deck_and_io_range():
    d = base()
    d["channels"][0]["deck"] = "E"
    with pytest.raises(config.ConfigError):
        config.parse(d)
    d = base()
    d["channels"][0]["start_io"] = 9
    with pytest.raises(config.ConfigError):
        config.parse(d)


def test_active_level():
    assert config.parse(base()).active_level == "low"
    d = base()
    d["active_level"] = "HIGH"
    assert config.parse(d).active_level == "high"
    d["active_level"] = "plus5"
    with pytest.raises(config.ConfigError, match="active_level"):
        config.parse(d)
