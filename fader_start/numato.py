"""Komunikácia s Numato Lab 8 Channel USB GPIO (USBGPIO8, starší PIC firmvér).

Protokol (sériový port, USB CDC):
    gpio read 0\\r   -> echo, riadok "0"/"1", prompt ">"
    gpio readall\\r  -> echo, hex bajt (napr. "fe"), prompt ">"   (nie každý firmvér)
    gpio iodir ff\\r -> všetky IO ako vstupy

Staršie firmvéry berú index IO ako "0", novšie ako "00" / "000" – zistí sa automaticky.
"""
from __future__ import annotations

import time

import serial
from serial.tools import list_ports

IO_COUNT = 8


class NumatoError(Exception):
    """Numato sa nedá nájsť, otvoriť alebo nereaguje."""


def find_port(vid: int, configured: str = "auto") -> str:
    """Vráti názov COM portu. `configured` != "auto" sa použije priamo."""
    if configured and configured.lower() != "auto":
        return configured
    for p in list_ports.comports():
        if p.vid == vid:
            return p.device
    raise NumatoError(f"Numato (VID 0x{vid:04X}) som nenašiel – je pripojený USB kábel?")


class Numato:
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 0.5):
        self.port = port
        self._baud = baudrate
        self._timeout = timeout
        self._ser: serial.Serial | None = None
        self._idx_width = 1          # 1 -> "0", 2 -> "00", 3 -> "000"
        self.use_readall = False
        self._msb_first = False      # True, ak readall vracia IO0 ako najvyšší bit
        self._verified = False       # poradie bitov readall potvrdené porovnaním s čítaním po jednom
        self.version = ""

    # ---- spojenie -------------------------------------------------------
    def open(self) -> None:
        try:
            self._ser = serial.Serial(self.port, self._baud, timeout=self._timeout, write_timeout=1)
        except serial.SerialException as e:
            raise NumatoError(f"Nedá sa otvoriť {self.port}: {e}")
        try:
            self._ser.reset_input_buffer()
            self._cmd("")  # vyčistí prípadný rozpísaný príkaz
            self.version = self._try_version()
            self._cmd("gpio iodir ff")  # všetko vstupy
            self._detect_index_format()
            self._detect_readall()
        except (serial.SerialException, OSError) as e:
            self.close()
            raise NumatoError(f"Chyba komunikácie s {self.port}: {e}")
        except NumatoError:
            self.close()
            raise

    def close(self) -> None:
        if self._ser is not None:
            try:
                self._ser.close()
            except Exception:
                pass
            self._ser = None

    @property
    def is_open(self) -> bool:
        return self._ser is not None and self._ser.is_open

    # ---- nízka úroveň ---------------------------------------------------
    def _cmd(self, text: str) -> list[str]:
        """Pošle príkaz, vráti riadky odpovede bez echa a promptu."""
        assert self._ser is not None
        self._ser.reset_input_buffer()
        self._ser.write(text.encode("ascii") + b"\r")
        buf = b""
        deadline = time.monotonic() + self._timeout
        while time.monotonic() < deadline:
            chunk = self._ser.read(self._ser.in_waiting or 1)
            if chunk:
                buf += chunk
                if buf.rstrip().endswith(b">"):
                    break
        else:
            if not buf:
                raise NumatoError("Numato neodpovedá.")
        lines = [ln.strip() for ln in buf.decode("ascii", "ignore").replace("\r", "\n").split("\n")]
        out = []
        for ln in lines:
            ln = ln.rstrip(">").strip()
            if ln and ln != text.strip():
                out.append(ln)
        return out

    def _try_version(self) -> str:
        try:
            lines = self._cmd("ver")
            return lines[0] if lines else ""
        except NumatoError:
            return ""

    def _idx(self, n: int) -> str:
        return str(n).zfill(self._idx_width)

    @staticmethod
    def _as_bit(lines: list[str]) -> int | None:
        for ln in lines:
            if ln in ("0", "1"):
                return int(ln)
        return None

    # ---- automatická detekcia formátu ----------------------------------
    def _detect_index_format(self) -> None:
        for width in (1, 3, 2):
            self._idx_width = width
            if self._as_bit(self._cmd(f"gpio read {self._idx(0)}")) is not None:
                return
        raise NumatoError("Numato neodpovedalo na „gpio read“ v žiadnom známom formáte.")

    def _read_each(self) -> list[int]:
        bits = []
        for i in range(IO_COUNT):
            b = self._as_bit(self._cmd(f"gpio read {self._idx(i)}"))
            if b is None:
                raise NumatoError(f"Neplatná odpoveď pri čítaní IO{i}.")
            bits.append(b)
        return bits

    def _parse_readall(self) -> list[int] | None:
        try:
            lines = self._cmd("gpio readall")
        except NumatoError:
            return None
        for ln in lines:
            if len(ln) in (1, 2) and all(c in "0123456789abcdefABCDEF" for c in ln):
                val = int(ln, 16)
                lsb = [(val >> i) & 1 for i in range(IO_COUNT)]
                return lsb[::-1] if self._msb_first else lsb
        return None

    def _detect_readall(self) -> None:
        self.use_readall = False
        self._msb_first = False
        self._verified = False
        for _ in range(3):  # stav sa môže medzi čítaniami zmeniť, skús znova
            each = self._read_each()
            ra = self._parse_readall()
            if ra is None:
                return  # firmvér readall nepodporuje -> čítame po jednom
            if ra == each:
                self.use_readall = True
                self._verified = each != each[::-1]  # pri symetrickom stave (napr. samé 1) sa poradie nedá overiť
                return
            self._msb_first = True
            if self._parse_readall() == each:
                self.use_readall = True
                self._verified = True
                return
            self._msb_first = False
        # readall nesedí s jednotlivými čítaniami -> radšej pomalšie, ale správne

    # ---- verejné API ----------------------------------------------------
    def read_all(self) -> list[int]:
        """Stav IO0..IO7 (0 alebo 1). Pri chybe spojenia vyhodí NumatoError."""
        if not self.is_open:
            raise NumatoError("Numato nie je otvorené.")
        try:
            if self.use_readall:
                ra = self._parse_readall()
                if ra is not None:
                    if not self._verified and ra != ra[::-1]:
                        # prvý nesymetrický stav: overíme poradie bitov čítaním po jednom
                        each = self._read_each()
                        if each == ra:
                            self._verified = True
                        elif each == ra[::-1]:
                            self._msb_first = not self._msb_first
                            self._verified = True
                        return each
                    return ra
            return self._read_each()
        except (serial.SerialException, OSError) as e:
            self.close()
            raise NumatoError(f"Spojenie s Numato sa prerušilo: {e}")

    def describe(self) -> str:
        mode = "readall (1 príkaz)" if self.use_readall else "čítanie po jednom IO"
        return f"{self.port}, formát indexu {self._idx_width} znak(y), {mode}" + (
            f", firmvér {self.version}" if self.version else ""
        )


if __name__ == "__main__":
    # Rýchly test hardvéru: python -m fader_start.numato
    from . import config as _config

    cfg = _config.load()
    port = find_port(cfg.numato_vid, cfg.numato_port)
    n = Numato(port, cfg.baudrate)
    n.open()
    print("Pripojené:", n.describe())
    try:
        while True:
            print("\r" + " ".join(f"IO{i}={b}" for i, b in enumerate(n.read_all())), end="", flush=True)
            time.sleep(cfg.polling_ms / 1000)
    except KeyboardInterrupt:
        pass
    finally:
        n.close()
