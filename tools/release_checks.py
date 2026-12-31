"""Release-time verification checks on the built disc (build/gochachiru_en.bin + .cue).

    python -X utf8 tools/release_checks.py jp-left      scan built EXE and all reachable DATA00.DAT string slots
    python -X utf8 tools/release_checks.py textcover    verify 100% string coverage and rendered page geometry
    python -X utf8 tools/release_checks.py boxes        export build/text.tsv + work/widths.tsv and run boxes.py
    python -X utf8 tools/release_checks.py debug-off    verify verify.py passes and no debug tool/marker is in build
"""
import argparse
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import skill  # noqa: E402
import units  # noqa: E402
import verify  # noqa: E402
from archive import BOOT, SECTOR, word  # noqa: E402

sys.path.append(skill.SCRIPTS)
import jp_left  # noqa: E402

BUILT_BIN = ROOT / f"build/{build.NAME}.bin"
KNOWN_EXE = ROOT / "docs/jp_known.txt"
EXE_BASE = 0x80137800
EXE_GP = 0x8018A230
# Dead code areas replaced/jumped over by tools/asm/names.asm
DEAD_CODE = [(0x8015E458, 0x8015E560), (0x8015F3D0, 0x8015F734)]
# Relocated original JP name slots in SLPS_029.44 (file offsets; 0x52aa4 is the single fullwidth space)
VACATED_NAMES = [(0x012FC, 0x0138C), (0x4A47C, 0x4A4BC), (0x52A9C, 0x52AA4), (0x52AA8, 0x52AE0)]
# In-place overwritten 16-byte default name slots in SLPS_029.44
INPLACE_NAMES = range(0x4A02C, 0x4A0F4, 20)


def _live_vacated_xrefs(exe: bytes) -> list[str]:
    """Return any live MIPS instruction in .text referencing a vacated JP name slot."""
    def in_dead(pc: int) -> bool:
        return any(a <= pc < b for a, b in DEAD_CODE)

    def in_vacated(vaddr: int) -> bool:
        off = vaddr - EXE_BASE
        return any(a <= off < b for a, b in VACATED_NAMES)

    lui_val: dict[int, int] = {}
    hits = []
    for off in range(0x800, 0x4A000, 4):
        pc = EXE_BASE + off
        if in_dead(pc):
            continue
        w = struct.unpack_from("<I", exe, off)[0]
        op, rs, rt = w >> 26, (w >> 21) & 31, (w >> 16) & 31
        imm_u = w & 0xFFFF
        imm_s = imm_u - 0x10000 if imm_u >= 0x8000 else imm_u
        if op == 15:  # lui
            lui_val[rt] = (imm_u << 16) & 0xFFFFFFFF
        elif op in (9, 13, 32, 33, 35, 36, 37, 40, 41, 43):
            if rs == 28:
                target = (EXE_GP + imm_s) & 0xFFFFFFFF
                if in_vacated(target):
                    hits.append(f"0x{pc:08x} ($gp) -> 0x{target:08x}")
            elif rs in lui_val:
                target = (lui_val[rs] + (imm_u if op == 13 else imm_s)) & 0xFFFFFFFF
                if in_vacated(target):
                    hits.append(f"0x{pc:08x} (lui+op{op}) -> 0x{target:08x}")
    return hits


def check_jp_left() -> int:
    """Scan built SLPS_029.44 and every reachable string slot in DATA00.DAT for leftover Japanese."""
    build.unpack()
    errors = []
    checked_slots = 0
    lat_pairs = set(latin.CODES.values()) | set(latin.PAIRS.values())
    code_re = re.compile(units.CODE)

    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="rel-jpl-") as td:
        tmp = Path(td)
        build.run(build.ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", BUILT_BIN.resolve(), cwd=tmp)
        tree = tmp / "tree"
        exe_file = tree / verify.EXE
        new_exe = exe_file.read_bytes()
        new_dat = (tree / verify.DAT).read_bytes()

        # 1. SLPS_029.44 full Shift-JIS scan (no --orig; audited docs/jp_known.txt)
        r = subprocess.run(
            [*PY, "tools/skill.py", "jp_left.py", str(exe_file), "--sjis", "--min", "2", "--known", str(KNOWN_EXE)],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if r.returncode != 0:
            errors.append(f"SLPS_029.44 jp_left.py failed:\n{r.stdout}{r.stderr}")

        # 2. Prove every vacated JP name in SLPS_029.44 has 0 live callers
        for hit in _live_vacated_xrefs(new_exe):
            errors.append(f"SLPS_029.44 live xref to vacated JP name: {hit}")

        # 3. In-place EXE default name slots must contain only Latin font codes + fullwidth spaces
        for off in INPLACE_NAMES:
            seg = new_exe[off:off + 16]
            for i in range(0, 16, 2):
                pair = seg[i:i + 2]
                if pair not in lat_pairs and pair != b"\x81\x40":
                    errors.append(f"SLPS_029.44 @ 0x{off:x}: non-Latin pair {pair.hex()}")
                    break

        # 4. Walk all reachable scripts in DATA00.DAT and scan all reachable string slots (kana + kanji)
        orig_tree = build.DISC / "tree"
        orig_exe = (orig_tree / verify.EXE).read_bytes()
        orig_dat = (orig_tree / verify.DAT).read_bytes()
        blocks = verify.pairs(orig_exe, orig_dat, new_exe, new_dat)

        slots = []
        for path, rows, us in units.load():
            if path.stem == "exe":
                continue
            s = int(path.stem[1:])
            if s not in blocks:
                continue
            _, sector, block = blocks[s]
            kb = insert.keyboard(rows)
            want = {**insert.lay_out(us, []), **kb, **insert.ellipses(rows, kb)}
            for r in rows:
                raw = want.get(r["id"])
                if raw is None:
                    continue
                if r["box"] == "pool" and not r["ptr"] and not r["candidates"] and len(raw) > r["max"]:
                    continue  # documented unreachable inline copy left in place
                ats = sorted({word(block, p) for p in r["ptr"]} or {word(block, p) for p in r["candidates"]} | {r["offset"]})
                for at in ats:
                    if at < len(block) and block[at:at + len(raw)] == raw:
                        slots.append((sector * SECTOR + at, r["id"], r["box"]))
                        break

        checked_slots = len(slots)
        reach = jp_left.slot_reach([(off, off) for off, _, _ in slots], new_dat, ends=(b"\0",))
        for s_off, e_off in jp_left.scan_dbcs(new_dat, jp_left.sjis_char, reach, 0, len(new_dat), 1):
            txt = new_dat[s_off:e_off].decode("cp932", "replace")
            errors.append(f"DATA00.DAT @ 0x{s_off:08X}: leftover Japanese in reachable string: {txt!r}")

        for off, rid, box in slots:
            end = new_dat.find(b"\0", off)
            seg = new_dat[off:end]
            if box == "card_title":
                seg = seg[24:]  # skip fixed 12-char console save header prefix
            i = 0
            while i + 1 < len(seg):
                if seg[i] == 0x5E:
                    m = code_re.match(seg[i:].decode("latin1"))
                    i += len(m[0]) if m else 2
                    continue
                pair = seg[i:i + 2]
                i += 2
                if pair in lat_pairs or pair == b"\x81\x40":
                    continue
                b0, b1 = pair[0], pair[1]
                if (0x88 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xEA) and (0x40 <= b1 <= 0xFC and b1 != 0x7F):
                    errors.append(f"DATA00.DAT {rid} ({box}): kanji pair {pair.decode('cp932', 'replace')!r}")
                    break

    if errors:
        print("\n".join(errors[:50]), file=sys.stderr)
        print(f"jp-left FAIL: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print(f"jp-left ok: 0 leftover Japanese runs across SLPS_029.44 (0 live vacated xrefs) and {checked_slots} reachable DATA00.DAT slots")
    return 0


def check_textcover() -> int:
    for cmd in (
        [*PY, "tools/skill.py", "textcover.py", "work/qa/cover", "build/strings.tsv"],
        [*PY, "tools/cover.py", "check"],
    ):
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            return r.returncode
    return 0


def check_boxes() -> int:
    for cmd in (
        [*PY, "tools/qa_tour.py", "export"],
        [*PY, "tools/skill.py", "boxes.py", "build/text.tsv", "docs/boxes.tsv", "--widths", "work/widths.tsv"],
    ):
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            return r.returncode
    return 0


def check_debug_off() -> int:
    """Verify verify.py passes and no debug tool, warp hooks, or marker strings are compiled into the build."""
    build.unpack()
    # 1. Static check: build/patch modules must not embed tools/debug into disc payloads
    #    (tools/insert.py's warps() only writes work/warp_en.lua on host disk, never into dat/exe)
    for src in ("tools/build.py", "tools/latin.py", "tools/names.py", "tools/movies.py", "tools/gfx.py"):
        for line in (ROOT / src).read_text(encoding="utf-8").splitlines():
            code = line.split("#", 1)[0]
            if "warp.lua" in code or "string_viewer.lua" in code or "tools/debug" in code:
                print(f"debug-off FAIL: {src} references tools/debug in code: {code.strip()}", file=sys.stderr)
                return 1
    # 2. Structural disc diff check (tools/verify.py)
    if subprocess.run([*PY, "tools/verify.py", str(BUILT_BIN)], cwd=ROOT).returncode:
        return 1
    # 3. Disc check: no Lua files, retail boot prologue intact, no marker strings
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="rel-dbg-") as td:
        tmp = Path(td)
        build.run(build.ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", BUILT_BIN.resolve(), cwd=tmp)
        tree = tmp / "tree"
        for p in tree.rglob("*"):
            if p.suffix.lower() == ".lua":
                print(f"debug-off FAIL: Lua script on disc: {p}", file=sys.stderr)
                return 1
        new_exe = (tree / verify.EXE).read_bytes()
        orig_exe = (build.DISC / "tree" / verify.EXE).read_bytes()
        if new_exe[BOOT:BOOT + 0x40] != orig_exe[BOOT:BOOT + 0x40]:
            print("debug-off FAIL: BOOT script prologue differs from retail", file=sys.stderr)
            return 1
        for needle in (b"The quick brown fox", b"VIEW_LIST", b"WARP_DREF"):
            if needle in new_exe:
                print(f"debug-off FAIL: debug/marker artifact in EXE: {needle!r}", file=sys.stderr)
                return 1
    print("debug-off ok: verify.py passed; no debug tool, warp hooks, or marker strings in build/gochachiru_en.bin")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["jp-left", "textcover", "boxes", "debug-off"])
    a = ap.parse_args()
    fn = {
        "jp-left": check_jp_left,
        "textcover": check_textcover,
        "boxes": check_boxes,
        "debug-off": check_debug_off,
    }[a.cmd]
    sys.exit(fn())


if __name__ == "__main__":
    main()
