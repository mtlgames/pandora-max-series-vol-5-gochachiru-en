"""Text drawn as pictures: recipes in gfx/<group>.tsv, drawn over the player's own disc art. No original pixels here.

    python -X utf8 tools/gfx.py index                    tbl/tims.tsv: every TIM in DATA00.DAT with its copies
    python -X utf8 tools/gfx.py list SECTOR ..           the images of a VRAM pack and which recipes touch them
    python -X utf8 tools/gfx.py show IMG .. --out PNG    originals, enlarged and numbered (--zoom N, default 3)
    python -X utf8 tools/gfx.py preview GROUP [--out PNG] [--only IMG ..]   original beside English, enlarged
    python -X utf8 tools/gfx.py check [GROUP ..]         every recipe draws, fits and clears; no image is owned twice;
                                                         without names: every other image is in tbl/gfx_left.tsv,
                                                         looked at and left, with the reason

An image is SECTOR_INDEX, as in docs/re/graphics.md (5509_03); the same picture elsewhere is found by its hash and
patched with it. A recipe is one row per label, any number per image, drawn top to bottom:

    img <tab> clear <tab> text <tab> box <tab> style
    5509_03   0,0,96,16   New Game   0,0,96,16   font=sans-b size=13 fill=#ffffff stroke=1,#000000

clear: rectangles x,y,w,h[=FILL], separated by spaces; "all" is the whole image. FILL: #rrggbb, "none" (transparent),
  "at:x,y" (that pixel's colour), "inpaint" (smooth fill from the edges), "rows"/"cols" (each row/column takes the
  colour just outside the rectangle's left/top edge: gradients). Without FILL: transparent if the image has a
  transparent colour touching the rectangle, else the commonest colour on the rectangle's border.
text: "|" breaks lines; empty for a clear-only row. style: key=value words. font (sans-b, sans, sans-cond-b, serif-b,
  serif, impact, comic, bangers, round, hand, or game = this patch's own dialogue letters), size (omit: largest that
  fits), fill, stroke=W,#colour, stroke2=W,#colour (outside the first), shadow=dx,dy,#colour, align=l|c|r,
  valign=t|m|b, xscale=0.8, spacing=N (between lines), tracking=N, rotate=degrees, aa=0 (no smoothing).
pal=IMG in style (any row) borrows the palette of another image, for one that has none of its own.
custom=NAME in style calls NAME(image, row) of tools/gfx_<group>.py on the RGBA picture instead of drawing text.
"""
import argparse
import hashlib
import importlib
import struct
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import latin  # noqa: E402

GFX = ROOT / "gfx"
INDEX = ROOT / "tbl/tims.tsv"
LEFT = ROOT / "tbl/gfx_left.tsv"
DAT = ROOT / "work/disc/tree/DATA00.DAT"
FONTS = {"sans-b": "LiberationSans-Bold.ttf", "sans": "LiberationSans-Regular.ttf",
         "sans-cond-b": "LiberationSansNarrow-Bold.ttf", "serif-b": "LiberationSerif-Bold.ttf",
         "serif": "LiberationSerif-Regular.ttf", "impact": "Anton-Regular.ttf", "comic": "ComicNeue-Bold.ttf",
         "bangers": "Bangers-Regular.ttf", "round": "LilitaOne-Regular.ttf", "hand": "PatrickHand-Regular.ttf"}


# ---- TIMs ----

class Tim:
    """One picture: palette indices, its palette, and where the pixel bytes sit in DATA00.DAT."""

    def __init__(self, dat, at):
        magic, flags = struct.unpack_from("<II", dat, at)
        if magic != 0x10 or flags & 7 > 1:
            raise ValueError(f"no indexed TIM at {at:#x}")
        self.bpp = 8 if flags & 7 else 4
        p, self.clut = at + 8, None
        if flags & 8:
            size, _, _, cw, ch = struct.unpack_from("<I4H", dat, p)
            self.clut = struct.unpack_from(f"<{cw * ch}H", dat, p + 12)
            p += size
        _, self.vx, self.vy, words, self.h = struct.unpack_from("<I4H", dat, p)
        self.w = words * 2 * 8 // self.bpp
        self.at, self.size = p + 12, words * 2 * self.h
        self.raw = bytes(dat[self.at:self.at + self.size])
        self.hash = hashlib.sha1(self.raw).hexdigest()[:12] + (f"{hash_clut(self.clut)}" if self.clut else "")

    def pixels(self):
        return list(self.raw) if self.bpp == 8 else [n for b in self.raw for n in (b & 15, b >> 4)]


def hash_clut(clut):
    return hashlib.sha1(struct.pack(f"<{len(clut)}H", *clut)).hexdigest()[:4]


def rgba(word):
    """A PS1 colour; 0 is transparent."""
    r, g, b = ((word >> s & 31) * 255 // 31 for s in (0, 5, 10))
    return (r, g, b, 0 if word == 0 else 255)


def pack(dat, sector):
    """Offsets of the TIMs in a VRAM pack."""
    base, out = sector * 2048, []
    if dat[base:base + 4] != b"VRAM":
        return out
    while (off := struct.unpack_from("<I", dat, base + 4 + 4 * len(out))[0]) != 0xffffffff:
        out.append(base + off)
    return out


def index():
    dat = DAT.read_bytes()
    out = ["img\toffset\tw\th\tbpp\tpalette\thash"]
    for s in range(len(dat) // 2048):
        for i, at in enumerate(pack(dat, s)):
            try:
                t = Tim(dat, at)
            except ValueError:
                continue
            out.append(f"{s}_{i:02d}\t{at}\t{t.w}\t{t.h}\t{t.bpp}\t{int(bool(t.clut))}\t{t.hash}")
    INDEX.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(out) - 1} TIMs, {len({x.split(chr(9))[6] for x in out[1:]})} different")


@lru_cache(None)
def images():
    """img -> (offset, w, h, hash)."""
    rows = [line.split("\t") for line in INDEX.read_text(encoding="utf-8").splitlines()[1:]]
    return {r[0]: (int(r[1]), int(r[2]), int(r[3]), r[6]) for r in rows}


@lru_cache(None)
def data():
    import mmap
    f = DAT.open("rb")
    return mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)


@lru_cache(None)
def tim(img):
    return Tim(data(), images()[img][0])


def palette(img, lend=None):
    """The image's own palette, `lend`'s, or that of the nearest image before it in the pack (it shares one)."""
    t = tim(img)
    if lend:
        return tim(lend).clut
    if t.clut:
        return t.clut
    s, i = img.split("_")
    near = sorted((k for k in images() if k.startswith(s + "_")), key=lambda k: (int(k.split("_")[1]) > int(i),
                                                                                 abs(int(k.split("_")[1]) - int(i))))
    for k in near:
        if tim(k).clut and tim(k).bpp == t.bpp:
            return tim(k).clut
    return tuple(n * 0x421 * 31 // (2 ** t.bpp - 1) | 0x8000 for n in range(2 ** t.bpp))


def picture(img, lend=None):
    t, pal = tim(img), [rgba(c) for c in palette(img, lend)]
    im = Image.new("RGBA", (t.w, t.h))
    im.putdata([pal[p] if p < len(pal) else (255, 0, 255, 255) for p in t.pixels()])
    return im


# ---- recipes ----

def groups():
    return sorted(p.stem for p in GFX.glob("*.tsv"))


def recipes(group):
    """img -> its rows, in file order."""
    out = {}
    for n, line in enumerate((GFX / f"{group}.tsv").read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#") or line.startswith("img\t"):
            continue
        cells = line.split("\t")
        if len(cells) != 5:
            raise ValueError(f"gfx/{group}.tsv:{n}: {len(cells)} columns, want 5")
        img, clear, text, box, style = (c.strip() for c in cells)
        keys = dict(w.split("=", 1) for w in style.split())
        out.setdefault(img, []).append(dict(img=img, clear=clear, text=text, box=box, style=keys, group=group, line=n))
    return out


def colour(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def rect(s, im):
    return (0, 0, im.width, im.height) if s in ("all", "") else tuple(int(v) for v in s.split(","))


def clear(im, spec):
    where, _, fill = spec.partition("=")
    x, y, w, h = rect(where, im)
    px = im.load()
    inside = [(i, j) for j in range(max(0, y), min(im.height, y + h)) for i in range(max(0, x), min(im.width, x + w))]
    edge = [px[i, j] for i in range(x - 1, x + w + 1) for j in range(y - 1, y + h + 1)
            if (i in (x - 1, x + w) or j in (y - 1, y + h)) and 0 <= i < im.width and 0 <= j < im.height]
    if not edge:
        edge = [px[i, j] for i, j in inside if i in (x, x + w - 1) or j in (y, y + h - 1)]
    if fill == "none" or not fill and any(p[3] == 0 for p in edge):
        for p in inside:
            px[p] = (0, 0, 0, 0)
    elif fill.startswith("at:"):
        c = px[tuple(int(v) for v in fill[3:].split(","))]
        for p in inside:
            px[p] = c
    elif fill == "rows":
        for i, j in inside:
            px[i, j] = px[max(0, x - 1), j]
    elif fill == "cols":
        for i, j in inside:
            px[i, j] = px[i, max(0, y - 1)]
    elif fill == "inpaint":
        import cv2
        import numpy as np
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rectangle((x, y, x + w - 1, y + h - 1), fill=255)
        done = cv2.inpaint(np.array(im.convert("RGB")), np.array(mask), 4, cv2.INPAINT_TELEA)
        im.paste(Image.fromarray(done).convert("RGBA"), (0, 0), mask)
    else:
        c = colour(fill) if fill else Counter(edge).most_common(1)[0][0]
        for p in inside:
            px[p] = c


class GameFont:
    """The dialogue letters of tools/latin.py, for small labels."""

    def getlength(self, text):
        return sum(latin.WIDTH[c] + 1 for c in text)

    def draw(self, mask, x, y, text):
        for c in text:
            d = latin.bitmap(c)
            w = d[0] >> 4
            for j in range(15):
                for i in range(w):
                    if d[2 + j * ((w + 3) // 4) + i // 4] >> (6 - 2 * (i % 4)) & 3 == 1:
                        mask.putpixel((int(x) + i, int(y) + j), 255) if x + i < mask.width and y + j < mask.height else 0
            x += latin.WIDTH[c] + 1


@lru_cache(None)
def font(name, size):
    return GameFont() if name == "game" else ImageFont.truetype(str(ROOT / "fonts" / FONTS[name]), size)


def text_mask(lines, name, size, style):
    """Ink of the lines as an L mask with room for strokes, trimmed to its line box."""
    f = font(name, size)
    track, gap = float(style.get("tracking", 0)), int(style.get("spacing", 0))
    align = style.get("align", "c")
    widths = [sum(f.getlength(c) + track for c in s) - track if track else f.getlength(s) for s in lines]
    if name == "game":
        asc, high = 13, 15
    else:
        box = f.getbbox("Ag|")
        asc, high = 0, box[3] - box[1]
        top = box[1]
    out = Image.new("L", (int(max(widths) + 4), (high + gap) * len(lines) - gap + 4), 0)
    d = ImageDraw.Draw(out)
    if style.get("aa") == "0":
        d.fontmode = "1"
    for n, s in enumerate(lines):
        x = 1 + {"l": 0, "c": (max(widths) - widths[n]) / 2, "r": max(widths) - widths[n]}[align]
        y = 1 + n * (high + gap)
        if name == "game":
            f.draw(out, x, y, s)
        elif track:
            for c in s:
                d.text((x, y - top), c, font=f, fill=255)
                x += f.getlength(c) + track
        else:
            d.text((x, y - top), s, font=f, fill=255)
    if (sx := float(style.get("xscale", 1))) != 1:
        out = out.resize((max(1, round(out.width * sx)), out.height), Image.LANCZOS)
    return out


def grow(mask, n):
    """The mask widened by n pixels, round."""
    import cv2
    import numpy as np
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1)) if n > 1 else np.ones((3, 3), "uint8")
    return Image.fromarray(cv2.dilate(np.array(mask), kernel))


def label(im, row):
    """Draw one row's text. Returns the pixels it wanted beyond its box: 0 when it fits."""
    style = row["style"]
    x, y, w, h = rect(row["box"], im)
    lines = row["text"].split("|")
    strokes = [(int(n), colour(c)) for k in ("stroke", "stroke2") if k in style for n, c in [style[k].split(",")]]
    pad = sum(n for n, _ in strokes)
    name = style.get("font", "sans-b")
    size = int(style["size"]) if "size" in style else 15 if name == "game" else 0
    sizes = [size] if size else range(min(h, 96), 6, -1)
    for size in sizes:
        mask = text_mask(lines, name, size, style)
        box = mask.getbbox() or (0, 0, 1, 1)
        over = max(box[2] - box[0] + 2 * pad - w, box[3] - box[1] + 2 * pad - h, 0)
        if not over:
            break
    mask = mask.crop(box)
    if "rotate" in style:
        mask = mask.rotate(float(style["rotate"]), expand=True, resample=Image.BICUBIC)
    big = Image.new("L", (mask.width + 2 * pad, mask.height + 2 * pad), 0)
    big.paste(mask, (pad, pad))
    left = x + {"l": 0, "c": (w - big.width) // 2, "r": w - big.width}[style.get("align", "c")]
    top = y + {"t": 0, "m": (h - big.height) // 2, "b": h - big.height}[style.get("valign", "m")]
    layers, total = [], 0
    for n, c in strokes:
        total += n
        layers.insert(0, (grow(big, total), c))
    if "shadow" in style:
        dx, dy, c = style["shadow"].split(",")
        under = layers[0][0] if layers else big
        im.paste(Image.new("RGBA", big.size, colour(c)), (left + int(dx), top + int(dy)), under)
    for m, c in [*layers, (big, colour(style.get("fill", "#ffffff")))]:
        solid = Image.new("RGBA", big.size, c)
        at = im.crop((left, top, left + big.width, top + big.height))
        alpha = Image.composite(Image.new("L", big.size, 255), at.getchannel("A"), m.point(lambda v: 255 if v >= 110 else 0))
        # over nothing there is no blending: ink is whole or absent
        solid.putalpha(m)
        ground = Image.new("RGBA", big.size, c)
        ground.paste(at, (0, 0), at.getchannel("A"))
        ground = Image.alpha_composite(ground, solid)
        ground.putalpha(alpha)
        im.paste(ground, (left, top))
    return over


def quantize(img, im, lend=None):
    """Palette indices for the drawn picture; untouched pixels keep the index they had."""
    t, pal = tim(img), [rgba(c) for c in palette(img, lend)]
    old, before = t.pixels(), picture(img, lend)
    clear_index = next((n for n, c in enumerate(pal) if c[3] == 0), None)
    solid = [(n, c) for n, c in enumerate(pal[:2 ** t.bpp]) if c[3]]
    if not t.clut:  # `pal` is a guess, and the game may load another: stay with the indices the original drew with
        used = set(old)
        solid = [s for s in solid if s[0] in used] or solid
    seen, out = {}, []
    for n, (a, b) in enumerate(zip(before.getdata(), im.getdata())):
        if a == b or a[3] == 0 and b[3] < 128:
            out.append(old[n])
            continue
        if b[3] < 128:
            if clear_index is None:
                raise ValueError(f"{img}: no transparent colour: give the clear a FILL")
            out.append(clear_index)
            continue
        if b not in seen:
            seen[b] = min(solid, key=lambda s: sum(k * (p - q) ** 2 for k, p, q in zip((3, 6, 1), s[1], b)))[0]
        out.append(seen[b])
    return out


def draw(img, rows):
    """(RGBA in the image's own colours, palette indices, problems)."""
    lend = next((r["style"]["pal"] for r in rows if "pal" in r["style"]), None)
    im, bad = picture(img, lend), []
    for row in rows:
        for spec in row["clear"].split():
            clear(im, spec)
        if "custom" in row["style"]:
            im = getattr(importlib.import_module(f"gfx_{row['group']}"), row["style"]["custom"])(im, row) or im
        elif row["text"]:
            if over := label(im, row):
                bad.append(f"gfx/{row['group']}.tsv:{row['line']}: {img}: {row['text']!r} is {over} px too big for its box")
    index_ = quantize(img, im, lend)
    pal = [rgba(c) for c in palette(img, lend)]
    out = Image.new("RGBA", im.size)
    out.putdata([pal[p] for p in index_])
    return out, index_, bad


def encode(img, index_):
    return bytes(index_) if tim(img).bpp == 8 else bytes(a | b << 4 for a, b in zip(index_[::2], index_[1::2]))


def copies(img):
    """Every image in the archive with these pixels (and this palette)."""
    want = images()[img][3]
    return [k for k, v in images().items() if v[3] == want]


def patches(names=None):
    """(offset in DATA00.DAT, bytes) for the build: every copy of every drawn image."""
    out, owner = [], {}
    for group in names or groups():
        for img, rows in recipes(group).items():
            _, index_, bad = draw(img, rows)
            if bad:
                raise ValueError(bad[0])
            raw = encode(img, index_)
            for k in copies(img):
                if owner.setdefault(k, img) != img:
                    raise ValueError(f"{k} is drawn by {owner[k]} and {img}")
                out.append((tim(k).at, raw))
    return out


# ---- looking ----

def board(rows, out, zoom):
    """[(caption, [pictures])] on a checkerboard-free grey sheet, wrapped to 1600 px."""
    x = y = high = 0
    placed, limit = [], 1600
    for caption, pics in rows:
        w = max(sum(p.width * zoom + 8 for p in pics), 8 * len(caption))
        h = max(p.height for p in pics) * zoom + 20
        if x and x + w > limit:
            x, y, high = 0, y + high, 0
        placed.append((x, y, caption, pics))
        x, high = x + w + 8, max(high, h)
    sheet = Image.new("RGB", (max(a + max(sum(p.width * zoom + 8 for p in b), 80) for a, _, _, b in placed), y + high),
                      (96, 96, 112))
    d = ImageDraw.Draw(sheet)
    for x, y, caption, pics in placed:
        d.text((x + 2, y + 2), caption, fill=(255, 255, 0))
        for p in pics:
            p = p.resize((p.width * zoom, p.height * zoom), 0)
            sheet.paste(p, (x, y + 16), p)
            x += p.width + 8
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(out, sheet.size)


def check_group(group):
    """(problems, images it draws) of one recipe file."""
    bad, drawn = [], []
    for img, rows in recipes(group).items():
        if img not in images():
            bad.append(f"gfx/{group}.tsv: no image {img}")
            continue
        drawn.append(img)
        try:
            _, index_, more = draw(img, rows)
            bad += more
            if index_ == tim(img).pixels():
                bad.append(f"{img}: nothing changed")
        except Exception as e:  # noqa: BLE001  a recipe can go wrong in any way; name it and go on
            bad.append(f"gfx/{group}.tsv: {img}: {type(e).__name__}: {e}")
    return bad, drawn


def check(names):
    bad, owner = [], {}
    with ProcessPoolExecutor(max_workers=6) as pool:
        for more, drawn in pool.map(check_group, names or groups()):
            bad += more
            for img in drawn:
                for k in copies(img):
                    if owner.setdefault(k, img) != img:
                        bad.append(f"{k} is drawn as {owner[k]} and as {img}")
    if not names:
        looked = dict(line.split("\t") for line in LEFT.read_text(encoding="utf-8").splitlines()[1:])
        bad += uncovered(images(), owner, looked)
    print("\n".join(bad) or f"OK: {len(owner)} images")
    return bool(bad)


def uncovered(all_, drawn, looked):
    """Pictures nobody has accounted for: neither redrawn nor looked at and left (tbl/gfx_left.tsv), or both."""
    drawn = {all_[k][3] for k in drawn}
    left = {all_[k][3] for k in looked if k in all_}
    first = {}
    for k, v in all_.items():
        first.setdefault(v[3], k)
    return ([f"{k}: no recipe, and not in tbl/gfx_left.tsv" for h, k in first.items() if h not in drawn | left]
            + [f"{first[h]}: has a recipe, yet tbl/gfx_left.tsv leaves it" for h in sorted(drawn & left)]
            + [f"tbl/gfx_left.tsv: {k}: no reason given" for k, why in looked.items() if not why])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["index", "list", "show", "preview", "check"])
    p.add_argument("names", nargs="*")
    p.add_argument("--out")
    p.add_argument("--zoom", type=int, default=3)
    p.add_argument("--only", nargs="*")
    a = p.parse_args()
    if a.action == "index":
        return index()
    if a.action == "check":
        return check(a.names)
    if a.action == "list":
        done = {k: g for g in groups() for i in recipes(g) for k in copies(i)}
        for s in a.names:
            for k, v in images().items():
                if k.startswith(s + "_"):
                    print(k, f"{v[1]}x{v[2]}", f"{tim(k).bpp}bpp", "own palette" if tim(k).clut else "shared palette",
                          f"copies {len(copies(k))}", done.get(k, ""))
        return 0
    if a.action == "show":
        return board([(k, [picture(k)]) for k in a.names], a.out or "work/gfx/show.png", a.zoom)
    for group in a.names:
        rows = [(img, [picture(img, next((r["style"]["pal"] for r in rs if "pal" in r["style"]), None)), draw(img, rs)[0]])
                for img, rs in recipes(group).items() if not a.only or img in a.only]
        board(rows, a.out or f"work/gfx/{group}.png", a.zoom)
    return 0


if __name__ == "__main__":
    sys.exit(main())
