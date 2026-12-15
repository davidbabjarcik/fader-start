"""Simulované Numato pre skúšanie bez hardvéru (--simulate)."""
from __future__ import annotations

import time

CYCLE_S = 16.0
# (od, do, IO) v sekundách – po túto dobu je daný IO v 0 (optočlen zopnutý)
SCRIPT = [
    (2.0, 2.5, 0),    # kanál 1 START (impulz 500 ms)
    (4.0, 4.5, 2),    # kanál 2 START
    (7.0, 7.3, 1),    # kanál 1 STOP
    (9.0, 12.0, 4),   # kanál 3 START nastavený ako trvalý
    (12.0, 12.3, 5),  # kanál 3 STOP
    (13.0, 13.3, 3),  # kanál 2 STOP
    (14.0, 14.5, 6),  # kanál 4 START
    (15.0, 15.3, 7),  # kanál 4 STOP
]


class FakeNumato:
    port = "SIMULÁCIA"

    def __init__(self):
        self._t0 = 0.0
        self.is_open = False

    def open(self) -> None:
        self._t0 = time.monotonic()
        self.is_open = True

    def close(self) -> None:
        self.is_open = False

    def read_all(self) -> list[int]:
        t = (time.monotonic() - self._t0) % CYCLE_S
        bits = [1] * 8
        for start, end, io in SCRIPT:
            if start <= t < end:
                bits[io] = 0
        return bits

    def describe(self) -> str:
        return "simulované Numato (žiadny hardvér)"
