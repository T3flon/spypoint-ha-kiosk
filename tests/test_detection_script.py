"""Tests for the optional detection step of the script-based setup."""

import importlib.util
import logging
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def downloader(tmp_path, monkeypatch):
    """The download script, with its folders in tmp_path and no SpyPoint client."""
    monkeypatch.setitem(sys.modules, "spypoint", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace())
    spec = importlib.util.spec_from_file_location("dl", ROOT / "spypoint_download.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "PERSONEN_DIR", tmp_path / "personen")
    monkeypatch.setattr(module, "FAHRZEUGE_DIR", tmp_path / "fahrzeuge")
    return module


def test_photos_are_sorted_into_alert_folders(downloader, tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    pytest.importorskip("PIL")
    monkeypatch.syspath_prepend(str(ROOT))
    import spypoint_personen

    scores = {
        "auto.jpg": (0.13, 0.78),
        "mensch.jpg": (0.75, 0.12),
        "beide.jpg": (0.60, 0.90),
        "leer.jpg": (0.01, 0.11),
    }

    def fake(path):
        if path.name == "kaputt.jpg":
            raise OSError("broken")
        return scores[path.name]

    monkeypatch.setattr(spypoint_personen, "confidences", fake)
    files = [tmp_path / name for name in ("kaputt.jpg", *scores)]
    for file in files:
        file.write_bytes(b"x")

    downloader.check_erkennung(files, logging.getLogger("test"))

    assert {p.name for p in (tmp_path / "personen").iterdir()} == {"mensch.jpg", "beide.jpg"}
    assert {p.name for p in (tmp_path / "fahrzeuge").iterdir()} == {"auto.jpg"}
