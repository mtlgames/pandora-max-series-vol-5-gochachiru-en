"""Custom drawing for the promo trailers (gfx/tr_*.tsv; gfx.py imports gfx_<group>, so each has a one-line shim).

pane   text laid out on a canvas `width` wide, of which this image shows the slice from `off=` (lines cut over tiles,
       full screens cut in halves). The row's box is in canvas coordinates. Style: font size fill grad=#bottom
       stroke=W,#c shadow=dx,dy,#c align=l|c|r valign=t|m|b slant=0.25 ys=1.5 (tall letters) spacing accent=#c (for
       {words}) aa=0. A line wider than the box is narrowed, never below MIN of its width.
erase  lettering drawn over art: pixels of the lettering colour (`pred=`) inside `er=x,y,w,h[;..]` are widened by
       `grow=` and repainted from their surroundings. Draws nothing.
"""
from PIL import Image, ImageDraw

import gfx

MIN = 0.55


def line_masks(text, f, asc, h, style):
    """(plain ink, accent ink) of one line; {words} are the accented ones."""
    parts, accent = [], False
    for chunk in text.replace("}", "{").split("{"):
        parts.append((chunk, accent))
        accent = not accent
    heart = gfx.font("sans-b", getattr(f, "size", 14))  # the heart is not in every face
    face = lambda c: heart if c == "♥" else f
    # hinted (aa=0) advances run wider than getlength says, and the caller crops to the ink
    width = int(1.3 * sum(face(c).getlength(c) for c, _ in parts)) + 8
    masks = [Image.new("L", (width, h), 0), Image.new("L", (width, h), 0)]
    x = 2
    for chunk, a in parts:
        d = ImageDraw.Draw(masks[a])
        if style.get("aa") == "0":
            d.fontmode = "1"
        d.text((x, asc), chunk, font=face(chunk), fill=255, anchor="ls")
        x += face(chunk).getlength(chunk)
    return masks


def pane(im, row):
    style = row["style"]
    if "turn" in style:
        # a column of letters: lay it out sideways and stand it up, reading downwards
        flat_style = {k: v for k, v in style.items() if k != "turn"}
        up = int(flat_style.pop("offy", 0))
        side = pane(Image.new("RGBA", (int(flat_style["tall"]), int(flat_style["width"])), (0, 0, 0, 0)),
                    {**row, "style": {**flat_style, "width": flat_style["tall"], "tall": flat_style["width"]}})
        im.alpha_composite(side.rotate(-90, expand=True).crop((0, up, im.width, up + im.height)))
        return im
    x, y, w, h = (int(v) for v in row["box"].split(","))
    width, off = int(style.get("width", im.width)), int(style.get("off", 0))
    tall, offy = int(style.get("tall", im.height)), int(style.get("offy", 0))
    f = gfx.font(style.get("font", "serif-b"), int(style.get("size", 14)))
    box = f.getbbox("AHbdfg", anchor="ls")
    asc, high = 1 - box[1], box[3] - box[1] + 2
    slant, ys = float(style.get("slant", 0)), float(style.get("ys", 1))
    lines = row["text"].split("|")
    step = round(high * ys) + int(style.get("spacing", 0))
    block = step * len(lines) - int(style.get("spacing", 0))
    top = y + {"t": 0, "m": (h - block) // 2, "b": h - block}[style.get("valign", "m")]
    if block > h + 2:
        raise ValueError(f"{row['text']!r} is {block} px high, box is {h}")
    ink = [Image.new("L", (width, tall), 0), Image.new("L", (width, tall), 0)]
    for n, text in enumerate(lines):
        masks = line_masks(text, f, asc, high, style)
        both = Image.new("L", masks[0].size, 0)
        for m in masks:
            both.paste(255, (0, 0), m)
        found = both.getbbox()
        if not found:
            continue
        x0, x1 = found[0], found[2]
        for i, m in enumerate(masks):
            m = m.crop((x0, 0, x1, high)).resize((x1 - x0, round(high * ys)), Image.LANCZOS)
            if slant:
                lean = int(slant * m.height + .999)
                m = m.transform((m.width + lean, m.height), Image.AFFINE, (1, slant, -lean, 0, 1, 0), Image.BICUBIC)
            if m.width > w:
                if w / m.width < MIN:
                    raise ValueError(f"{text!r} is {m.width} px, box is {w}")
                m = m.resize((w, m.height), Image.LANCZOS)
            if style.get("aa") == "0":
                m = m.point(lambda v: 255 if v >= 110 else 0)
            left = x + {"l": 0, "c": (w - m.width) // 2, "r": w - m.width}[style.get("align", "c")]
            ink[i].paste(255, (left, top + n * step), m)
    both = Image.composite(Image.new("L", ink[0].size, 255), ink[0], ink[1])
    if "arc" in style:
        # the ends hang `arc` px below the middle
        ink = [bend(i, int(style["arc"]), x, w) for i in ink]
        both = bend(both, int(style["arc"]), x, w)
    if "rot" in style:
        turn = float(style["rot"])
        ink = [i.rotate(turn, resample=Image.BICUBIC, center=(x + w / 2, y + h / 2)) for i in ink]
        both = both.rotate(turn, resample=Image.BICUBIC, center=(x + w / 2, y + h / 2))
    cut = (off, offy, off + im.width, offy + im.height)
    layers = []
    if "stroke" in style:
        n, c = style["stroke"].split(",")
        outline = gfx.grow(both, int(n))
    else:
        outline = both
    if "shadow" in style:
        dx, dy, c = style["shadow"].split(",")
        moved = Image.new("L", outline.size, 0)
        moved.paste(outline, (int(dx), int(dy)))
        layers.append((moved.crop(cut), flat(im, gfx.colour(c))))
    if "stroke" in style:
        layers.append((outline.crop(cut), flat(im, gfx.colour(style["stroke"].split(",")[1]))))
    face = flat(im, gfx.colour(style.get("fill", "#ffffff")))
    if "grad" in style:
        a, b = gfx.colour(style.get("fill", "#ffffff")), gfx.colour(style["grad"])
        d = ImageDraw.Draw(face)
        for j in range(im.height):
            t = min(1, max(0, (j + offy - top) / max(1, block - 1)))
            d.line((0, j, im.width, j), fill=tuple(round(p + (q - p) * t) for p, q in zip(a, b)))
    layers.append((ink[0].crop(cut), face))
    layers.append((ink[1].crop(cut), flat(im, gfx.colour(style.get("accent", "#00ffff")))))
    for mask, paint in layers:
        under = im.getchannel("A")
        solid = Image.composite(paint, im, mask)
        bare = Image.composite(paint, im, mask.point(lambda v: 255 if v >= 110 else 0))
        im.paste(Image.composite(solid, bare, under.point(lambda v: 255 if v >= 128 else 0)))
    return im


def bend(mask, depth, x, w):
    out = Image.new("L", mask.size, 0)
    for i in range(mask.width):
        t = (i - x - w / 2) / (w / 2)
        out.paste(mask.crop((i, 0, i + 1, mask.height)), (i, round(depth * t * t)))
    return out


def gate(im, row):
    """The school gate's plate of gfx_signs.plate, where the trailer has it (8 px higher); `x0=` its new left end."""
    x0 = int(row["style"]["x0"])
    wide = im.crop((202, 131, 249, 148)).resize((267 - x0, 17), Image.NEAREST)
    im.paste(wide, (x0, 131))
    d = ImageDraw.Draw(im)
    d.rectangle((x0 + 4, 133, 262, 143), fill=gfx.colour("#737373"))
    d.line((x0 + 4, 143, 262, 143), fill=gfx.colour("#949494"))
    ink = gfx.text_mask([row["text"]], "sans-cond-b", 11, {})
    ink = ink.crop(ink.getbbox())
    ink = ink.resize((min(ink.width, 260 - x0 - 4), ink.height), Image.LANCZOS)
    at = ((x0 + 4 + 262 - ink.width) // 2, 138 - ink.height // 2)
    edge = Image.new("L", (ink.width + 2, ink.height + 2), 0)
    edge.paste(ink, (1, 1))
    im.paste(Image.new("RGBA", edge.size, gfx.colour("#a4a4a4")), (at[0] - 1, at[1] - 1), gfx.grow(edge, 1))
    im.paste(Image.new("RGBA", ink.size, gfx.colour("#080808")), at, ink)
    return im


def flat(im, c):
    return Image.new("RGBA", im.size, c)


def logo(im, row):
    """A title plate cut into tiles: letter the whole picture (`whole=`) once, copy what changed into this tile.
    `er=` is repainted from around it first; the text goes in the row's box of the whole picture; off= offy=."""
    style = dict(row["style"])
    base = gfx.picture(style["whole"])
    work = base.copy()
    erase(work, {**row, "style": {"er": style["er"], "pred": "plate", "grow": "1"}})
    off, offy = int(style.pop("off", 0)), int(style.pop("offy", 0))
    pane(work, {**row, "style": style})
    new, old = work.load(), base.load()
    px = im.load()
    for j in range(im.height):
        for i in range(im.width):
            a, b = i + off, j + offy
            if a < work.width and b < work.height and new[a, b] != old[a, b] and px[i, j][3]:
                px[i, j] = new[a, b]
    return im


def banner(im, row):
    """A slanted title strip over two tiles: paint over its old lettering (`poly=x:y:..` in canvas coords, `under=`)
    and letter it as pane does."""
    style = row["style"]
    n = [int(v) for v in style["poly"].split(":")]
    off = int(style.get("off", 0))
    ImageDraw.Draw(im).polygon([(a - off, b) for a, b in zip(n[::2], n[1::2])], fill=gfx.colour(style["under"]))
    return pane(im, row)


PRED = {
    "crimson": lambda r, g, b: r > g + 40 or max(r, g, b) < 14,
    "pink": lambda r, g, b: r > 130 and 50 < g < 175 and r > g + 40 and b >= g - 5
    or 70 < r < 190 and g < 45 and 10 < b < 70 and r > 3 * g,
    "white": lambda r, g, b: max(r, g, b) > 30 and max(r, g, b) - min(r, g, b) < 30,
    "gold": lambda r, g, b: r > 185 and g > 125 and (b < 125 or g > 215 and b > 160),
    "blue": lambda r, g, b: b > 90 and b > r + 35 and b >= g - 10,
    "plate": lambda r, g, b: b > r + 10 or max(r, g, b) < 110,
    "teal": lambda r, g, b: g > r + 30 and g > 40,
    "green": lambda r, g, b: g > 25 and g > r + 15 and g > b + 15,
    "red": lambda r, g, b: r > 90 and g < 25 and b < 25 or r > 180 and g > 140 and b < 60,
    "pat": lambda r, g, b: b > 175 and b > r + 45 or min(r, g, b) > 205 or r > 185 and 45 < g < 105 and b < 70,
}


def erase(im, row):
    import cv2
    import numpy as np
    style = row["style"]
    pred = PRED[style["pred"]]
    px = im.load()
    mask = np.zeros((im.height, im.width), "uint8")
    for spec in style["er"].split(";"):
        x, y, w, h = (int(v) for v in spec.split(","))
        for j in range(y, min(y + h, im.height)):
            for i in range(x, min(x + w, im.width)):
                if pred(*px[i, j][:3]):
                    mask[j, i] = 255
    if n := int(style.get("grow", 1)):
        mask = cv2.dilate(mask, np.ones((2 * n + 1, 2 * n + 1), "uint8"))
    if style.get("to") == "none":
        im.paste((0, 0, 0, 0), (0, 0), Image.fromarray(mask))
        return im
    done = cv2.inpaint(np.array(im.convert("RGB")), mask, 2, cv2.INPAINT_TELEA)
    im.paste(Image.fromarray(done).convert("RGBA"), (0, 0), Image.fromarray(mask))
    return im
