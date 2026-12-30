"""Unit tests for tools/debug/save.py (PS1 Memory Card save editor)."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import save  # noqa: E402


def make_synthetic_mcd() -> bytes:
    """Build a minimal structurally valid 128 KB PS1 Memory Card with one active save in Slot 1."""
    mcd = bytearray(save.MCD_SIZE)
    mcd[0:2] = b"MC"
    # Slot 1 directory entry
    d1 = save.FRAME_SIZE
    struct.pack_into("<IIH", mcd, d1, 0x51, save.BLOCK_SIZE, 0xFFFF)
    fname = b"BISLPS-02945CHIRU_00"
    mcd[d1 + 10 : d1 + 10 + len(fname)] = fname
    # Slot 1 block
    s0 = save.BLOCK_SIZE
    mcd[s0 : s0 + 2] = b"SC"
    mcd[s0 + 2] = 0x13
    mcd[s0 + 3] = 0x01
    struct.pack_into("<h", mcd, s0 + save.OFF_GVAR, 0x32)
    struct.pack_into("<h", mcd, s0 + save.OFF_GVAR + 2 * 2, 1000)
    struct.pack_into("<I", mcd, s0 + save.OFF_CHECKSUM, save.calc_payload_checksum(mcd[s0 : s0 + save.BLOCK_SIZE]))
    save.fix_mc_frame_xors(mcd)
    return bytes(mcd)


def test_edit_and_verify_roundtrip():
    base = make_synthetic_mcd()
    assert save.verify_mcd(base) == []

    edited = save.edit_save(
        base,
        family="ＷＷＷＷ",
        given="チル",
        map_id=2,
        money=12345,
        bgm=100,
        se=80,
        speed=2,
        unlock_all=True,
    )
    assert save.verify_mcd(edited) == []

    blk = edited[save.BLOCK_SIZE : 2 * save.BLOCK_SIZE]
    assert struct.unpack_from("<h", blk, save.OFF_GVAR + 2 * 2)[0] == 12345
    assert struct.unpack_from("<h", blk, save.OFF_GVAR + 0x69 * 2)[0] == 2
    assert struct.unpack_from("<3H", blk, save.OFF_BGM) == (100, 80, 2)
    assert save.decode_name16(blk[save.OFF_FAMILY : save.OFF_FAMILY + 20]).startswith("ＷＷＷＷ")
    assert save.decode_name16(blk[save.OFF_GIVEN : save.OFF_GIVEN + 20]).startswith("チル")


def test_corruption_detected():
    base = bytearray(make_synthetic_mcd())
    # Flip a payload byte without updating checksum
    base[save.BLOCK_SIZE + save.OFF_PAYLOAD + 10] ^= 0xFF
    errs = save.verify_mcd(base)
    assert any("checksum mismatch" in e for e in errs)
