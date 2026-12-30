"""Custom drawing for gfx/saves.tsv.

pix      gfx_system's pixel lettering (memory card conversion, shop words, Yes / No).
wood     lettering on a textured panel: ink inside `area` is inpainted, then the label is drawn. Ink is a blue
         channel over 0x30 (the brown grain never reaches it) or, with keep=#rrggbb,.., any other colour.
flowers  pix over the flowered Yes / No panel, after rebuilding the pattern under the Japanese.
"""
import cv2
import numpy as np
from PIL import Image

import gfx
from gfx_system import pix  # noqa: F401  used through custom=pix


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
        # nearest kept pixel inside the panel: a smooth inpaint would drag in the black frame
        good = np.argwhere(kept & inside)
        for j, i in np.argwhere(~kept & inside):
            near = good[((good - (j, i)) ** 2).sum(axis=1).argmin()]
            im.putpixel((int(i), int(j)), im.getpixel((int(near[1]), int(near[0]))))
    else:
        mask[y:y + h, x:x + w] = (rgb[y:y + h, x:x + w, 2] > 0x30) * 255
        mask = cv2.dilate(mask, np.ones((3, 3), "uint8"))
        im.paste(Image.fromarray(cv2.inpaint(rgb, mask, 3, cv2.INPAINT_TELEA)).convert("RGBA"), (0, 0))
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
