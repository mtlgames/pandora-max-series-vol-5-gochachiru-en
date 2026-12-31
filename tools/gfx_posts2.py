"""Custom drawing for gfx/posts2.tsv: the reader postcards' handwriting.

wipe  paint out ink inside `box` (or `poly=`, `circle=cx,cy,r`), picked by colour so art crossing the area survives:
      dark=N (luma under N), red=N (r - g over N), green=N (g - r over N), ink=N (differs from the area's median by N).
pix   gfx_system's pixel letters, with the digits and marks these cards need.
"""
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageStat

import gfx
import gfx_system
from gfx_system import pix  # noqa: F401
from gfx_signs import inpaint, luma

gfx_system.NARROW.update({
    ",": "0 0 0 0 0 1 1 1", "!": "1 1 1 1 1 0 1", ":": "0 0 1 0 0 1 0", "?": "110 001 001 010 010 000 010",
    "(": "01 10 10 10 10 10 01", ")": "10 01 01 01 01 01 10", "&": "0100 1010 1010 0100 1010 1001 0110",
    "♥": "00000 01010 11111 11111 01110 00100 00000", "^": "010 101 000 000 000 000 000",
    "_": "000 000 000 000 000 000 111",
    "0": "010 101 101 101 101 101 010", "1": "010 110 010 010 010 010 111", "2": "110 001 001 010 100 100 111",
    "3": "110 001 001 010 001 001 110", "%": "101 001 010 010 010 100 101","♪": "0110 0101 0100 0100 1100 1100 0000", "5": "111 100 100 110 001 001 110","6": "011 100 100 110 101 101 010", ".": "0 0 0 0 0 0 1",
})

TESTS = {"dark": lambda p, m, n: luma(p) < n, "red": lambda p, m, n: p[0] - p[1] > n,
         "green": lambda p, m, n: p[1] - p[0] > n, "ink": lambda p, m, n: max(abs(a - b) for a, b in zip(p, m)) > n}


def wipe(im, row):
    style = row["style"]
    area = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(area)
    if "poly" in style:
        v = [int(n) for n in style["poly"].split(",")]
        d.polygon(list(zip(v[::2], v[1::2])), fill=255)
    elif "circle" in style:
        cx, cy, r = (int(n) for n in style["circle"].split(","))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    else:
        x, y, w, h = gfx.rect(row["box"], im)
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=255)
    solid = im.getchannel("A").point(lambda v: 255 if v else 0)
    area = ImageChops.darker(area, solid)  # the cards' transparent margin stays transparent
    median = ImageStat.Stat(im.convert("RGB"), area).median
    tests = [(TESTS[k], int(style[k])) for k in TESTS if k in style]
    ink = Image.new("L", im.size, 0)
    ink.putdata([255 if a and any(t(p, median, n) for t, n in tests) else 0
                 for p, a in zip(im.getdata(), area.getdata())])
    # the grown fringe stays inside the area so neighbouring art is not touched
    mask = ImageChops.darker(gfx.grow(ink, int(style.get("grow", 1))), area)
    if "paper" in style:  # flat paper under big lettering: smooth inpainting would smear its outline
        im.paste(im.getpixel(tuple(int(n) for n in style["paper"].split(","))), (0, 0), area)
        return im
    # mirrored margin: TELEA leaves black pixels where the mask reaches the picture's edge
    pad = 4
    big = Image.fromarray(np.pad(np.array(im), ((pad, pad), (pad, pad), (0, 0)), mode="symmetric"))
    # transparent pixels are masked too, so their black is never sampled
    wide = Image.fromarray(np.pad(np.array(ImageChops.lighter(mask, ImageChops.invert(solid))), pad, mode="symmetric"))
    inpaint(big, wide)
    im.paste(big.crop((pad, pad, pad + im.width, pad + im.height)), (0, 0), mask)
    return im
