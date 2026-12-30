"""Custom drawing for gfx/corner.tsv: the sound test track list and the reader corner's banners.

track   a skeleton label in the narrow 10 px lettering (gfx_system's, plus the marks and digits a title needs),
        ringed 1 px, centred in its row; "|" makes two rows of the 7 px letters.
banner  repaints the plate (every opaque pixel that is not `plate`), then draws the ringed skeleton. `faces` lists
        face:gap choices, the first that fits wins.
"""
from PIL import Image

import gfx
from gfx_system import NARROW, skeleton

EXTRA = {
    "0": "010 101 101 101 101 101 010", "1": "010 110 010 010 010 010 111", "2": "110 001 001 010 100 100 111",
    "3": "110 001 001 010 001 001 110", "4": "101 101 101 111 001 001 001", "8": "010 101 101 010 101 101 010",
    ",": "0 0 0 0 0 0 1 1", "!": "1 1 1 1 1 0 1", "?": "110 001 001 010 010 000 010",
    "¥": "101 101 010 111 010 111 010",
    # redrawn: the shared v, V, G and hyphen read as u, U, C and a dot at this size
    "v": "000 000 101 101 101 010 010", "V": "101 101 101 101 101 010 010", "G": "011 100 100 100 111 101 011",
    "-": "000 000 000 000 111 000 000",
}
LETTERS = NARROW | EXTRA


def narrow(text, tall, gap):
    out = Image.new("L", (7 * len(text) + 4, 20), 0)
    x = 0
    for c in text:
        if c == " ":
            x += 2 + gap
            continue
        rows = LETTERS[c].split()
        if tall:
            rows = [r for n, r in enumerate(rows) for r in [r] * (2 if n in (1, 3, 5) else 1)]
        for j, row in enumerate(rows):
            for i, bit in enumerate(row):
                if bit == "1":
                    out.putpixel((x + i, j), 255)
        x += len(LETTERS[c].split()[0]) + gap
    return out.crop(out.getbbox())


def rings(style):
    return [(int(n), gfx.colour(c)) for k in ("stroke", "stroke2") if k in style for n, c in [style[k].split(",")]]


def put(im, masks, box, style, text):
    """The skeleton masks, one a line, centred in `box`, rings first."""
    x, y, w, h = box
    strokes = rings(style)
    pad = sum(n for n, _ in strokes)
    wide = max(m.width for m in masks)
    pitch = masks[0].height + 2 * pad + int(style.get("spacing", 0))
    mask = Image.new("L", (wide + 2 * pad, pitch * (len(masks) - 1) + masks[-1].height + 2 * pad), 0)
    for n, m in enumerate(masks):
        mask.paste(m, (pad + (wide - m.width) // 2, pad + n * pitch))
    if mask.width > w or mask.height > h:
        raise ValueError(f"{text!r} is {mask.width}x{mask.height}, box {w}x{h}")
    at = (x + (w - mask.width) // 2, y + (h - mask.height) // 2)
    layers, total = [], 0
    for n, c in strokes:
        total += n
        layers.insert(0, (gfx.grow(mask, total), c))
    for m, c in [*layers, (mask, gfx.colour(style["fill"]))]:
        im.paste(Image.new("RGBA", mask.size, c), at, m)
    return im


def track(im, row):
    lines = row["text"].split("|")
    gap = int(row["style"].get("gap", 1))
    masks = [narrow(s, len(lines) == 1, gap) for s in lines]
    return put(im, masks, gfx.rect(row["box"], im), row["style"], row["text"])


def banner(im, row):
    style = row["style"]
    plate = gfx.colour(style["plate"])
    px = im.load()
    for j in range(im.height):
        for i in range(im.width):
            if px[i, j][3]:
                px[i, j] = plate
    x, y, w, h = gfx.rect(row["box"], im)
    pad = sum(n for n, _ in rings(style))
    for choice in style["faces"].split(","):
        face, gap = choice.split(":")
        mask = narrow(row["text"], True, int(gap)) if face == "tall" else skeleton(row["text"], face, int(gap))
        if mask.width + 2 * pad <= w and mask.height + 2 * pad <= h:
            break
    return put(im, [mask], (x, y, w, h), style, row["text"])
