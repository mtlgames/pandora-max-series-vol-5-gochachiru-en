"""Disc rebuild with an edit: it reaches the image and leaves the unpacked tree alone. No edits: test_identity.py (a
separate file so check.py packs both discs side by side)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402

DUMP = ROOT / f"rom/{build.ROM}.bin"
pytestmark = pytest.mark.skipif(not (DUMP.is_file() and build.ISO_TOOLS.is_dir()), reason="no dump or mkpsxiso here")


def test_edit_reaches_image(tmp_path):
    build.unpack()
    src = build.DISC / "tree/SYSTEM.CNF"
    before = src.read_bytes()
    marker = b"MARKER-7f3a\r\n"
    out = tmp_path / "edit.bin"
    build.pack({"SYSTEM.CNF": before + marker}, out)
    assert marker in out.read_bytes()
    assert src.read_bytes() == before


def test_unknown_file_refused(tmp_path):
    build.unpack()
    with pytest.raises(SystemExit):
        build.pack({"NOPE.BIN": b""}, tmp_path / "x.bin")
