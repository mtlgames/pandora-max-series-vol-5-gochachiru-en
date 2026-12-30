"""Hand-drawn sounds of the sfx2 sectors: what gfx/sfx2.tsv cannot say in one label row.

custom=put     the row's box and text like a plain label, plus turn=DEGREES (the box is the finished, turned room)
custom=scene   scene=NAME: tiles drawn as one picture (a word cut across several images, or letters over a background)
custom=spiky   put, with short bristles around the outline
custom=candy   put, with slanted stripes (stripe=#colour) over the fill
custom=shout   the two lightning marks of 55821_14 and the call between them
custom=unpaint inpaint the lettering's own colour out of the art first, then put (mask=NAME)
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx

# name -> (background image or None, canvas size, tile -> its place on the canvas)
SCENES = {
    "kyaa": (None, (128, 72), {"55754_05": (0, 0), "55754_06": (64, 0)}),
    "rumble": (None, (192, 80), {"55924_05": (0, 0), "55924_07": (96, 0)}),
    "aah": (None, (96, 48), {"56474_58": (0, 0), "56474_59": (48, 0)}),
    "grah": (None, (112, 64), {"60428_48": (0, 0), "60428_49": (0, 32)}),
    "cho": ("55781_00", (320, 224), {"55781_01": (15, 12), "55781_02": (55, 12)}),
    "mp": ("55781_00", (320, 224), {"55781_03": (266, 148), "55781_04": (226, 148), "55781_05": (266, 180)}),
    "ch": ("56715_00", (320, 176), {"56715_01": (8, 11)}),
    "om": ("56715_00", (320, 176), {"56715_02": (58, 100)}),
    "p": ("56715_00", (320, 176), {"56715_03": (266, 112)}),
    "shelf": (None, (176, 104), {"56474_27": (0, 56), "56474_34": (64, 56), "56474_33": (72, 56),
                                 "56474_26": (88, 0)}),
}


def words(row, text=None, **style):
    keys = {**row["style"], **style}
    return {**row, "text": row["text"] if text is None else text, "style": keys}


def layer(row, box):
    """The row's lettering alone, fitted to the box after turning: a transparent picture and where it goes."""
    x, y, w, h = box
    turn = float(row["style"].get("turn", 0))
    c, s = abs(np.cos(np.radians(turn))), abs(np.sin(np.radians(turn)))
    pad = 2 * sum(int(row["style"][k].split(",")[0]) for k in ("stroke", "stroke2") if k in row["style"])
    name, sizes = row["style"].get("font", "bangers"), range(int(row["style"].get("size", 80)), 6, -1)
    for size in sizes:
        mask = gfx.text_mask(row["text"].split("|"), name, size, row["style"])
        a, b = mask.getbbox()[2] - mask.getbbox()[0] + pad, mask.getbbox()[3] - mask.getbbox()[1] + pad
        if a * c + b * s <= w + 1 and a * s + b * c <= h + 1:
            break
    pic = Image.new("RGBA", (a + 8, b + 8))
    flat = {k: v for k, v in row["style"].items() if k not in ("rotate", "align", "valign")}
    gfx.label(pic, {**row, "box": f"0,0,{a + 8},{b + 8}", "style": {**flat, "font": name, "size": str(size)}})
    if turn:
        pic = pic.rotate(turn, expand=True, resample=Image.BICUBIC)
    pic = pic.crop(pic.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox())
    pic.putalpha(pic.getchannel("A").point(lambda v: 255 if v >= 128 else 0))
    return pic, (x + (w - pic.width) // 2, y + (h - pic.height) // 2)


def stamp(im, pic, at):
    full = Image.new("RGBA", im.size)
    full.paste(pic, at)
    im.alpha_composite(full)


def put(im, row):
    stamp(im, *layer(row, gfx.rect(row["box"], im)))
    return im


def spiky(im, row):
    pic, (x, y) = layer(row, gfx.rect(row["box"], im))
    a = np.array(pic.getchannel("A"))
    d = ImageDraw.Draw(im)
    ink = gfx.colour(row["style"]["stroke"].split(",")[1])
    for edge in cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        pts = edge[:, 0]
        for i in range(0, len(pts), 8):
            t = pts[(i + 3) % len(pts)] - pts[i - 3]
            n = np.array([-t[1], t[0]]) / (np.hypot(*t) or 1)
            p = pts[i] + (x, y)
            d.line([tuple(p), tuple(p + n * 5)], fill=ink, width=1)
    stamp(im, pic, (x, y))
    return im


def candy(im, row):
    pic, at = layer(row, gfx.rect(row["box"], im))
    fill, other = gfx.colour(row["style"]["fill"]), gfx.colour(row["style"]["stripe"])
    px = pic.load()
    for j in range(pic.height):
        for i in range(pic.width):
            if (i + j) // 6 % 2 and px[i, j] == fill:
                px[i, j] = other
    stamp(im, pic, at)
    return im


def shout(im, row):
    d = ImageDraw.Draw(im)
    for line in ([(5, 14), (24, 45), (29, 37), (44, 61)], [(211, 11), (192, 46), (185, 38), (170, 60)]):
        d.line(line, fill=(255, 255, 255, 255), width=8, joint="curve")
        d.line(line, fill=gfx.colour(row["style"]["fill"]), width=4, joint="curve")
    return put(im, row)


# 57412_03's lettering, traced on a 5x view cropped at x 70: glyph outlines, and the wavy stroke of the groan
SMACK = [[(70, 80), (232, 52), (218, 140), (295, 250), (285, 310), (205, 275), (190, 305), (115, 270), (185, 140),
          (75, 130)],
         [(362, 25), (460, 40), (465, 170), (368, 145)],
         [(315, 245), (405, 255), (400, 360), (470, 395), (525, 385), (530, 445), (420, 475), (315, 375)],
         [(515, 385), (585, 385), (595, 448), (645, 448), (645, 500), (540, 512), (515, 470)],
         [(630, 330), (695, 325), (718, 455), (655, 465)],
         [(745, 435), (805, 435), (865, 460), (862, 485), (815, 540), (775, 522), (810, 472), (750, 468)]]
OWW = [(290, 480), (345, 500), (325, 545), (270, 590), (320, 610), (350, 640), (300, 730), (355, 718), (400, 660),
       (425, 690), (410, 765), (445, 758), (480, 690), (505, 700), (520, 740), (555, 675), (585, 690)]


def _green(a):
    r, g, b = (a[:, :, i].astype(int) for i in range(3))
    return (r < 90) & (g > 70) & (g < 190) & (b < 130) & (g - r > 40) & (g - b > 15)


def unpaint(im, row):
    a = np.array(im.convert("RGB"))
    mask = np.zeros(a.shape[:2], "uint8")
    if row["style"]["mask"] == "green":
        x, y, w, h = gfx.rect(row["style"]["area"], im)
        near = cv2.dilate(_green(a)[y:y + h, x:x + w].astype("uint8") * 255, np.ones((7, 7), "uint8"))
        mask[y:y + h, x:x + w] = near
    else:
        def real(points):
            return np.array([(70 + px / 5, py / 5) for px, py in points]).round().astype(int)

        if row["style"]["mask"] == "smack":
            cv2.fillPoly(mask, [real(p) for p in SMACK], 255)
            mask = cv2.dilate(mask, np.ones((5, 5), "uint8"))
        else:
            cv2.polylines(mask, [real(OWW)], False, 255, 13)
    done = Image.fromarray(cv2.inpaint(a, mask, 3, cv2.INPAINT_NS)).convert("RGBA")
    im.paste(done, (0, 0), Image.fromarray(mask))
    return put(im, row)


def scene(im, row):
    back, size, places = SCENES[row["style"]["scene"]]
    whole = gfx.picture(back) if back else Image.new("RGBA", size)
    if not back:
        for k, at in places.items():
            whole.paste(gfx.picture(k), at)
    name = row["style"]["scene"]
    if name == "shelf":
        d = ImageDraw.Draw(whole)
        for box, flat, text, style in (
                ((15, 68, 25, 24), "#d56262", "SALE", dict(fill="#ffffff", font="sans-cond-b", size="13", aa="0")),
                ((66, 68, 27, 25), "#ffffff", "EGGS", dict(fill="#e6834a", font="game")),
                ((147, 68, 17, 25), "#d56262", "BUY", dict(fill="#eee641", font="game", turn="-90"))):
            d.rectangle((box[0], box[1], box[0] + box[2] - 1, box[1] + box[3] - 1), fill=gfx.colour(flat))
            stamp(whole, *layer(words(row, text, **style), box))
    elif name == "kyaa":
        whole = Image.new("RGBA", size)
        spiky(whole, row)
    else:
        if not back:
            whole = Image.new("RGBA", size)
        put(whole, row)
    x, y = places[row["img"]]
    return whole.crop((x, y, x + im.width, y + im.height))
