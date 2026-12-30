"""Custom drawing for gfx/book.tsv: the Card Book.

bio     a character card: the first "|" part is the name (centred), the second the text (wrapped, left aligned),
        in `font`/`size` with a 1 px `stroke`. `line` = line pitch.
entry   one row of the chapter list in the dialogue letters, on a fixed baseline, centred. Gap `gap`.
series  one row of the series list: the two note marks are kept and moved to the ends of the English.
hollow  the "has been added!" banner: see-through letters ringed in light yellow on the olive band.
logo    one half of the Rubbish Blazon plate: the katakana are painted out of the oval and the English written
        across both halves, then this half is cut back out.
"""
from PIL import Image, ImageDraw

import gfx
from gfx_system import pix, skeleton  # noqa: F401  (pix is used by a recipe row)

CLEAR = (0, 0, 0, 0)


def paint(im, mask, at, fill, strokes):
    """`mask` (with room for the strokes) at `at`, rings first."""
    layers, total = [], 0
    for n, c in strokes:
        total += n
        layers.insert(0, (gfx.grow(mask, total), c))
    for m, c in [*layers, (mask, fill)]:
        im.paste(Image.new("RGBA", mask.size, c), at, m)


def strokes_of(style):
    return [(int(n), gfx.colour(c)) for k in ("stroke", "stroke2") if k in style for n, c in [style[k].split(",")]]


def bio(im, row):
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    face = gfx.font(style.get("font", "sans-cond-b"), int(style.get("size", 11)))
    pitch = int(style.get("line", 11))
    name, body = row["text"].split("|")
    room = w - 2
    lines = [""]
    for word in body.split():
        trial = (lines[-1] + " " + word).strip()
        if face.getlength(trial) <= room:
            lines[-1] = trial
        else:
            lines.append(word)
    high = pitch * (len(lines) + 1) + 3
    if high > h or face.getlength(name) > room:
        raise ValueError(f"{name!r}: {len(lines) + 1} lines, {high} px in {h}")
    mask = Image.new("L", (w, high), 0)
    d = ImageDraw.Draw(mask)  # smoothed (11 px): without it C reads as G and rn as m
    d.text(((w - face.getlength(name)) // 2, 1), name, font=face, fill=255)
    for n, line in enumerate(lines, 1):
        d.text((1, 1 + n * pitch), line, font=face, fill=255)
    paint(im, mask, (x, y), gfx.colour(style["fill"]), strokes_of(style))
    return im


def entry(im, row):
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    text, gap = row["text"], int(style.get("gap", 1))
    face = style.get("face", "game")
    ink = skeleton(text, face, gap)
    top = skeleton("H", face, gap).height
    # skeleton() crops to the ink, so a row without tall letters would ride high: every entry has a capital first.
    big = Image.new("L", (ink.width + 2, max(ink.height, top) + 2), 0)
    big.paste(ink, (1, 1))
    if big.width > w or big.height > h:
        raise ValueError(f"{text!r} is {big.width}x{big.height}, box {w}x{h}")
    paint(im, big, (x + (w - big.width) // 2, y), gfx.colour(style["fill"]), strokes_of(style))
    return im


def series(im, row):
    """The box is the whole row; `notes` = left edge of the left mark, right edge of the right one (original ink)."""
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    left, right = (int(v) for v in style["notes"].split(","))
    size = 12
    marks = [im.crop((left, y, left + size, y + h)), im.crop((right - size, y, right, y + h))]
    ImageDraw.Draw(im).rectangle((0, y, im.width - 1, y + h - 1), fill=CLEAR)
    ink = skeleton(row["text"], style.get("face", "game"), int(style.get("gap", 1)))
    strokes = strokes_of(style)
    pad = sum(n for n, _ in strokes)
    big = Image.new("L", (ink.width + 2 * pad, ink.height + 2 * pad), 0)
    big.paste(ink, (pad, pad))
    space = 2
    wide = big.width + 2 * (size + space)
    if wide > im.width or big.height > h:
        raise ValueError(f"{row['text']!r} is {wide}x{big.height}, row {im.width}x{h}")
    start = (im.width - wide) // 2
    im.paste(marks[0], (start, y))
    paint(im, big, (start + size + space, y + (h - big.height) // 2), gfx.colour(style["fill"]), strokes)
    im.paste(marks[1], (start + size + space + big.width + space, y))
    return im


def hollow(im, row):
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    ink = skeleton(row["text"], "game", int(style.get("gap", 2)))
    big = Image.new("L", (ink.width + 4, ink.height + 4), 0)
    big.paste(ink, (2, 2))
    if big.width > w or big.height > h:
        raise ValueError(f"{row['text']!r} is {big.width}x{big.height}, box {w}x{h}")
    at = {"l": x, "r": x + w - big.width, "c": x + (w - big.width) // 2}[style.get("align", "c")]
    paint(im, big, (at, y + (h - big.height) // 2), CLEAR, strokes_of(style))
    return im


def logo(im, row):
    import cv2
    import numpy as np
    left = gfx.picture("63356_17")
    right = gfx.picture("63356_15", "63356_17")
    both = Image.new("RGBA", (left.width + right.width, left.height))
    both.paste(left, (0, 0))
    both.paste(right, (left.width, 0))
    rgb = np.array(both.convert("RGB"))
    r, g, b = (rgb[:, :, n].astype(int) for n in range(3))
    # the lettering: everything in its band that is not the oval's tan (dark edge, navy, light blue)
    band = np.zeros(r.shape, "uint8")
    band[17:27, 17:87] = 1
    tan = (r > 150) & (r - b > 60) & (g - b > 30)
    mask = ((band == 1) & ~tan).astype("uint8") * 255
    mask = cv2.dilate(mask, np.ones((3, 3), "uint8"))
    done = Image.fromarray(cv2.inpaint(rgb, mask, 3, cv2.INPAINT_TELEA)).convert("RGBA")
    text = row["text"]
    face = gfx.font("sans-cond-b", 12)
    ink = Image.new("L", (int(face.getlength(text)) + 8, 16), 0)
    d = ImageDraw.Draw(ink)
    d.fontmode = "1"
    d.text((4, 1), text, font=face, fill=255)
    ink = ink.transform(ink.size, Image.AFFINE, (1, 0.2, -1.6, 0, 1, 0), resample=Image.NEAREST)
    ink = ink.crop(ink.getbbox())
    if ink.width > 76:
        raise ValueError(f"{text!r} is {ink.width} px, the oval holds 76")
    big = Image.new("L", (ink.width + 4, ink.height + 4), 0)
    big.paste(ink, (2, 2))
    at = ((done.width - big.width) // 2, 22 - big.height // 2)
    edge = gfx.grow(big, 1)
    done.paste(Image.new("RGBA", big.size, (8, 8, 16, 255)), (at[0] + 1, at[1] + 1), edge)
    paint(done, big, at, (189, 230, 246, 255), [(1, (16, 32, 57, 255))])
    x0 = 0 if row["img"] == "63356_17" else left.width
    im.paste(done.crop((x0, 0, x0 + im.width, im.height)), (0, 0))
    return im
