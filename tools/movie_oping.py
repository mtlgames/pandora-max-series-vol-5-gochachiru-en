"""OPING.STR: the "under construction" sign. It stands still, in front of everything, in three shots."""
import functools

import cv2
import numpy as np
from PIL import Image, ImageDraw

import movies

W, H = 320, 240
SHOTS = range(644, 681), range(720, 800), range(957, 980)
REF = 650
# the board inside its olive frame, clockwise from the top left
BOARD = np.float32([(189.3, 173.0), (290.4, 135.6), (303.6, 176.9), (202.4, 213.0)])
BIG = 4  # the English is drawn this many times larger on a flat board, then laid on the tilted one


class Film(movies.Movie):
    name, w, h = "OPING", W, H
    trim_from = 0  # a few frames fill their sectors: room comes out of the picture's busiest blocks before the letters'

    def wanted(self):
        return [i for shot in SHOTS for i in shot]

    @functools.cached_property
    def sign(self):
        """(planes of the reference frame with the sign lettered anew, where they differ)"""
        img = self.frame(REF)
        inside = np.zeros((H, W), np.uint8)
        cv2.fillConvexPoly(inside, np.int32(np.rint(BOARD * 16)), 1, cv2.LINE_8, 4)
        inside = cv2.erode(inside, np.ones((3, 3), np.uint8)).astype(bool)
        cb, cr = (p.repeat(2, 0).repeat(2, 1) for p in img[1:])
        red = cv2.dilate((inside & (cr > 156)).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        paper = inside & ~red
        # the yellow and white stripes: find their slant, then paint each band right across the letters
        ys, xs = np.nonzero(inside)
        known = paper[ys, xs]
        best = None
        for angle in np.arange(0, 180, .5):
            a = np.radians(angle)
            band = np.rint(xs * np.cos(a) + ys * np.sin(a)).astype(int)
            band -= band.min()
            count = np.bincount(band[known], minlength=band.max() + 1)
            mean = np.bincount(band[known], cb[ys, xs][known], band.max() + 1) / np.maximum(count, 1)
            error = float(((cb[ys, xs][known] - mean[band[known]]) ** 2).mean())
            if best is None or error < best[0]:
                best = error, band
        band = best[1]
        out = [p.copy() for p in img]
        full = [img[0], cb, cr]
        painted = [p.copy() for p in full]
        for plane, new in zip(full, painted):
            values = np.full(band.max() + 1, np.nan)
            for k in np.unique(band[known]):
                values[k] = np.median(plane[ys, xs][known & (band == k)])
            have = np.nonzero(~np.isnan(values))[0]
            new[ys, xs] = np.interp(band, have, values[have])
        # the words, on a flat board of the same size
        width = int(round(float(np.linalg.norm(BOARD[1] - BOARD[0]))))
        height = int(round(float(np.linalg.norm(BOARD[3] - BOARD[0]))))
        flat = Image.new("L", (width * BIG, height * BIG))
        d = ImageDraw.Draw(flat)
        for text, size, y in (("UNDER", 19, .28), ("CONSTRUCTION", 19, .71)):
            face = "LiberationSansNarrow-Bold.ttf"
            f = movies.font(face, size * BIG)
            while f.getlength(text) > (width - 8) * BIG:
                size -= 1
                f = movies.font(face, size * BIG)
            d.text((width * BIG / 2, height * BIG * y), text, font=f, fill=255, anchor="mm")
        corners = np.float32([(0, 0), (width, 0), (width, height), (0, height)])
        warp = cv2.getPerspectiveTransform(corners * BIG, BOARD * BIG)
        ink = cv2.warpPerspective(np.asarray(flat), warp, (W * BIG, H * BIG), flags=cv2.INTER_LINEAR)
        ink = cv2.resize(ink, (W, H), interpolation=cv2.INTER_AREA).astype(float) / 255 * inside
        colour = [float(np.median(p[inside & (cr > 190)])) for p in full]
        for new, value in zip(painted, colour):
            new += (value - new) * np.clip(ink * 1.15, 0, 1)
        out[0][inside] = painted[0][inside]
        small = inside.reshape(H // 2, 2, W // 2, 2).any((1, 3))
        for plane, new in zip(out[1:], painted[1:]):
            plane[small] = new.reshape(H // 2, 2, W // 2, 2).mean((1, 3))[small]
        return out, (inside, small, small)

    def draw(self, i):
        img = self.frame(i)
        new, where = self.sign
        for plane, other, mask in zip(img, new, where):
            plane[mask] = other[mask]
        return img
