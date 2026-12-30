"""Helpers of gfx/signs3.tsv: the apron, the medal, card credits, the gym shirt, SPECIAL cards, box logos."""
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

import gfx

# tiny capitals, rows of each letter; 4 and 5 px high
FONT5 = {"A": "010 101 111 101 101", "B": "110 101 110 101 110", "D": "110 101 101 101 110", "E": "111 100 110 100 111",
         "G": "011 100 101 101 011", "H": "101 101 111 101 101", "I": "111 010 010 010 111", "L": "100 100 100 100 111",
         "M": "10001 11011 10101 10001 10001", "N": "1001 1101 1011 1001 1001", "O": "010 101 101 101 010",
         "P": "110 101 110 100 100", "R": "110 101 110 101 101", "S": "011 100 010 001 110", "U": "101 101 101 101 111",
         "Z": "111 001 010 100 111"}
FONT4 = {"A": "010 101 111 101", "M": "10001 11011 10101 10001", "N": "1001 1101 1011 1001", "O": "010 101 101 010",
         "R": "110 101 110 101", "U": "101 101 101 111"}

CARDS = [f"{n}_00" for n in range(62764, 62891, 9)]


def _dots(im, text, cx, y, ink, font, plate=None):
    """A word in tiny capitals centred on cx with its top at y; `plate` paints a 1 px margin behind it."""
    cells = [font[c].split() for c in text]
    wide = sum(len(c[0]) for c in cells) + len(cells) - 1
    x = cx - wide // 2
    if plate:
        for j in range(y - 1, y + len(cells[0]) + 1):
            for i in range(x - 1, x + wide + 1):
                im.putpixel((i, j), plate)
    for cell in cells:
        for j, bits in enumerate(cell):
            for i, b in enumerate(bits):
                if b == "1":
                    im.putpixel((x + i, y + j), ink)
        x += len(cell[0]) + 1


def _arr(im):
    return np.array(im.convert("RGBA")).astype(int)


def _inpaint(im, mask, radius=3):
    """Fill the masked pixels from around them; alpha is kept."""
    rgb = np.array(im.convert("RGB"))
    done = Image.fromarray(cv2.inpaint(rgb, mask.astype("uint8") * 255, radius, cv2.INPAINT_TELEA)).convert("RGBA")
    done.putalpha(im.getchannel("A"))
    im.paste(done, (0, 0), Image.fromarray(mask.astype("uint8") * 255))


def _window(shape, spec):
    x, y, w, h = (int(v) for v in spec.split(","))
    out = np.zeros(shape, bool)
    out[y:y + h, x:x + w] = True
    return out


def shirt(im, row):
    """Mon / Amour on the white shirt. style: wipe=x,y,w,h (old red ink), at=cx,y_mon,y_amour, tall=4|5."""
    st = row["style"]
    a = _arr(im)
    red = _window(a.shape[:2], st["wipe"]) & (a[..., 0] - a[..., 1] > 30) & (a[..., 3] > 0)
    white = (238, 238, 232, 255)
    for j, i in zip(*np.nonzero(red)):
        im.putpixel((int(i), int(j)), white)
    cx, top, low = (int(v) for v in st["at"].split(","))
    font = FONT4 if st["tall"] == "4" else FONT5
    ink = (172, 40, 40, 255)
    _dots(im, "MON", cx, top, ink, font, white)
    _dots(im, "AMOUR", cx, low, ink, font, white)
    return im


def medal(im, row):
    a = _arr(im)
    brown = _window(a.shape[:2], "8,11,31,15") & (a[..., 0] < 150) & (a[..., 0] - a[..., 1] > 30) & (a[..., 3] > 0)
    grown = cv2.dilate(brown.astype("uint8"), np.ones((3, 3), "uint8")) > 0
    _inpaint(im, grown & (a[..., 3] > 0))
    pale, ink = (246, 246, 222, 255), (107, 49, 33, 255)
    _dots(im, "GRAND", 21, 11, ink, FONT5, pale)
    _dots(im, "PRIZE", 21, 18, ink, FONT5, pale)
    return im


@lru_cache(None)
def _credit_mask():
    """The white lettering is the same on all 15 cards: pixels bright on nearly all of them."""
    votes = sum((_arr(gfx.picture(c))[..., :3].min(axis=2) > 205).astype(int) for c in CARDS)
    mask = (votes >= 13) & _window(votes.shape, "34,141,66,15")
    return cv2.dilate(mask.astype("uint8"), np.ones((3, 3), "uint8")) > 0


def credit(im, row):
    _inpaint(im, _credit_mask(), 4)
    name = "sans-cond-b"
    mask = gfx.text_mask(["\u00a9 Takahiro Seguchi"], name, 10, {})
    mask = mask.crop(mask.getbbox())
    wide = min(mask.width, 68)
    mask = mask.resize((wide, mask.height), Image.LANCZOS)
    big = Image.new("L", (mask.width + 2, mask.height + 2), 0)
    big.paste(mask, (1, 1))
    left, top = 64 - big.width // 2, 149 - big.height // 2
    # a soft edge in a darkened shade of what is behind, so white reads on the pale glow
    edge = gfx.grow(big, 1)
    under = im.crop((left, top, left + big.width, top + big.height)).convert("RGB").point(lambda v: v * 55 // 100)
    im.paste(under.convert("RGBA"), (left, top), edge.point(lambda v: 255 if v > 110 else 0))
    im.paste(Image.new("RGBA", big.size, (255, 255, 255, 255)), (left, top), big)
    return im


def gym(im, row):
    """The name brushed on the gym shirt."""
    a = _arr(im)
    lum = a[..., :3].sum(axis=2) // 3
    ink = _window(a.shape[:2], "20,101,34,18") & (lum < 185) & (np.abs(a[..., 0] - a[..., 2]) < 45)
    grown = cv2.dilate(ink.astype("uint8"), np.ones((3, 3), "uint8")) > 0
    _inpaint(im, grown)
    mask = gfx.text_mask([row["text"]], "comic", 11, {})
    mask = mask.crop(mask.getbbox())
    mask = mask.resize((min(mask.width, 40), mask.height), Image.LANCZOS)
    mask = mask.rotate(-6, expand=True, resample=Image.BICUBIC)
    mask = mask.point(lambda v: min(255, v * 3 // 2))
    im.paste(Image.new("RGBA", mask.size, (16, 12, 12, 255)), (38 - mask.width // 2, 110 - mask.height // 2), mask)
    return im


# SPECIAL cards, canvas = _01 then _00 at x=104. Per sector: rectangles whose ink components go (lettering that stands
# free of the art), polygons emptied outright (lettering that touches it), and the lettering blocks (cx, cy, size, tilt)
SPECIAL = {
    63142: (["25,11,31,78", "99,11,30,48"], [],
            [(36, 45, 14, -82), (118, 36, 14, -82)]),
    63151: (["25,11,31,78", "101,11,28,32"], [],
            [(37, 45, 15, -84), (116, 23, 14, -6)]),
    63160: ([], ["25,11 67,11 67,22 59,26 55,30 53,36 50,40 44,43 41,45 29,45 25,45",
                 "108,67 114,65 128,65 128,88 104,88 103,81 103,77 104,70"],
            [(43, 28, 11, 0, 0.66),(117, 78, 11, -4, 0.85)]),
    63169: ([], ["25,38 66,38 66,88 25,88"],
            [(46, 62, 15, 8)]),
    63178: (["104,11,25,66"], [],
            [(116, 40, 14, -88)]),
    63187: ([], ["25,11 40,11 40,24 36,29 34,31 34,50 25,50",
                 "80,11 128,11 128,42 120,42 115,45 111,48 106,49 105,53 94,58 84,60 77,61 77,52 80,50"],
            [(31, 29, 13, -84), (103, 27, 11, 0)]),
}


def _polygon(shape, spec):
    out = np.zeros(shape, "uint8")
    cv2.fillPoly(out, [np.array([p.split(",") for p in spec.split()], int)], 1)
    return out > 0


def special(im, row):
    sector = int(row["img"].split("_")[0])
    off = int(row["style"].get("off", "0"))
    own = f"{sector}_01"
    canvas = Image.new("RGBA", (160, 104))
    canvas.paste(gfx.picture(own), (0, 0))
    canvas.paste(gfx.picture(f"{sector}_00", own), (104, 0))
    before = canvas.copy()
    wipe, force, blocks = SPECIAL[sector]
    a = _arr(canvas)
    inner = _window(a.shape[:2], "25,11,104,78")
    if sector == 63169:  # dark brown letters over pale art: take the dark ink and fill from the art
        ink = a[..., :3].sum(axis=2) < 300
        grown = cv2.dilate((ink & _polygon(ink.shape, force[0])).astype("uint8"), np.ones((3, 3), "uint8")) > 0
        _inpaint(canvas, grown & inner)
    else:
        dark = inner & (a[..., :3].max(axis=2) < 110)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(dark.astype("uint8"), connectivity=8)
        gone = np.zeros(dark.shape, bool)
        for n in range(1, count):
            x, y, w, h, _ = stats[n]
            for spec in wipe:
                wx, wy, ww, wh = (int(v) for v in spec.split(","))
                if x >= wx and y >= wy and x + w <= wx + ww and y + h <= wy + wh:
                    gone |= labels == n
        # the soft edge of removed letters: greys only, never the art's own black or colour
        grey = a[..., :3].max(axis=2) - a[..., :3].min(axis=2) < 40
        for _ in range(2):
            grown = cv2.dilate(gone.astype("uint8"), np.ones((3, 3), "uint8")) > 0
            gone |= grown & inner & grey & ~dark
        for spec in force:
            gone |= _polygon(gone.shape, spec) & inner
        for j, i in zip(*np.nonzero(gone)):
            canvas.putpixel((int(i), int(j)), (255, 255, 255, 255))
    for text, block in zip(row["text"].split("//"), blocks):
        _hand(canvas, text.split("|"), *block, halo=sector == 63169)
    # only the white field may carry lettering: put the frame back
    out = before.copy()
    out.paste(canvas, (0, 0), Image.fromarray(inner.astype("uint8") * 255))
    return out.crop((off, 0, off + im.width, im.height))


def _hand(im, lines, cx, cy, size, tilt, xscale=1, halo=False):
    """Hand lettering in black, lines centred on (cx, cy)."""
    mask = gfx.text_mask(lines, "comic", size, {"aa": "0"} if size < 11 else {"xscale": xscale})
    mask = mask.crop(mask.getbbox())
    if tilt:
        mask = mask.rotate(tilt, expand=True, resample=Image.BICUBIC if size >= 11 else Image.NEAREST)
    left, top = cx - mask.width // 2, cy - mask.height // 2
    if halo:
        big = Image.new("L", (mask.width + 2, mask.height + 2), 0)
        big.paste(mask, (1, 1))
        im.paste(Image.new("RGBA", big.size, (255, 250, 220, 255)), (left - 1, top - 1),
                 gfx.grow(big, 1).point(lambda v: 255 if v > 110 else 0))
    ink = (48, 24, 12, 255) if halo else (8, 8, 8, 255)
    im.paste(Image.new("RGBA", mask.size, ink), (left, top), mask)


def box63205(im, row):
    """The red logo of Shisha no Yobu Yakata on black."""
    a = _arr(im)
    red = _window(a.shape[:2], "27,108,48,22") & (a[..., 0] - a[..., 1] > 25)
    light = _window(a.shape[:2], "33,109,38,20") & (a[..., :3].max(axis=2) > 45)
    grown = cv2.dilate((red | light).astype("uint8"), np.ones((3, 3), "uint8")) > 0
    _inpaint(im, grown & _window(a.shape[:2], "25,108,52,21"))
    for n, line in enumerate(row["text"].split("|")):
        mask = gfx.text_mask([line], "serif-b", 11, {})
        mask = mask.crop(mask.getbbox())
        mask = mask.resize((min(mask.width, 60), mask.height), Image.LANCZOS)
        im.paste(Image.new("RGBA", mask.size, (214, 8, 41, 255)), (52 - mask.width // 2, 110 + n * 10), mask)
    return im


def box63214(im, row):
    """The logo plate of Rubbish Blazon."""
    dark, light = (33, 66, 74, 255), (222, 246, 246, 255)
    left, right = 46, 87
    for j in range(107, 120):
        cut = 2 if j in (107, 119) else 1 if j in (108, 118) else 0
        for i in range(left + cut, right - cut + 1):
            im.putpixel((i, j), dark)
    _dots(im, "RUBBISH", 67, 108, light, FONT5)
    _dots(im, "BLAZON", 67, 114, light, FONT5)
    return im
