"""15-pixel Latin font. Source rows are five bits, high bit on the left."""
import re
import string
from struct import pack, pack_into, unpack_from

FONTS = {3: 79, 82: 70, 854: 119, 37906: 119, 38025: 24, 53491: 120}
POOL = 0x75ec
# Seven design rows plus two for descenders. Double selected stems vertically
# to reach a ten-pixel cap height, leaving room for the engine's dark keyline.
CAPS = """
0e1111111f1111 1e11111e11111e 0f10101010100f 1e11111111111e
1f10101e10101f 1f10101e101010 0f10101711110f 1111111f111111
0e04040404040e 0702020212120c 11121418141211 1010101010101f
111b1515111111 11191915131311 0e11111111110e 1e11111e101010
0e11111115120d 1e11111e141211 0f10100e01011e 1f040404040404
1111111111110e 111111110a0a04 1111111515150a 11110a040a1111
11110a04040404 1f01020408101f
"""
LOWER = """
00000e010f110f 10101e1111111e 00000f1010100f 01010f1111110f
00000e111f100e 0608081c080808 00000f1111110f010e 10101e11111111
04000404040404 02000602020202020c 10101214181412 08080808080804
00001a15151515 00001e11111111 00000e1111110e 00001e1111111e1010
00000f1111110f0101 00001619101010 00000f100e011e 08081c08080806
0000111111110f 00001111110a04 0000111115150a 0000110a040a11
0000111111110f010e 00001f0204081f
"""
DIGITS = """
0e11131519110e 040c040404040e 0e11010204081f 1e01010601011e
02060a121f0202 1f101e0101110e 0608101e11110e 1f010204080808
0e11110e11110e 0e11110f01020c
"""
PUNCT = """
04040404040004 0a0a0a00000000 0a0a1f0a1f0a0a 040f140e051e04
19190204081313 0c12140815120d 04040400000000 02040808080402
08040202020408 00040e1f0e0400 0004041f040400 0000000000040408
0000001f000000 00000000000004 01010204081010
00000400000400 0000040000040408 02040810080402 00001f001f0000 08040201020408
0e110102040004
0e11151517100f 0e08080808080e 10100804020101 0e02020202020e
040a1100000000 0000000000001f 08040000000000 06040408040406
04040404040404 0c04040204040c 00000916000000
"""
ALPHABET = string.ascii_letters + string.digits + string.punctuation
ROWS = dict(zip(ALPHABET, (LOWER + CAPS + DIGITS + PUNCT).split(), strict=True))
# CP932 fullwidth letters and digits work in saves too. Punctuation without
# a CP932 counterpart and the narrow space take unused standard table slots.
CODES = {c: chr(ord(c)+0xfee0).encode("cp932") for c in ALPHABET if c not in '"\'-~'}
CODES.update({c: bytes((0x81, 0xad+i)) for i, c in enumerate(" \"'-~@")})
# Two letters in one cell, for a name whose fixed place is too short ("Pandora Box" in eight cells).
PAIRS = {c: bytes((0x81, 0xb3+i)) for i, c in enumerate(("Pa", "nd", "or"))}


def pairs(text):
    """The cells of a name in a fixed place of eight: single letters, or PAIRS where those are too many."""
    return re.findall("|".join(PAIRS) + "|.", text) if len(text) > 8 else list(text)


def bitmap(c, fixed=False):
    mask = bytes.fromhex(ROWS[c]) if c in ROWS else bytes(7)
    if c in PAIRS:  # the second letter one pixel after the first
        a, b = (bytes.fromhex(ROWS[x]).ljust(9, b"\0") for x in c)
        gap = min(k for v in a for k in range(5) if v & 1 << k)
        mask = [v << 6-gap | w for v, w in zip(a, b)]
    bits = [k for k in range(11) if any(v & (1 << k) for v in mask)]
    w = max(bits)-min(bits)+3 if bits else 4
    width = 15 if fixed else w
    ink = set()
    for y, line in enumerate((0, 1, 1, 2, 3, 3, 4, 5, 5, 6, 7, 8), 1):
        if line < len(mask):
            ink.update((1+(width-w)//2+max(bits)-k, y) for k in bits if mask[line] & (1 << k))
    stride = (width+3)//4
    pixels = bytearray(15*stride)
    for x, y in ink:
        for u in range(x-1, x+2):
            for v in range(y-1, y+2):
                val = 1 if (u, v) in ink else 3
                pixels[v*stride+u//4] |= val << (6-2*(u % 4))
    return pack("<H", width*16+15) + pixels


WIDTH = {c: bitmap(c)[0] >> 4 for c in CODES}


def encode(text):
    return b"".join(CODES[c] for c in text)


def slot(pair):
    lead, trail = pair
    assert lead in (0x81, 0x82)
    return 8+4*((lead-129)*191+trail-64)


def patch_font(buf, fixed=False):
    """Retain all non-Latin glyphs, including aliases in the extension table."""
    header = bytearray(buf[:POOL])
    assert header[:4] == b"e\0\x0f\0"
    targets = {slot(v): k for k, v in (CODES | PAIRS).items()}
    pool = bytearray()
    offsets = {}
    for i in (*range(8, 0x746c, 4), *range(0x74ec, POOL, 4)):
        offset, = unpack_from("<I", buf, i)
        if i in targets:
            glyph = bitmap(targets[i], fixed)
        elif offset == 0xffffffff or (i >= 0x74ec and not any(buf[0x746c+(i-0x74ec)//2:0x746e+(i-0x74ec)//2])):
            continue
        else:
            pos = POOL + offset
            w, h = buf[pos] >> 4, buf[pos] & 15
            glyph = bytes(buf[pos:pos+2+h*((w+3)//4)])
        if glyph not in offsets:
            offsets[glyph] = len(pool)
            pool.extend(glyph)
        pack_into("<I", header, i, offsets[glyph])
    if len(header)+len(pool) > len(buf):
        raise ValueError(f"font exceeds bank by {len(header)+len(pool)-len(buf)}")
    return (header+pool).ljust(len(buf), b"\0")
