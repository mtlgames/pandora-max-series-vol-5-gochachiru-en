"""gfx/tr_rubbish.tsv draws through the shared trailer code."""
from PIL import Image

from gfx_trailers import erase, logo, pane  # noqa: F401


def typed(im, row):
    """One letter tile of the caption script 3722 types out (もちろんそれも / 楽しいけれど). `box=` is the words' place on
    the screen, `at=` where this tile is put, `own=` the screen columns it draws: neighbours overlap. The tiles of も and
    れ come twice, so the first stays empty and the second holds the dots of both lines."""
    style = {k: v for k, v in row["style"].items() if k not in ("custom", "at", "own")}
    screen = pane(Image.new("RGBA", (320, 224), (0, 0, 0, 0)), {**row, "style": style})
    x, y = (int(v) for v in row["style"]["at"].split(","))
    a, b = (int(v) for v in row["style"]["own"].split(","))
    im.paste(screen.crop((a, y, b, y + im.height)), (a - x, 0))
    return im
