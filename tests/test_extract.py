"""Pin the extraction gate and cases missed by a word-aligned C string scan."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import extract


def test_codec():
    table = extract.codec()
    raw = bytes.fromhex("8197 876a 876b 8755 4c31 5231") + b"^G01^R12^Cff0000^m^L"
    jp, used = table.decode(raw, length=len(raw))
    assert jp == "♥⁉‼Ⅱ{L1}{R1}^G01^R12^Cff0000^m^L"
    assert used == len(raw) and table.encode(jp) == raw
    assert table.decode(b"\xff\x82\xa0", length=3) == ("[FF]あ", 3)


def test_coverage_and_edits(tmp_path):
    with pytest.raises(ValueError, match="uncovered kana"):
        extract.coverage("example", "あい".encode("cp932"), [])
    path = tmp_path / "example.json"
    row = dict(id="example", offset=0, ptr=[], candidates=[], jp="あい",
               max=4, box="direct", status="todo", en="")
    path.write_text(json.dumps([dict(row, status="done", en="Love")]), encoding="utf8")
    extract.compare(path, [row], "en")
    with pytest.raises(ValueError, match="jp"):
        extract.compare(path, [dict(row, jp="あ")], "en")
    with pytest.raises(ValueError, match="expected 0"):
        extract.compare(path, [], "en")


@pytest.mark.skipif(not (ROOT / f"rom/{build.ROM}.bin").is_file(), reason="no dump here")
def test_original_text():
    banks = extract.extract("en")
    for bank, rows in banks.items():
        extract.compare(ROOT / f"script/{bank}.json", rows, "en")
    assert len(banks["exe"]) == 32
    assert any(r["jp"].startswith("みょうじ") and r["max"] == 16 for r in banks["exe"])
    assert any(r["offset"] == 0x46e and r["ptr"] == [0x31c] for r in banks["s38260"])
    assert any(r["offset"] == 0x1f58 and r["jp"] == "アジ" for r in banks["s56425"])
    assert any(r["offset"] == 0xec8 and r["max"] == 16 for r in banks["s32374"])
    assert any(r["jp"] == "CATCH釣り" and r["status"] == "todo" for r in banks["s32315"])
    assert any(r["box"] == "card_title" and r["max"] == 64 for r in banks["s31712"])
    assert any(r["box"] == "stage" and r["offset"] == 0x13ca0 for r in banks["s01040"])
