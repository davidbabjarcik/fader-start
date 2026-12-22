"""Aktualizácia: výber verzie, overenie a výmena súborov (bez internetu)."""
import zipfile

import pytest

from fader_start import updater


def release(tag, name=None, digest="sha256:abc", draft=False, url=None):
    v = tag.lstrip("v")
    name = name or f"FaderStart-{v}.zip"
    url = url or f"{updater.DOWNLOAD_PREFIX}{tag}/{name}"
    return {"tag_name": tag, "draft": draft, "prerelease": True,
            "assets": [{"name": name, "browser_download_url": url, "digest": digest}]}


def test_picks_highest_newer_version():
    rels = [release("v0.1.2"), release("v0.10.0"), release("v0.2.0")]
    assert updater.pick_update(rels, "0.1.2").version == "0.10.0"


def test_nothing_when_up_to_date():
    assert updater.pick_update([release("v0.1.2"), release("v0.1.0")], "0.1.2") is None


@pytest.mark.parametrize("bad", [
    release("v9.0.0", draft=True),
    release("v9.0.0", digest=None),
    release("v9.0.0", url="https://example.com/FaderStart-9.0.0.zip"),
    release("v9.0.0", name="iny.zip"),
    release("nightly"),
])
def test_ignores_unusable_release(bad):
    assert updater.pick_update([bad], "0.1.2") is None


def make_zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)


def test_install_replaces_files_but_keeps_config(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    (app / "FaderStart.exe").write_bytes(b"old")
    (app / "config.json").write_text("moje")
    z = tmp_path / "u.zip"
    make_zip(z, {"FaderStart.exe": b"new", "config.json": "cudzie", "README.md": "r"})
    updater.install(z, app)
    assert (app / "FaderStart.exe").read_bytes() == b"new"
    assert (app / "FaderStart.exe.old").read_bytes() == b"old"
    assert (app / "config.json").read_text() == "moje"
    updater.cleanup(app)
    assert not (app / "FaderStart.exe.old").exists()


def test_install_rejects_zip_without_exe(tmp_path):
    z = tmp_path / "u.zip"
    make_zip(z, {"README.md": "r"})
    with pytest.raises(updater.UpdateError):
        updater.install(z, tmp_path)
    assert not (tmp_path / "README.md").exists()


def test_install_rolls_back_on_error(tmp_path):
    (tmp_path / "FaderStart.exe").write_bytes(b"old")
    (tmp_path / "README.md").mkdir()                  # zápis README zlyhá
    (tmp_path / "README.md.old").mkdir()
    (tmp_path / "README.md.old" / "x").write_text("x")
    z = tmp_path / "u.zip"
    make_zip(z, {"FaderStart.exe": b"new", "README.md": "r"})
    with pytest.raises(updater.UpdateError):
        updater.install(z, tmp_path)
    assert (tmp_path / "FaderStart.exe").read_bytes() == b"old"
