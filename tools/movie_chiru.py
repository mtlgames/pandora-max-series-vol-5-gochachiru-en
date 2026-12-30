"""CHIRU.STR, Chiru-chan's drawing song: the title card (black, purple glow) and five sung lines on a blue band."""
import functools

import cv2
import numpy as np
from PIL import Image, ImageDraw

import movies

W, H = 320, 224
TITLE = range(212, 332)
LYRICS = range(455, 978)
BLACK, STILL = 440, 990  # no text, no band: over black, and the coloured picture
# (english, reference frame of the Japanese line, frames it may be on)
LINES = [("A ball of fire grew some hands", 525, range(455, 592)),
         ("Caught some fireflies in a net", 650, range(579, 706)),
         ("Bamboo leaves came drifting down", 760, range(692, 832)),
         ("Draw a mouth, and what do you know?", 860, range(820, 892)),
         ("It's Chiru-chan!", 920, range(882, 978))]
ROWS = slice(169, 189)  # where the Japanese is, outline included
TORCH = np.zeros(W, bool)
TORCH[24:61] = TORCH[258:297] = True
BLUE = 29.0, 255.0, 107.0  # the band: pure blue, its opacity growing downwards


def band(h):
    """Opacity of the blue band on each row of a plane h rows high."""
    y = (np.arange(h) + .5) * (H / h)
    return np.where(y < 189, np.clip((y - 171) * .031, 0, .52), 0)[:, None]


def rgb_layer(size, draw):
    """Coverage 0..1 of what `draw` paints, drawn 4x and scaled down."""
    im = Image.new("L", (size[0] * 4, size[1] * 4))
    draw(ImageDraw.Draw(im))
    return np.asarray(im.resize(size, Image.LANCZOS), float) / 255


def paint(layer, mask, rgb):
    """layer: (planes premultiplied, coverage). Lay a colour over it."""
    img, cover = layer
    small = mask.reshape(H // 2, 2, W // 2, 2).mean((1, 3))
    for plane, value, m in zip(img, movies.ycc(rgb), (mask, small, small)):
        plane *= 1 - m
        plane += value * m
    cover *= 1 - mask
    cover += mask


def empty():
    return [np.zeros((H, W)), np.zeros((H // 2, W // 2)), np.zeros((H // 2, W // 2))], np.zeros((H, W))


def over(img, layer, alpha):
    planes, cover = layer
    small = cover.reshape(H // 2, 2, W // 2, 2).mean((1, 3))
    for plane, top, c in zip(img, planes, (cover, small, small)):
        plane *= 1 - alpha * c
        plane += alpha * top


class Film(movies.Movie):
    name, w, h = "CHIRU", W, H
    trim_from = 0  # a few frames fill their sectors: room comes out of the picture's busiest blocks before the letters'

    def wanted(self):
        return [*TITLE, *LYRICS]

    # ---- title ----

    @functools.cached_property
    def title_layer(self):
        layer = empty()
        lilita = "LilitaOne-Regular.ttf"
        words = [("Chiru", 50, (62, 52), "lm", (225, 0, 45), 0),
                 ("-chan's", 23, (185, 57), "lm", (0, 0, 0), 0),
                 ("Drawing Song", 29, (282, 85), "rm", (250, 165, 35), 0)]

        def mask(text, size, at, anchor, grow):
            def draw(d):
                d.text((at[0] * 4, at[1] * 4), text, font=movies.font(lilita, size * 4), fill=255, anchor=anchor,
                       stroke_width=grow * 4, stroke_fill=255)
            im = rgb_layer((W, H), draw)
            # lean like the Japanese brush letters
            m = np.float32([[1, -.16, .16 * at[1]], [0, 1, 0]])
            return np.clip(cv2.warpAffine(im.astype(np.float32), m, (W, H)), 0, 1).astype(float)

        for text, size, at, anchor, _, _ in words:
            glow = mask(text, size, at, anchor, 4).astype(np.float32)
            glow = cv2.GaussianBlur(glow, (0, 0), 2.6)
            down = np.roll(glow, 5, 0)
            paint(layer, np.clip(np.maximum(glow, down * .8) * 1.15, 0, 1).astype(float) * .9, (118, 34, 128))
        for text, size, at, anchor, rgb, _ in words:
            paint(layer, mask(text, size, at, anchor, 0), rgb)
        return layer

    @functools.cached_property
    def title_ref(self):
        y = self.frame(260)[0][10:120, 56:300]
        return y, (y ** 2).sum()

    def title(self, i):
        img = self.frame(i)
        ref, norm = self.title_ref
        alpha = float(np.clip((img[0][10:120, 56:300] * ref).sum() / norm, 0, 1))
        alpha = 1.0 if alpha > .97 else alpha
        if alpha < .02:
            return img
        y, cb, cr = img
        big = [p.repeat(2, 0).repeat(2, 1) for p in (cb, cr)]
        ball = (y > 24) & (big[1] <= 129) & (big[0] >= 126)  # the fireball: white and blue, the title never is
        ball[:, 50:] = False
        ball = cv2.dilate(ball.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        area = np.zeros((H, W), bool)
        area[12:138, 42:306] = True
        clear = area & ~ball
        small = clear.reshape(H // 2, 2, W // 2, 2).all((1, 3))
        y[clear], cb[small], cr[small] = 0, 128, 128
        planes, cover = self.title_layer
        cover = np.where(ball, 0, cover)
        shown = cover.reshape(H // 2, 2, W // 2, 2).mean((1, 3))
        y[:] = y * (1 - alpha * cover) + alpha * planes[0] * ~ball
        for plane, top in zip((cb, cr), planes[1:]):
            full = self.title_layer[1].reshape(H // 2, 2, W // 2, 2).mean((1, 3))
            colour = np.divide(top, full, out=np.full_like(top, 128), where=full > 1e-3)
            plane += (128 + (colour - 128) * alpha - plane) * shown
        return img

    # ---- lyrics ----

    @functools.cached_property
    def chin(self):
        """The top edge of the white chin line in each column, from a frame where all of it is drawn."""
        y = self.frame(880)[0]
        xs, tops = [], []
        for x in range(92, 229):
            rows = np.nonzero(y[140:170, x] > 180)[0]
            if len(rows):
                xs.append(x)
                tops.append(rows.max() + 140 if rows.max() + 140 < 167 else rows.min() + 140)
        xs, tops = np.array(xs), np.array(tops, float)
        # the lower line of the two edges: fit the top edge, leaving out columns where other strokes are higher
        keep = np.ones(len(xs), bool)
        for _ in range(6):
            fit = np.polyfit((xs[keep] - 160) / 70, tops[keep], 4)
            keep = np.abs(np.polyval(fit, (xs - 160) / 70) - tops) < 2.5
        return xs, np.polyval(fit, (xs - 160) / 70)

    def plate(self, i):
        """Frame i as it would be with neither the Japanese nor the band."""
        black, still = self.frame(BLACK), self.frame(STILL)
        # the line drawing is gone at 881 and the picture comes up out of black
        t = float(i >= 900)
        if 881 <= i < 900:
            b, c = still[0][150:169, 40:280], self.frame(i)[0][150:169, 40:280]
            t = float(np.clip(np.median(c[b > 150] / b[b > 150]), 0, 1))
            t = 1.0 if t > .97 else t
        chin = np.zeros((H, W))
        if i < 881:
            y = self.frame(i)[0]
            yy = np.arange(H)
            for x, top in zip(*self.chin):
                probe = int(round(top + 1.5))
                if probe < 170 and y[probe, x] > 150 * (1 - t):
                    chin[:, x] = np.clip(yy - top + .5, 0, 1) * np.clip(top + 6.3 - yy, 0, 1) * (1 - t)
        return [p + (q - p) * t for p, q in zip(black, still)], chin

    def clean(self, i, beta=1.0):
        out, chin = self.plate(i)
        for plane, blue in zip(out, BLUE):
            plane += (blue - plane) * band(plane.shape[0]) * beta
        out[0] += (235 - out[0]) * chin  # the drawing's chin line stands on the band
        small = chin.reshape(H // 2, 2, W // 2, 2).mean((1, 3))
        for plane in out[1:]:
            plane += (128 - plane) * small
        return out

    @functools.cached_property
    def japanese(self):
        """Per line: where its letters are, and the frame that shows them."""
        out = []
        for _, ref, _ in LINES:
            clean = self.clean(ref)
            always = np.ones((H, W), bool)
            for i in (ref - 9, ref - 4, ref, ref + 5, ref + 11):
                y, cb, cr = self.frame(i)
                diff = np.abs(y - clean[0])
                chroma = np.maximum(np.abs(cb - clean[1]), np.abs(cr - clean[2])).repeat(2, 0).repeat(2, 1)
                always &= (diff > 40) | (chroma > 45)
            mask = np.zeros((H, W), np.uint8)
            mask[170:188, 28:294] = always[170:188, 28:294]
            mask = cv2.dilate(mask, np.ones((5, 5), np.uint8)).astype(bool)
            mask[:ROWS.start] = mask[ROWS.stop:] = False  # the dilation stays inside them
            out.append((mask, self.frame(ref)))
        return out

    def alphas(self, i):
        """How much of each Japanese line frame i holds."""
        clean, img = self.clean(i), self.frame(i)
        live = [k for k, (_, _, span) in enumerate(LINES) if i in span]
        if not live:
            return {}
        where = np.zeros((H, W), bool)
        for k in live:
            where |= self.japanese[k][0]
        where &= ~TORCH[None, :]
        cr = [p[2].repeat(2, 0).repeat(2, 1) for p in (clean, img)]
        basis = []
        for k in live:
            mask, ref = self.japanese[k]
            basis.append(np.r_[((ref[0] - clean[0]) * mask)[where],
                               ((ref[2].repeat(2, 0).repeat(2, 1) - cr[0]) * mask)[where]])
        basis = np.array(basis).T
        seen = np.r_[(img[0] - clean[0])[where], (cr[1] - cr[0])[where]]
        fit = np.linalg.lstsq(basis, seen, rcond=None)[0]
        out = {k: float(np.clip(v, 0, 1)) for k, v in zip(live, fit)}
        return {k: 1.0 if v > .9 else v for k, v in out.items() if v > .07}

    @functools.cached_property
    def lines(self):
        out = []
        for text, _, _ in LINES:
            def font(size):
                return movies.font("LilitaOne-Regular.ttf", size * 4)
            size = next(s for s in range(15, 9, -1) if font(s).getlength(text) <= 196 * 4)
            squeeze = 1.0
            if size < 14:
                size, squeeze = 14, 196 * 4 / font(14).getlength(text)
            layer = empty()
            for grow, rgb in ((5, (255, 255, 255)), (0, (205, 0, 20))):
                wide = int(W / squeeze) + 1
                im = Image.new("L", (wide * 4, H * 4))
                ImageDraw.Draw(im).text((wide * 2, 179 * 4), text, font=font(size), fill=255, anchor="mm",
                                        stroke_width=grow, stroke_fill=255)
                im = im.resize((round(wide * squeeze), H), Image.LANCZOS)
                flat = Image.new("L", (W, H))
                flat.paste(im, ((W - im.width) // 2, 0))
                paint(layer, np.asarray(flat, float) / 255, rgb)
            out.append(layer)
        return out

    def lyric(self, i):
        img = self.frame(i)
        alphas = self.alphas(i)
        if not alphas:
            return img
        first, last = i < 500, i > 940
        beta = max(alphas.values()) if first or last else 1.0
        mask = np.zeros((H, W), bool)
        for k in alphas:
            mask |= self.japanese[k][0]
        if first or last:  # the band has its own fade: read it off the blue between and beside the letters
            bare, full = self.clean(i, 0)[1], self.clean(i, 1)[1]
            seen = ~mask.reshape(H // 2, 2, W // 2, 2).any((1, 3))
            seen[:89] = seen[94:] = False
            seen[:, :31] = seen[:, 129:] = False
            seen &= np.abs(full - bare) > 20
            beta = float(np.clip(np.median((img[1] - bare)[seen] / (full - bare)[seen]), 0, 1))
        clean = self.clean(i, beta)
        # the torch bearers stand in front: keep what is neither background nor Japanese
        want = clean[0].copy()
        for k, a in alphas.items():
            letters, ref = self.japanese[k]
            want += (ref[0] - clean[0]) * letters * a
        torch = (np.abs(img[0] - want) > 55) & TORCH[None, :]
        torch[:178] = False
        mask &= ~torch
        small = mask.reshape(H // 2, 2, W // 2, 2).any((1, 3)) & ~torch.reshape(H // 2, 2, W // 2, 2).any((1, 3))
        for plane, under, m in zip(img, clean, (mask, small, small)):
            plane[m] = under[m]
        for k, a in alphas.items():
            planes, cover = self.lines[k]
            over(img, (planes, np.where(torch, 0, cover)), a)
        return img

    def draw(self, i):
        return self.title(i) if i in TITLE else self.lyric(i)
