"""Custom drawing for gfx/shop.tsv.

header  gfx_system's: pix over the red flowers, the Japanese ink filled from around it.
pix     gfx_system's pixel lettering.
repeat  the `areas` (x,y,w,h;..) take the pixels `from=dx,dy` away (the window's pattern repeats), then pix.
"""
from gfx_system import header, pix  # noqa: F401  used through custom=


def repeat(im, row):
    dx, dy = (int(v) for v in row["style"]["from"].split(","))
    before = im.copy()
    for area in row["style"]["areas"].split(";"):
        x, y, w, h = (int(v) for v in area.split(","))
        for j in range(y, y + h):
            for i in range(x, x + w):
                im.putpixel((i, j), before.getpixel((i + dx, j + dy)))
    return pix(im, row)
