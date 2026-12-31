"""PS1 Memory Card save editor for Pandora Max Series Vol. 5: Gochachiru (SLPS-02944).

Starts every edit from a real game-written base Memory Card (work/saves/base.mcd), never zeros.
If work/saves/base.mcd does not exist yet, `capture-base` (called automatically by `make-cases`)
boots the game's Save screen in PCSX-Redux and lets the game itself write Slot 1.
Recomputes both the game's 32-bit payload checksum (block+0x200, sum of 1,031 u32 words) and
the PS1 Memory Card directory frame XOR checksums.

Usage:
    python -X utf8 tools/debug/save.py capture-base [--rom build/gochachiru_en.cue] [--out work/saves/base.mcd]
    python -X utf8 tools/debug/save.py inspect work/saves/base.mcd [--slot 1]
    python -X utf8 tools/debug/save.py verify  work/saves/case_village.mcd [--slot 1]
    python -X utf8 tools/debug/save.py edit    work/saves/base.mcd work/saves/out.mcd --map-id 1 --money 50000
    python -X utf8 tools/debug/save.py make-cases [--base work/saves/base.mcd] [--out work/saves]
"""
import argparse
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL as _SKILL  # noqa: E402

SKILL = Path(_SKILL)
WARP_LUA = Path(__file__).resolve().parent / "warp.lua"
DEFAULT_BASE = ROOT / "work/saves/base.mcd"
DEFAULT_OUT_DIR = ROOT / "work/saves"
DEFAULT_ROM = ROOT / "build/gochachiru_en.cue"

MCD_SIZE = 131072
BLOCK_SIZE = 8192
FRAME_SIZE = 128

# Block-relative offsets (verified in tools/debug/save_layout.md)
OFF_SC_TITLE   = 0x004    # 64 B Shift-JIS PS1 save title
OFF_CHECKSUM   = 0x200    # u32 sum of 1,031 (0x407) u32 words at 0x204..0x121f
OFF_PAYLOAD    = 0x204    # 0x101c B (1,031 u32 words)
PAYLOAD_WORDS  = 0x407    # 1,031
PAYLOAD_BYTES  = PAYLOAD_WORDS * 4

OFF_GVAR       = 0x204    # 0x100 B -> RAM 0x801a2038 (128 x i16: G[2]=money, G[0x69]=map)
OFF_GMASK      = 0x304    # 0x50 B  -> RAM 0x801b3e88 (20 x u32)
OFF_GFLAG      = 0x354    # 0x100 B -> RAM 0x801a1eb8 (256 B)
OFF_GEXT       = 0x454    # 0xc00 B -> RAM 0x801a2138 (3,072 B)
OFF_SYS        = 0x1054   # 0x1cc B -> RAM 0x801b3cb8 (460 B)

OFF_FAMILY     = OFF_SYS + 0x000  # 20 B (16 B + NUL + 3 pad)
OFF_GIVEN      = OFF_SYS + 0x014  # 20 B (16 B + NUL + 3 pad)
OFF_SLOT6      = OFF_SYS + 0x028  # u8
OFF_SLOT7      = OFF_SYS + 0x029  # u8
OFF_BGM        = OFF_SYS + 0x1BA  # u16
OFF_SE         = OFF_SYS + 0x1BC  # u16
OFF_SPEED      = OFF_SYS + 0x1BE  # u16
OFF_SLOT8      = OFF_SYS + 0x1C0  # u16
OFF_SLOT9      = OFF_SYS + 0x1C2  # u16
OFF_SLOT10     = OFF_SYS + 0x1C4  # u16
OFF_OPT_FLAGS  = OFF_SYS + 0x1C8  # u32


def frame_xor(frame: bytes) -> int:
    x = 0
    for b in frame[:127]:
        x ^= b
    return x


def fix_mc_frame_xors(mcd: bytearray) -> None:
    """Recompute XOR checksum byte (offset 127) on MC header frame and all 15 directory frames."""
    for f in range(16):
        off = f * FRAME_SIZE
        mcd[off + 127] = frame_xor(mcd[off : off + FRAME_SIZE])


def calc_payload_checksum(blk: bytes | bytearray) -> int:
    words = struct.unpack_from(f"<{PAYLOAD_WORDS}I", blk, OFF_PAYLOAD)
    return sum(words) & 0xFFFFFFFF


def slot_slice(mcd: bytearray, slot: int) -> tuple[int, int]:
    if not (1 <= slot <= 15):
        raise ValueError(f"slot must be 1..15, got {slot}")
    start = slot * BLOCK_SIZE
    return start, start + BLOCK_SIZE


def encode_name16(text: str) -> bytes:
    """Encode an up-to-16-byte Shift-JIS name padded with fullwidth spaces (0x81 0x40) + NUL + 3 pad."""
    raw = text.encode("cp932")
    if len(raw) > 16:
        raise ValueError(f"name {text!r} encodes to {len(raw)} bytes (max 16)")
    while len(raw) + 2 <= 16:
        raw += b"\x81\x40"
    if len(raw) < 16:
        raw += b"\x20" * (16 - len(raw))
    return raw + b"\x00\x00\x00\x00"


def decode_name16(raw: bytes) -> str:
    return raw.split(b"\x00", 1)[0].decode("cp932", "replace")


def verify_mcd(mcd: bytes | bytearray, slot: int = 1) -> list[str]:
    errs = []
    if len(mcd) != MCD_SIZE:
        return [f"expected {MCD_SIZE} bytes, got {len(mcd)}"]
    if mcd[0:2] != b"MC":
        errs.append("missing MC header magic")
    for f in range(16):
        off = f * FRAME_SIZE
        want = frame_xor(mcd[off : off + FRAME_SIZE])
        got = mcd[off + 127]
        if got != want:
            errs.append(f"frame {f} XOR mismatch: got 0x{got:02x}, expected 0x{want:02x}")
    dir_off = slot * FRAME_SIZE
    if mcd[dir_off] != 0x51:
        errs.append(f"slot {slot} is not an active single-block save (0x{mcd[dir_off]:02x})")
    s0, s1 = slot_slice(bytearray(mcd), slot)
    blk = mcd[s0:s1]
    if blk[0:2] != b"SC":
        errs.append(f"slot {slot} block missing SC header magic")
    stored = struct.unpack_from("<I", blk, OFF_CHECKSUM)[0]
    calc = calc_payload_checksum(blk)
    if stored != calc:
        errs.append(f"slot {slot} payload checksum mismatch: stored 0x{stored:08x}, calc 0x{calc:08x}")
    return errs


def edit_save(
    base_bytes: bytes,
    *,
    slot: int = 1,
    family: str | None = None,
    given: str | None = None,
    map_id: int | None = None,
    money: int | None = None,
    bgm: int | None = None,
    se: int | None = None,
    speed: int | None = None,
    opt_flags: int | None = None,
    unlock_all: bool = False,
    gvars: dict[int, int] | None = None,
    gmasks: dict[int, int] | None = None,
    sc_title: str | None = None,
) -> bytes:
    mcd = bytearray(base_bytes)
    if len(mcd) != MCD_SIZE:
        raise ValueError(f"base .mcd must be {MCD_SIZE} bytes, got {len(mcd)}")
    s0, s1 = slot_slice(mcd, slot)
    blk = bytearray(mcd[s0:s1])

    if family is not None:
        blk[OFF_FAMILY : OFF_FAMILY + 20] = encode_name16(family)
    if given is not None:
        enc_g = encode_name16(given)
        blk[OFF_GIVEN : OFF_GIVEN + 20] = enc_g
        if sc_title is None and len(blk) >= OFF_SC_TITLE + 16:
            blk[OFF_SC_TITLE : OFF_SC_TITLE + 16] = enc_g[:16]
    if map_id is not None:
        struct.pack_into("<h", blk, OFF_GVAR + 0x69 * 2, map_id)
    if money is not None:
        struct.pack_into("<h", blk, OFF_GVAR + 2 * 2, max(-32768, min(32767, money)))
    if bgm is not None:
        struct.pack_into("<H", blk, OFF_BGM, bgm & 0x7F)
    if se is not None:
        struct.pack_into("<H", blk, OFF_SE, se & 0x7F)
    if speed is not None:
        struct.pack_into("<H", blk, OFF_SPEED, speed & 0xFFFF)
    if opt_flags is not None:
        struct.pack_into("<I", blk, OFF_OPT_FLAGS, opt_flags & 0xFFFFFFFF)
    if unlock_all:
        blk[OFF_GFLAG : OFF_GFLAG + 0x100] = b"\xff" * 0x100
        blk[OFF_GMASK : OFF_GMASK + 0x50] = b"\xff" * 0x50
    if gvars:
        for idx, val in gvars.items():
            if not (0 <= idx < 128):
                raise ValueError(f"gvar index {idx} out of range 0..127")
            struct.pack_into("<h", blk, OFF_GVAR + idx * 2, val)
    if gmasks:
        for idx, val in gmasks.items():
            if not (0 <= idx < 20):
                raise ValueError(f"gmask index {idx} out of range 0..19")
            struct.pack_into("<I", blk, OFF_GMASK + idx * 4, val & 0xFFFFFFFF)
    if sc_title is not None:
        raw = sc_title.encode("cp932")[:63]
        blk[OFF_SC_TITLE : OFF_SC_TITLE + 64] = raw + b"\x00" * (64 - len(raw))

    struct.pack_into("<I", blk, OFF_CHECKSUM, calc_payload_checksum(blk))
    mcd[s0:s1] = blk
    fix_mc_frame_xors(mcd)
    return bytes(mcd)


def inspect_cmd(args) -> int:
    mcd = Path(args.mcd).read_bytes()
    errs = verify_mcd(mcd, args.slot)
    dir_off = args.slot * FRAME_SIZE
    fname = mcd[dir_off + 10 : dir_off + 30].split(b"\x00", 1)[0].decode("ascii", "replace")
    s0 = args.slot * BLOCK_SIZE
    blk = mcd[s0 : s0 + BLOCK_SIZE]
    title = blk[OFF_SC_TITLE : OFF_SC_TITLE + 64].split(b"\x00", 1)[0].decode("cp932", "replace")
    stored = struct.unpack_from("<I", blk, OFF_CHECKSUM)[0]
    calc = calc_payload_checksum(blk)
    money = struct.unpack_from("<h", blk, OFF_GVAR + 2 * 2)[0]
    map_id = struct.unpack_from("<h", blk, OFF_GVAR + 0x69 * 2)[0]
    bgm, se, speed = struct.unpack_from("<3H", blk, OFF_BGM)
    opt_flags = struct.unpack_from("<I", blk, OFF_OPT_FLAGS)[0]
    gmask_nz = sum(1 for b in blk[OFF_GMASK : OFF_GMASK + 0x50] if b)
    gflag_nz = sum(1 for b in blk[OFF_GFLAG : OFF_GFLAG + 0x100] if b)

    print(f"File: {args.mcd} (slot {args.slot}: {fname})")
    print(f"  SC title:      {title}")
    print(f"  Checksum:      stored=0x{stored:08x} calc=0x{calc:08x} ({'OK' if stored == calc else 'MISMATCH'})")
    print(f"  Protagonist:   family={decode_name16(blk[OFF_FAMILY:OFF_FAMILY+20])!r} given={decode_name16(blk[OFF_GIVEN:OFF_GIVEN+20])!r}")
    print(f"  Progress:      map_id={map_id} money={money}")
    print(f"  Options:       bgm={bgm} se={se} speed={speed} flags=0x{opt_flags:08x}")
    print(f"  Flags:         gmask_bytes={gmask_nz}/80 gflag_bytes={gflag_nz}/256")
    if errs:
        for e in errs:
            print("  ERROR:", e)
        return 1
    return 0


def parse_kv_list(items: list[str] | None, hex_val: bool = False) -> dict[int, int]:
    out = {}
    for s in items or []:
        k, v = s.split("=", 1)
        out[int(k, 0)] = int(v, 16 if hex_val else 0)
    return out


def capture_base(rom_path: Path, out_path: Path) -> Path:
    """Boot the game's Save screen in PCSX-Redux and let the game write a real Memory Card fixture."""
    run_dir = ROOT / "work/qa/_capture_base"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    warp_script = ROOT / "work/warp_en.lua"
    if not warp_script.is_file() or "gochachiru_en" not in str(rom_path):
        warp_script = WARP_LUA
    cmd = [
        sys.executable, "-X", "utf8", str(SKILL / "scripts/emu.py"),
        str(rom_path), "--out", str(run_dir),
        "--script", str(warp_script),
        "--var", "SCENE='save_screen'",
        "--route-str", "1400 -;8 circle;400 -;8 circle;200 -;8 up;40 -;8 circle;600 -",
    ]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        raise RuntimeError(f"capture-base emu.py failed ({r.returncode})")
    src = run_dir / "memcard1.mcd"
    if not src.is_file():
        raise RuntimeError(f"capture-base produced no {src}")
    data = src.read_bytes()
    errs = verify_mcd(data)
    if errs:
        raise RuntimeError(f"captured base save failed verify: {errs}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(data)
    print(f"captured real game-written base save -> {out_path}")
    return out_path


def make_cases(base_path: Path, out_dir: Path, rom_path: Path = DEFAULT_ROM) -> list[Path]:
    """Generate boot-checked save fixtures for scene_states.py --sav-cases and stress testing."""
    if not base_path.is_file():
        capture_base(rom_path, base_path)
    base = base_path.read_bytes()
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = [
        ("case_village.mcd", dict(map_id=0, money=1000)),
        ("case_downtown.mcd", dict(map_id=1, money=9999)),
        ("case_residential.mcd", dict(map_id=2, money=30000, speed=2)),
        ("case_custom_name.mcd", dict(
            map_id=0, money=32767, speed=2,
            family="ＷＷＷＷＷＷＷＷ", given="ＷＷＷＷＷＷＷＷ",
            unlock_all=True,
        )),
    ]
    written = []
    for fname, kw in cases:
        out = out_dir / fname
        data = edit_save(base, **kw)
        errs = verify_mcd(data)
        if errs:
            raise RuntimeError(f"{fname} failed self-verify: {errs}")
        out.write_bytes(data)
        written.append(out)
        print(f"wrote {out}")
    return written


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="print decoded fields and checksum status")
    p_ins.add_argument("mcd")
    p_ins.add_argument("--slot", type=int, default=1)

    p_ver = sub.add_parser("verify", help="exit 0 iff all MC and payload checksums pass")
    p_ver.add_argument("mcd")
    p_ver.add_argument("--slot", type=int, default=1)

    p_ed = sub.add_parser("edit", help="edit fields from a game-written base .mcd and fix checksums")
    p_ed.add_argument("base")
    p_ed.add_argument("out")
    p_ed.add_argument("--slot", type=int, default=1)
    p_ed.add_argument("--family")
    p_ed.add_argument("--given")
    p_ed.add_argument("--map-id", type=int)
    p_ed.add_argument("--money", type=int)
    p_ed.add_argument("--bgm", type=int)
    p_ed.add_argument("--se", type=int)
    p_ed.add_argument("--speed", type=int)
    p_ed.add_argument("--opt-flags", type=lambda s: int(s, 0))
    p_ed.add_argument("--unlock-all", action="store_true")
    p_ed.add_argument("--gvar", action="append", help="IDX=VAL (repeatable)")
    p_ed.add_argument("--gmask", action="append", help="IDX=HEX (repeatable)")
    p_ed.add_argument("--title", dest="sc_title")

    p_cb = sub.add_parser("capture-base", help="let the game write work/saves/base.mcd in PCSX-Redux")
    p_cb.add_argument("--rom", default=str(DEFAULT_ROM))
    p_cb.add_argument("--out", default=str(DEFAULT_BASE))

    p_mc = sub.add_parser("make-cases", help="write standard boot-check save cases into work/saves/")
    p_mc.add_argument("--base", default=str(DEFAULT_BASE))
    p_mc.add_argument("--out", default=str(DEFAULT_OUT_DIR))
    p_mc.add_argument("--rom", default=str(DEFAULT_ROM))

    a = ap.parse_args(argv)
    if a.cmd == "capture-base":
        capture_base(Path(a.rom), Path(a.out))
        return 0
    if a.cmd == "inspect":
        return inspect_cmd(a)
    if a.cmd == "verify":
        errs = verify_mcd(Path(a.mcd).read_bytes(), a.slot)
        if errs:
            for e in errs:
                print("FAIL:", e)
            return 1
        print(f"OK: {a.mcd}")
        return 0
    if a.cmd == "edit":
        out = edit_save(
            Path(a.base).read_bytes(),
            slot=a.slot,
            family=a.family,
            given=a.given,
            map_id=a.map_id,
            money=a.money,
            bgm=a.bgm,
            se=a.se,
            speed=a.speed,
            opt_flags=a.opt_flags,
            unlock_all=a.unlock_all,
            gvars=parse_kv_list(a.gvar),
            gmasks=parse_kv_list(a.gmask, hex_val=True),
            sc_title=a.sc_title,
        )
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_bytes(out)
        print(f"wrote {a.out}")
        return 0
    if a.cmd == "make-cases":
        make_cases(Path(a.base), Path(a.out), Path(a.rom))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
