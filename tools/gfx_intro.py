"""Custom drawing for gfx/intro.tsv: one line of text centred over its pieces, this image's share of it.

strip   white narration in the dialogue letters with a black shadow.
motto   the red words, 32 px high.
"""
from PIL import Image, ImageDraw

import gfx


def share(im, row, mask, fill, shadow, drop):
    """Paste `mask`, centred in the whole line (`width=`), shifted by this piece's `off=`."""
    width, off = int(row["style"]["width"]), int(row["style"]["off"])
    if mask.width + drop > width:
        raise ValueError(f"{row['text']!r} is {mask.width + drop} px, line is {width}")
    at = ((width - mask.width - drop) // 2 - off, (im.height - mask.height - drop) // 2)
    im.paste(Image.new("RGBA", mask.size, gfx.colour(shadow)), (at[0] + drop, at[1] + drop), mask)
    im.paste(Image.new("RGBA", mask.size, gfx.colour(fill)), at, mask)
    return im


def strip(im, row):
    f = gfx.GameFont()
    mask = Image.new("L", (f.getlength(row["text"]), 15), 0)
    f.draw(mask, 0, 0, row["text"])
    return share(im, row, mask, "#ffffff", "#000000", 1)


def motto(im, row):
    f = gfx.font("sans-cond-b", 19)
    box = f.getbbox("Ayg")
    mask = Image.new("L", (int(f.getlength(row["text"])) + 1, box[3] - box[1]), 0)
    d = ImageDraw.Draw(mask)
    d.fontmode = "1"
    d.text((0, -box[1]), row["text"], font=f, fill=255)
    return share(im, row, mask, "#ff0000", "#000000", 2)
