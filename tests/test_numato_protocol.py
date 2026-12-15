"""Protokol Numata na simulovanom zariadení (starší aj novší firmvér)."""
import itertools

import pytest

from fader_start import numato


class FakeSerial:
    def __init__(self, width, readall, msb, state):
        self.w, self.ra, self.msb, self.state = width, readall, msb, state
        self.out = b""
        self.is_open = True

    @property
    def in_waiting(self):
        return len(self.out)

    def reset_input_buffer(self):
        self.out = b""

    def close(self):
        self.is_open = False

    def write(self, data):
        c = data.decode().strip()
        r = ""
        if c == "gpio readall":
            if self.ra:
                bits = self.state[::-1] if self.msb else self.state
                r = "%02x" % sum(b << i for i, b in enumerate(bits))
            else:
                r = "Command not found"
        elif c.startswith("gpio read "):
            a = c[10:]
            r = str(self.state[int(a)]) if len(a) == self.w else "Invalid"
        elif c == "ver":
            r = "00000008"
        self.out = (c + "\n\r" + (r + "\n\r" if r else "") + ">").encode()

    def read(self, n):
        d, self.out = self.out[:n], self.out[n:]
        return d


@pytest.mark.parametrize("width,readall,msb", list(itertools.product((1, 3), (False, True), (False, True))))
def test_formats(width, readall, msb):
    state = [1, 0, 1, 1, 0, 1, 1, 1]
    n = numato.Numato("FAKE")
    n._ser = FakeSerial(width, readall, msb, state)
    n._timeout = 0.2
    n._detect_index_format()
    n._detect_readall()
    assert n.use_readall is readall
    assert n.read_all() == state


def test_bit_order_verified_lazily_when_idle_state_is_symmetric():
    """Pri samých 1 sa poradie bitov nedá rozlíšiť; opraví sa pri prvom nesymetrickom stave."""
    fake = FakeSerial(1, True, True, [1] * 8)        # firmvér vracia IO0 ako najvyšší bit
    n = numato.Numato("FAKE")
    n._ser = fake
    n._timeout = 0.2
    n._detect_index_format()
    n._detect_readall()
    assert n.use_readall and not n._verified
    assert n.read_all() == [1] * 8
    fake.state = [0, 1, 1, 1, 1, 1, 1, 1]            # fader na IO0
    assert n.read_all() == [0, 1, 1, 1, 1, 1, 1, 1]  # správne už pri prvom čítaní
    assert n._verified
    fake.state = [1, 1, 0, 1, 1, 1, 1, 1]
    assert n.read_all() == [1, 1, 0, 1, 1, 1, 1, 1]
