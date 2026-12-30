"""PS1 STR video, bitstream version 2: change some macroblocks of a frame, keep every other bit.

A frame is macroblocks top to bottom, then left to right, each Cr Cb Y1 Y2 Y3 Y4. Version 2 stores each block's DC as it
is, so a block's bits don't depend on its neighbours: `splice` swaps the bits of whole macroblocks. It pads what it writes
to the old length modulo 16, so all the untouched picture stays the same bytes (perhaps moved) and the patch doesn't
carry it. Padding costs no picture: a level written as an escape code, or a zero level.
Started from riot-stars-en's version 3 codec.
"""
import functools
import struct

import numpy as np

_AC = """11 0 1|011 1 1|0100 0 2|0101 2 1|00101 0 3|00110 4 1|00111 3 1|000100 7 1|000101 6 1|000110 1 2|000111 5 1|0000100 2 2
0000101 9 1|0000110 0 4|0000111 8 1|00100000 13 1|00100001 0 6|00100010 12 1|00100011 11 1|00100100 3 2|00100101 1 3
00100110 0 5|00100111 10 1|0000001000 16 1|0000001001 5 2|0000001010 0 7|0000001011 2 3|0000001100 1 4|0000001101 15 1
0000001110 14 1|0000001111 4 2"""
AC = {tuple(map(int, e.split()[1:])): e.split()[0] for e in _AC.replace("\n", "|").split("|")}
# the longer codes come in groups of 16: that many zeros, a one, four more bits
for zeros, group in ((7, "0,11 8,2 4,3 0,10 2,4 7,2 21,1 20,1 0,9 19,1 18,1 1,5 3,3 0,8 6,2 17,1"),
                     (8, "10,2 9,2 5,3 3,4 2,5 1,7 1,6 0,15 0,14 0,13 0,12 26,1 25,1 24,1 23,1 22,1"),
                     (9, " ".join(f"0,{n}" for n in range(31, 15, -1))),
                     (10, " ".join(f"0,{n}" for n in range(40, 31, -1)) + " " + " ".join(f"1,{n}" for n in range(14, 7, -1))),
                     (11, "1,18 1,17 1,16 1,15 6,3 16,2 15,2 14,2 13,2 12,2 11,2 31,1 30,1 29,1 28,1 27,1")):
    for n, pair in enumerate(group.split()):
        AC[tuple(map(int, pair.split(",")))] = "0" * zeros + f"1{n:04b}"
ESCAPE, EOB, END = "000001", "10", "0111111111"
ZERO, FAINT = ESCAPE + "0" * 16, "110"  # padding: a zero level, a level of 1
SECTOR = 2336  # a mode 2 sector without its first 16 bytes: 8 of subheader, 32 of STR header, 2016 of picture
PAYLOAD = 2016

ZIGZAG = sorted(range(64), key=lambda i: (i // 8 + i % 8, i // 8 if (i // 8 + i % 8) % 2 else i % 8))
QUANT = np.array([2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22,
                  26, 27, 29, 34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29,
                  34, 38, 46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83], float).reshape(8, 8)
_k = np.arange(8)
DCT = np.cos((2 * _k[None, :] + 1) * _k[:, None] * np.pi / 16) * np.where(_k[:, None] == 0, 8 ** -.5, .5)


@functools.cache
def _peek():
    """17 bits -> (bits used, coefficients): an AC code with its sign, the end of a block (0) or an escape (-1)."""
    table = [None] * (1 << 17)

    def put(code, value):
        first = int(code.ljust(17, "0"), 2)
        table[first:first + (1 << 17 - len(code))] = [(len(code), value)] * (1 << 17 - len(code))
    for code in AC.values():
        put(code + "0", 1)
        put(code + "1", 1)
    put(EOB, 0)
    put(ESCAPE, -1)
    return table


def starts(data, macroblocks):
    """The bit each macroblock begins at (from byte 8 of the frame), the end marker's last, and the code count of each."""
    _, magic, _, version = struct.unpack_from("<4H", data)
    if magic != 0x3800 or version != 2:
        raise ValueError(f"not a version 2 frame: {magic:#x} {version}")
    raw = np.frombuffer(data, "<u2", offset=8, count=len(data) // 2 - 4).byteswap().tobytes() + b"\0" * 8
    table, pos, at, codes = _peek(), 0, [], []
    for _ in range(macroblocks):
        at.append(pos)
        n = 0
        for _ in range(6):
            pos += 10
            while True:
                used, kind = table[int.from_bytes(raw[pos >> 3:(pos >> 3) + 4], "big") >> 15 - (pos & 7) & 0x1FFFF]
                n += 1
                if kind < 0:
                    pos += 22
                    continue
                pos += used
                if not kind:
                    break
            n += 1
        codes.append(n)
    at.append(pos)
    if int.from_bytes(raw[pos >> 3:(pos >> 3) + 4], "big") >> 22 - (pos & 7) & 0x3FF != int(END, 2):
        raise ValueError("no end marker")
    return at, codes


def levels(px, q, drop=0):
    """8x8 samples around 0 -> [dc, (run, level), ..]; levels up to `drop` are left out to save room."""
    f = DCT @ px @ DCT.T
    lv = np.rint(f * 8 / (QUANT * q)).astype(int).clip(-511, 511).ravel()
    lv[np.abs(lv) <= drop] = 0
    block, run = [int(np.rint(f[0, 0] / 2).clip(-511, 510))], 0
    for i in ZIGZAG[1:]:
        if lv[i]:
            block.append((run, int(lv[i])))
            run = 0
        else:
            run += 1
    return block


def codes_of(block):
    """The block's bit strings: DC, one per level, end. Second list: the same levels as escape codes."""
    short, long = [f"{block[0] & 0x3FF:010b}"], [None]
    for run, level in block[1:]:
        esc = f"{ESCAPE}{run:06b}{level & 0x3FF:010b}"
        code = AC.get((run, abs(level)))
        short.append(code + "01"[level < 0] if code else esc)
        long.append(esc if code else None)
    return short + [EOB], long + [None]


def encode(blocks, length=None):
    """Bits of the blocks and their code count. length: padded so that len(bits) % 16 == length % 16."""
    parts, longs, room, extra = [], [], [], 0
    for block in blocks:
        s, lo = codes_of(block)
        used = sum(r + 1 for r, _ in block[1:])
        room.append((len(parts) + len(s) - 1, 63 - used))
        parts += s
        longs += lo
    if length is not None and (need := (length - sum(map(len, parts))) % 16):
        # shortest way to `need` modulo 16: every level can grow to its escape code, every free place takes a zero (22)
        items = [(22 - len(parts[i]), i, None) for i, lo in enumerate(longs) if lo]
        items += [(22, i, ZERO) for i, free in room for _ in range(min(free, 8))]
        # flat blocks have no level to grow: the faintest one (a third of a grey step) has an odd length
        items += [(3, i, FAINT) for i, free in room if free == 63]
        by = {}
        for it in items:  # a few of each size are enough
            by.setdefault(it[0], []).append(it)
        items = [it for group in by.values() for it in group[:15]]
        best = {0: (0, ())}
        for it in items:
            for r, (cost, used) in list(best.items()):
                k, c = (r + it[0]) % 16, cost + it[0]
                if k not in best or c < best[k][0]:
                    best[k] = (c, used + (it,))
        if need not in best:
            raise ValueError("no padding reaches the old alignment")
        for _, i, pad in best[need][1]:
            parts[i] = longs[i] if pad is None else pad + parts[i]
            extra += pad is not None
    return "".join(parts), len(parts) + extra


def macroblock(y, cb, cr, q, drop=0):
    """16x16 luma and 8x8 chroma samples (0..255) -> the six blocks."""
    y, cb, cr = (np.asarray(p, float) - 128 for p in (y, cb, cr))
    return [levels(p, q, drop) for p in (cr, cb, y[:8, :8], y[:8, 8:], y[8:, :8], y[8:, 8:])]


def splice(data, macroblocks, new, room):
    """data: the frame's bytes. new: {macroblock: (y, cb, cr)}. Gives the new bytes, at most `room` long, and the drop
    level it took: small detail of the new macroblocks goes first when the frame has no room."""
    at, codes = starts(data, macroblocks)
    q = struct.unpack_from("<H", data, 4)[0]
    body = np.frombuffer(data, "<u2", offset=8, count=len(data) // 2 - 4).byteswap().tobytes()
    old = f"{int.from_bytes(body, 'big'):0{len(body) * 8}b}"
    runs = []  # neighbours in the stream are written and padded together
    for m in sorted(new):
        if runs and runs[-1][-1] == m - 1:
            runs[-1].append(m)
        else:
            runs.append([m])
    for drop in range(0, 24):
        out, pos, total = [], 0, sum(codes)
        for run in runs:
            a, b = at[run[0]], at[run[-1] + 1]
            bits, n = encode([blk for m in run for blk in macroblock(*new[m], q, drop)], b - a)
            out += [old[pos:a], bits]
            pos = b
            total += n - sum(codes[m] for m in run)
        text = "".join(out) + old[pos:at[-1]] + END
        text = text.ljust(-(-len(text) // 32) * 32, "0")
        if len(text) // 8 + 8 <= room:
            head = struct.pack("<4H", -(-total // 64) * 32, 0x3800, q, 2)
            words = np.frombuffer(int(text, 2).to_bytes(len(text) // 8, "big"), "<u2").byteswap().tobytes()
            return head + words, drop
    raise ValueError(f"frame needs {len(text) // 8 + 8} bytes, has {room}")


def frames(data):
    """(frame number, [offset of each sector's STR header], bytes used, width, height) for each complete frame."""
    now, chunks = None, []
    for o in range(8, len(data) - SECTOR + 9, SECTOR):
        magic, kind, _, count, number, used, w, h = struct.unpack_from("<4HII2H", data, o)
        if magic != 0x160 or kind != 0x8001:
            continue
        if number != now:
            now, chunks = number, []
        chunks.append(o)
        if len(chunks) == count:
            yield number, chunks, used, w, h
