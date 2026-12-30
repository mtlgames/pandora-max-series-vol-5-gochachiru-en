"""Custom drawing for gfx/saves.tsv.

pix      gfx_system's pixel lettering (memory card conversion, shop words, Yes / No).
wood     lettering on a textured panel: ink inside `area` gives way to speckle from its own row, then the label. Ink is a blue
         channel over 0x30 (the brown grain never reaches it) or, with keep=#rrggbb,.., any other colour.
flowers  pix over the flowered Yes / No panel, after rebuilding the pattern under the Japanese.
"""
import random

import cv2
import numpy as np
from PIL import Image

import gfx
from gfx_system import pix  # noqa: F401  used through custom=pix


def scatter(im, ink, good):
    """Each `ink` pixel takes a random `good` one close by in its own row (or the rows beside it): the grain's own
    speckle, with no smear or outline of the old letters. Seeded, so every build is the same."""
    pick, before = random.Random(1), im.copy()
    for j, i in np.argwhere(ink):
        near, reach = [], 8
        while len(near) < 6 and reach <= im.width:
            near = [(x, y) for y in (j, j - 1, j + 1) if 0 <= y < im.height
                    for x in range(max(0, i - reach), min(im.width, i + reach + 1)) if good[y, x] and (y == j or reach > 8)]
            reach *= 2
        if not near:
            near = [(int(x), int(y)) for y, x in np.argwhere(good)]
        x, y = near[pick.randrange(len(near))]
        im.putpixel((int(i), int(j)), before.getpixel((int(x), int(y))))


def wood(im, row):
    x, y, w, h = gfx.rect(row["style"].get("area", "all"), im)
    rgb = np.array(im.convert("RGB"))
    mask = np.zeros(rgb.shape[:2], "uint8")
    if "keep" in row["style"]:  # the plain mottled panel: everything but these background colours is lettering
        kept = np.zeros(rgb.shape[:2], bool)
        for c in row["style"]["keep"].split(","):
            kept |= (rgb == gfx.colour(c)[:3]).all(axis=2)
        inside = np.zeros_like(kept)
        inside[y:y + h, x:x + w] = True
        scatter(im, ~kept & inside, kept & inside)
    else:
        mask[y:y + h, x:x + w] = (rgb[y:y + h, x:x + w, 2] > 0x30) * 255
        ink = cv2.dilate(mask, np.ones((3, 3), "uint8")) > 0
        scatter(im, ink, ~ink & (rgb[:, :, 2] <= 0x30))
    if over := gfx.label(im, row):
        raise ValueError(f"{row['text']!r} is {over} px too big for its box")
    return im


def flowers(im, row):
    """Rebuild the `areas` (x,y,w,h;..) from the same phase of the pattern elsewhere in the panel: it repeats every
    20 px across and down, and at (10, 10). Then draw."""
    areas = [tuple(int(v) for v in a.split(",")) for a in row["style"]["areas"].split(";")]
    old = {(i, j) for x, y, w, h in areas for i in range(x, x + w) for j in range(y, y + h)}
    before = im.copy()
    steps = sorted(((10 * a, 10 * b) for a in range(-6, 7) for b in range(-6, 7) if (a + b) % 2 == 0),
                   key=lambda s: s[0] ** 2 + s[1] ** 2)
    for i, j in old:
        for dx, dy in steps:
            q = (i + dx, j + dy)
            if 5 <= q[0] < im.width - 5 and 5 <= q[1] < im.height - 5 and q not in old:
                im.putpixel((i, j), before.getpixel(q))
                break
        else:
            raise ValueError(f"nothing to copy for {(i, j)}")
    return pix(im, row)
