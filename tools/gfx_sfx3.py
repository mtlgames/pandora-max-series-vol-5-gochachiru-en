"""Hand-drawn sounds of the sfx3 sectors: what gfx/sfx3.tsv cannot say in one label row.

custom=put / spiky / candy   from gfx_sfx2
custom=speckle               put, with dots=#colour sprinkled over the fill
custom=scene scene=NAME      tiles drawn as one picture
custom=bubble                wipe the writing inside a white balloon, then put
custom=lift lift=NAME        inpaint the Japanese out of the art, then put (lift= only on an image's first row)
custom=hearted               put, with a small heart after the text
custom=sucks                 one small word over every little pair of kana
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx
from gfx_sfx2 import candy, layer, put, spiky, stamp, words  # noqa: F401  named in gfx/sfx3.tsv


def speckle(im, row):
    pic, at = layer(row, gfx.rect(row["box"], im))
    fill, dot = gfx.colour(row["style"]["fill"]), gfx.colour(row["style"]["dots"])
    px = pic.load()
    for j in range(pic.height):
        for i in range(pic.width):
            if (i * 7 + j * 13 + i * j) % 5 == 0 and px[i, j] == fill:
                px[i, j] = dot
    stamp(im, pic, at)
    return im


# ---- balloons and painted art ----

def holes(mask):
    """The mask with everything it surrounds."""
    wide = np.pad(mask, 1)
    flood = wide.copy()
    cv2.floodFill(flood, None, (0, 0), 255)
    return (wide | ~flood)[1:-1, 1:-1]


def bubble(im, row):
    a = np.array(im)
    white = ((a[:, :, :3].min(axis=2) > 200) & (a[:, :, 3] > 0)).astype("uint8") * 255
    n, lab, stats, _ = cv2.connectedComponentsWithStats(white, 4)
    big = (lab == 1 + stats[1:, cv2.CC_STAT_AREA].argmax()).astype("uint8") * 255
    if row["style"].get("hull"):
        # writing that runs to the rim cuts the white up: take the outline round all of it
        ys, xs = np.nonzero(white)
        inside = np.zeros_like(white)
        cv2.fillConvexPoly(inside, cv2.convexHull(np.stack([xs, ys], axis=1).astype("int32")), 255)
    else:
        inside = holes(cv2.morphologyEx(np.pad(big, 8), cv2.MORPH_CLOSE, np.ones((9, 9), "uint8"))[8:-8, 8:-8])
    deep = (cv2.erode(inside, np.ones((3, 3), "uint8")) > 0)
    if row["style"].get("hull"):
        deep |= (inside > 0) & (a[:, :, :3].astype(int).sum(axis=2) < 330)
    inside = deep & (a[:, :, 3] > 0)
    colours, counts = np.unique(a[big > 0], axis=0, return_counts=True)
    a[inside] = colours[counts.argmax()]
    if row["style"].get("hull"):
        a[~inside & (a[:, :, 0] < 90) & (a[:, :, 1] < 60) & (a[:, :, 3] > 0)] = 0  # ink sticking out of the rim
    im.paste(Image.fromarray(a))
    return put(im, row)


def channels(a):
    return (a[:, :, i].astype(int) for i in range(3))


def t_poof(r, g, b):
    return ((r > 190) & (g < 80) & (b < 90)) | ((r > 215) & (g > 175) & (b > 175))


def t_plop(r, g, b):
    return ((r > 225) & (g > 225) & (b > 225)) | ((g > 140) & (b < 110) & (g - b > 60))


def t_bomf(r, g, b):
    return ((r > 140) & (g < 160) & (b < 140) & (r - b > 40)) | ((r < 150) & (g < 100) & (b < 90))


def t_dobon(r, g, b):
    return ((g > 110) & (b < 100) & (g - b > 40)) | ((r < 110) & (g < 100) & (b < 60))


def t_splash(r, g, b):
    return ((r - b > 60) & (r > 120)) | ((r > 140) & (g > 110) & (b > 80) & (r - b > 20))


def t_krak(r, g, b):
    teal = (r < 110) & (g > 70) & (b > 70) & (g - r > 30)
    near = cv2.dilate(teal.astype("uint8"), np.ones((9, 9), "uint8")) > 0
    return teal | (near & (g > 205) & (b > 150))


def t_toss(r, g, b):
    return (g > 90) & (g > r + 10) & (b < 110)


def t_glomp(r, g, b):
    return ((r > 160) & (g > 50) & (g < 135) & (b < 60)) | ((r > 80) & (r < 180) & (g < 90) & (b > 100) & (b < 200))


def t_hug(r, g, b):
    white = (r > 225) & (g > 225) & (b > 225)
    pink = (r > 215) & (g < 215) & (b > 90) & (b < 235) & (b - g > 20)
    return white | pink


def t_squeal(r, g, b):
    rainbow = ((b - g > 40) | ((r > 245) & (g < 130) & (b < 110)) | ((r > 190) & (g > 100) & (b < 45))
               | ((g - r > 40) & (b < 170)))
    near = cv2.dilate(rainbow.astype("uint8"), np.ones((9, 9), "uint8")) > 0
    return rainbow | (near & (g > 205) & (b > 200))


# name -> (colour test, rectangles the lettering sits in, growth, whether the background is drawn around the art)
LIFTS = {
    "poof": (t_poof, None, 1, True),
    "plop": (t_plop, [(14, 0, 90, 46)], 1, True),
    "bomf": (t_bomf, [(44, 24, 104, 62)], 1, True),
    "dobon": (t_dobon, [(0, 0, 112, 60)], 1, True),
    "splash": (t_splash, [(0, 0, 90, 43)], 1, True),
    "krak": (t_krak, [(196, 0, 124, 150)], 1, False),
    "toss": (t_toss, [(40, 105, 180, 76)], 2, False),
    "glomp": (t_glomp, [(52, 18, 165, 152)], 2, False),
    "hug": (t_hug, [(18, 84, 62, 74), (196, 86, 56, 72), (254, 96, 62, 66)], 2, False),
    "squeal": (t_squeal, [(0, 8, 57, 62), (104, 0, 92, 30), (150, 22, 57, 56)], 1, False),
}


def lifted(im, name):
    test, rects, grow, around = LIFTS[name]
    a = np.array(im)
    mask = np.zeros(a.shape[:2], "uint8")
    found = test(*channels(a)) & (a[:, :, 3] > 0)
    for x, y, w, h in rects or [(0, 0, im.width, im.height)]:
        mask[y:y + h, x:x + w] = found[y:y + h, x:x + w] * 255
    mask = cv2.dilate(mask, np.ones((2 * grow + 1, 2 * grow + 1), "uint8"))
    done = a.copy()
    hole = mask
    if name == "squeal":  # it touches the ears: their ink must not run into the sky
        hole = mask | cv2.dilate((a[:, :, :3].astype(int).sum(axis=2) < 420).astype("uint8") * 255, np.ones((3, 3), "uint8"))
    fresh = cv2.inpaint(a[:, :, :3], hole, 3, cv2.INPAINT_NS)
    done[mask > 0, :3] = fresh[mask > 0]
    if around and name != "poof":
        # loose lettering over a splash or puff: its own colours inside the art, nothing outside it
        ground = a[0, 0].copy()
        kept = (a[:, :, 3] > 0) & (mask == 0)
        disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        shape = holes(cv2.morphologyEx(np.pad(kept.astype("uint8") * 255, 12), cv2.MORPH_CLOSE, disc))[12:-12, 12:-12]
        fill = kept & (a[:, :, :3].astype(int).sum(axis=2) >= 300)
        _, near = cv2.distanceTransformWithLabels((~fill).astype("uint8"), cv2.DIST_L2, 5,
                                                  labelType=cv2.DIST_LABEL_PIXEL)
        of = np.zeros((near.max() + 1, 4), "uint8")
        of[near[fill]] = a[fill]
        done = a.copy()
        done[mask > 0] = of[near[mask > 0]]
        if name != "bomf":  # that lettering lies wholly on the puff
            done[(mask > 0) & (shape == 0)] = ground
    elif around:
        ground = a[0, 0].copy()
        bare = (a[:, :, 3] == 0) | (np.abs(a.astype(int) - ground.astype(int)).sum(axis=2) == 0)
        # flat cartoon art: its silhouette is closed over the lettering, then filled and ringed again
        kept = ~bare & (mask == 0)
        disc, dot = (cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)) for n in (23, 7))
        shape = holes(cv2.morphologyEx(np.pad(kept.astype("uint8") * 255, 24), cv2.MORPH_CLOSE, disc))
        shape = cv2.morphologyEx(shape, cv2.MORPH_OPEN, dot)[24:-24, 24:-24] > 0
        _, lab, stats, _ = cv2.connectedComponentsWithStats(shape.astype("uint8"), 8)
        shape = lab == 1 + stats[1:, cv2.CC_STAT_AREA].argmax()
        light = a[:, :, :3].astype(int).sum(axis=2)
        fill, ring = kept & (light >= 260), kept & (light < 260)
        _, near = cv2.distanceTransformWithLabels((~fill).astype("uint8"), cv2.DIST_L2, 5,
                                                  labelType=cv2.DIST_LABEL_PIXEL)
        of = np.zeros((near.max() + 1, 4), "uint8")
        of[near[fill]] = a[fill]
        done = a.copy()
        done[mask > 0] = of[near[mask > 0]]
        done[~shape & ~bare] = ground  # crumbs of the lettering's edge go too
        rim = shape & (cv2.erode(np.pad(shape.astype("uint8"), 1), np.ones((3, 3), "uint8"))[1:-1, 1:-1] == 0)
        colours, counts = np.unique(a[ring], axis=0, return_counts=True)
        done[rim & (mask > 0)] = colours[counts.argmax()]
    return Image.fromarray(done)


def lift(im, row):
    if "lift" in row["style"]:
        im.paste(lifted(im, row["style"]["lift"]))
    return put(im, row)


# ---- words cut across images ----

def stack(a, b, low=112):
    return (168, 2 * low), {a: ((0, 0), a), b: ((0, low), a)}


# name -> (background or None, canvas size, tile -> (place, palette), wipes on the canvas, lift name)
SCENES = {
    "slam1": (None, (168, 224), {"70199_03": ((0, 0), "70199_03"), "70199_04": ((0, 72), "70199_03"),
                                 "70199_02": ((0, 144), "70199_03")}),
    "slam2": (None, *stack("70759_12", "70759_16")),
    "slam3": (None, (168, 224), {"70877_28": ((0, 0), "70877_21"), "70877_21": ((0, 112), "70877_21")}),
    "cho": ("74586_01", (320, 224), {"74586_00": ((0, 0), "74586_00")}),
    "mp": ("74586_01", (320, 224), {"74586_02": ((224, 152), "74586_00")}),
    "cho2": ("70473_00", (320, 224), {"70473_01": ((15, 12), "70473_01")}),
    "mp2": ("70473_00", (320, 224), {"70473_02": ((226, 148), "70473_02")}),
    "police": (None, (128, 112), {"70817_02": ((0, 0), "70817_04"), "70817_03": ((0, 64), "70817_04")}),
    "poofbig": (None, (200, 152), {"70936_10": ((0, 0), "70936_04"), "70936_07": ((0, 56), "70936_04")}),
    "poofmid": (None, (152, 112), {"70936_09": ((0, 0), "70936_04"), "70936_04": ((80, 0), "70936_04"),
                                   "70936_12": ((112, 0), "70936_04")}),
    "flop": (None, (120, 96), {"74289_05": ((0, 0), "74289_04"), "74289_04": ((64, 0), "74289_04")}),
}


def scene(im, row):
    name = row["style"]["scene"]
    back, size, places = SCENES[name]
    if back:
        whole = gfx.picture(back)
    else:
        whole = Image.new("RGBA", size)
        if name.startswith("poof") or name in ("flop", "police"):
            for k, (at, pal) in places.items():
                whole.paste(gfx.picture(k, pal), at)
    if name == "police":
        whole.paste((255, 255, 255, 255), (39, 52, 80, 72))  # the sign's face
    if name.startswith("poof"):
        whole = lifted(whole, "poof")
    if name == "flop":
        whole.paste((0, 0, 0, 0), (0, 0, 76, 96))
    put(whole, row)
    (x, y), _ = places[row["img"]]
    return whole.crop((x, y, x + im.width, y + im.height))


# ---- odds ----

def hearted(im, row):
    pic, (x, y) = layer(row, gfx.rect(row["box"], im))
    stamp(im, pic, (x, y))
    d = ImageDraw.Draw(im)
    cx, cy = x + pic.width + 7, y + pic.height // 2
    pts = [(cx - 6, cy - 2), (cx - 4, cy - 5), (cx - 2, cy - 5), (cx, cy - 2), (cx + 2, cy - 5), (cx + 4, cy - 5),
           (cx + 6, cy - 2), (cx, cy + 6)]
    d.polygon(pts, fill=gfx.colour(row["style"]["fill"]), outline=gfx.colour(row["style"]["stroke"].split(",")[1]))
    return im


# where each pair of kana sits: the middle of the first letter, then of the second
PAIRS = {
    "78671_03": [((8, 61), (27, 75)), ((64, 15), (75, 37)), ((130, 53), (117, 73))],
    "78671_04": [((46, 11), (32, 32)), ((64, 31), (76, 55)), ((112, 23), (127, 43)), ((41, 62), (60, 72)),
                 ((9, 78), (28, 92)), ((131, 71), (118, 91))],
    "78671_05": [((15, 38), (26, 59)), ((64, 23), (51, 44)), ((104, 14), (108, 32)), ((175, 26), (172, 47)),
                 ((84, 43), (96, 67)), ((131, 37), (146, 57)), ((60, 76), (78, 86)), ((120, 70), (115, 91)),
                 ((29, 92), (47, 106)), ((150, 83), (137, 104))],
}


def sucks(im, row):
    """Each little pair of kana becomes one small word, along the line from its first letter to its second."""
    out = Image.new("RGBA", im.size)
    for top, low in PAIRS[row["img"]]:
        cx, cy = (top[0] + low[0]) / 2, (top[1] + low[1]) / 2
        turn = -np.degrees(np.arctan2(low[1] - top[1], low[0] - top[0]))
        turn = turn + 180 if turn < -90 else turn - 180 if turn > 90 else turn  # never upside down
        pic, _ = layer(words(row, turn=str(round(turn)), size="22"), (0, 0, 60, 60))
        stamp(out, pic, (max(0, min(im.width - pic.width, round(cx - pic.width / 2))),
                         max(0, min(im.height - pic.height, round(cy - pic.height / 2)))))
    return out
