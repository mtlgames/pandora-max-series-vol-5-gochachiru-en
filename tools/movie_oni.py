"""ONI.STR, the trailer of ONI Zero: English cues (tbl/oni_subs.tsv) in the black bars, two captions redrawn in place."""
import functools

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import movies

BARS = {"bottom": (128, 187), "top": (44, 12)}  # centre and baseline; 13 px ink stays in one row of macroblocks
BOX = slice(148, 174), slice(48, 208)  # where the two captions sit over the still
BARE = 2752, 2755, 2758  # frames between the captions
FULL = {"予価 1,980円": 2600, "鋭意制作中": 2880}  # a frame showing each at full strength


class Film(movies.Movie):
    name, w, h = "ONI", 256, 192
    trim_from = 6# these frames fill their sectors: room for a cue comes out of the picture's busiest blocks

    def __init__(self):
        super().__init__()
        self.cues = movies.table("oni_subs")
        for c in self.cues:
            c["first"], c["last"] = int(c["first"]), int(c["last"])

    def wanted(self):
        return sorted({i for c in self.cues for i in range(c["first"], c["last"] + 1)})

    @functools.cache  # noqa: B019  one object per process
    def mask(self, text, place):
        im = Image.new("L", (self.w, self.h))
        d = ImageDraw.Draw(im)
        if place == "still":
            f = movies.font("LiberationSerif-Bold.ttf", 14)
            d.text((128, 166), text, font=f, fill=255, anchor="ms")
        else:
            f = movies.font("LiberationSansNarrow-Bold.ttf", 13)
            d.text(BARS[place], text, font=f, fill=230, anchor="ms")
        if f.getlength(text) > 248:
            raise ValueError(f"oni: too wide: {text}")
        return np.asarray(im) / 255

    @functools.cached_property
    def bare(self):
        frames = [self.frame(i) for i in BARE]
        return [np.median([f[p] for f in frames], 0) for p in range(3)]

    def backdrop(self, img, keep):
        """The still without a caption, brought to this frame's fade: planes fitted outside `keep`."""
        out = []
        for p, (plane, bare) in enumerate(zip(img, self.bare)):
            box = BOX if p == 0 else tuple(slice(s.start // 2, s.stop // 2) for s in BOX)
            free = np.zeros(plane.shape, bool)
            free[box] = True
            free &= ~(keep if p == 0 else keep[::2, ::2] | keep[1::2, 1::2])
            x, y = bare[free], plane[free]
            ok = np.ones(x.size, bool)
            for _ in range(3):  # petals are left out of the fit
                a, b = np.polyfit(x[ok], y[ok], 1) if x[ok].std() > 1 else (1.0, float(np.median(y - x)))
                ok = np.abs(y - a * x - b) < 8
            out.append(bare * a + b)
        return out

    @functools.cache  # noqa: B019
    def caption(self, jp):
        """(pixels of the Japanese, its strength over the backdrop in the full frame, its luma)."""
        img = self.frame(FULL[jp])
        rough = np.zeros((self.h, self.w), bool)
        rough[BOX] = img[0][BOX] - self.bare[0][BOX] > 25
        back = self.backdrop(img, grow(rough, 5))
        diff = np.zeros((self.h, self.w))
        diff[BOX] = img[0][BOX] - back[0][BOX]
        ink = grow(diff > 14, 5)
        return ink, np.where(diff > 14, diff, 0), float(np.percentile(img[0][diff > 40], 95))

    def still(self, img, cue):
        ink, ref, luma = self.caption(cue["jp"])
        english = self.mask(cue["en"], "still")
        area = ink | grow(english > 0, 3)
        back = self.backdrop(img, area)
        strength = float(((img[0] - back[0]) * ref).sum() / (ref * ref).sum())
        if strength < 0.06:
            return
        strength = min(strength, 1.0)
        petal = (img[2] > back[2] + 12) & (img[2] > 134)  # red of a petal drifting past
        petal = petal.repeat(2, 0).repeat(2, 1)
        wipe = ink & ~petal
        img[0][wipe] = back[0][wipe]
        half = wipe[::2, ::2] | wipe[1::2, 1::2] | wipe[::2, 1::2] | wipe[1::2, ::2]
        for p in (1, 2):
            img[p][half] = back[p][half]
        m = english * strength * ~petal
        small = m.reshape(self.h // 2, 2, self.w // 2, 2).mean((1, 3))
        for plane, value, mm in zip(img, (luma, 128.0, 128.0), (m, small, small)):
            plane += (value - plane) * mm

    def draw(self, i):
        img = self.frame(i)
        for c in self.cues:
            if not c["first"] <= i <= c["last"]:
                continue
            if c["place"] == "still":
                self.still(img, c)
            else:
                self.put(img, self.mask(c["en"], c["place"]), (255, 255, 255))
        return img


def grow(mask, size):
    return np.asarray(Image.fromarray(mask).convert("L").filter(ImageFilter.MaxFilter(size))) > 0
