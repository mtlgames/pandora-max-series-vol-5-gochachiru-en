"""Custom drawing for gfx/maps.tsv.

plaque  the navy Japanese on a sign plaque (its ink ramp, rows 3..20 only: the posts share no colour with it)
        becomes the plaque's cream, then the label.
pix     gfx_system's pixel lettering (the warp list).
board   the dojo's sign on the district map: repainted a little larger (9 px could not take two lines), sloped.
face    the supermarket's side wall: the band is repainted and lettered along its slope.
"""
from PIL import Image, ImageDraw

import gfx
from gfx_system import pix, skeleton  # noqa: F401  pix is used through custom=pix


def slanted(im, text, x, y, slope, fill):
    """5 px capitals from (x, y), stepping down the wall's slope letter by letter (each stays upright and whole)."""
    i = 0
    for c in text:
        mask = skeleton(c, "caps", 1)
        dy = round(slope * (i + mask.width // 2))
        im.paste(Image.new("RGBA", mask.size, fill), (x + i, y + dy), mask)
        i += mask.width + 1


def board(im, row):
    d = ImageDraw.Draw(im)
    d.polygon([(230, 70), (262, 78), (262, 92), (230, 84)], fill=gfx.colour("#ffc58b"), outline=gfx.colour("#c58329"))
    first, second = row["text"].split("|")
    slanted(im, first, 235, 73, 0.27, gfx.colour("#4a2900"))
    slanted(im, second, 239, 80, 0.27, gfx.colour("#4a2900"))
    return im


def face(im, row):
    d = ImageDraw.Draw(im)
    d.polygon([(85, 111), (126, 77), (124, 93), (85, 126)], fill=gfx.colour("#ff9431"), outline=gfx.colour("#632900"))
    first, second = row["text"].split("|")
    slanted(im, first, 92, 107, -0.79, gfx.colour("#187b10"))
    slanted(im, second, 86, 118, -0.79, gfx.colour("#203183"))
    return im


def plaque(im, row):
    pal = gfx.palette(row["img"], row["style"].get("pal"))
    ink = {gfx.rgba(pal[n]) for n in (1, 3, 5, 8, 12)}
    cream = gfx.rgba(pal[15])
    for j in range(3, 21):
        for i in range(8, 64):
            if im.getpixel((i, j)) in ink:
                im.putpixel((i, j), cream)
    if over := gfx.label(im, row):
        raise ValueError(f"{row['text']!r} is {over} px too big for its box")
    return im
