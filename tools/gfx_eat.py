"""Custom drawing for gfx/eat.tsv (sneak-eating and fishing).

clean    removes lettering that sits on art: `ink=` colours inside `areas=x,y,w,h;..` (plus `near=` colours touching
         them) take the nearest other pixel; with `oval=cx,cy,rx,ry` pixels outside the oval turn transparent.
         Then draws the row's text, if it has any.
tag      the hanging bait tag: whitens the lettering inside the paper, then sets the words on the same slope.
paper    the wall poster: pink lettering on cream paper.
apron    the five or four row capitals on the chef's apron.
mayday   the double shout: redraws the flowers behind it, then the words.
buffet   the all-you-can-eat sign: a new burst inside the frame, with the words.
pix      gfx_system's pixel lettering.
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx
from gfx_system import header, pix  # noqa: F401  used through custom=

CAPS = {
    "A": "010 101 111 101", "M": "10001 11011 10101 10001", "O": "111 101 101 111", "U": "101 101 101 111",
    "R": "110 101 110 101",
}
NARROW_M = "101 111 111 101"


def _label(im, row):
    if row["text"] and (over := gfx.label(im, row)):
        raise ValueError(f"{row['text']!r} is {over} px too big for its box")
    return im


def _fill(im, gone, oval=None):
    """Every pixel of `gone` takes the nearest pixel that is not; inside/outside an oval are kept apart."""
    def inside(i, j):
        if oval is None:
            return True
        cx, cy, rx, ry = oval
        return ((i - cx) / rx) ** 2 + ((j - cy) / ry) ** 2 <= 1

    before = im.copy()
    keep = [(i, j) for j in range(im.height) for i in range(im.width) if (i, j) not in gone]
    if oval:
        keep = [p for p in keep if inside(*p) and before.getpixel(p)[3]]
    for i, j in gone:
        if not inside(i, j):
            im.putpixel((i, j), (0, 0, 0, 0))
            continue
        near = min(keep, key=lambda p: ((p[0] - i) ** 2 + (p[1] - j) ** 2, p[1] - j))
        im.putpixel((i, j), before.getpixel(near))


def _colours(style, key):
    return {gfx.colour(c) for c in style[key].split(",")} if key in style else set()


def clean(im, row):
    style = row["style"]
    if "areas" in style:
        ink, near = _colours(style, "ink"), _colours(style, "near")
        areas = [tuple(int(v) for v in a.split(",")) for a in style["areas"].split(";")]
        pts = {(i, j) for x, y, w, h in areas for i in range(x, min(x + w, im.width))
               for j in range(y, min(y + h, im.height))}
        gone = {p for p in pts if im.getpixel(p) in ink}
        for _ in range(int(style.get("reach", 1))):
            gone |= {(i, j) for i, j in pts if im.getpixel((i, j)) in near
                     and any((i + a, j + b) in gone for a in (-1, 0, 1) for b in (-1, 0, 1))}
        oval = tuple(int(v) for v in style["oval"].split(",")) if "oval" in style else None
        _fill(im, gone, oval)
        if "flat" in style:  # inside the oval the lettering leaves one colour, not its neighbours'
            for p in gone:
                if im.getpixel(p)[3]:
                    im.putpixel(p, gfx.colour(style["flat"]))
    if "drops" in style:  # water drops the Japanese half covered
        d = ImageDraw.Draw(im)
        for cx, cy, r in (tuple(int(v) for v in a.split(",")) for a in style["drops"].split(";")):
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=gfx.colour("#0094f6"), outline=gfx.colour("#ffffff"))
    return _label(im, row)


def tag(im, row):
    # the tag's silhouette less its 2 px border (the string is thinner, so it drops out)
    solid = (np.array(im.getchannel("A")) > 0).astype("uint8") * 255
    inside = cv2.erode(solid, np.ones((5, 5), "uint8"))
    im.paste(Image.new("RGBA", im.size, gfx.colour("#ffffff")), (0, 0), Image.fromarray(inside))
    return _label(im, row)


def paper(im, row):
    if "area" in row["style"]:
        x, y, w, h = gfx.rect(row["style"]["area"], im)
        gone = set()
        for j in range(y, y + h):
            for i in range(x, x + w):
                r, g, _, _ = im.getpixel((i, j))
                if r - g > 12 and not (i >= 252 and j < 55):  # the doodle stays
                    gone.add((i, j))
        _fill(im, gone)
    return _label(im, row)


def apron(im, row):
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    ink, white = _colours(style, "ink"), gfx.colour("#ffffff")
    for j in range(y, y + h):
        for i in range(x, x + w):
            if im.getpixel((i, j)) in ink:
                im.putpixel((i, j), white)
    cells = [(NARROW_M if c == "M" and w < 21 else CAPS[c]).split() for c in row["text"]]
    wide = sum(len(c[0]) for c in cells) + len(cells) - 1
    if wide > w:
        raise ValueError(f"{row['text']!r} is {wide} px, apron {w}")
    at = x + (w - wide) // 2
    for cell in cells:
        for j, bits in enumerate(cell):
            for i, bit in enumerate(bits):
                if bit == "1":
                    im.putpixel((at + i, y + j), gfx.colour(style["fill"]))
        at += len(cell[0]) + 1
    return im


def _flower(d, cx, cy, r, petal):
    for k in range(5):
        a = math.radians(72 * k - 90)
        px, py = cx + 0.55 * r * math.cos(a), cy + 0.55 * r * math.sin(a)
        d.ellipse((px - r / 2, py - r / 2, px + r / 2, py + r / 2), fill=petal)
    d.ellipse((cx - r / 2.2, cy - r / 2.2, cx + r / 2.2, cy + r / 2.2), fill=petal)
    d.ellipse((cx - r / 3, cy - r / 3, cx + r / 3, cy + r / 3), fill=gfx.colour("#dede08"))


def mayday(im, row):
    if "flowers" in row["style"]:
        im.paste((0, 0, 0, 0), (0, 0, im.width, im.height))
        d = ImageDraw.Draw(im)
        for cx, cy, r, c in ((66, 40, 19, "#21007b"), (140, 30, 22, "#de3100"), (84, 48, 20, "#bd009c"),
                             (46, 108, 22, "#007b10"), (130, 80, 24, "#de3100"), (190, 66, 24, "#bd009c"),
                             (104, 82, 23, "#21007b"), (86, 94, 24, "#bd009c"), (164, 100, 23, "#bd009c"),
                             (66, 76, 15, "#bd009c")):
            _flower(d, cx, cy, r, gfx.colour(c))
    return _label(im, row)


def buffet(im, row):
    """Frame interior x 3..37, y 37..79; the red word above it lies on the background."""
    arr = np.array(im.convert("RGB")).astype(int)
    red = (arr[:, :, 0] > 140) & (arr[:, :, 1] < 120)
    pale = (arr[:, :, 0] > 190) & (arr[:, :, 2] > 170)
    mask = np.zeros(red.shape, "uint8")
    mask[26:39, 0:46] = ((red | pale)[26:39, 0:46]) * 255
    mask = cv2.dilate(mask, np.ones((3, 3), "uint8"))
    done = cv2.inpaint(np.array(im.convert("RGB")), mask, 3, cv2.INPAINT_TELEA)
    im.paste(Image.fromarray(done).convert("RGBA"), (0, 0), Image.fromarray(mask))
    burst = Image.new("RGBA", (35, 43), gfx.colour("#ff31ff"))
    d = ImageDraw.Draw(burst)
    for k in range(0, 360, 36):
        d.pieslice((-30, -26, 64, 68), k, k + 18, fill=gfx.colour("#f6ff31"))
    d.ellipse((5, 9, 29, 33), fill=gfx.colour("#ffff9c"))
    d.rectangle((0, 0, 34, 42), outline=gfx.colour("#83417b"))
    im.paste(burst, (3, 37))
    return _label(im, row)
