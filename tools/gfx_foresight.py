"""Custom drawing for gfx/foresight.tsv.

pix      gfx_system's pixel lettering (the small word on the turn ribbon).
slim     the same, squeezed further for "Professor Wildcat" on a 56 px plate.
ordinal  the turn numbers: the kanji numeral's cell is only 16 px wide and as little as 8 px high, so "1st".."5th"
         are set from 6 row bitmaps, ringed like the Japanese.
"""
from PIL import Image

import gfx
from gfx_system import NARROW, pix  # noqa: F401  used through custom=pix

GLYPHS = {
    "1": "010 110 010 010 010 111",
    "2": "110 001 001 010 100 111",
    "3": "110 001 010 001 001 110",
    "4": "001 011 101 111 001 001",
    "5": "111 100 110 001 001 110",
    "s": "000 011 110 001 110",
    "t": "010 111 010 010 011",
    "n": "000 110 101 101 101",
    "d": "001 011 101 101 011",
    "r": "00 11 10 10 10",
    "h": "100 110 101 101 101",
}
SLIM = {"s": "00 00 01 10 01 01 10", "c": "00 00 01 10 10 10 01", "t": "10 10 11 10 10 10 01"}


def slim(im, row):
    """pix with face=narrow for the one name it can't hold: s, c and t two pixels wide, `ro` and `fe` closed up."""
    x = 0
    mask = Image.new("L", (96, 9), 0)
    for n, c in enumerate(row["text"]):
        if c == " ":
            x += 2
            continue
        rows = (SLIM.get(c) or NARROW[c]).split()
        x -= row["text"][max(0, n - 1):n + 1] in ("ro", "fe")
        for j, bits in enumerate(rows):
            for i, bit in enumerate(bits):
                if bit == "1":
                    mask.putpixel((x + i, j), 255)
        x += len(rows[0]) + 1
    left, top, w, h = gfx.rect(row["box"], im)
    if x + 1 > w:
        raise ValueError(f"{row['text']!r} is {x + 1} wide, box {w}")
    big = Image.new("L", (x + 1, 11), 0)
    big.paste(mask.crop((0, 0, x - 1, 9)), (1, 1))
    for m, c in ((gfx.grow(big, 1), row["style"]["stroke"][2:]), (big, row["style"]["fill"])):
        im.paste(Image.new("RGBA", big.size, gfx.colour(c)), (left + (w - big.width) // 2, top + 1), m)
    return im


def turned(im, row):
    """A label reading top to bottom: set flat on the picture turned on its side, then turned back."""
    x, y, w, h = gfx.rect(row["box"], im)
    side = im.transpose(Image.ROTATE_90)
    if over := gfx.label(side, {**row, "box": f"{y},{im.width - x - w},{h},{w}"}):
        raise ValueError(f"{row['text']!r} is {over} px too big for its box")
    return side.transpose(Image.ROTATE_270)


def ordinal(im, row):
    x, y, w, h = gfx.rect(row["box"], im)
    cells = [GLYPHS[c].split() for c in row["text"]]
    wide = sum(len(c[0]) for c in cells) + len(cells) - 1
    mask = Image.new("L", (wide + 2, 8), 0)
    at = 1
    for cell in cells:
        for j, bits in enumerate(cell):
            for i, bit in enumerate(bits):
                if bit == "1":
                    mask.putpixel((at + i, 1 + j + 6 - len(cell)), 255)
        at += len(cell[0]) + 1
    if mask.width > w or mask.height > h:
        raise ValueError(f"{row['text']!r} is {mask.width}x{mask.height}, box {w}x{h}")
    where = (x + (w - mask.width) // 2, y + (h - mask.height) // 2)
    for m, c in ((gfx.grow(mask, 1), row["style"]["ring"]), (mask, row["style"]["fill"])):
        im.paste(Image.new("RGBA", mask.size, gfx.colour(c)), where, m)
    return im
