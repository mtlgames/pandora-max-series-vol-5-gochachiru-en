"""Custom drawing for gfx/launch.tsv: launcher menu, bonus scenario covers.

plank    button face: the columns of `src=x,w` (bare face) tiled over the clear box, then the label.
catch    half of the Catch! cover subtitle; the two halves are one line (`off=` this half's x on the joined logo).
ruby     the katakana inside the Dragon Knights logo's sword: the box becomes sword again.
rubbish  Rubbish Blazon logo: the katakana becomes wood, the English title (and subtitle) drawn over it.
         at=x0,y0,x1,y1 (title box on this image, may run outside it: the other half) sub=.. likewise.
credit   the artist's signature: blue ink and its glow inpainted, then romanised.
cover    title over art: the box's ink (mask=red|pink) inpainted, then the lines; `heart=1` appends a heart.
"""
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx

pix = __import__("gfx_system").pix


def plank(im, row):
    x, y, w, h = gfx.rect(row["box"], im)
    sx, sw = map(int, row["style"]["src"].split(","))
    strip = im.crop((sx, y, sx + sw, y + h))
    flip = strip.transpose(Image.FLIP_LEFT_RIGHT)
    for n, at in enumerate(range(x, x + w, sw)):
        part = flip if n % 2 else strip
        im.paste(part.crop((0, 0, min(sw, x + w - at), h)), (at, y))
    if over := gfx.label(im, row):
        raise ValueError(f"{row['text']!r} is {over} px too big for its box")
    return im


def inpaint(im, mask, radius=4):
    done = cv2.inpaint(np.array(im.convert("RGB")), mask.astype("uint8") * 255, radius, cv2.INPAINT_TELEA)
    im.paste(Image.fromarray(done).convert("RGBA"), (0, 0), Image.fromarray(mask.astype("uint8") * 255))


def ink(text, name, size, width):
    """The line as a tight L mask, squeezed to `width` if wider."""
    f = gfx.font(name, size)
    box = f.getbbox(text)
    out = Image.new("L", (box[2] - box[0] + 2, box[3] - box[1] + 2), 0)
    ImageDraw.Draw(out).text((1 - box[0], 1 - box[1]), text, font=f, fill=255)
    if out.width > width:
        out = out.resize((width, out.height), Image.LANCZOS)
    return out


def stamp(im, mask, at, layers):
    """Draw `mask` at `at`: layers = [(grow, colour)], outermost first; parts off the image are dropped."""
    pad = max(n for n, _ in layers)
    big = Image.new("L", (mask.width + 2 * pad, mask.height + 2 * pad), 0)
    big.paste(mask, (pad, pad))
    for n, c in layers:
        m = gfx.grow(big, n) if n else big
        m = m.point(lambda v: 255 if v >= 110 else 0)
        src = c if isinstance(c, Image.Image) else Image.new("RGBA", big.size, gfx.colour(c))
        if isinstance(c, Image.Image):
            src = c.resize(big.size)
        im.paste(src, (at[0] - pad, at[1] - pad), m)


def hollow(im, row):
    """The original's see-through letters: only their 3 px rim is painted."""
    m = ink(row["text"], row["style"]["font"], int(row["style"]["size"]), im.width - 6)
    big = Image.new("L", (m.width + 6, m.height + 6), 0)
    big.paste(m.point(lambda v: 255 if v >= 128 else 0), (3, 3))
    rim = Image.fromarray(np.array(gfx.grow(big, 3)) & ~np.array(big))
    at = ((im.width - big.width) // 2, (im.height - big.height) // 2)
    im.paste(Image.new("RGBA", big.size, gfx.colour(row["style"]["fill"])), at, rim)
    return im


def catch(im, row):
    off = int(row["style"]["off"])
    a = np.array(im)
    a[65:] = 0
    im = Image.fromarray(a, "RGBA")
    m = ink(row["text"], "round", 15, 150)
    stamp(im, m, (128 - m.width // 2 - off, 70), [(2, "#084a73"), (0, "#62c5ff")])
    return im


def ruby(im, row):
    x, y, w, h = gfx.rect(row["box"], im)
    dark = gfx.colour(row["style"]["fill"])
    for j in range(y, y + h):
        for i in range(x, x + w):
            r, g, b, a = im.getpixel((i, j))
            if a and max(r, g, b) > 24:
                im.putpixel((i, j), dark)
    return im


def rubbish(im, row):
    style = row["style"]
    a = np.array(im).astype(int)
    r, g, b, al = (a[..., n] for n in range(4))
    wood = (al > 0) & (r >= 150) & (r - b >= 60) & (r - g >= 25) & (r - g < 90)
    boxes = [tuple(int(v) for v in style[k].split(",")) for k in ("at", "sub") if k in style]
    mask = np.zeros(wood.shape, bool)
    for x0, y0, x1, y1 in boxes:
        x0, x1, y0, y1 = max(0, x0), min(im.width, x1), max(0, y0), min(im.height, y1)
        if x0 < x1:
            mask[y0:y1, x0:x1] = True
    mask &= al > 0
    # everything in the title boxes goes, wood included: no halo can stay
    rnd = random.Random(5)
    out = a.copy()
    for j in sorted({j for j, _ in zip(*np.nonzero(mask))}):
        pool = []
        for d in (0, -1, 1, -2, 2, -4, 4, -6, 6, -9, 9, -12, 12):
            if 0 <= j + d < im.height:
                pool += [a[j + d, i] for i in range(im.width) if wood[j + d, i] and not mask[j + d, i]]
            if len(pool) >= 8:
                break
        i = 0
        cols = [i for i in range(im.width) if mask[j, i]]
        while cols and pool:
            start, run = rnd.randrange(len(pool)), rnd.randint(2, 6)
            for k in range(run):
                if not cols:
                    break
                out[j, cols.pop(0)] = pool[min(start + k, len(pool) - 1)]
    im = Image.fromarray(out.astype("uint8"), "RGBA")

    x0, y0, x1, y1 = boxes[0]
    high = y1 - y0 - 3
    m = ink("RUBBISH BLAZON", "impact", 40, 10000)
    m = m.resize((x1 - x0 - 4 - high // 4, high), Image.LANCZOS)
    slant = 0.25
    m = m.transform((m.width + int(high * slant) + 1, high), Image.AFFINE, (1, slant, -high * slant, 0, 1, 0),
                    resample=Image.BICUBIC)
    grad = Image.new("RGBA", (1, high))
    for j in range(high):
        grad.putpixel((0, j), gfx.colour("#f6ffee" if j < high * 0.45 else "#a4deff"))
    ring = 2 if high >= 16 else 1
    layers = [(ring + 1, "#415a6a"), (ring, "#202029"), (0, grad.resize((8, high), Image.NEAREST))]
    stamp(im, m, (x0 + 2, y0 + 2), layers)
    if "sub" in style:
        sx0, sy0, sx1, sy1 = boxes[1]
        f = gfx.font("sans-b", 10)
        box = f.getbbox("~Spiral's Day~")
        s = Image.new("L", (box[2] - box[0] + 2, box[3] - box[1] + 2), 0)
        d = ImageDraw.Draw(s)
        d.fontmode = "1"
        d.text((1 - box[0], 1 - box[1]), "~Spiral's Day~", font=f, fill=255)
        stamp(im, s, ((sx0 + sx1 - s.width) // 2, (sy0 + sy1 - s.height) // 2), [(0, "#202029")])
    return im


def credit(im, row):
    x, y, w, h = gfx.rect(row["box"], im)
    a = np.array(im).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    blue = (b - r > 30) & (b - g > 20)
    area = np.zeros(blue.shape, bool)
    area[y - 2:y + h + 2, x - 2:x + w + 2] = True
    mask = cv2.dilate((blue & area).astype("uint8"), np.ones((5, 5), "uint8")).astype(bool)
    inpaint(im, mask, 5)
    m = ink(row["text"], "sans-cond-b", 10, w - 2)
    stamp(im, m, (x + (w - m.width) // 2, y + (h - m.height) // 2), [(2, "#e6eeff"), (0, "#415ad5")])
    return im


def cover(im, row):
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    a = np.array(im).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    area = np.zeros(r.shape, bool)
    if style["mask"] == "red":
        # the brush title: red letters and the black drop around them
        area[y:y + h, x:x + w] = True
        red = ((r - g > 45) & (r - b > 25) & area).astype("uint8")
        mask = cv2.dilate(red, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(bool)
    else:
        area[y:y + h, x:x + w] = True
        mask = area
    inpaint(im, mask, 6)
    lines = row["text"].split("|")
    size = int(style["size"])
    strokes = [(int(n), c) for k in ("stroke", "stroke2") if k in style for n, c in [style[k].split(",")]]
    layers, total = [], 0
    for n, c in strokes:
        total += n
        layers.insert(0, (total, c))
    layers.append((0, style["fill"]))
    marks = [ink(s, style.get("font", "round"), size, w - 2 * total - (16 if "heart" in style else 0)) for s in lines]
    pitch = int(style.get("line", size + 4))
    top = y + (h - (pitch * (len(lines) - 1) + marks[-1].height)) // 2
    if "shadow" in style:
        for n, m in enumerate(marks):
            stamp(im, m, (x + (w - m.width) // 2 + 3, top + n * pitch + 3), [(total, style["shadow"])])
    for n, m in enumerate(marks):
        if "heart" in style:
            joined = Image.new("L", (m.width + 15, max(m.height, 12)), 0)
            joined.paste(m, (0, 0))
            big = Image.new("L", (44, 40), 0)
            d = ImageDraw.Draw(big)
            d.ellipse((0, 0, 23, 23), fill=255)
            d.ellipse((20, 0, 43, 23), fill=255)
            d.polygon([(1, 16), (42, 16), (22, 39)], fill=255)
            joined.paste(big.resize((11, 10), Image.LANCZOS), (m.width + 4, 1))
            m = joined
        stamp(im, m, (x + (w - m.width) // 2, top + n * pitch), layers)
    return im
