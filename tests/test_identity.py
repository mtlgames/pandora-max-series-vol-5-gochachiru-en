"""Disc rebuild with no edits gives the dump back byte for byte."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402

DUMP = ROOT / f"rom/{build.ROM}.bin"


@pytest.mark.skipif(not (DUMP.is_file() and build.ISO_TOOLS.is_dir()), reason="no dump or mkpsxiso here")
def test_identity(tmp_path):
    build.unpack()
    out = tmp_path / "id.bin"
    build.pack({}, out)
    assert build.sha1(out) == build.sha1(DUMP)
