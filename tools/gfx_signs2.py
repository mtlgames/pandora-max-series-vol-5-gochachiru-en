"""Small signs of the signs2 sectors: pixel lettering for spaces too small for a font, and removal of painted text.

custom=erase   paint out ink=KIND pixels inside the box (or poly=x,y,..): into=#colour, or smoothed from around
custom=pix     the row's text in pixel letters: rows=HEIGHT wide=3|5, turn=0|90|180|-90 (clockwise is -90),
               lean=x shift per line down, outline=#colour, clip=x,y,.. polygon
custom=put     gfx_sfx2's turned, font-drawn label
custom=falling letters stacked in one eye-chart column, each smaller than the one above
custom=wall    1486_00's wallpaper: the scattered kanji out, scattered English words in
custom=whap    54969_00's slap sound
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx
import gfx_sfx2

put = gfx_sfx2.put

# 5x7 and 3x5 pixel letters, rows of bits
BIG = {k: v.split() for k, v in {
    "A": "01110 10001 10001 11111 10001 10001 10001", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "I": "111 010 010 010 010 010 111", "i": "1 1 1 1 1 1 1", "U": "10001 10001 10001 10001 10001 10001 01110",
    "N":"10001 11001 11001 10101 10011 10011 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "R": "11110 10001 10001 11110 10100 10010 10001", "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "!": "1 1 1 1 1 0 1", " ": "00 00 00 00 00 00 00"}.items()}
SMALL = {k: v.split() for k, v in {
    "A": "010 101 111 101 101", "B": "110 101 110 101 110", "C": "011 100 100 100 011", "D": "110 101 101 101 110",
    "E": "111 100 110 100 111", "F": "111 100 110 100 100", "G": "011 100 101 101 011", "H": "101 101 111 101 101",
    "I": "111 010 010 010 111", "i": "1 1 1 1 1", "K": "101 101 110 101 101", "L": "100 100 100 100 111",
    "M": "10001 11011 10101 10001 10001", "N": "1001 1101 1011 1001 1001", "O": "010 101 101 101 010",
    "Q": "010 101 101 111 011", "R": "110 101 110 101 101", "S": "111 100 111 001 111", "T": "111 010 010 010 010",
    "U": "101 101 101 101 111", "V": "101 101 101 101 010", "W": "10001 10001 10101 11011 10001",
    "Y": "101 101 010 010 010", "'": "1 1 0 0 0", "!": "1 1 1 0 1", " ": "0 0 0 0 0"}.items()}

INK = {"red": lambda r, g, b: r - g > 14 and r - b > 8,
       "dark": lambda r, g, b: 3 * r + 6 * g + b < 1900,
       "pale": lambda r, g, b: g > 76,
       "blue": lambda r, g, b: not (r > 200 and g > 190 and b < 110),
       "white": lambda r, g, b: r > 120 and g > 155,
       "orange": lambda r, g, b: r > 120,
       "green": lambda r, g, b: g > 135 and r < 245,
       "leaf": lambda r, g, b: 3 * r + 6 * g + b < 1650 and b > r,
       "title": lambda r, g, b: not (r > 225 and g > 225 and b > 225),
       "paint": lambda r, g, b: 3 * r + 6 * g + b < 1500 and r < 150 and g < 140}


def points(s):
    v = [int(n) for n in s.split(",")]
    return list(zip(v[::2], v[1::2]))


def region(im, row, key="poly"):
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    if key in row["style"]:
        d.polygon(points(row["style"][key]), fill=255)
    else:
        x, y, w, h = gfx.rect(row["box"], im)
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=255)
    return np.array(mask) > 0


def inpaint(im, mask, radius=3):
    done = cv2.inpaint(np.array(im.convert("RGB")), mask.astype(np.uint8) * 255, radius, cv2.INPAINT_TELEA)
    im.paste(Image.fromarray(done).convert("RGBA"), (0, 0), Image.fromarray(mask.astype(np.uint8) * 255))


def nearest(im, mask):
    """Each masked pixel takes the closest unmasked one: flat cartoon fills stay crisp."""
    a = np.array(im)
    _, label = cv2.distanceTransformWithLabels(mask.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    colours = np.zeros((label.max() + 1, 4), np.uint8)
    colours[label[~mask]] = a[~mask]
    a[mask] = colours[label[mask]]
    for _ in range(2):  # round off the shards where two fills meet
        a[mask] = cv2.medianBlur(a, 7)[mask]
    im.paste(Image.fromarray(a, "RGBA"))


def erase(im, row):
    s, px = row["style"], im.load()
    inside, test = region(im, row), INK[s["ink"]]
    found = np.zeros(inside.shape, bool)
    for j, i in zip(*np.nonzero(inside)):
        found[j, i] = test(*px[int(i), int(j)][:3])
    if n := int(s.get("grow", 0)):
        found = cv2.dilate(found.astype(np.uint8), np.ones((2 * n + 1, 2 * n + 1), np.uint8)).astype(bool) & inside
    if s.get("into") == "rows":  # each row takes the middle colour of what it keeps inside the region
        a = np.array(im)
        for j in np.nonzero(found.any(axis=1))[0]:
            keep = a[j][inside[j] & ~found[j]]
            if len(keep):
                c = tuple(int(v) for v in keep[np.argsort(keep[:, :3].sum(axis=1))[len(keep) // 2]])
                for i in np.nonzero(found[j])[0]:
                    px[int(i), int(j)] = c
    elif "into" in s:
        c = gfx.colour(s["into"])
        for j, i in zip(*np.nonzero(found)):
            px[int(i), int(j)] = c
    else:
        inpaint(im, found)
    return im


def word(text, rows, wide):
    """One line of pixel letters as a boolean array."""
    font = BIG if wide == 5 else SMALL
    cells = []
    for c in text:
        a = np.array([[b == "1" for b in line] for line in font[c]], np.uint8)
        a = cv2.resize(a, (a.shape[1], rows), interpolation=cv2.INTER_NEAREST)
        cells += [a, np.zeros((rows, 1), np.uint8)]
    return np.hstack(cells[:-1]).astype(bool)


def stack(lines, gap=1):
    width = max(a.shape[1] for a in lines)
    out = []
    for a in lines:
        left = (width - a.shape[1]) // 2
        out += [np.pad(a, ((0, 0), (left, width - a.shape[1] - left))), np.zeros((gap, width), bool)]
    return np.vstack(out[:-1])


def paint(im, row, mask, x, y):
    """A boolean array at x,y in the row's fill, with its outline, inside clip=."""
    s = row["style"]
    full = np.zeros((im.height, im.width), bool)
    for j, i in zip(*np.nonzero(mask)):
        if 0 <= y + j < im.height and 0 <= x + i < im.width:
            full[y + j, x + i] = True
    keep = region(im, row, "clip") if "clip" in s else np.ones(full.shape, bool)
    if "outline" in s:
        cross = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)
        ring = cv2.dilate(full.astype(np.uint8), cross).astype(bool) & ~full & keep
        im.paste(gfx.colour(s["outline"]), (0, 0), Image.fromarray(ring.astype(np.uint8) * 255))
    im.paste(gfx.colour(s["fill"]), (0, 0), Image.fromarray((full & keep).astype(np.uint8) * 255))


def pix(im, row):
    s = row["style"]
    rows, wide = int(s.get("rows", 5)), int(s.get("wide", 3))
    mask = stack([word(t, rows, wide) for t in row["text"].split("|")], int(s.get("gap", 1)))
    mask = np.rot90(mask, int(s.get("turn", 0)) // 90)
    if lean := float(s.get("lean", 0)):
        shift = [round(lean * (j - (mask.shape[0] - 1) / 2)) for j in range(mask.shape[0])]
        low, high = min(shift), max(shift)
        mask = np.vstack([np.pad(line, (n - low, high - n)) for line, n in zip(mask, shift)])
    x, y, w, h = gfx.rect(row["box"], im)
    paint(im, row, mask, x + (w - mask.shape[1]) // 2, y + (h - mask.shape[0]) // 2)
    return im


def falling(im, row):
    x, y, w, _ = gfx.rect(row["box"], im)
    sizes = [(9, 9), (8, 8), (7, 8), (6, 7), (5, 6), (5, 6), (5, 5), (5, 5), (5, 5)]
    for c, (cw, ch) in zip(row["text"].replace(" ", ""), sizes):
        font = BIG
        a = np.array([[b == "1" for b in line] for line in font[c]], np.uint8)
        a = cv2.resize(a * 255, (cw, ch), interpolation=cv2.INTER_AREA) >= 110
        paint(im, row, a, x + (w - cw) // 2, y)
        y += ch + 1
    return im


# word, centre, turn (degrees, negative is clockwise), size
WALL = [("HOPE", 11, 12, -40, 13), ("HONOR", 72, 14, -40, 13), ("PRIDE", 14, 43, -35, 13),
        ("PASSION", 16, 68, 55, 13), ("JUSTICE", 120, 25, -108, 14), ("PREVAILS", 102, 27, -108, 14),
        ("TRUTH", 156, 3, -5, 11), ("SPIRIT", 181, 30, -35, 13), ("LOVE", 194, 10, -20, 13), ("HEART", 130, 75, 30, 13),
        ("DREAM", 162, 72, 55, 13)]


def wall(im, row):
    a = np.array(im)
    r, g, b = (a[..., n].astype(int) for n in range(3))
    h, w = r.shape
    paper = (r > 90) & (g >= 68) & (r >= g - 4) & (b < 110)
    yy, xx = np.mgrid[:h, :w]
    for x0, y0, x1, y1 in ((143, 6, 173, 50), (162, 30, 190, 50)):  # the poster and the flower pot
        paper &= ~((xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1))
    paper &= (xx - 35) ** 2 + (yy - 24) ** 2 > 18 ** 2  # the hanging ball
    paper &= (yy < 96) & (xx < 214)
    chair = Image.new("L", im.size, 0)
    ImageDraw.Draw(chair).polygon(points("8,100,10,88,18,76,29,70,40,49,65,45,89,47,106,56,110,72,121,81,130,100"),
                                  fill=255)
    paper &= np.array(chair) == 0
    out = a.copy()
    ink = None
    for j in range(96):
        found, count = np.unique(a[j][paper[j]].reshape(-1, 4), axis=0, return_counts=True)
        if not len(count):
            continue
        ground = found[count.argmax()]
        other = paper[j] & (np.abs(a[j].astype(int) - ground.astype(int)).sum(axis=1) > 24)
        out[j][other] = ground
    dark = paper & (g < 135) & (r < 190) & (b < 60)
    found, count = np.unique(a[dark], axis=0, return_counts=True)
    ink = "#%02x%02x%02x" % tuple(found[count.argmax()][:3])
    clean = Image.fromarray(out, "RGBA")
    words = Image.new("RGBA", im.size)
    for text, cx, cy, turn, size in WALL:
        style = {"font": "sans-b", "size": str(size), "fill": ink, "turn": str(turn)}
        pic, _ = gfx_sfx2.layer({**row, "text": text, "style": style}, (0, 0, 120, 120))
        gfx_sfx2.stamp(words, pic, (cx - pic.width // 2, cy - pic.height // 2))
    mask = np.array(words.getchannel("A")) >= 128
    clean.paste(words, (0, 0), Image.fromarray((mask & paper).astype(np.uint8) * 255))
    return clean


def whap(im, row):
    a = np.array(im)
    r, g, b = (a[..., n].astype(int) for n in range(3))
    cream = (r > 225) & (g > 190) & (b > 140) & (b < 232)
    crimson = (r > 140) & (g < 190) & (b > 35) & (b > g - 30)
    area = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(area)
    for poly in ("84,11,118,11,122,19,134,20,146,53,131,60,123,46,113,65,104,68,93,58,102,24,84,22",
                 "143,5,155,7,167,10,166,37,143,41",
                 "153,39,166,44,152,68,148,75,160,72,173,65,180,73,157,89,140,91,134,75",
                 "173,67,188,68,189,91,202,92,202,101,177,105,173,90", "199,66,211,66,216,94,201,97",
                 "216,82,244,82,250,94,239,112,222,112,228,97,216,97"):
        d.polygon(points(poly), fill=255)
    area = np.array(area) > 0
    area = cv2.dilate(area.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    mask = cv2.dilate(((cream | crimson) & area).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & area
    nearest(im, mask)
    for c, cx, cy, size in (("W", 112, 37, 54), ("H", 142, 52, 49), ("A", 166, 68, 46), ("P", 189, 82, 44),
                            ("!", 214, 93, 44)):
        style = {"font": "bangers", "size": str(size), "fill": "#f7efc6", "stroke": "2,#c60046", "turn": "-18"}
        pic, _ = gfx_sfx2.layer({**row, "text": c, "style": style}, (0, 0, 200, 200))
        gfx_sfx2.stamp(im, pic, (cx - pic.width // 2, cy - pic.height // 2))
    return im
