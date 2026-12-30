"""Custom drawing for gfx/entry.tsv (name entry windows).

plank  the Japanese ink (`ink=` colours, inside `areas=x,y,w,h;..`) takes the nearest other pixel of its own row,
       which keeps the wood grain; `from=IMG` starts from that image instead (same window, nothing over its
       mushrooms). Then gfx_system's pixel lettering, if the row has text.
split  one line across two sprites: lettered on a canvas `wide` px wide, of which this image shows the part from
       `part`. The window is cleaned first, as for plank.
"""
from PIL import Image

import gfx
from gfx_system import pix  # noqa: F401  also used through custom=pix


def clean(im, style):
    ink = {gfx.colour(c) for c in style["ink"].split(",")}
    if "from" in style:
        im = gfx.picture(style["from"])
    before = im.copy()
    for area in style["areas"].split(";"):
        x, y, w, h = (int(v) for v in area.split(","))
        for j in range(y, y + h):
            keep = [i for i in range(im.width) if before.getpixel((i, j))[3] and before.getpixel((i, j)) not in ink]
            for i in range(x, x + w):
                if before.getpixel((i, j)) in ink:
                    im.putpixel((i, j), before.getpixel((min(keep, key=lambda k: abs(k - i)), j)))
    if "edge" in style:  # lettering ran onto the torn edge: x,y,w,h is rebuilt from the clean rows at `rows=top,n`
        x, y, w, h = (int(v) for v in style["edge"].split(","))
        top, n = (int(v) for v in style["rows"].split(","))
        for j in range(y, y + h):
            for i in range(x, x + w):
                im.putpixel((i, j), before.getpixel((i, top + (j - y) % n)))
    return im


def plank(im, row):
    im = clean(im, row["style"])
    return pix(im, row) if row["text"] else im


def split(im, row):
    style = row["style"]
    if "ink" in style:
        im = clean(im, style)
    canvas = Image.new("RGBA", (int(style["wide"]), im.height), (0, 0, 0, 0))
    pix(canvas, row)
    part = int(style["part"])
    im.alpha_composite(canvas.crop((part, 0, part + im.width, im.height)))
    return im
