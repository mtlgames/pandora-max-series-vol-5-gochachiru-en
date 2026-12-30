"""Drive tools/debug/string_viewer.lua to render any string IDs through the game's real op 0x30 box.

Reads strings directly from DATA00.DAT (by script sector) or from an explicit --tsv (id<TAB>hex),
splits multi-page ^L strings into individual pages, converts ^M pause-newlines to ^m for full-box
viewing, runs PCSX-Redux headless (no --debugger), verifies every requested string was logged as
`TEXT <id>`, and builds a zoomed dialogue-box contact sheet (`sheet.png`).

Usage:
    python -X utf8 tools/debug/view_strings.py --rom build/gochachiru_en.cue --out work/qa/viewer_check \
        --sec 72939 --start 0 --limit 8
    python -X utf8 tools/debug/view_strings.py --rom build/gochachiru_en.cue --out work/qa/viewer_check \
        --sec 1040 --host dkg --start 0 --limit 6
"""
import argparse
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL as _SKILL  # noqa: E402

SKILL = Path(_SKILL)
VIEWER_LUA = Path(__file__).resolve().parent / "string_viewer.lua"
# Dialogue box crop in 320x240 frame (lower wood-branch dialogue box)
DIALOGUE_CROP = "0,140,320,100"


def extract_script_strings(dat_path: Path, sec: int) -> list[tuple[str, bytes]]:
    """Extract unique op 0x30 sub 0x0b / sub 0x17 / sub 0x1d strings from a DATA00.DAT script sector."""
    with open(dat_path, "rb") as f:
        f.seek(sec * 2048)
        hdr = f.read(4)
        sz = struct.unpack("<I", hdr)[0]
        f.seek(sec * 2048)
        buf = f.read(sz)

    offs = []
    seen_off = set()
    nw = len(buf) // 4
    for w in range(1, nw - 2):
        val = struct.unpack_from("<I", buf, w * 4)[0]
        b0, b1, b2 = val & 0xFF, (val >> 8) & 0xFF, (val >> 16) & 0xFF
        if b0 != 0x30:
            continue
        if b1 in (0x17, 0x1D):
            so = struct.unpack_from("<I", buf, (w + 2) * 4)[0]
            if 4 <= so < len(buf) and so not in seen_off:
                seen_off.add(so)
                offs.append(so)
        elif b1 == 0x0B and b2 == 0:
            so = struct.unpack_from("<I", buf, (w + 1) * 4)[0]
            if 4 <= so < len(buf) and so not in seen_off:
                seen_off.add(so)
                offs.append(so)

    out = []
    seen_bytes = set()
    for so in offs:
        end = buf.find(b"\x00", so)
        if end <= so:
            continue
        raw = buf[so:end]
        if raw in seen_bytes:
            continue
        # Skip blank staging buffers (all fullwidth space / ^l) and debug stubs
        stripped = raw.replace(b"^l", b"").replace(b"\x81\x40", b"")
        if not stripped or b"hako" in raw or b"\x83t\x83F\x81[\x83h" in raw:
            continue
        seen_bytes.add(raw)
        out.append((f"s{sec:05d}_{so:05x}", raw))
    return out


def split_pages(raw: bytes) -> list[bytes]:
    """Split a string on ^L page breaks, turn ^M into ^m, strip leading/trailing ^l/^L/^S/^wxx."""
    # Walk in 2-byte steps so we never split inside a Shift-JIS trail byte
    pages = []
    cur = bytearray()
    i = 0
    n = len(raw)
    while i < n:
        b = raw[i]
        if b == 0x5E and i + 1 < n:  # '^'
            c = raw[i + 1]
            if c == ord("L"):  # page break
                if cur:
                    pages.append(bytes(cur))
                    cur = bytearray()
                i += 2
            elif c == ord("l") or c == ord("S"):
                i += 2
            elif c == ord("M"):  # wait + newline -> newline so full box renders cleanly
                cur.extend(b"^m")
                i += 2
            elif c == ord("w"):  # ^wxx (4 bytes) -> strip pause
                i += 4
            elif c == ord("C"):  # ^Crrggbb (8 bytes)
                cur.extend(raw[i : i + 8])
                i += 8
            elif c == ord("W") or c == ord("P"):  # ^Wxxxx / ^PCnnn / ^PLnnn (6 bytes)
                cur.extend(raw[i : i + 6])
                i += 6
            elif c in (ord("A"), ord("F"), ord("G"), ord("N"), ord("R"), ord("T")):  # 4 bytes
                cur.extend(raw[i : i + 4])
                i += 4
            else:  # 2-byte code (^m, ^B, ^b, ^O, ^o, ^e)
                cur.extend(raw[i : i + 2])
                i += 2
        else:
            cur.extend(raw[i : i + 2])
            i += 2
    if cur:
        pages.append(bytes(cur))
    return pages or [b"\x81\x40"]


def write_lua_list(path: Path, entries: list[tuple[str, str, str]]) -> None:
    lines = ["return {"]
    for sid, shot, hx in entries:
        lines.append(f'  {{ id = "{sid}", shot = "{shot}", hex = "{hx}" }},')
    lines.append("}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="build/gochachiru_en.cue")
    ap.add_argument("--dat", default="work/disc/tree/DATA00.DAT")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sec", type=int, help="DATA00.DAT script sector to pull strings from")
    ap.add_argument("--tsv", help="optional TSV of id<TAB>hex_bytes instead of --sec")
    ap.add_argument("--host", default="chiru", choices=["chiru", "dkg"], help="host dialogue scene/font")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--frames", type=int, default=0, help="override max frames (0 = auto)")
    ap.add_argument("--no-sheet", action="store_true")
    a = ap.parse_args(argv)

    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if a.tsv:
        raw_items = []
        for ln in Path(a.tsv).read_text(encoding="utf-8").splitlines():
            if not ln.strip() or ln.startswith("#"):
                continue
            sid, hx = ln.split("\t", 1)
            raw_items.append((sid.strip(), bytes.fromhex(hx.strip())))
    elif a.sec is not None:
        raw_items = extract_script_strings(Path(a.dat), a.sec)
    else:
        sys.exit("specify --sec <sector> or --tsv <file>")

    slice_items = raw_items[a.start : a.start + a.limit]
    if not slice_items:
        sys.exit(f"no strings selected (found {len(raw_items)} total)")

    lua_entries = []
    expected_ids = []
    for idx, (sid, raw) in enumerate(slice_items):
        expected_ids.append(sid)
        pages = split_pages(raw)
        for pno, pbytes in enumerate(pages, 1):
            shot = f"{idx:03d}_{sid}_p{pno}"
            lua_entries.append((sid, shot, pbytes.hex()))

    list_path = out_dir / "view_list.lua"
    write_lua_list(list_path, lua_entries)

    max_frames = a.frames or (2300 + len(lua_entries) * 35)
    cmd = [
        sys.executable, "-X", "utf8", str(SKILL / "scripts/emu.py"),
        a.rom, "--out", str(out_dir),
        "--script", str(VIEWER_LUA),
        "--var", f"HOST='{a.host}'",
        "--var", f"VIEW_LIST='{list_path.resolve().as_posix()}'",
        "--frames", str(max_frames),
        "--smoke",
    ]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        sys.exit(f"emu.py failed ({r.returncode})")

    log_txt = (out_dir / "log.txt").read_text(encoding="utf-8", errors="replace")
    shown = set(re.findall(r"^TEXT (\S+)", log_txt, re.M))
    missing = [sid for sid in expected_ids if sid not in shown]
    if missing:
        sys.exit(f"viewer missed {len(missing)}/{len(expected_ids)} strings: {missing[:5]}")

    shots = sorted(p for p in out_dir.glob("*.png") if p.name not in ("final.png", "sheet.png"))
    if not a.no_sheet and shots:
        scmd = [
            sys.executable, "-X", "utf8", str(SKILL / "scripts/sheet.py"),
            *[str(p) for p in shots],
            "--crop", DIALOGUE_CROP, "--zoom", "2", "--cols", "2",
            "--out", str(out_dir / "sheet.png"),
        ]
        subprocess.run(scmd, cwd=ROOT, check=True)

    print(f"viewer ok: {len(expected_ids)} strings ({len(lua_entries)} pages) -> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
