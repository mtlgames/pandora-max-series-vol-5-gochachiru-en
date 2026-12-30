"""Custom drawing for gfx/endcards.tsv.

Lettering with rings (The End, the sound effects, game over) takes each colour from the Japanese:
the colour it had at that depth from the edge, on that row. So rings, stripes and palette swaps
survive without naming any colour.

Keys: set=NAME (one picture cut over several sprites, see SETS), at=x,y,w,h (box on the whole
picture), ring=N (outline thickness), size=N (largest font size tried), rotate, xscale."""
import random

import cv2
import numpy as np
from PIL import Image

import gfx
from gfx_system import pix  # noqa: F401  (named by a row as custom=pix)

SETS = {
    "over": [("33041_01", 0, 0), ("33041_00", 224, 0)],
    "go": [("76191_33", 0, 0), ("76191_32", 128, 0), ("76191_31", 128, 16)],
    "end05": [("54593_05", 0, 0), ("54593_06", 248, 0)],
    "end17": [("78028_17", 0, 0), ("78028_23", 112, 0), ("78028_24", 224, 0), ("78028_25", 224, 32)],
    "job": [("78028_15", 0, 0), ("78028_16", 248, 0)],
}


def _canvas(im, row):
    """(whole picture, where this sprite sits in it)."""
    style, img = row["style"], row["img"]
    if "set" not in style:
        return im.copy(), (0, 0)
    parts = [(gfx.picture(n, style.get("pal")), n, x, y) for n, x, y in SETS[style["set"]]]
    size = (max(x + p.width for p, _, x, _ in parts), max(y + p.height for p, _, _, y in parts))
    whole, at = Image.new("RGBA", size), None
    for part, n, x, y in parts:
        whole.paste(im if n == img else part, (x, y))
        if n == img:
            at = (x, y)
    return whole, at


def _cut(whole, im, at):
    return whole.crop((at[0], at[1], at[0] + im.width, at[1] + im.height))


def _box(row, whole):
    if "at" in row["style"]:
        return tuple(int(v) for v in row["style"]["at"].split(","))
    return (0, 0, whole.width, whole.height)


def _glyphs(row, box, pad=0, name="round", text=None):
    """The lettering as a hard mask, as large as fits the box with pad around it."""
    style = row["style"]
    x, y, w, h = box
    name = style.get("font", name)
    lines = (text or row["text"]).split("|")
    for size in range(int(style.get("size", 80)), 6, -1):
        mask = gfx.text_mask(lines, name, size, style)
        mask = mask.crop(mask.getbbox())
        if "rotate" in style:
            mask = mask.rotate(float(style["rotate"]), expand=True, resample=Image.BICUBIC)
            mask = mask.crop(mask.getbbox())
        if mask.width + 2 * pad <= w and mask.height + 2 * pad <= h:
            break
    else:
        raise ValueError(f"{row['text']!r} does not fit {box}")
    hard = Image.new("L", (w, h), 0)
    hard.paste(mask, ((w - mask.width) // 2, (h - mask.height) // 2))
    full = Image.new("L", (x + w, y + h), 0)
    full.paste(hard.point(lambda v: 255 if v >= 120 else 0), (x, y))
    return full


def _depth(mask):
    padded = np.pad(mask.astype("uint8"), 1)
    return np.rint(cv2.distanceTransform(padded, cv2.DIST_L2, 3)).astype(int)[1:-1, 1:-1]


def _table(pixels, ink):
    """colour(depth, row): the commonest colour the Japanese had there; rows are taken as fractions."""
    depth = _depth(ink)
    rows = np.where(ink.any(axis=1))[0]
    top, bottom = rows.min(), rows.max()
    cache = {}

    def colour(d, f):
        d = min(d, int(depth.max()))
        y = int(round(top + (0.5 if f is None else f) * (bottom - top)))
        if (d, y) not in cache:
            # f None: one colour for each depth, from every row
            for reach in range(bottom - top if f is None else 0, bottom - top + 1):
                lo, hi = max(0, y - reach), y + reach + 1
                found = pixels[lo:hi][ink[lo:hi] & (depth[lo:hi] == d)]
                if len(found):
                    values, counts = np.unique(found, axis=0, return_counts=True)
                    cache[d, y] = values[counts.argmax()]
                    break
            else:
                cache[d, y] = colour(d - 1, f)
        return cache[d, y]

    return colour


def _letter(out, row, box, colour):
    """Glyphs with ring pixels of outline round each: depth counts from the outline's outer edge,
    so the outline stays round each letter even where two letters' outlines meet."""
    ring = int(row["style"]["ring"])
    mask = np.array(_glyphs(row, box, ring)) >= 128
    glyphs = np.zeros(out.shape[:2], bool)
    height, width = (min(a, b) for a, b in zip(glyphs.shape, mask.shape))
    glyphs[:height, :width] = mask[:height, :width]
    away = np.rint(cv2.distanceTransform((~glyphs).astype("uint8"), cv2.DIST_L2, 5)).astype(int)
    depth = np.where(glyphs, ring + _depth(glyphs), ring + 1 - away)
    shape = depth > 0
    rows = np.where(shape.any(axis=1))[0]
    top, bottom = rows.min(), rows.max()
    for y, x in zip(*np.where(shape)):
        f = (y - top) / max(1, bottom - top) if row["style"].get("stripes") != "0" else None
        out[y, x] = colour(int(depth[y, x]), f)


def rings(im, row):
    """Lettering on nothing: the whole Japanese goes, the English wears its colours.
    keep=y drops only the rows above y, leaving the art below."""
    whole, at = _canvas(im, row)
    pixels = np.array(whole)
    ink = pixels[..., 3] > 0
    if "keep" in row["style"]:
        ink[int(row["style"]["keep"]):] = False
    colour = _table(pixels, ink)
    out = pixels.copy()
    out[ink] = 0
    _letter(out, row, _box(row, whole), colour)
    return _cut(Image.fromarray(out), im, at)


def over(im, row):
    """The game over screen: pink letters on the wallpaper. The wallpaper under the Japanese is
    copied, letter by letter, from where the pattern around it repeats best; the heart moves to the O."""
    whole, at = _canvas(im, row)
    pixels = np.array(whole)
    rgb = pixels[..., :3].astype(int)
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    ink = (red > 165) & (green < 175) & (red - green > 40)
    ink[:80], ink[145:] = False, False
    hole = cv2.dilate(ink.astype("uint8"), np.ones((5, 5), "uint8")).astype(bool)
    out = pixels.copy()
    count, labels = cv2.connectedComponents(cv2.dilate(hole.astype("uint8"), np.ones((5, 5), "uint8")))
    height, width = hole.shape
    for n in range(1, count):
        part = labels == n
        ys, xs = np.where(part & ~hole)
        hy, hx = np.where(part & hole)
        best = None
        for dy in range(-150, 151):
            if min(ys.min(), hy.min()) + dy < 0 or max(ys.max(), hy.max()) + dy >= height:
                continue
            for dx in range(-200, 201):
                if min(xs.min(), hx.min()) + dx < 0 or max(xs.max(), hx.max()) + dx >= width:
                    continue
                if hole[hy + dy, hx + dx].any():
                    continue
                miss = np.abs(rgb[ys + dy, xs + dx] - rgb[ys, xs]).sum(axis=1).mean()
                if best is None or miss < best[0]:
                    best = (miss, dy, dx)
        _, dy, dx = best
        out[hy, hx] = pixels[hy + dy, hx + dx]
    heart = np.zeros_like(ink)
    heart[90:108, 185:205] = True
    heart &= ink & (((green > 60) & (blue > 180)) | ((blue > 130) & (red > 200) & (green < 60)))
    heart = cv2.morphologyEx(heart.astype("uint8"), cv2.MORPH_CLOSE, np.ones((3, 3), "uint8")).astype(bool) & ink
    letters = ink & ~heart
    _letter(out, row, _box(row, whole), _table(pixels, letters))
    hy, hx = np.where(heart)
    ox, oy = (int(v) for v in row["style"]["heart"].split(","))
    out[hy - hy.min() + oy, hx - hx.min() + ox] = pixels[hy, hx]
    return _cut(Image.fromarray(out), im, at)


def black(im, row):
    """White title on black, over two sprites."""
    whole, at = _canvas(im, row)
    whole.paste((0, 0, 0, 255), (0, 0, *whole.size))
    glyphs = _glyphs(row, _box(row, whole), name="sans-b")
    white = Image.new("RGBA", glyphs.size, (255, 255, 255, 255))
    whole.paste(white, (0, 0), glyphs)
    return _cut(whole, im, at)


def plain(im, row):
    """White letters in a blue glow: the white Japanese becomes glow, then the English is set on it.
    areas=x,y,w,h;.. and texts in the row split by / in the same order."""
    pixels = np.array(im)
    rgb = pixels[..., :3].astype(int)
    bright = (rgb[..., 2] > 130) & (rgb[..., 2] >= rgb[..., 0]) & (pixels[..., 3] > 0)
    flat = (0x18, 0x31, 0xac, 255)
    areas = [tuple(int(v) for v in a.split(",")) for a in row["style"]["areas"].split(";")]
    for x, y, w, h in areas:
        pixels[y:y + h, x:x + w][bright[y:y + h, x:x + w]] = flat
    out = Image.fromarray(pixels)
    for box, text in zip(areas, row["text"].split("/")):
        glyphs = _glyphs(row, box, name="serif-b", text=text)
        out.paste(Image.new("RGBA", glyphs.size, (255, 255, 255, 255)), (0, 0), glyphs)
    return out


def job(im, row):
    """Butch's Big Job Plan title: the board is rebuilt from its own grain, then lettered again.
    Text is top/bottom: striped blue on white, then red brush letters on the wood."""
    t = gfx.tim(row["img"])
    index = np.array(t.pixels()).reshape(im.height, im.width)
    pal = [gfx.rgba(c) for c in gfx.palette(row["img"])]
    pixels = np.array(im)
    ys, xs = np.mgrid[0:im.height, 0:im.width]
    # the marker lies over the board and shares the red: distance to its axis keeps it
    ax, ay, bx, by = 196, 66, 231, 29
    along = np.clip(((xs - ax) * (bx - ax) + (ys - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
    pen = np.hypot(xs - ax - along * (bx - ax), ys - ay - along * (by - ay)) <= 8.5
    board = np.isin(index, (1, 3, 7, 9, 10, 12, 13))
    region = np.zeros_like(board)
    region[2:92, 5:232] = True
    old = region & ~board & ~pen & (pixels[..., 3] > 0)
    old = cv2.dilate(old.astype("uint8"), np.ones((3, 3), "uint8")).astype(bool) & ~pen & (pixels[..., 3] > 0)
    out = pixels.copy()
    out[old & (ys < 30)] = 0
    out[old & ((xs < 17) | (xs > 209))] = 0
    frame = {30: 1, 31: 3, 32: 3, 33: 3, 34: 3, 35: 3, 36: 7}
    for y, n in frame.items():
        # the whole row: blends of the top letters count as board colours and would stay as dashes
        out[y, 19:210][~pen[y, 19:210]] = pal[n]
    rng = random.Random(5)
    for y in range(37, 92):
        clean = [x for x in range(26, 202) if not old[y, x] and not pen[y, x] and board[y, x]]
        x = 17
        while x < 210:
            if not old[y, x]:
                x += 1
                continue
            if 25 <= x <= 202 and y <= 83 and clean:
                start, length = rng.randrange(len(clean)), rng.randint(5, 14)
                for source in clean[start:start + length]:
                    if x >= 203 or not old[y, x]:
                        break
                    out[y, x] = pixels[y, source]
                    x += 1
            else:
                out[y, x] = pal[3 if y < 89 else 1]
                x += 1
    top, bottom = row["text"].split("/")
    canvas = Image.fromarray(out)
    # bottom: red brush
    red = gfx.grow(_glyphs(row, (30, 40, 164, 46), 1, name="comic", text=bottom), 1)
    canvas.paste(Image.new("RGBA", red.size, pal[2]), (0, 0), red)
    # top: blue with purple slants, white edge, shade below and to the right
    row = dict(row, style={k: v for k, v in row["style"].items() if k != "size"} | {"size": "27"})
    ink = _glyphs(row, (10, 6, 208, 31), 3, name="round", text=top)
    edge = gfx.grow(ink, 2)
    canvas.paste(Image.new("RGBA", edge.size, pal[5]), (2, 2), edge)
    canvas.paste(Image.new("RGBA", edge.size, pal[15]), (0, 0), edge)
    fill = np.zeros((edge.height, edge.width, 4), "uint8")
    gy, gx = np.mgrid[0:edge.height, 0:edge.width]
    fill[...] = pal[8]
    fill[(gx + gy) % 9 < 4] = pal[4]
    canvas.paste(Image.fromarray(fill), (0, 0), ink)
    # the marker stays on top
    final = np.array(canvas)
    final[pen & (pixels[..., 3] > 0) & ~board] = pixels[pen & (pixels[..., 3] > 0) & ~board]
    return Image.fromarray(final)
