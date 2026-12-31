"""Custom drawing for gfx/signs.tsv: lettering inside pictures. Coordinates are the images' own pixels.

tag     the gym shirt's name tag: ink inside `poly` painted out, the name set on the cloth's slope.
banner  the party ball's streamer: two lines read downwards, hidden by the ball where the Japanese was.
plate   the school gate's plate, widened along the wall so the name fits.
card    the handwriting on the White Knight's card.
logo    the trailer thumbnails: one title piece each (`what=`).
"""
from PIL import Image, ImageDraw

import gfx
from gfx_system import skeleton


def mask_of(im, poly, test):
    inside = Image.new("L", im.size, 0)
    ImageDraw.Draw(inside).polygon(poly, fill=255)
    out = Image.new("L", im.size, 0)
    for j in range(im.height):
        for i in range(im.width):
            if inside.getpixel((i, j)) and test(im.getpixel((i, j))):
                out.putpixel((i, j), 255)
    return out, inside


def inpaint(im, mask, radius=3):
    import cv2
    import numpy as np
    done = cv2.inpaint(np.array(im.convert("RGB")), np.array(mask), radius, cv2.INPAINT_TELEA)
    im.paste(Image.fromarray(done).convert("RGBA"), (0, 0), mask)


def words(text, font, size, colour, angle=0, xscale=1.0, spacing=0, edge=None, aa=True):
    """The lettering on its own transparent tile, cropped to the ink."""
    style = {"xscale": str(xscale), "spacing": str(spacing), **({} if aa else {"aa": "0"})}
    ink = gfx.text_mask(text.split("|"), font, size, style)
    ink = ink.crop(ink.getbbox())
    pad = 2
    big = Image.new("L", (ink.width + 2 * pad, ink.height + 2 * pad), 0)
    big.paste(ink, (pad, pad))
    if angle:
        big = big.rotate(angle, expand=True, resample=Image.BICUBIC)
    tile = Image.new("RGBA", big.size, (0, 0, 0, 0))
    if edge:
        tile.paste(Image.new("RGBA", big.size, gfx.colour(edge)), (0, 0), gfx.grow(big.point(lambda v: 255 if v > 110 else 0), 1))
    tile.alpha_composite(Image.merge("RGBA", [*Image.new("RGB", big.size, gfx.colour(colour)[:3]).split(), big]))
    return tile.crop(tile.getbbox())


def put(im, tile, cx, cy):
    at = (round(cx - tile.width / 2), round(cy - tile.height / 2))
    if at[0] < 0 or at[1] < 0 or at[0] + tile.width > im.width or at[1] + tile.height > im.height:
        raise ValueError(f"lettering {tile.size} leaves the picture at {at}")
    im.alpha_composite(tile, at)


def luma(p):
    return (3 * p[0] + 6 * p[1] + p[2]) / 10


def ints(s):
    v = [int(n) for n in s.split(",")]
    return list(zip(v[::2], v[1::2]))


def tag(im, row):
    style = row["style"]
    # `poly` hugs the lettering inside the tag's grey rim: the ink and 2 px of its fringe are painted out
    ink, inside = mask_of(im, ints(style["poly"]), lambda p: p[3] and luma(p) < 170)
    spread = Image.composite(gfx.grow(ink, 2), Image.new("L", im.size, 0), inside)
    inpaint(im, spread)
    cx, cy, width = (int(n) for n in style["at"].split(","))
    for size in range(14, 6, -1):
        tile = words(row["text"], "comic", size, "#100808", float(style["slope"]), 0.9)
        if tile.width <= width:
            break
    put(im, tile, cx, cy)
    return im


def banner(im, row):
    poly = [(121, 20), (127, 21), (129, 86), (109, 89), (107, 40)]
    # red and its pink fringe only: the ball's yellows have far less blue than green
    # everything on the streamer but the ball's yellows and browns (far less blue than green) becomes paper
    red, _ = mask_of(im, poly, lambda p: p[1] - p[2] < 36)
    for j in range(im.height):
        for i in range(im.width):
            if red.getpixel((i, j)):
                im.putpixel((i, j), gfx.colour("#ffffff" if j < 74 else "#eeeeee" if j < 80 else "#dee6e6"))
    paper, _ = mask_of(im, poly, lambda p: min(p[:3]) > 195)
    tile = words(row["text"], "sans-cond-b", 12, "#a41010", -93, 0.85, 0)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    put(layer, tile, 118, 63)
    im.paste(Image.alpha_composite(im, layer), (0, 0), paper)
    return im


def plate(im, row):
    old = im.crop((202, 139, 249, 156))
    wide = old.resize((82, 17), Image.NEAREST)
    im.paste(wide, (185, 139))
    d = ImageDraw.Draw(im)
    d.rectangle((189, 141, 262, 151), fill=gfx.colour("#737373"))
    d.line((189, 151, 262, 151), fill=gfx.colour("#949494"))
    put(im, words(row["text"], "sans-cond-b", 11, "#080808", xscale=0.95, edge="#a4a4a4"), 226, 146)
    return im


def card(im, row):
    ink, inside = mask_of(im, [(0, 2), (93, 2), (146, 124), (50, 142), (0, 142)], lambda p: luma(p) < 185)
    spread = gfx.grow(ink, 2)
    spread.paste(0, (0, 0), inside.point(lambda v: 255 - v))
    inpaint(im, spread, 5)
    # text, size, centre
    for text, size, cx, cy in (("-san,", 25, 34, 22), ("From the", 23, 50, 62), ("White Knight", 23, 66, 100)):
        put(im, words(text, "hand", size, "#080808", 20, 0.95), cx, cy)
    return im


def rows_from(im, box, column):
    """Repaint a box with the colour each of its rows has in `column`."""
    x, y, w, h = box
    for j in range(y, y + h):
        c = im.getpixel((column, j))
        for i in range(x, x + w):
            im.putpixel((i, j), c)


def narrow(im, text, colour, cx, top):
    m = skeleton(text, "narrow", 1)
    if m.width > im.width - 2:
        raise ValueError(f"{text!r} is {m.width} px wide")
    im.paste(Image.new("RGBA", m.size, gfx.colour(colour)), (round(cx - m.width / 2), top), m)


def logo(im, row):
    what = row["style"]["what"]
    d = ImageDraw.Draw(im)
    if what == "shisha":
        rows_from(im, (1, 47, 58, 37), 58)
        for text, cx, cy in (("Shisha no", 28, 55), ("Yobu", 30, 65), ("Yakata", 33, 76)):
            put(im, words(text, "serif-b", 12, "#cd0810", xscale=0.95, edge="#100808"), cx, cy)
    elif what == "oni":
        white, _ = mask_of(im, [(11, 40), (29, 40), (29, 63), (11, 63)],
                           lambda p: luma(p) > 95 and max(p[:3]) - min(p[:3]) < 70)
        inpaint(im, gfx.grow(white, 1))
        d.rectangle((5, 63, 54, 77), fill=gfx.colour("#000000"))
        put(im, words(row["text"], "serif-b", 10, "#b41018", xscale=0.85), 30, 69)
    elif what == "sanagi":
        d.rectangle((4, 24, 55, 79), fill=im.getpixel((3, 24)))
        for text, cy in (("Chrysalis", 31), ("of", 43), ("Darkness", 55)):
            put(im, words(text, "serif-b", 12, "#eeeeee", xscale=0.9), 30, cy)
        narrow(im, "Yami no Sanagi", "#c52010", 30, 70)
    elif what in ("rubbish", "rubbish2"):
        top = 13 if what == "rubbish" else 36
        d.rounded_rectangle((1, top, 58, top + 8), 2, fill=gfx.colour("#182031"))
        narrow(im, "Rubbish Blazon", "#e6eef6", 30, top + 1)
    elif what == "layoff":
        d.polygon([(1, 18), (58, 10), (58, 24), (1, 32)], fill=gfx.colour("#cdcdcd"))
        put(im, words("Layoff Morning", "sans-cond-b", 11, "#ffffff", 8, 0.72, edge="#313131"), 30, 21)
    elif what == "catch":
        blue, _ = mask_of(im, [(1, 77), (58, 77), (58, 86), (1, 86)],
                          lambda p: p[2] - p[0] > 25)
        inpaint(im, gfx.grow(blue, 1))
        put(im, words("Kimochi Sensation", "sans-cond-b", 9, "#1862b4", xscale=0.82, edge="#ffffff"), 30, 81)
    else:
        raise ValueError(what)
    return im
