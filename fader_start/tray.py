"""Ikona v oznamovacej oblasti (tray) so stavom Numata, MIDI a 4 deckov."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

from . import __version__, singleton, updater
from .config import Config, ConfigError, app_dir, default_config_path, load
from .core import Runner
from .logsetup import get as get_log, log_path

GREEN = (46, 158, 91, 255)
ORANGE = (224, 160, 32, 255)
RED = (208, 59, 59, 255)
GRAY = (130, 130, 130, 255)


def resource(rel: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / rel


def _nine() -> Image.Image:
    return Image.open(resource("assets/icon.png")).convert("RGBA")


def make_icon(color: tuple[int, int, int, int]) -> Image.Image:
    """Ikona loga (9) s farebným bodom stavu v rohu."""
    img = _nine().resize((64, 64), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    d.ellipse((38, 38, 63, 63), fill=color, outline=(255, 255, 255, 255), width=3)
    return img


class TrayApp:
    def __init__(self, cfg: Config, simulate: bool = False):
        self.cfg = cfg
        self.simulate = simulate
        self.log = get_log()
        self.runner: Runner | None = None
        self.icon: pystray.Icon | None = None
        self._updating = threading.Lock()
        self.enabled = True  # zapnutie/vypnutie fader startu (pamätá sa aj po znovunačítaní configu)

    # ---- stav -----------------------------------------------------------
    def _color(self):
        r = self.runner
        if not self.enabled:
            return GRAY
        if r is None or not r.numato_ok:
            return RED
        if not r.midi_ok:
            return ORANGE
        return GREEN

    def _title(self) -> str:
        r = self.runner
        if r is None:
            return "Fader Start"
        parts = [f"Fader Start {__version__}" + ("" if self.enabled else "  – VYPNUTÝ"), f"Numato: {'OK' if r.numato_ok else 'ODPOJENÉ'}",
                 f"MIDI: {'OK' if r.midi_ok else 'ODPOJENÉ'}"]
        return "\n".join(parts)[:127]

    def _refresh(self) -> None:
        if self.icon is None:
            return
        self.icon.icon = make_icon(self._color())
        self.icon.title = self._title()
        self.icon.update_menu()

    # ---- menu -----------------------------------------------------------
    def _deck_item(self, deck: str, name: str) -> pystray.MenuItem:
        def text(_item) -> str:
            playing = self.runner.decks.get(deck, False) if self.runner else False
            return f"Deck {deck} ({name}):  {'▶ hrá' if playing else '■ stojí'}"

        return pystray.MenuItem(text, None, enabled=False)

    def _menu(self) -> pystray.Menu:
        items = [
            pystray.MenuItem(
                lambda _i: "Numato: " + (f"pripojené ({self.runner.numato_info})" if self.runner and self.runner.numato_ok else "ODPOJENÉ"),
                None, enabled=False),
            pystray.MenuItem(
                lambda _i: "MIDI: " + (f"pripojené ({self.runner.midi_info})" if self.runner and self.runner.midi_ok else "ODPOJENÉ"),
                None, enabled=False),
            pystray.Menu.SEPARATOR,
        ]
        items += [self._deck_item(c.deck, c.name) for c in self.cfg.active_channels]
        items += [
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Otvoriť log", self._open_log),
            pystray.MenuItem("Upraviť config.json", self._open_config),
            pystray.MenuItem("Znovu načítať config", self._reload),
            pystray.MenuItem("Skontrolovať aktualizácie", self._check_updates),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Fader start zapnutý (odškrtni = vypnúť)", self._toggle, checked=lambda _i: self.enabled),
            pystray.MenuItem("Made by Lampa for Radio9 2026", None, enabled=False),
            pystray.MenuItem(f"Koniec (Fader Start {__version__})", self._quit),
        ]
        return pystray.Menu(*items)

    # ---- akcie ----------------------------------------------------------
    def _open_log(self, *_):
        p = log_path()
        if p.exists():
            os.startfile(str(p))  # type: ignore[attr-defined]

    def _open_config(self, *_):
        subprocess.Popen(["notepad.exe", str(default_config_path())])

    def _reload(self, *_):
        try:
            new_cfg = load()
        except ConfigError as e:
            self.log.error("Config sa nenačítal: %s", e)
            if self.icon:
                self.icon.notify(str(e), "Fader Start – chyba v config.json")
            return
        self.log.info("Znovu načítavam config.")
        self._stop_runner()
        self.cfg = new_cfg
        self._start_runner()
        if self.icon:
            self.icon.menu = self._menu()
        self._refresh()

    def _toggle(self, *_):
        self.enabled = not self.enabled
        if self.runner is not None:
            self.runner.set_enabled(self.enabled)
        self._refresh()

    # ---- aktualizácia ----------------------------------------------------
    def _check_updates(self, *_):
        # v samostatnom vlákne, aby menu počas sťahovania nezamrzlo
        threading.Thread(target=self._update, name="updater", daemon=True).start()

    def _update(self) -> None:
        if not self._updating.acquire(blocking=False):
            return
        title = "Fader Start – aktualizácia"
        try:
            upd = updater.check(__version__)
            if upd is None:
                singleton.message_box(title, f"Máš najnovšiu verziu ({__version__}).", error=False)
                return
            if not getattr(sys, "frozen", False):
                singleton.message_box(title, f"Je dostupná verzia {upd.version}. Zo zdrojákov ju stiahni cez git pull.", error=False)
                return
            if not singleton.ask(title, f"Je dostupná verzia {upd.version} (máš {__version__}).\n\n"
                                 "Stiahnuť a nainštalovať? Appka sa reštartuje a fader start bude pár sekúnd "
                                 "nefunkčný, preto to nerob počas vysielania.\nconfig.json ostane bez zmeny."):
                return
            self.log.info("Sťahujem verziu %s", upd.version)
            if self.icon:
                self.icon.notify(f"Sťahujem verziu {upd.version}…", title)
            with tempfile.TemporaryDirectory(prefix="faderstart-") as tmp:
                updater.install(updater.download(upd, Path(tmp)), app_dir())
            self.log.info("Verzia %s nainštalovaná, reštartujem.", upd.version)
            self._stop_runner()  # uvoľní COM a MIDI port pre novú verziu
            singleton.release()
            updater.restart(app_dir() / updater.MAIN_EXE)
            if self.icon:
                self.icon.stop()
        except updater.UpdateError as e:
            self.log.error("Aktualizácia zlyhala: %s", e)
            singleton.message_box(title, str(e))
        except Exception as e:
            self.log.exception("Aktualizácia zlyhala")
            singleton.message_box(title, f"Aktualizácia zlyhala: {e}\nSpusti appku znova.")
        finally:
            self._updating.release()

    def _quit(self, *_):
        self._stop_runner()
        if self.icon:
            self.icon.stop()

    # ---- runner ---------------------------------------------------------
    def _start_runner(self) -> None:
        self.runner = Runner(self.cfg, send_midi=True, simulate=self.simulate, on_change=self._refresh)
        self.runner.enabled = self.enabled
        self.runner.start()

    def _stop_runner(self) -> None:
        if self.runner is not None:
            self.runner.stop()
            self.runner.join(timeout=3)
            self.runner = None

    def run(self) -> None:
        self._start_runner()
        self.icon = pystray.Icon("fader_start", make_icon(RED), self._title(), self._menu())
        self.icon.run()
