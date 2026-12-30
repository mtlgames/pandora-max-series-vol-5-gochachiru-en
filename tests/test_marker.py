from pathlib import Path
import sys
from struct import unpack_from
import string

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import latin
import measure
import marker


def test_alphabet():
    chars = string.ascii_letters + string.digits + string.punctuation + " "
    assert set(chars) == set(latin.CODES)
    assert len(set(latin.CODES.values())) == 95
    assert not {b"\x81\x97", b"\x81@", b"^m"}.intersection(latin.CODES.values())
    for c in chars:
        data = latin.bitmap(c)
        w = latin.WIDTH[c]
        assert 3 <= w <= 7
        assert len(data) == 2+15*((w+3)//4)
        assert any(data[2:]) == (c != " ")
        assert latin.bitmap(c, True)[0] == 255


def test_in_place_and_fixed_pitch():
    # Synthetic sparse bank with one standard and one custom alias.
    data = bytearray(49152)
    data[:4] = b"e\0\x0f\0"
    data[8:0x746c] = b"\xff"*(0x746c-8)
    data[8:12] = bytes(4)
    data[0x746c:0x746e] = b"1L"
    data[latin.POOL:latin.POOL+2] = b"\xff\0"
    for fixed in (False, True):
        bank = latin.patch_font(data, fixed)
        assert len(bank) == len(data)
        assert bank[8:12] == bank[0x74ec:0x74f0]
        for c, code in latin.CODES.items():
            offset = latin.POOL+unpack_from("<I", bank, latin.slot(code))[0]
            glyph = latin.bitmap(c, fixed)
            assert bank[offset:offset+len(glyph)] == glyph


def test_probe_widths():
    for n, (key, limit, rows, x, y, width) in enumerate(measure.boxes(), 1):
        assert limit <= width and limit+x <= 320, key
        assert y+17*(rows-1)+15 <= 224, key
        assert measure.advance(measure.fill(limit, n)) == limit, key


def test_labels():
    for size in range(1, 25):
        assert len(marker.label(51944, size)) == size
    assert len({marker.label(i, 3) for i in range(51945)}) == 51945
