"""Custom drawing for gfx/bubbles.tsv: stage cards and HUD of the bubble games.

neon    Awachiru stage card: every glowing pixel of the two Japanese lines is inpainted, then pink letters in the
        same blue glow. text = stage|question.
act     Shisha stage card subtitle, white in a blue glow, one 320 px line over two images (`off=`).
ink     dark ink on parchment: inpainted, then the label (none: erase only).
tab     the HUD tabs' 5 px capitals.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import gfx


def inpaint(im, mask, radius):
    done = cv2.inpaint(np.array(im.convert("RGB")), mask.astype("uint8") * 255, radius, cv2.INPAINT_TELEA)
    im.paste(Image.fromarray(done).convert("RGBA"), (0, 0), Image.fromarray(mask.astype("uint8") * 255))


def letters(text, name, size, tracking=0):
    f = gfx.font(name, size)
    box = f.getbbox("Agy?")
    width = int(sum(f.getlength(c) + tracking for c in text) - tracking) + 2
    out = Image.new("L", (width, box[3] - box[1] + 2), 0)
    d, x = ImageDraw.Draw(out), 1
    for c in text:
        d.text((x, 1 - box[1]), c, font=f, fill=255)
        x += f.getlength(c) + tracking
    return out.crop((0, 0, width, out.height))


def glow(im, mask, centre, colour, grow, blur, strength):
    """`mask` centred on `centre`, over a soft halo; returns the drawn box."""
    pad = 10
    big = Image.new("L", (mask.width + 2 * pad, mask.height + 2 * pad), 0)
    big.paste(mask, (pad, pad))
    halo = gfx.grow(big, grow).filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * strength)))
    at = (int(centre[0]) - big.width // 2, int(centre[1]) - big.height // 2)
    under = im.crop((at[0], at[1], at[0] + big.width, at[1] + big.height))
    under = Image.composite(Image.new("RGBA", big.size, gfx.colour(colour[1])), under, halo)
    under = Image.composite(Image.new("RGBA", big.size, gfx.colour(colour[0])), under, big)
    im.paste(under, at)


def undim(im, plain):
    """The card under its lettering: the disc's own undimmed background `plain`, darkened as the rest of the card is
    (per background colour the median card colour, else the channel's straight-line fit)."""
    card = np.array(im.convert("RGB")).astype(float)
    back = np.array(gfx.picture(plain).convert("RGB")).astype(float)
    box = np.zeros(card.shape[:2], bool)
    box[58:142, 50:272] = True
    fit = np.dstack([np.polyval(np.polyfit(back[..., n][~box], card[..., n][~box], 1), back[..., n])
                     for n in range(3)]).clip(0, 255)
    key = (back[..., 0] * 65536 + back[..., 1] * 256 + back[..., 2]).astype(int)
    for k in np.unique(key[box]):
        outside = (key == k) & ~box
        if outside.sum() >= 4:
            fit[(key == k) & box] = np.median(card[outside], axis=0)
    mask = Image.fromarray(box.astype("uint8") * 255)
    im.paste(Image.fromarray(fit.astype("uint8")).convert("RGBA"), (0, 0), mask)


def neon(im, row):
    undim(im, row["style"]["plain"])
    stage, question = row["text"].split("|")
    glow(im, letters(stage, "round", 14, 2), (160, 81), ("#f6a4c5", "#0094cd"), 3, 2.2, 1.3)
    m = letters(question, "round", 19, 1)
    if m.width > 290:
        raise ValueError(f"{question!r} is {m.width} px wide")
    glow(im, m, (160, 113), ("#f6a4c5", "#0094cd"), 4, 2.6, 1.3)
    return im


def act(im, row):
    off = int(row["style"]["off"])
    flat = im.getpixel((2, 150))
    im.paste(Image.new("RGBA", (im.width, 60), flat), (0, 160))
    m = letters(row["text"], "serif-b", 14)
    if m.width > 308:
        raise ValueError(f"{row['text']!r} is {m.width} px wide")
    glow(im, m, (160 - off, 188), ("#ffffff", "#394a9c"), 3, 2.0, 1.2)
    return im


def ink(im, row):
    x, y, w, h = gfx.rect(row["box"], im)
    if "from" in row["style"]:  # the paper's shading runs sideways: repeat a clean column over the box
        clean = int(row["style"]["from"])
        for n in range(w):
            im.paste(im.crop((clean - n % 4, y, clean - n % 4 + 1, y + h)), (x + n, y))
        return im
    a = np.array(im).astype(int)
    r, b = a[..., 0], a[..., 2]
    area = np.zeros(r.shape, bool)
    area[y:y + h, x:x + w] = True
    mask = area & ((r < 178) | (r - b > 40))
    inpaint(im, mask, 3)
    if row["text"] and (over := gfx.label(im, row)):
        raise ValueError(f"{row['text']!r} is {over} px too big for its box")
    return im


FIVE = {
    "S": "011 100 010 001 110", "C": "011 100 100 100 011", "O": "010 101 101 101 010",
    "R": "110 101 110 101 101", "E": "111 100 110 100 111", "H": "101 101 111 101 101",
    "I": "1 1 1 1 1", "G": "011 100 101 101 011",
}


def tab(im, row):
    x, y, w, h = gfx.rect(row["box"], im)
    colour = gfx.colour(row["style"]["fill"])
    words = row["text"]
    wide = sum(2 if c == " " else len(FIVE[c].split()[0]) + 1 for c in words) - 1
    at = x + (w - wide) // 2
    for c in words:
        if c == " ":
            at += 2
            continue
        rows = FIVE[c].split()
        for j, bits in enumerate(rows):
            for i, bit in enumerate(bits):
                if bit == "1":
                    im.putpixel((at + i, y + j), colour)
        at += len(rows[0]) + 1
    return im
