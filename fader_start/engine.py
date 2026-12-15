"""Detekcia zostupných hrán (1→0) na vstupoch Numata s debounce."""
from __future__ import annotations


class EdgeDetector:
    """Prvé čítanie len uloží východiskový stav (nič nespustí), potom hlási zmeny.

    Optočlen zopne → vstup (s pull-upom) klesne na 0. To je hrana 1→0 a pri
    START impulze aj pri trvalom START nastane len raz, pri zopnutí.
    """

    def __init__(self, debounce_ms: int):
        self._debounce = debounce_ms / 1000.0
        self.prev: list[int] | None = None
        self._last_fall: dict[int, float] = {}

    def reset(self) -> None:
        self.prev = None
        self._last_fall.clear()

    def update(self, bits: list[int], now: float) -> tuple[list[int], list[tuple[int, int, int]]]:
        """Vráti (zostupné hrany po debounce, všetky zmeny ako (io, z, na))."""
        if self.prev is None:
            self.prev = list(bits)
            return [], []
        falls: list[int] = []
        changes: list[tuple[int, int, int]] = []
        for io, (a, b) in enumerate(zip(self.prev, bits)):
            if a == b:
                continue
            changes.append((io, a, b))
            if a == 1 and b == 0 and now - self._last_fall.get(io, -1e9) >= self._debounce:
                falls.append(io)
                self._last_fall[io] = now
        self.prev = list(bits)
        return falls, changes
