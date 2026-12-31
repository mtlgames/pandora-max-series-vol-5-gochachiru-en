"""Custom drawing for gfx/system.tsv: pixel lettering, title signs, item headers, the splash sound.

pix     the originals' lettering: a 1 px skeleton (the dialogue letters, or the narrow ones below) in `fill`, ringed by
        `stroke` and `stroke2`. Extra style keys: face=game|tiny|caps|narrow (caps: 5 px capitals;
        narrow: a 3 px wide alphabet for tight lists; tall: the same, 10 px high), gap=N (pixels between
        letters, default 2; never 0: the skeletons would touch), align=l (menu lists), line=N (pitch of "|" lines).
header  pix over a picture: the Japanese ink (`ink=`#rrggbb,..) is first filled from the nearest other pixel.
sign    rebuilds a title sign's wood under the Japanese and its halo, then draws the label (with its own halo).
splash  one big bouncing sound word.
"""
from PIL import Image, ImageDraw

import gfx

# For the 32 px boxes: 3 px wide letters (M is 5), 7 rows and 2 for the descender.
TINY = {
    "R": "110 101 101 110 110 101 101",
    "e": "000 000 010 101 111 100 011",
    "s": "000 000 011 100 010 001 110",
    "u": "000 000 101 101 101 101 011",
    "l": "1 1 1 1 1 1 1",
    "t": "010 010 111 010 010 010 011",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "o": "000 000 010 101 101 101 010",
    "n": "000 000 110 101 101 101 101",
    "y": "000 000 101 101 101 101 011 001 110",
    "G": "011 100 100 101 101 101 011",
    "T": "111 010 010 010 010 010 010",
    "a": "000 000 110 001 011 101 011",
    "d": "001 001 011 101 101 101 011",
    "r": "00 00 11 10 10 10 10",
}
# For the 8 px high boxes: capitals 5 rows high.
CAPS = {
    "M": "10001 11011 10101 10001 10001", "O": "010 101 101 101 010", "N": "1001 1101 1011 1001 1001",
    "E": "111 100 110 100 111", "Y": "101 101 010 010 010", "I": "1 1 1 1 1", "T": "111 010 010 010 010",
    "P": "110 101 110 100 100", "R": "110 101 110 101 101", "C": "011 100 100 100 011",
    "S": "011 100 010 001 110", "K": "101 101 110 101 101", "A": "010 101 111 101 101", "D": "110 101 101 101 110",
    "G": "011 100 101 101 011", "H": "101 101 111 101 101", "J": "001 001 001 101 010", "U": "101 101 101 101 111",
}


# A whole narrow alphabet for lists in boxes too tight for the dialogue letters: 7 rows, 2 more for descenders.
NARROW = {
    "a": "000 000 110 001 011 101 011", "b": "100 100 110 101 101 101 110", "c": "000 000 011 100 100 100 011",
    "d": "001 001 011 101 101 101 011", "e": "000 000 010 101 111 100 011", "f": "01 10 11 10 10 10 10",
    "g": "000 000 011 101 101 101 011 001 110", "h": "100 100 110 101 101 101 101", "i": "1 0 1 1 1 1 1",
    "k": "100 100 101 101 110 101 101", "l": "1 1 1 1 1 1 1",
    "m": "00000 00000 11010 10101 10101 10101 10101", "n": "000 000 110 101 101 101 101",
    "o": "000 000 010 101 101 101 010", "p": "000 000 110 101 101 101 110 100 100", "r": "00 00 11 10 10 10 10",
    "s": "000 000 011 100 010 001 110", "t": "010 010 111 010 010 010 011", "u": "000 000 101 101 101 101 011",
    "v": "000 000 101 101 101 101 010", "w": "00000 00000 10001 10101 10101 10101 01010",
    "y": "000 000 101 101 101 101 011 001 110",
    "A": "010 101 101 111 101 101 101", "B": "110 101 101 110 101 101 110", "C": "011 100 100 100 100 100 011", "D": "110 101 101 101 101 101 110",
    "G": "011 100 100 101 101 101 011", "H": "101 101 101 111 101 101 101", "I": "111 010 010 010 010 010 111",
    "K": "101 101 110 100 110 101 101", "L": "100 100 100 100 100 100 111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "1001 1101 1101 1011 1011 1001 1001",
    "O": "010 101 101 101 101 101 010", "R": "110 101 101 110 101 101 101", "S": "011 100 100 010 001 001 110",
    "V": "101 101 101 101 101 101 010", "W": "10001 10001 10001 10101 10101 11011 10001",
    "j": "01 00 01 01 01 01 01 01 10", "q": "000 000 011 101 101 101 011 001 001",
    "x": "000 000 101 101 010 101 101", "z": "000 000 111 001 010 100 111",
    "E": "111 100 100 110 100 100 111", "F": "111 100 100 110 100 100 100", "J": "001 001 001 001 001 101 010",
    "P": "110 101 101 110 100 100 100", "Q": "010 101 101 101 101 110 011", "T": "111 010 010 010 010 010 010",
    "U": "101 101 101 101 101 101 111", "X": "101 101 010 010 010 101 101", "Y": "101 101 101 010 010 010 010",
    "Z": "111 001 001 010 100 100 111",
    "'": "1 1 0 0 0 0 0", "-": "00 00 00 11 00 00 00", ".": "0 0 0 0 0 0 1",
}


def skeleton(text, face, gap, space=None):
    """The bare letters as an L mask, cropped to their ink."""
    out = Image.new("L", (16 * len(text) + 4, 20), 0)
    x = 0
    for c in text:
        if c == " ":
            x += (space if space is not None else {"caps": 2, "narrow": 2, "tall": 2}.get(face, 4)) + gap
        elif face in ("tiny", "caps", "narrow", "tall"):
            rows = {"tiny": TINY, "caps": CAPS, "narrow": NARROW, "tall": NARROW}[face][c].split()
            if face == "tall":  # the narrow letters stretched to 10 px capitals, as tall as the menus' own
                rows = [r for n, r in enumerate(rows) for r in [r] * (2 if n in (1, 3, 5) else 1)]
            for j, row in enumerate(rows):
                for i, bit in enumerate(row):
                    if bit == "1":
                        out.putpixel((x + i, j), 255)
            x += len(rows[0]) + gap
        else:
            letter = Image.new("L", (16, 20), 0)
            gfx.GameFont().draw(letter, 0, 0, c)
            box = letter.getbbox()
            out.paste(letter.crop((box[0], 0, box[2], 20)), (x, 0))
            x += box[2] - box[0] + gap
    return out.crop(out.getbbox())


def pix(im, row):
    style = row["style"]
    x, y, w, h = gfx.rect(row["box"], im)
    sp = int(style["space"]) if "space" in style else None
    lines = [skeleton(s, style.get("face", "game"), int(style.get("gap", 2)), sp) for s in row["text"].split("|")]
    pitch, wide = int(style.get("line", 16)), max(m.width for m in lines)
    mask = Image.new("L", (wide, pitch * (len(lines) - 1) + lines[-1].height), 0)
    for n, m in enumerate(lines):
        mask.paste(m, (0 if style.get("align") == "l" else (wide - m.width) // 2, n * pitch))
    strokes = [(int(n), gfx.colour(c)) for k in ("stroke", "stroke2") if k in style for n, c in [style[k].split(",")]]
    pad = sum(n for n, _ in strokes)
    big = Image.new("L", (mask.width + 2 * pad, mask.height + 2 * pad), 0)
    big.paste(mask, (pad, pad))
    if big.width > w or big.height > h:
        raise ValueError(f"{row['text']!r} is {big.width}x{big.height}, box {w}x{h}")
    at = (x + (0 if style.get("align") == "l" else (w - big.width) // 2), y + (h - big.height) // 2)
    layers, total = [], 0
    for n, c in strokes:
        total += n
        layers.insert(0, (gfx.grow(big, total), c))
    for m, c in [*layers, (big, gfx.colour(style["fill"]))]:
        im.paste(Image.new("RGBA", big.size, c), at, m)
    return im


def header(im, row):
    ink = {gfx.colour(c) for c in row["style"]["ink"].split(",")}
    before = im.copy()
    keep = [(i, j) for j in range(im.height) for i in range(im.width) if before.getpixel((i, j)) not in ink]
    for j in range(im.height):
        for i in range(im.width):
            if before.getpixel((i, j)) in ink:
                near = min(keep, key=lambda p: ((p[0] - i) ** 2 + (p[1] - j) ** 2, abs(p[1] - j)))
                im.putpixel((i, j), before.getpixel(near))
    return pix(im, row)


def sign(im, row):
    """The halo (everything within 5 px of the red) becomes board again, taken from the rows 12 px above or below
    it in the same column, so the grain runs on. Only board colours are read or written: rim and mushrooms stay."""
    red = {gfx.colour(c) for c in ("#ff5252", "#ffb4b4")}
    board = {gfx.colour(c) for c in ("#e6bd94", "#eecdb4", "#eed5b4", "#f6e6d5", "#fff6ee", "#ffffff")}
    ink = Image.new("L", im.size, 0)
    for j in range(20, 52):
        for i in range(6, 74):
            if im.getpixel((i, j)) in red:
                ink.putpixel((i, j), 255)
    halo = gfx.grow(ink, 5)
    before = im.copy()
    top, _, bottom = (halo.getbbox()[n] for n in (1, 2, 3))
    for j in range(top, bottom):
        for i in range(im.width):
            if not halo.getpixel((i, j)) or before.getpixel((i, j)) not in board | red:
                continue
            away = -1 if j < (top + bottom) // 2 else 1  # upper half reads above the halo, lower half below
            rows = [j + away * d for d in (12, 13, 11, 14, 10)] + [j - away * d for d in (12, 13, 11, 14)]
            src = next(((x, y) for dx in (0, 7, -7, 14, -14) for y in rows for x in [i + dx]
                        if 0 <= x < im.width and 0 <= y < im.height and not halo.getpixel((x, y))
                        and before.getpixel((x, y)) in board - {gfx.colour("#ffffff")}), None)
            if src:
                im.putpixel((i, j), before.getpixel(src))
    if over := gfx.label(im, row):
        raise ValueError(f"{row['text']!r} is {over} px too big for its box")
    return im


def splash(im, row):
    """Letters set one by one on the Japanese's slope: high on the left, falling to the right, each tilted."""
    style = row["style"]
    text, size = row["text"], int(style["size"])
    face = gfx.font(style.get("font", "round"), size)
    tilts = [14, -8, 7, -10, 9, -7, 10, -12]
    drops = [0, 17, 26, 17, 25, 18, 28, 22]
    stroke, rim = style["stroke"].split(",")
    stroke, big = int(stroke), 4
    step = [face.getlength(c) for c in text]
    over = float(style.get("tracking", 0))
    wide = sum(step) + over * (len(text) - 1)
    canvas = Image.new("L", (im.width * big, im.height * big), 0)
    tall = gfx.font(style.get("font", "round"), size * big)
    x = (im.width - wide) / 2
    for n, c in enumerate(text):
        tile = Image.new("L", (size * big * 2, size * big * 2), 0)
        ImageDraw.Draw(tile).text((size * big, size * big), c, font=tall, fill=255, anchor="mm")
        tile = tile.rotate(tilts[n % 8], resample=Image.BICUBIC)
        cx, cy = x + step[n] / 2, int(style.get("top", 30)) + drops[n % 8] + size / 4
        canvas.paste(255, (int(cx * big) - size * big, int(cy * big) - size * big), tile)
        x += step[n] + over
    core = canvas.resize(im.size, Image.LANCZOS)
    hard = core.point(lambda v: 255 if v >= 128 else 0)
    ring = gfx.grow(hard, stroke)
    box = ring.getbbox()
    if box[0] <= 0 or box[1] <= 0 or box[2] >= im.width or box[3] >= im.height:
        raise ValueError(f"{text!r} touches the edge: {box}")
    im.paste(Image.new("RGBA", im.size, gfx.colour(rim)), (0, 0), ring)
    fill = gfx.colour(style["fill"])
    ink = Image.composite(Image.new("RGBA", im.size, fill), im, core)
    im.paste(ink, (0, 0), ring)
    return im
