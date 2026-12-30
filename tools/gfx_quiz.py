"""Custom drawing for gfx/quiz.tsv.

pix    gfx_system's pixel lettering: the word tiles.
caps   two lines of 5 row capitals, for "total cards" in its 40x16 cell.
"""
from PIL import Image

import gfx
from gfx_system import pix  # noqa: F401  used through custom=pix

GLYPHS = {
    "T": "111 010 010 010 010", "O": "010 101 101 101 010", "A": "010 101 111 101 101",
    "L": "100 100 100 100 111", "C": "011 100 100 100 011", "R": "110 101 110 101 101",
    "D": "110 101 101 101 110", "S": "011 100 010 001 110",
}


def caps(im, row):
    x, y, w, h = gfx.rect(row["box"], im)
    lines = row["text"].split("|")
    mask = Image.new("L", (max(4 * len(s) - 1 for s in lines) + 2, 6 * len(lines) + 1), 0)
    for n, line in enumerate(lines):
        left = (mask.width - (4 * len(line) - 1)) // 2
        for k, c in enumerate(line):
            for j, bits in enumerate(GLYPHS[c].split()):
                for i, bit in enumerate(bits):
                    if bit == "1":
                        mask.putpixel((left + 4 * k + i, 1 + 6 * n + j), 255)
    if mask.width > w or mask.height > h:
        raise ValueError(f"{row['text']!r} is {mask.width}x{mask.height}, box {w}x{h}")
    at = (x + (w - mask.width) // 2, y + (h - mask.height) // 2)
    for m, c in ((gfx.grow(mask, 1), row["style"]["ring"]), (mask, row["style"]["fill"])):
        im.paste(Image.new("RGBA", mask.size, gfx.colour(c)), at, m)
    return im
