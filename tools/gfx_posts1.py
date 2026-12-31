"""Custom drawing for gfx/posts1.tsv: the handwriting on the reader postcards.

wipe  inpaint only the pen strokes inside the box: `lum=`N (darker than), `chroma=`N (greyer than), or
      `key=`red|warm|blue for a coloured pen. Art of another colour in the box stays.
txt   lettering in `fill`, optional `halo=`#rrggbb. Without `font=` the 3 px narrow pixel alphabet (`line=` pitch);
      `off=`112 shifts a box given in whole-card coordinates onto the right half of a two-part card.
"""
import cv2
import numpy as np
from PIL import Image

import gfx
from gfx_system import NARROW

FACE = dict(NARROW)
for c, rows in {
    "!": "1 1 1 1 1 0 1", "?": "110 001 001 010 010 000 010", ",": "00 00 00 00 00 01 10", ":": "0 0 1 0 0 1 0",
    "(": "01 10 10 10 10 10 01", ")": "10 01 01 01 01 01 10", "♥": "00000 00000 01010 11111 11111 01110 00100",
    "♪": "0110 0101 0100 0100 0100 1100 1100", "0": "010 101 101 101 101 101 010", "1": "010 110 010 010 010 010 111",
    "2": "110 001 001 010 100 100 111", "3": "110 001 001 010 001 001 110", "7": "111 001 001 010 010 010 010",
    "8": "010 101 101 010 101 101 010", "9": "010 101 101 011 001 001 110",
}.items():
    FACE.setdefault(c, rows)


def wipe(im, row):
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    a = np.array(im)
    part = a[y:y + h, x:x + w, :3].astype(int)
    r, g, b = part[..., 0], part[..., 1], part[..., 2]
    key = style.get("key")
    if key == "red":
        ink = (r - g > 45) & (g < int(style.get("g", 190)))
    elif key == "g":  # red and black strokes on pink paper
        ink = g < int(style["g"])
    elif key == "warm":
        ink = (r - b > 60) & (g < 215)
    elif key == "blue":
        ink = (b - r > 40) & (r < 180)
    else:
        lum = (3 * r + 6 * g + b) // 10
        ink = (lum < int(style.get("lum", 170))) & (part.max(2) - part.min(2) < int(style.get("chroma", 256)))
    mask = np.zeros(a.shape[:2], "uint8")
    mask[y:y + h, x:x + w] = ink * 255
    mask = cv2.dilate(mask, np.ones((3, 3), "uint8"))
    if "chroma" in style:  # the widened mask must not eat a coloured stroke beside the ink
        mask[(a[..., :3].max(2).astype(int) - a[..., :3].min(2)) > int(style["chroma"])] = 0
    a[..., :3] = cv2.inpaint(np.ascontiguousarray(a[..., :3]), mask, 3, cv2.INPAINT_TELEA)
    return Image.fromarray(a)


def narrow(lines, pitch, align):
    """The lines as an L mask on a fixed baseline (descenders do not shift a line)."""
    def width(s):
        return sum(2 if c == " " else len(FACE[c].split()[0]) for c in s) + len(s) - 1

    wide = max(map(width, lines))
    out = Image.new("L", (wide, pitch * (len(lines) - 1) + 9), 0)
    for n, s in enumerate(lines):
        x = {"l": 0, "c": (wide - width(s)) // 2, "r": wide - width(s)}[align]
        for c in s:
            rows = ["00"] if c == " " else FACE[c].split()
            for j, bits in enumerate(rows):
                for i, bit in enumerate(bits):
                    if bit == "1":
                        out.putpixel((x + i, n * pitch + j), 255)
            x += len(rows[0]) + 1
    return out.crop((0, 0, wide, out.getbbox()[3]))


def txt(im, row):
    style = row["style"]
    x, y, w, h = (int(v) for v in row["box"].split(","))
    x -= int(style.get("off", 0))
    lines, align = row["text"].split("|"), style.get("align", "c")
    if "font" in style:
        mask = gfx.text_mask(lines, style["font"], int(style["size"]), style)
        mask = mask.crop(mask.getbbox())
    else:
        mask = narrow(lines, int(style.get("line", 8)), align)
    if mask.width > w or mask.height > h:
        raise ValueError(f"{row['text']!r} is {mask.width}x{mask.height}, box {w}x{h}")
    left = x + {"l": 0, "c": (w - mask.width) // 2, "r": w - mask.width}[align]
    big = Image.new("L", (mask.width + 2, mask.height + 2), 0)
    big.paste(mask, (1, 1))
    at = (left - 1, y + (h - mask.height) // 2 - 1)
    for m, c in ([(gfx.grow(big, 1), style["halo"])] if "halo" in style else []) + [(big, style["fill"])]:
        # the originals have no soft edges to blend with: ink is whole or absent
        im.paste(Image.new("RGBA", big.size, gfx.colour(c)), at, m.point(lambda v: 255 if v >= 110 else 0))
    return im
