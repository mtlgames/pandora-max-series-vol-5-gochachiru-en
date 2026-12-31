"""Custom drawing for gfx/intro.tsv: one line of text centred over its pieces, this image's share of it.

strip   white narration in the dialogue letters with a black shadow.
motto   the red words, 32 px high.
"""
from PIL import Image, ImageDraw

import gfx


def share(im, row, mask, fill, shadow, drop):
    """Paste `mask`, centred in the whole line (`width=`, starting at `left=`), shifted by this piece's `off=`."""
    width, off = int(row["style"]["width"]), int(row["style"]["off"])
    left = int(row["style"].get("left", 0))
    if mask.width + drop > width:
        raise ValueError(f"{row['text']!r} is {mask.width + drop} px, line is {width}")
    at = (left + (width - mask.width - drop) // 2 - off, (im.height - mask.height - drop) // 2)
    im.paste(Image.new("RGBA", mask.size, gfx.colour(shadow)), (at[0] + drop, at[1] + drop), mask)
    im.paste(Image.new("RGBA", mask.size, gfx.colour(fill)), at, mask)
    return im


def strip(im, row):
    f = gfx.GameFont()
    gap = int(row["style"].get("gap", 1))
    if gap == 1:
        mask = Image.new("L", (f.getlength(row["text"]), 15), 0)
        f.draw(mask, 0, 0, row["text"])
    else:
        import latin
        text = row["text"]
        total = sum(latin.WIDTH[c] + gap for c in text)
        mask = Image.new("L", (max(total + 2, 1), 15), 0)
        x = 0
        for c in text:
            f.draw(mask, x, 0, c)
            x += latin.WIDTH[c] + gap
    return share(im, row, mask, "#ffffff", "#000000", 1)


def motto(im, row):
    f = gfx.font("sans-cond-b", 19)
    box = f.getbbox("Ayg")
    mask = Image.new("L", (int(f.getlength(row["text"])) + 1, box[3] - box[1]), 0)
    d = ImageDraw.Draw(mask)
    d.fontmode = "1"
    d.text((0, -box[1]), row["text"], font=f, fill=255)
    return share(im, row, mask, "#ff0000", "#000000", 2)
