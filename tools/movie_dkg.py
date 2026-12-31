"""DKG.STR, the Dragon Knights Glorious trailer: eight captions over black, stills and sliding screens."""
import functools

import cv2
import numpy as np
from PIL import Image, ImageDraw

import movies

W, H = 320, 240
SERIF, BOLD = "LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf"
STORY = range(44, 148)
TOP1, BOTTOM1 = range(282, 428), range(348, 428)
FRIENDS = range(516, 570)
NUMBERS = range(570, 630)
FUN = range(630, 690)
TOP2, BOTTOM2 = range(690, 840), range(758, 840)
ORIGIN = range(846, 939)
PRICE, SALE, FLIGHT = range(1066, 1162), range(1162, 1268), range(1066, 1200)


# ---- layers: (colour planes times coverage, coverage) ----

def half(a):
    return a.reshape(H // 2, 2, W // 2, 2).mean((1, 3))


def mask_of(text, size, at, face, anchor="mm", grow=0, width=None, lean=0.0):
    """Coverage of a line of text, drawn 4x; width: the most it may take; lean: a slant, as in the Japanese."""
    def font(s):
        return movies.font(face, s * 4)
    while width and font(size).getlength(text) > width * 4 and size > 15:
        size -= 1
    squeeze = min(1.0, width * 4 / font(size).getlength(text)) if width else 1.0
    im = Image.new("L", (W * 8, H * 4))
    ImageDraw.Draw(im).text((W * 4, at[1] * 4), text, font=font(size), fill=255, anchor=anchor, stroke_width=grow,
                            stroke_fill=255)
    im = im.resize((round(W * 2 * squeeze), H), Image.LANCZOS)
    flat = Image.new("L", (W, H))
    flat.paste(im, (round(at[0] - W * squeeze), 0))
    out = np.asarray(flat, np.float32) / 255
    if lean:
        out = cv2.warpAffine(out, np.float32([[1, -lean, lean * at[1]], [0, 1, 0]]), (W, H))
    return np.clip(out, 0, 1).astype(float)


def layer(*coats):
    """coats: (mask, rgb), laid one over the other."""
    planes = [np.zeros((H, W)), np.zeros((H // 2, W // 2)), np.zeros((H // 2, W // 2))]
    cover = np.zeros((H, W))
    for mask, rgb in coats:
        for plane, value, m in zip(planes, movies.ycc(rgb), (mask, half(mask), half(mask))):
            plane *= 1 - m
            plane += value * m
        cover = cover * (1 - mask) + mask
    return planes, cover


def on(img, lay, alpha=1.0, window=None):
    """The planes with the layer over them; window: 0..1 per pixel, what of it shows."""
    planes, cover = lay
    seen = alpha * (window if window is not None else np.ones((H, W)))
    shade = cover * seen
    out = []
    for plane, top, s, c in zip(img, planes, (seen, half(seen), half(seen)), (shade, half(shade), half(shade))):
        out.append(plane * (1 - c) + top * s)
    return out


def black():
    return [np.zeros((H, W)), np.full((H // 2, W // 2), 128.0), np.full((H // 2, W // 2), 128.0)]


def blur(mask, sigma, gain):
    return np.clip(cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sigma) * gain, 0, 1).astype(float)


def rows(img, box, new):
    """img with the rows box[0]..box[1] taken from new."""
    a, b = box
    for plane, other, s in zip(img, new, (1, 2, 2)):
        plane[a // s:b // s] = other[a // s:b // s]
    return img


class Film(movies.Movie):
    name, w, h = "DKG", W, H
    trim_from = 0  # the frames fill their sectors: room comes out of the picture's busiest blocks before the letters'

    def wanted(self):
        out = set()
        for r in (STORY, TOP1, BOTTOM1, FRIENDS, NUMBERS, FUN, TOP2, BOTTOM2, ORIGIN, PRICE, SALE, FLIGHT):
            out.update(r)
        return sorted(out)

    # ---- the English ----

    @functools.cached_property
    def story(self):
        def m(**kw):
            return mask_of("The story is yours to make.", 27, (160, 121), SERIF, width=262, **kw)
        plain = layer((m(), (228, 55, 18)))
        glow = layer((blur(m(grow=9), 3.0, 1.5), (255, 250, 222)), (m(grow=3), (255, 246, 225)), (m(), (232, 75, 30)))
        return plain, glow

    @functools.cached_property
    def bars(self):
        def bar(text, x, y, anchor, width):
            return layer((mask_of(text, 19, (x, y), SERIF, anchor=anchor, width=width, lean=.25), (232, 232, 232)))
        return {"top1": bar("The drama of an adventure,", 14, 20, "lm", 230),
                "bottom1": bar("the freedom of an RPG", 304, 215, "rm", 196),
                "top2": bar("Battles, adventure, romance, minigames", 8, 21, "lm", 236),
                # this one lies across the foot of the screens, so it gets a shadow
                "bottom2": layer(*[(mask_of("You're sure to find your way to play!", 19, (307, 212), SERIF, anchor="rm",
                                            grow=g, width=254, lean=.25), c) for g, c in ((5, (0, 20, 0)), (0, (240,) * 3))])}

    @functools.cached_property
    def last_line(self):
        """The second scene's bottom line crosses the screens' foot and the green frame: its letters."""
        letters = np.ones((H, W), bool)
        for k in range(808, 833, 4):
            y, _, cr = self.frame(k)
            letters &= (y > 98) & (np.abs(cr.repeat(2, 0).repeat(2, 1) - 128) < 30)
        letters[:200] = letters[222:] = False
        letters[:, :48] = letters[:, 312:] = False
        return cv2.dilate(letters.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2)

    def bare(self, img):
        """The frame's planes without that line."""
        img = [p.copy() for p in img]
        mask = self.last_line
        small = (half(mask.astype(float)) > 0).astype(np.uint8)
        for plane, m, s in zip(img, (mask, small, small), (1, 2, 2)):
            new = cv2.inpaint(np.clip(plane, 0, 255).astype(np.uint8), m, 3, cv2.INPAINT_TELEA).astype(float)
            for row in range(207 // s, 222 // s + s - 1):  # the frame and the black under it run level
                new[row] = np.median(plane[row, :44 // s])
            plane[m > 0] = new[m > 0]
        return img

    def draw_last(self, i, img):
        lay = self.bars["bottom2"]
        cols = np.nonzero((img[0][214:221, 48:312] > 90).any(0))[0] + 48
        if i < 812:
            if not len(cols):
                return img
            f = float(np.clip((cols.max() - 53) / 253, 0, 1))
            shown = np.nonzero(lay[1].any(0))[0]
            edge = shown.min() + f * (shown.max() - shown.min() + 14)
            window = np.clip((edge - np.arange(W)) / 14, 0, 1) * np.ones((H, 1))
            return on(self.bare(img), lay, 1.0, window)
        jp = self.frame(816)[0][214:221]
        letters = jp > 60
        level = float(np.clip((img[0][214:221] * jp)[letters].sum() / (jp[letters] ** 2).sum(), 0, 1))
        if i < 832 or level > .93:
            return on(self.bare(img), lay)
        if level < .05:
            return img
        old = self.frame(816)
        en = on(self.bare(old), lay)
        for plane, new, ref, s in zip(img, en, old, (1, 2, 2)):
            u, v = 198 // s, 224 // s
            plane[u:v] += level * (new[u:v] - ref[u:v])
        return img

    @functools.cached_property
    def friends(self):
        out = []
        for text, y in (("Join your friends and", 111), ("become Dragon Knights!", 144)):
            def m(grow, text=text, y=y):
                return mask_of(text, 27, (160, y), BOLD, grow=grow, width=268)
            out += [(m(11), (255, 255, 255)), (m(1), (40, 120, 55))]
        return layer(*out)

    @functools.cached_property
    def numbers(self):
        out = []
        for text, y in (("A story of over 600,000 characters", 102), ("25 different endings", 135)):
            def m(grow, text=text, y=y):
                return mask_of(text, 23, (160, y), SERIF, grow=grow, width=296)
            out += [(blur(m(7), 1.0, 1.0) * .85, (15, 20, 12)), (m(1), (255, 255, 255))]
        return layer(*out)

    @functools.cached_property
    def fun(self):
        def m(grow):
            return mask_of("So many ways to have fun", 30, (160, 121), SERIF, grow=grow, width=290, lean=.18)
        return layer((blur(m(6), 1.2, 1.0) * .9, (105, 100, 225)), (m(1), (238, 232, 255)))

    @functools.cached_property
    def origin(self):
        """White, the white flash, the blue glow."""
        lines = (("The Pandora Max Series", 109), ("starts here", 137))

        def m(grow):
            return np.maximum(*[mask_of(t, 27, (160, y), SERIF, grow=grow, width=290) for t, y in lines])
        white = layer((m(1), (245, 245, 245)))
        flash = layer((blur(m(12), 3.2, 1.7), (175, 255, 255)), (m(2), (255, 255, 255)))
        glow = layer((blur(m(12), 3.2, 1.6), (0, 150, 215)), (m(5), (30, 185, 240)), (m(0), (235, 255, 255)))
        return white, flash, glow

    @functools.cached_property
    def prices(self):
        """For each of the two: blue on a white rim, and the white flash."""
        out = []
        for text in ("Only 1,980 yen", "On sale now!"):
            def m(grow, text=text):
                return mask_of(text, 33, (160, 122), BOLD, grow=grow, width=270)
            out.append((layer((m(8), (255, 255, 255)), (m(0), (15, 55, 190))),
                        layer((m(8), (255, 255, 255)), (m(0), (235, 240, 255)))))
        return out

    # ---- captions ----

    def ref_region(self, i, box):
        return rows(black(), box, self.frame(i))

    def draw_story(self, i):
        img, box = self.frame(i), (90, 148)
        plain, glow = self.story
        if i <= 72:
            seen = np.nonzero((img[0][95:145] > 40).any(0))[0]
            f = float(np.clip((seen.max() - 36) / 251, 0, 1)) if len(seen) else 0.0
            left, right = 24, 296
            edge = left + f * (right - left + 14)
            window = np.clip((edge - np.arange(W)) / 14, 0, 1) * np.ones((H, 1))
            return rows(img, box, on(black(), plain, 1.0, window))
        total = [self.frame(k)[0][95:145].sum() for k in (75, 120)]
        g = float(np.clip((img[0][95:145].sum() - total[0]) / (total[1] - total[0]), 0, 1))
        en = [a + (b - a) * g for a, b in zip(on(black(), plain), on(black(), glow))]
        if i < 136:
            return rows(img, box, en)
        # the dragon page comes up: what is left of the caption is what the page has not covered
        page = self.frame(150)[0][200:236, 0:60]
        left = 1 - float(np.clip(np.median(img[0][200:236, 0:60] / page), 0, 1))
        jp = self.ref_region(120, box)
        for plane, e, j, s in zip(img, en, jp, (1, 2, 2)):
            a, b = box[0] // s, box[1] // s
            plane[a:b] += left * (e[a:b] - j[a:b])
        return img

    def draw_bar(self, i, img, key, box, ref, span, rightwards):
        """A line of italic white on a black bar, wiped on, then gone with the scene."""
        lay = self.bars[key]
        a, b = box
        jp = self.frame(ref)[0][a:b]
        now = img[0][a:b]
        letters = jp > 40
        level = float((now * jp)[letters].sum() / (jp[letters] ** 2).sum())
        first, last = span
        cols = np.nonzero((now[4:-3] > 90).any(0))[0]
        cols = cols[(cols >= first - 2) & (cols <= last + 2)]
        wiping = i < ref and len(cols) and np.median(now) < 8
        if wiping:
            f = (cols.max() - first if rightwards else last - cols.min()) / (last - first)
            f = float(np.clip(f, 0, 1))
            shown = np.nonzero(lay[1].any(0))[0]
            left, right = shown.min(), shown.max()
            x = np.arange(W)
            edge = f * (right - left + 14)
            window = np.clip((left + edge - x if rightwards else x - right + edge) / 14, 0, 1) * np.ones((H, 1))
            return rows(img, box, on(black(), lay, 1.0, window))
        if i < ref:
            return rows(img, box, black()) if np.median(now) < 8 else img
        # it leaves with the fade to the next scene: fit frame = back + level * Japanese
        k = np.polyfit(jp[letters], now[letters], 1)[0]
        flat = float(np.median(now))
        level = float(np.clip(k if flat > 8 else level, 0, 1))
        if level < .05:
            return img
        en = on(black(), lay)
        old = self.ref_region(ref, box)
        for plane, e, j, s in zip(img, en, old, (1, 2, 2)):
            u, v = a // s, b // s
            plane[u:v] += level * (e[u:v] - j[u:v])
        return img

    def draw_friends(self, i):
        img, clean = self.frame(i), self.frame(515)
        full = self.frame(545)
        diff = np.maximum(np.abs(full[0] - clean[0]),
                          np.maximum(np.abs(full[1] - clean[1]), np.abs(full[2] - clean[2])).repeat(2, 0).repeat(2, 1))
        letters = np.zeros((H, W), np.uint8)
        letters[91:167, 24:296] = diff[91:167, 24:296] > 28
        letters = cv2.dilate(letters, np.ones((5, 5), np.uint8)).astype(bool)
        # it opens up from a flat strip
        tall = np.nonzero((np.abs(img[0] - clean[0])[85:175, 30:290] > 60).sum(1) > 6)[0]
        s = float(np.clip((tall.max() - tall.min() + 1) / 66, .08, 1)) if len(tall) and i < 530 else 1.0
        s = 1.0 if s > .93 else s
        small = letters.reshape(H // 2, 2, W // 2, 2).any((1, 3))
        for plane, under, m in zip(img, clean, (letters, small, small)):
            plane[m] = under[m]
        planes, cover = self.friends
        if s < 1:
            stretch = np.float32([[1, 0, 0], [0, s, 128 * (1 - s)]])

            def squash(p, k):
                m = stretch.copy()
                m[1, 2] /= k
                return cv2.warpAffine(p.astype(np.float32), m, (p.shape[1], p.shape[0])).astype(float)
            planes, cover = [squash(planes[0], 1), squash(planes[1], 2), squash(planes[2], 2)], squash(cover, 1)
        return on(img, (planes, cover))

    @functools.cached_property
    def glyphs(self):
        """The thin white letters that stand still while the screens slide under them."""
        dark, page = self.frame(625)[0], self.frame(571)[0]
        m = np.zeros((H, W), np.uint8)
        for a, b in ((93, 114), (123, 147)):
            thin = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_TOPHAT, np.ones((5, 5), np.uint8))
            m[a:b] = (thin[a:b] > 34) & (dark[a:b] > 100) & (page[a:b] > 150)
        for a, b in ((109, 114), (141, 150)):  # the strokes along the foot of the letters, faint on the page
            thin = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_TOPHAT, np.ones((5, 5), np.uint8))
            m[a:b] |= (thin[a:b] > 40) & (dark[a:b] > 110)
        return cv2.dilate(m, np.ones((3, 3), np.uint8))

    def draw_numbers(self, i):
        img = self.frame(i)
        small = (half(self.glyphs.astype(float)) > 0).astype(np.uint8)
        out = [cv2.inpaint(np.clip(p, 0, 255).astype(np.uint8), m, 4, cv2.INPAINT_TELEA).astype(float)
               for p, m in zip(img, (self.glyphs, small, small))]
        for plane, new, m in zip(img, out, (self.glyphs, small, small)):
            plane[m > 0] = new[m > 0]
        return on(img, self.numbers)

    @functools.cached_property
    def parchment(self):
        """The page under the flying letters: each pixel from the frames in which no letter is on it."""
        still = self.frame(680)
        stack, green = [], []
        for i in range(630, 686, 2):
            y, cb, cr = self.frame(i)
            y -= np.median(y[:50] - still[0][:50])
            stack.append((y, cb, cr))
            letters = (cb >= 119) | (cr >= 130)
            green.append(cv2.dilate(letters.astype(np.uint8), np.ones((3, 3), np.uint8)) == 0)
        green = np.array(green)
        out = []
        for k in range(3):
            seen = green.repeat(2, 1).repeat(2, 2) if k == 0 else green  # the masks are chroma's size
            none = (~seen.any(0)).astype(np.uint8)
            plane = np.ma.median(np.ma.array(np.array([s[k] for s in stack]), mask=~seen), axis=0).filled(0)
            out.append(cv2.inpaint(np.clip(plane, 0, 255).astype(np.uint8), none, 4, cv2.INPAINT_TELEA).astype(float))
        smooth = cv2.medianBlur(out[0].astype(np.uint8), 5).astype(float)
        out[0] = np.where(out[0] - smooth > 30, smooth, out[0])  # a few crumbs of white letter
        return out

    def draw_fun(self, i):
        img = self.frame(i)
        still = self.frame(680)
        ratio = float(img[0][:50].mean() / still[0][:50].mean())
        plate = [p.copy() for p in self.parchment]
        level = 1.0
        if i < 668:
            plate[0] += float(np.median(img[0][:50] - still[0][:50]))
        elif ratio < .97:
            level = ratio
            plate = [plate[0] * ratio, 128 + (plate[1] - 128) * ratio, 128 + (plate[2] - 128) * ratio]
        # only where there are letters
        off = np.abs(img[0] - plate[0]) > 9
        for k in (1, 2):
            off |= (np.abs(img[k] - plate[k]) > 5).repeat(2, 0).repeat(2, 1)
        off[:45] = off[195:] = False
        off = cv2.dilate(off.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        small = off.reshape(H // 2, 2, W // 2, 2).any((1, 3))
        for plane, under, m in zip(img, plate, (off, small, small)):
            plane[m] = under[m]
        planes, cover = self.fun
        alpha = float(np.clip((i - 632) / 26, 0, 1))
        if level < 1:
            planes = [planes[0] * level] + [128 * half(cover) + (p - 128 * half(cover)) * level for p in planes[1:]]
        return on(img, (planes, cover), alpha)

    @functools.cached_property
    def origin_refs(self):
        clean = self.frame(844)
        refs = [self.frame(k) for k in (888, 904, 930)]
        where = np.zeros((H, W), bool)
        for r in refs:
            where |= np.abs(r[0] - clean[0]) > 12
            for k in (1, 2):
                where |= (np.abs(r[k] - clean[k]) > 10).repeat(2, 0).repeat(2, 1)
        where[:75] = where[175:] = False
        return clean, refs, where

    def draw_origin(self, i):
        img = self.frame(i)
        clean, refs, where = self.origin_refs

        def vector(f):
            return np.r_[(f[0] - clean[0])[where], *[(f[k] - clean[k]).repeat(2, 0).repeat(2, 1)[where] for k in (1, 2)]]
        basis = np.array([vector(r) for r in refs]).T
        fit = np.linalg.lstsq(basis, vector(img), rcond=None)[0]
        fit = np.clip(fit, 0, None)
        if fit.sum() > 1:
            fit /= fit.sum()
        fit[fit < .06] = 0
        if not fit.any():
            return img
        out = [p.copy() for p in clean]
        for a, lay in zip(fit, self.origin):
            for plane, new, under in zip(out, on(clean, lay), clean):
                plane += a * (new - under)
        small = where.reshape(H // 2, 2, W // 2, 2).any((1, 3))
        spread = cv2.dilate(where.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
        drawn = spread.reshape(H // 2, 2, W // 2, 2).any((1, 3)) | small
        for plane, new, m in zip(img, out, (spread, drawn, drawn)):
            plane[m] = new[m]
        return img

    def wiped(self, i, lay, plate, first, last):
        """The price leaves from the left: how much of it the Japanese still has, as a window."""
        cols = np.nonzero((np.abs(self.frame(i)[0] - plate[0])[100:144] > 70).sum(0) > 1)[0]
        cols = cols[(cols >= first - 2) & (cols <= last + 2)]
        if not len(cols):
            return np.zeros((H, W))
        f = float(np.clip((last - cols.min()) / (last - first), 0, 1))
        if f > .97:
            return np.ones((H, W))
        shown = np.nonzero(lay[1].any(0))[0]
        x = np.arange(W)
        return np.clip((x - shown.max() + f * (shown.max() - shown.min() + 10)) / 10, 0, 1) * np.ones((H, 1))

    def draw_price(self, i):
        plate = self.frame(1270)
        img = plate
        if i < 1073:  # the logo page gives way to the picture
            bars = self.frame(i)[0][:30]
            u = 1 - float(np.clip(np.median(bars) / 248, 0, 1))
            img = [a + (b - a) * u for a, b in zip(self.frame(1060), plate)]
        if i >= 1073:  # take the plate only where the Japanese is, and leave the rest of the frame as it is
            img = self.frame(i)
            off = np.abs(img[0] - plate[0]) > 24
            for k in (1, 2):
                off |= (np.abs(img[k] - plate[k]) > 12).repeat(2, 0).repeat(2, 1)
            off = cv2.dilate(off.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
            small = off.reshape(H // 2, 2, W // 2, 2).any((1, 3))
            for plane, under, m in zip(img, plate, (off, small, small)):
                plane[m] = under[m]
        which = int(i >= 1162)
        blue, white = self.prices[which]
        start, full, flash = ((1074, 1096, 1100), (1166, 1198, 1204))[which]
        alpha = float(np.clip((i - start) / (full - start), 0, 1))
        window = None
        if which == 0 and i >= 1155:
            window = self.wiped(i, blue, plate, 49, 272)
        if which == 1 and i >= 1262:
            window = self.wiped(i, blue, plate, 54, 266)
        out = on(img, blue, alpha, window)
        s = float(np.clip(1 - abs(i - flash) / 6, 0, 1))
        if s:
            out = [a + (b - a) * s for a, b in zip(out, on(img, white, alpha, window))]
        return out

    def draw(self, i):
        if i in STORY:
            return self.draw_story(i)
        if i in FRIENDS:
            return self.draw_friends(i)
        if i in NUMBERS:
            return self.draw_numbers(i)
        if i in FUN:
            return self.draw_fun(i)
        if i in ORIGIN:
            return self.draw_origin(i)
        if i in FLIGHT or i in SALE:
            return self.draw_price(i)
        img = self.frame(i)
        for key, span, box, ref, extent, rightwards in (
                ("top1", TOP1, (5, 32), 380, (14, 244), False), ("bottom1", BOTTOM1, (202, 227), 400, (108, 306), True),
                ("top2", TOP2, (5, 34), 780, (8, 241), False)):
            if i in span:
                img = self.draw_bar(i, img, key, box, ref, extent, rightwards)
        return self.draw_last(i, img) if i in BOTTOM2 else img
