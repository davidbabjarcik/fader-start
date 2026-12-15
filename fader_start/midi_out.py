"""Odosielanie MIDI do virtuálneho portu (loopMIDI) pre Traktor."""
from __future__ import annotations

try:
    import mido
    _IMPORT_ERROR = None
except Exception as e:  # chýba python-rtmidi a pod.
    mido = None
    _IMPORT_ERROR = e


class MidiError(Exception):
    """MIDI port sa nedá nájsť alebo otvoriť."""


def list_outputs() -> list[str]:
    if mido is None:
        raise MidiError(f"MIDI knižnica sa nenačítala: {_IMPORT_ERROR}")
    return list(mido.get_output_names())


class MidiOut:
    def __init__(self, port_name: str, channel: int = 1):
        self.wanted = port_name
        self.channel = channel  # 1-16
        self.name = ""
        self._port = None

    def open(self) -> None:
        names = list_outputs()
        # loopMIDI pridáva k názvu poradové číslo ("FaderStart 1"), preto hľadáme podľa začiatku/podreťazca
        wanted = self.wanted.lower()
        match = next((n for n in names if n.lower() == wanted), None) or next(
            (n for n in names if wanted in n.lower()), None
        )
        if match is None:
            shown = ", ".join(names) if names else "žiadne"
            raise MidiError(f"MIDI port „{self.wanted}“ neexistuje (dostupné: {shown}). Beží loopMIDI?")
        try:
            self._port = mido.open_output(match)
        except Exception as e:
            raise MidiError(f"MIDI port „{match}“ sa nedá otvoriť: {e}")
        self.name = match

    def close(self) -> None:
        if self._port is not None:
            try:
                self._port.close()
            except Exception:
                pass
            self._port = None

    @property
    def is_open(self) -> bool:
        return self._port is not None

    def send_cc(self, cc: int, value: int) -> None:
        if self._port is None:
            raise MidiError("MIDI port nie je otvorený.")
        try:
            self._port.send(mido.Message("control_change", channel=self.channel - 1, control=cc, value=value))
        except Exception as e:
            self.close()
            raise MidiError(f"Odoslanie MIDI zlyhalo: {e}")


class NullMidi:
    """Náhrada pri simulácii: nič neposiela, len sa tvári, že je pripojená."""

    name = "(simulácia – MIDI sa neposiela)"
    is_open = True

    def open(self) -> None:
        pass

    def close(self) -> None:
        pass

    def send_cc(self, cc: int, value: int) -> None:
        pass
