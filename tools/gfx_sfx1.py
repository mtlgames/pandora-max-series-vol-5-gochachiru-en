"""Custom drawing for gfx/sfx1.tsv: hand-drawn sounds. One function, `sound`, looks the image up in ART.

A sound is a list of words; a word is letters set one by one from `start` to `end` (their centres), each tilted by
the next of `tilt`, in `fill` ringed by `rings` (width, colour, inner first). `erase` says what of the Japanese goes;
the rest of the picture (motion lines, star, bubble) stays.
"""
import math

from PIL import Image, ImageDraw

import gfx

BIG = 4


def letter(size, char, font, angle, centre, canvas, weight):
    face = gfx.font(font, size * BIG)
    tile = Image.new("L", (size * BIG * 3, size * BIG * 3), 0)
    ImageDraw.Draw(tile).text((tile.width / 2, tile.height / 2), char, font=face, fill=255, anchor="mm",
                              stroke_width=round(weight * BIG), stroke_fill=255)
    tile = tile.rotate(angle, resample=Image.BICUBIC)
    canvas.paste(255, (round(centre[0] * BIG - tile.width / 2), round(centre[1] * BIG - tile.height / 2)), tile)


def word(im, text, start, end, size, fill, rings, tilt=(0,), font="round", bob=0, weight=0.0, spikes=None):
    """Letters centred on the line start -> end, spaced by their own widths."""
    face = gfx.font(font, size * BIG)
    widths = [face.getlength(c) / BIG for c in text]
    along, at = [], 0.0
    for w in widths:
        along.append(at + w / 2)
        at += w
    span = (along[-1] - along[0]) or 1
    canvas = Image.new("L", (im.width * BIG, im.height * BIG), 0)
    for n, c in enumerate(text):
        t = (along[n] - along[0]) / span if len(text) > 1 else 0.5
        centre = (start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t + (bob if n % 2 else -bob))
        cols = fill if isinstance(fill, list) else [fill]
        one = Image.new("L", canvas.size, 0)
        letter(size, c, font, tilt[n % len(tilt)], centre, one, weight)
        canvas.paste(n % len(cols) + 1, (0, 0), one.point(lambda v: 255 if v >= 128 else 0))
    cols = fill if isinstance(fill, list) else [fill]
    hard = canvas.point(lambda v: 255 if v else 0).resize(im.size, Image.LANCZOS).point(lambda v: 255 if v >= 100 else 0)
    total = sum(w for w, _ in rings)
    for w, colour in reversed(rings):
        ring = gfx.grow(hard, total) if total else hard
        im.paste(Image.new("RGBA", im.size, gfx.colour(colour)), (0, 0), ring)
        if spikes and colour == spikes:
            bristle(im, ring, colour)
        total -= w
    for n, colour in enumerate(cols):
        core = canvas.point(lambda v: 255 if v == n + 1 else 0).resize(im.size, Image.LANCZOS)
        solid = Image.new("RGBA", im.size, gfx.colour(colour))
        under = Image.composite(solid, im, core)
        im.paste(under, (0, 0), core.point(lambda v: 255 if v >= 60 else 0).convert("L"))
    box = hard.getbbox()
    grown = sum(w for w, _ in rings)
    if box[0] - grown < 0 or box[1] - grown < 0 or box[2] + grown > im.width or box[3] + grown > im.height:
        raise ValueError(f"{text!r} leaves the picture: {box} in {im.size}, rings {grown}")
    return im


def bristle(im, ring, colour):
    """Short thorns round a ring, as round the Japanese scream."""
    import cv2
    import numpy as np
    contours, _ = cv2.findContours(np.array(ring), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    d = ImageDraw.Draw(im)
    for c in contours:
        pts = c[:, 0]
        for n in range(0, len(pts), 7):
            a, b = pts[n - 3], pts[(n + 3) % len(pts)]
            dx, dy = float(b[0] - a[0]), float(b[1] - a[1])
            length = math.hypot(dx, dy) or 1
            x, y = int(pts[n][0]), int(pts[n][1])
            nx, ny = dy / length, -dx / length
            px, py = x + nx * 2, y + ny * 2
            if 0 <= px < im.width and 0 <= py < im.height and ring.getpixel((int(px), int(py))):
                nx, ny = -nx, -ny
            d.line((x, y, x + nx * 4, y + ny * 4), fill=gfx.colour(colour))


def wipe(im, poly=None, box=None):
    """Make a region transparent (all of it when neither is given)."""
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    if poly:
        d.polygon(poly, fill=255)
    else:
        x0, y0, x1, y1 = box or (0, 0, im.width, im.height)
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=255)
    im.paste((0, 0, 0, 0), (0, 0), mask)


# ---- one function per picture ----

def nmomo(im):
    from gfx_system import skeleton
    for j in range(im.height):
        for i in range(im.width):
            if im.getpixel((i, j))[3]:
                im.putpixel((i, j), gfx.colour("#ffffff"))
    for text, cx, top in (("Mmmo-mo", 24, 3), ("-mo-mo", 30, 12)):
        m = skeleton(text, "narrow", 1)
        im.paste(Image.new("RGBA", m.size, gfx.colour("#202020")), (round(cx - m.width / 2), top), m)


def talks(im):
    wipe(im)
    rings = [(2, "#004aff"), (1, "#002994")]
    word(im, "Talks", (30, 17), (80, 13), 20, "#00ffff", rings, (7, -5))
    word(im, "Break Down", (13, 43), (99, 36), 17, "#00ffff", rings, (-6, 5), weight=0.2)


def bow(im):
    wipe(im)
    word(im, "Bow", (9, 8), (31, 8), 14, "#08a4e6", [(1, "#080810")], (8, 0, -8), weight=0.2)


def snap(im):
    wipe(im, box=(0, 0, 48, 19))
    word(im, "Snap!", (13, 7), (41, 12), 11, "#73dede", [(1, "#207b7b")], (8, -5))


FLOP = ("#6200bd", "#ffff00")


def flop(im, left, fill, ring, gone=None):
    """`left`: where the letters stand; `gone`: the Japanese's outline. The motion lines beside them stay."""
    wipe(im, poly=gone, box=(left, 0, left + 68, im.height))
    word(im, "Fl", (left + 20, 27), (left + 44, 24), 36, fill, [(4, ring)], (8, -4), weight=0.6)
    word(im, "op", (left + 22, 66), (left + 46, 70), 36, fill, [(4, ring)], (-8, 6), weight=0.6)


def hop(im):
    wipe(im, box=(35, 0, 88, 72))
    word(im, "Hop", (50, 14), (68, 52), 20, "#bdde31", [(2, "#ee838b"), (2, "#ffffff")], (14, -6, 10), weight=0.3)


STAR = [(43, 6), (53, 32), (82, 31), (60, 49), (69, 79), (43, 61), (16, 79), (24, 49), (4, 33), (32, 32)]


def thud(im):
    wipe(im)
    d = ImageDraw.Draw(im)
    d.polygon(STAR, fill=gfx.colour("#f6f608"), outline=gfx.colour("#ffcd29"))
    rings = [(2, "#ffffff"), (1, "#292920")]
    word(im, "Th", (27, 23), (48, 31), 31, "#b45a62", rings, (12, 6), "bangers", weight=0.5)
    word(im, "ud!", (37, 55), (62, 63), 31, "#b45a62", rings, (8, -4, -10), "bangers", weight=0.5)


def waah(im):
    wipe(im)
    for colour, cx, cy, size in (("#0020a4", 34, 14, 22), ("#2962c5", 39, 41, 18), ("#20acc5", 39, 61, 14)):
        word(im, "Waah", (cx - size, cy), (cx + size, cy), size, colour, [(1, "#ffffff")], (6, -4), bob=1)


def grin(im):
    for j in range(7, 30):
        for i in range(2, 53):
            if im.getpixel((i, j))[3]:
                im.putpixel((i, j), gfx.colour("#ffffff"))
    word(im, "Grin", (16, 19), (41, 17), 18, "#ee4120", [(1, "#ffe6d5")], (8, -4, 4, -6), weight=0.3)


EVERYBODY = [(20, 0), (199, 0), (189, 30), (179, 45), (167, 64), (60, 64), (44, 47), (26, 23)]


def everybody(top, bottom):
    """One 216 x 64 picture cut in two."""
    def half(im, y):
        whole = Image.new("RGBA", (216, 64))
        whole.paste(gfx.picture(top), (0, 0))
        whole.paste(gfx.picture(bottom, top), (0, 32))
        wipe(whole, poly=EVERYBODY)
        word(whole, "Everybody~!", (43, 26), (177, 26), 26, "#f60000", [(3, "#ffffff")], (7, -5, 5, -7), bob=2,
             weight=0.3)
        im.paste(whole.crop((0, y, 216, y + 32)), (0, 0))
    return lambda im: half(im, 0), lambda im: half(im, 32)


def roll(im):
    wipe(im)
    word(im, "Roll", (13, 13), (58, 65), 26, "#1839e6", [(1, "#ffffff"), (1, "#9c9c9c")], (10, -6, 6, -8),
         weight=0.3)


def bam(im):
    before = im.copy()
    ink = Image.new("L", im.size, 0)
    for j in range(im.height):
        for i in range(im.width):
            r, g, b, a = before.getpixel((i, j))
            if a and (r > 90 and g < 70 and b < 110 or min(r, g, b) > 235):
                ink.putpixel((i, j), 255)
    spread = gfx.grow(ink, 1)
    rays = [(0, 74), (6, 62), (40, 14), (58, 6), (58, 40), (44, 70), (26, 82), (8, 82)]
    under = Image.new("L", im.size, 0)
    ImageDraw.Draw(under).polygon(rays, fill=255)
    rest = [(i, j) for j in range(im.height) for i in range(im.width)
            if before.getpixel((i, j))[3] and not spread.getpixel((i, j))]
    for j in range(im.height):
        for i in range(im.width):
            if spread.getpixel((i, j)):
                near = min(rest, key=lambda p: (p[0] - i) ** 2 + (p[1] - j) ** 2)
                keep = under.getpixel((i, j))
                im.putpixel((i, j), before.getpixel(near) if keep else (0, 0, 0, 0))
    rings = [(2, "#ffffff")]
    word(im, "Ba", (30, 26), (48, 16), 24, "#830041", rings, (22, 14), weight=0.6)
    word(im, "m!", (39, 68), (55, 62), 24, "#830041", rings, (16, 8), weight=0.6)


def ring(im):
    wipe(im)
    word(im, "Rrrring!", (13, 20), (92, 22), 19, "#ffa408", [(1, "#625294"), (2, "#eef6a4")], (12, -10), bob=2,
         weight=0.3)


def yay_wide(im):
    wipe(im)
    word(im, "Yay", (13, 17), (41, 23), 20, "#ffffff", [(3, "#f64a5a")], (10, -4, -10), weight=0.3)


def yay_tall(im):
    wipe(im)
    word(im, "Yay", (13, 15), (33, 47), 20, "#ffffff", [(3, "#f67b83")], (12, -6, 8), weight=0.3)


def yummy(im):
    wipe(im)
    word(im, "Yummy~~", (13, 48), (90, 16), 19, "#94ffff", [(2, "#081018")], (22, 10), weight=0.2)


def yaay(im):
    wipe(im)
    word(im, "Yaay!", (15, 19), (78, 61), 27, ["#fff673", "#ffa4a4"], [(2, "#8b4110")], (-18, -30), weight=0.3)


def ahaha(im):
    wipe(im)
    word(im, "Ahahaha", (13, 18), (89, 45), 20, "#d5de8b", [(2, "#101808")], (-12, -24), weight=0.3)


def nod(im):
    wipe(im, box=(44, 0, 112, 96))
    word(im, "Nod", (65, 20), (86, 72), 28, "#ffffff", [(3, "#f600f6")], (14, -8, 10), weight=0.3)


def eek(im):
    wipe(im)
    word(im, "Eeek!", (26, 36), (102, 34), 34, "#ffff00", [(4, "#6200b4")], (8, -8, 6, -6), bob=3, weight=0.7,
         spikes="#6200b4")


def raah(im):
    wipe(im)
    word(im, "Rrah!", (18, 30), (94, 27), 34, "#ffff00", [(4, "#ff0000")], (10, -6, 6, -8), bob=2, weight=0.8)


def plip(im):
    wipe(im)
    for start, end in (((12, 12), (24, 32)), ((95, 33), (107, 55))):
        word(im, "Plip", start, end, 14, "#ee8308", [(2, "#ffe6a4")], (-10, -25), weight=0.3)


def chomp(where, main, sliver, text, tilt):
    """One 72 x 64 letter tile, stored as a 56 px and a 16 px piece, on the big picture at `where`."""
    def piece(im, x):
        x0, y0 = where
        whole = gfx.picture("54651_02").crop((x0, y0, x0 + 72, y0 + 64))
        three = len(text) > 2
        word(whole, text, (16 if three else 19, 34), (52 if three else 52, 32), 42 if three else 52,
             "#ffffff", [(3, "#080852")], tilt, "bangers", weight=0.4)
        im.paste(whole.crop((x, 0, x + im.width, 64)), (0, 0))
    return {main: lambda im: piece(im, 0), sliver: lambda im: piece(im, 56)}


_top, _bottom = everybody("2676_25", "2676_39")
ART = {
    "1252_08": nmomo, "1252_25": talks, "1393_16": bow, "1393_26": snap,
    "1393_38": lambda im: flop(im, 0, *FLOP), "2744_35": lambda im: flop(im, 0, *FLOP),
    "54602_13": lambda im: flop(im, 0, "#5a00b4", "#f6f600", [(0, 0), (73, 0), (73, 36), (60, 38), (56, 96), (0, 96)]),
    "54873_12": lambda im: flop(im, 52, "#5a00ac", "#eeee00", [(50, 0), (119, 0), (119, 95), (56, 95), (56, 48), (50, 44)]),
    "1804_12": hop, "2368_16": thud, "2676_00": waah, "2676_19": grin, "2676_25": _top, "2676_39": _bottom,
    "2744_33": roll, "2744_34": bam, "54359_14": ring, "54460_15": yay_wide, "54460_16": yay_tall,
    "54460_17": yummy, "54460_27": yaay, "54460_37": ahaha, "54460_39": nod, "54602_09": eek, "54602_10": raah,
    "54602_14": plip,
    **chomp((15, 12), "54651_01", "54651_00", "CHO", (8, -4, -8)),
    **chomp((226, 148), "54651_04", "54651_03", "MP", (8, -8)),
}


def sound(im, row):
    ART[row["img"]](im)
    return im
