"""Hlavná logika: hrana na IO -> správny MIDI príkaz (bez hardvéru)."""
from pathlib import Path

from fader_start import config
from fader_start.core import CC_PAUSE, CC_PLAY, Runner

ROOT = Path(__file__).resolve().parent.parent


class RecMidi:
    def __init__(self):
        self.sent = []

    def send_cc(self, cc, value):
        self.sent.append((cc, value))

    def close(self):
        pass


def make(send_midi=True):
    cfg = config.load(ROOT / "config.json")
    r = Runner(cfg, send_midi=send_midi)
    r._midi = RecMidi()
    return r


def bits(*low):
    b = [1] * 8
    for i in low:
        b[i] = 0
    return b


def test_start_and_stop_per_deck():
    r = make()
    r._process(bits(), 0.0)                  # základný stav
    r._process(bits(4), 0.1)                 # Deck C START (IO4)
    r._process(bits(), 0.2)
    r._process(bits(7), 0.5)                 # Deck D STOP (IO7)
    assert r._midi.sent == [(22, CC_PLAY), (23, CC_PAUSE)]
    assert r.decks["C"] is True and r.decks["D"] is False


def test_all_four_decks_independent():
    r = make()
    r._process(bits(), 0.0)
    for n, io in enumerate((0, 2, 4, 6)):
        r._process(bits(io), 1.0 + n)
        r._process(bits(), 1.5 + n)
    assert [cc for cc, _ in r._midi.sent] == [20, 21, 22, 23]
    assert all(v == CC_PLAY for _, v in r._midi.sent)


def test_test_mode_sends_nothing():
    r = make(send_midi=False)
    r._process(bits(), 0.0)
    r._process(bits(0), 0.1)
    assert r._midi.sent == []
    assert r.decks["A"] is True              # ale stav deckov sa ukáže


def test_no_midi_port_does_not_crash_and_does_not_mark_playing():
    r = make()
    r._midi = None
    r._process(bits(), 0.0)
    r._process(bits(0), 0.1)
    assert r.decks["A"] is False


def test_active_high_inverts_signal():
    cfg = config.load(ROOT / "config.json")
    cfg.active_level = "high"
    r = Runner(cfg, send_midi=True)
    r._midi = RecMidi()
    idle = [0] * 8                           # pri "high" je pokoj 0 a zopnutie 1
    r._process(idle, 0.0)
    r._process([1] + [0] * 7, 0.1)           # IO0 -> aktívne = Deck A START
    assert r._midi.sent == [(20, CC_PLAY)]


def test_disabled_ignores_edges_but_tracks_state():
    r = make()
    r._process(bits(), 0.0)
    r.set_enabled(False)
    r._process(bits(0), 0.1)                 # Deck A START počas vypnutia
    assert r._midi.sent == [] and r.decks["A"] is False
    r._process(bits(), 0.3)
    r.set_enabled(True)
    r._process(bits(0), 1.0)                 # po zapnutí už funguje
    assert r._midi.sent == [(20, CC_PLAY)]
