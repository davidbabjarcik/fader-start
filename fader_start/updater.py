"""Aktualizácia z GitHub Releases: kontrola, stiahnutie s overením SHA-256, výmena .exe.

Spúšťa sa len na požiadanie (tlačidlo v menu). config.json a log sa nikdy neprepisujú.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

REPO = "davidbabjarcik/fader-start"
API_URL = f"https://api.github.com/repos/{REPO}/releases?per_page=30"
DOWNLOAD_PREFIX = f"https://github.com/{REPO}/releases/download/"
HEADERS = {"User-Agent": "FaderStart", "Accept": "application/vnd.github+json"}
TIMEOUT_S = 30

MAIN_EXE = "FaderStart.exe"
# iba tieto súbory zo zipu sa prepisujú (config.json ostáva tvoj)
FILES = (
    MAIN_EXE, "FaderStart-test.exe", "README.md", "CHANGELOG.md", "LICENSE",
    "install.ps1", "install.bat", "uninstall.ps1", "uninstall.bat",
)


class UpdateError(Exception):
    """Správa po slovensky, určená človeku."""


@dataclass
class Update:
    version: str
    url: str
    sha256: str


def parse_version(tag: str) -> tuple[int, ...] | None:
    parts = tag.strip().lstrip("vV").split(".")
    if not parts or not all(p.isdigit() for p in parts):
        return None
    return tuple(int(p) for p in parts)


def pick_update(releases: list[dict], current: str) -> Update | None:
    """Najvyššia verzia novšia než `current`, ktorá má náš zip. Berie aj pred-vydania."""
    best: tuple[tuple[int, ...], Update] | None = None
    have = parse_version(current) or (0,)
    for rel in releases:
        ver = parse_version(str(rel.get("tag_name", "")))
        if rel.get("draft") or ver is None or ver <= have or (best and ver <= best[0]):
            continue
        text = ".".join(map(str, ver))
        for asset in rel.get("assets", []):
            url = str(asset.get("browser_download_url", ""))
            digest = str(asset.get("digest") or "")
            if (asset.get("name") == f"FaderStart-{text}.zip" and url.startswith(DOWNLOAD_PREFIX)
                    and digest.startswith("sha256:")):
                best = (ver, Update(text, url, digest.split(":", 1)[1].lower()))
    return best[1] if best else None


def _open(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=TIMEOUT_S)


def check(current: str) -> Update | None:
    try:
        with _open(API_URL) as r:
            releases = json.load(r)
    except urllib.error.HTTPError as e:
        raise UpdateError(f"GitHub odpovedal chybou {e.code}. Skús to neskôr.")
    except (OSError, ValueError) as e:
        raise UpdateError(f"Nedá sa spojiť s GitHubom (je internet?): {e}")
    return pick_update(releases, current)


def download(update: Update, dest_dir: Path) -> Path:
    target = dest_dir / f"FaderStart-{update.version}.zip"
    digest = hashlib.sha256()
    try:
        with _open(update.url) as r, open(target, "wb") as f:
            while chunk := r.read(256 * 1024):
                f.write(chunk)
                digest.update(chunk)
    except OSError as e:
        raise UpdateError(f"Sťahovanie zlyhalo: {e}")
    if digest.hexdigest() != update.sha256:
        target.unlink(missing_ok=True)
        raise UpdateError("Stiahnutý súbor je poškodený (nesedí SHA-256). Nič som nezmenil.")
    return target


def install(zip_path: Path, app_dir: Path) -> None:
    """Nahradí súbory v `app_dir`. Bežiace .exe sa nedá prepísať, ale dá sa premenovať na .old.

    Pri chybe vráti pôvodné súbory.
    """
    done: list[tuple[Path, Path | None]] = []  # (nový súbor, záloha)
    try:
        with zipfile.ZipFile(zip_path) as z:
            names = set(z.namelist())
            if MAIN_EXE not in names:
                raise UpdateError("V balíku chýba FaderStart.exe. Nič som nezmenil.")
            for name in FILES:
                if name not in names:
                    continue
                data = z.read(name)
                target, backup = app_dir / name, None
                if target.exists():
                    backup = app_dir / (name + ".old")
                    backup.unlink(missing_ok=True)
                    os.replace(target, backup)
                done.append((target, backup))
                target.write_bytes(data)
    except (OSError, zipfile.BadZipFile) as e:
        _rollback(done)
        raise UpdateError(f"Súbory sa nedali vymeniť, vrátil som pôvodné: {e}")


def _rollback(done: list[tuple[Path, Path | None]]) -> None:
    for target, backup in reversed(done):
        try:
            target.unlink(missing_ok=True)
            if backup is not None:
                os.replace(backup, target)
        except OSError:
            pass


def cleanup(app_dir: Path) -> None:
    """Po reštarte zmaže zálohy .old (ak ich starý proces ešte drží, zmažú sa nabudúce)."""
    for name in FILES:
        try:
            (app_dir / (name + ".old")).unlink(missing_ok=True)
        except OSError:
            pass


def restart(exe: Path) -> None:
    # bez PYINSTALLER_RESET_ENVIRONMENT by nový proces použil dočasné súbory starého, ktorý práve končí
    env = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
    subprocess.Popen([str(exe)], cwd=str(exe.parent), env=env)
