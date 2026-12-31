"""The phase 6 gates see what is missing, and the crossover's chapters run in the order the game plays them."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import review  # noqa: E402
import routes_story  # noqa: E402


def test_a_picture_nobody_looked_at_is_reported():
    pics = {"1_00": (0, 8, 8, "a"), "1_01": (0, 8, 8, "b"), "2_00": (0, 8, 8, "b"), "2_01": (0, 8, 8, "c")}
    assert gfx.uncovered(pics, {"1_00"}, {"2_00": "art", "2_01": "art"}) == []
    assert [x.split(":")[0] for x in gfx.uncovered(pics, {"1_00"}, {"2_01": "art"})] == ["1_01"]
    assert len(gfx.uncovered(pics, {"1_00", "2_00"}, {"1_01": "art", "2_01": ""})) == 2


def test_a_chapter_outside_the_manifest_is_reported():
    assert review.unlisted({"01_a", "24_quiz_1"}, "01_a\tpath\tsha\ttime\n") == ["24_quiz_1"]


def test_alfred_is_recruited_before_his_ending():
    route = routes_story.routes()[42664]
    assert route.index(50841) < route.index(51780) < route.index(50775)


def test_insert_preserves_opcodes_matching_append_offsets():
    import archive
    import insert
    import units
    exe, dat = archive.original()
    blocks = archive.scripts(exe, dat)
    listed = {p.stem: (rows, us) for p, rows, us in units.load()}
    for sec, check_off, want_op in ((40638, 0x660, 0x0b30), (45476, 0x664, 0x0c30), (48287, 0x4bc, 0x1530)):
        old = blocks[sec]
        assert archive.word(old, check_off) == want_op
        new, _ = insert.script(sec, old, *listed[f"s{sec:05d}"])
        assert archive.word(new, check_off) == want_op


def test_s77327_inline_goto_pool_pointers_rewritten():
    import archive
    import insert
    import units
    exe, dat = archive.original()
    blocks = archive.scripts(exe, dat)
    listed = {p.stem: (rows, us) for p, rows, us in units.load()}
    old = blocks[77327]
    rows, us = listed["s77327"]
    new, notes = insert.script(77327, old, rows, us)
    assert notes == []
    # Every pool row's inline-GOTO candidate must now point to English text (not original offset)
    for r in rows:
        if r["box"] == "pool" and r["candidates"]:
            p = r["candidates"][0]
            assert archive.word(new, p) != r["offset"]


def test_names_patch_zero_extends_lookup_offsets():
    import archive
    import names
    exe, _ = archive.original()
    patched = names.patch(exe)
    base = 0x80138000 - 0x800
    for addr in (0x801595e4, 0x80159638):
        assert archive.word(exe, addr - base) == 0x84420000      # original: lh v0, 0(v0)
        assert archive.word(patched, addr - base) == 0x94420000  # patched:  lhu v0, 0(v0)


def test_no_monologue_exceeds_glyph_table_limit():
    """Engine Bug #4: op 0x30 resets its ~512-entry glyph table on ^L/[page], not ^M/[wait]."""
    import json
    import re
    over = []
    for path in sorted((ROOT / "script").glob("*.json")):
        for u in json.loads(path.read_text(encoding="utf-8")):
            en = u.get("en", "")
            if not en:
                continue
            for seg in re.split(r"\[page\]|\^L|\^l", en):
                plain = re.sub(r"\[[^\]]*\]|\{[^}]*\}", "", seg)
                vis = sum(1 for c in plain if c not in " \n\r\t")
                if vis > 440:
                    over.append((path.name, u["id"], vis))
    assert over == [], f"segments exceeding 440 visible glyphs without [page]: {over}"
