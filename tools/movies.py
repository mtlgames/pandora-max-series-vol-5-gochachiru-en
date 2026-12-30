"""English text in the movies (.STR): only the 16x16 blocks a change touches are written again (see mdec.py).

    python -X utf8 tools/movies.py [NAME ..]                   draw them; result kept in work/movies/ until a source changes
    python -X utf8 tools/movies.py sheet NAME OUT.png F F ..   those frames of the original over the English, x2

The credits are here, every other movie in tools/movie_<name>.py (class Film): `wanted()` gives the frames it changes, `draw(i)` one frame's new planes. Needs ffmpeg on PATH.
"""
import functools
import hashlib
import importlib
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mdec  # noqa: E402

TREE = ROOT / "work/disc/tree"
WORK = ROOT / "work/movies"


def table(name):
    rows = [line.split("\t") for line in (ROOT / f"tbl/{name}.tsv").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")]
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def planes(name, w, h):
    """Every frame of the original decoded: (frames, w*h*3/2) bytes, Y then Cb then Cr."""
    path = WORK / f"{name}.yuv"
    if not path.exists():
        from skill import SKILL
        WORK.mkdir(parents=True, exist_ok=True)
        raw, part = WORK / f"{name}.2352", WORK / f"{name}.part"
        subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/str2352.py", str(TREE / f"{name}.STR"), str(raw)],
                       check=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "psxstr", "-i", str(raw), "-an", "-fps_mode", "passthrough",
                        "-pix_fmt", "yuvj420p", "-f", "rawvideo", str(part)], check=True)
        raw.unlink()
        part.replace(path)
    return np.memmap(path, np.uint8, "r").reshape(-1, w * h * 3 // 2)


@functools.cache
def font(name, size):
    return ImageFont.truetype(str(ROOT / "fonts" / name), size)


def ycc(rgb):
    return np.asarray(Image.new("RGB", (1, 1), rgb).convert("YCbCr"))[0, 0].astype(float)


class Movie:
    name, w, h = "", 320, 240
    trim_from = None  # see mdec.splice: for a movie whose frames have no room for its text

    def __init__(self):
        self.film = planes(self.name, self.w, self.h)

    def split(self, flat):
        n, c = self.w * self.h, self.w * self.h // 4
        return (np.array(flat[:n], float).reshape(self.h, self.w), np.array(flat[n:n + c], float).reshape(self.h // 2, -1),
                np.array(flat[n + c:], float).reshape(self.h // 2, -1))

    def frame(self, i):
        return self.split(self.film[i])

    def put(self, img, mask, rgb):
        """Lay a colour over the planes through a mask of 0..1."""
        small = mask.reshape(self.h // 2, 2, self.w // 2, 2).mean((1, 3))
        for plane, value, m in zip(img, ycc(rgb), (mask, small, small)):
            plane += (value - plane) * m

    def changed(self, i, img, least=10):
        """The macroblocks (stream order: down, then right) whose samples differ from the original's."""
        old = self.frame(i)
        out = {}
        for m in range((self.w // 16) * (self.h // 16)):
            x, y = m // (self.h // 16) * 16, m % (self.h // 16) * 16
            a = slice(y, y + 16), slice(x, x + 16)
            b = slice(y // 2, y // 2 + 8), slice(x // 2, x // 2 + 8)
            if max(np.abs(img[0][a] - old[0][a]).max(), np.abs(img[1][b] - old[1][b]).max(),
                   np.abs(img[2][b] - old[2][b]).max()) > least:
                out[m] = img[0][a], img[1][b], img[2][b]
        return out


class Ending(Movie):
    """The staff roll: white lines that climb one pixel a frame, over black and the right edge of the pictures."""
    name = "ENDING"
    ZERO, TOP, BOTTOM = 951, 8, 232  # roll row r is at screen row r - (i - ZERO); the lines show between TOP and BOTTOM
    PICTURE = 76, 164, 188  # its rows and right edge
    LEFT, CENTRE = 156, 246  # the Japanese was centred on 236; ten more keep English off the pictures

    def __init__(self):
        super().__init__()
        self.rows = table("credits")
        size = int(self.rows[-1]["bottom"]) + 260
        self.busy = np.zeros(size, bool)  # roll rows whose Japanese crosses the picture
        self.roll, self.rim = np.zeros((2, size, self.w))
        for r in self.rows:
            top, bottom = int(r["top"]), int(r["bottom"])
            self.busy[top - 3:bottom + 3] |= int(r["left"]) < self.PICTURE[2] + 4
            sizes = range(15 if r["kind"] == "h" else 13, 11, -1)
            f = next((f for f in (font("LilitaOne-Regular.ttf", s) for s in sizes)
                      if f.getlength(r["en"]) <= 2 * (self.w - 4 - self.CENTRE)), None)
            if not f:
                raise ValueError(f"credits: too wide: {r['en']}")
            at = (top + bottom) // 2 - 12
            for roll, stroke in ((self.roll, 0), (self.rim, 1)):
                im = Image.new("L", (self.w, 24))
                ImageDraw.Draw(im).text((self.CENTRE, 12), r["en"], font=f, fill=255, anchor="mm", stroke_width=stroke)
                roll[at:at + 24] = np.maximum(roll[at:at + 24], np.asarray(im) / 255)

        self.splash = self.redone_splash()

    # The sound ざばっ is lettered into the sixth picture: seen alone in frames 2560-2720, fading in and out around them.
    ALONE, FADES = range(2560, 2721, 20), (2490, 2790)
    SOUND = ((26, 108, 70, 146), (74, 84, 126, 120), (44, 141, 74, 160))  # boxes round its three letters

    def redone_splash(self):
        """(the still picture's planes, the change to them that makes the sound English)."""
        import cv2
        n = self.w * self.h
        still = self.split(np.median(self.film[list(self.ALONE)], 0))
        new = [p.copy() for p in still]
        inside = np.zeros((self.h, self.w), bool)
        for x0, y0, x1, y1 in self.SOUND:
            inside[y0:y1, x0:x1] = True
        cb, cr = (p.repeat(2, 0).repeat(2, 1) for p in still[1:])
        orange = (cr > 150) & (cb < 100) & (still[0] < 175)
        purple = (cb > 128) & (cr > 128) & (still[0] < 150)
        ink = cv2.dilate(((orange | purple) & inside).astype(np.uint8), np.ones((5, 5), np.uint8))
        for plane, size in zip(new, (n, n // 4, n // 4)):
            m = ink if size == n else ink[::2, ::2]
            plane[:] = cv2.inpaint(plane.astype(np.uint8), m, 3, cv2.INPAINT_TELEA)
        for stroke, rgb in ((3, (120, 50, 130)), (0, (225, 105, 20))):
            im = Image.new("L", (self.w, self.h))
            word = Image.new("L", (130, 50))
            ImageDraw.Draw(word).text((65, 25), "SPLASH", font=font("Bangers-Regular.ttf", 34), fill=255, anchor="mm",
                                      stroke_width=stroke)
            word = word.rotate(24, expand=True, resample=Image.BICUBIC)
            im.paste(word, (75 - word.width // 2, 118 - word.height // 2))
            self.put(new, np.asarray(im) / 255, rgb)
        return still, [b - a for a, b in zip(still, new)]

    def fade(self, i):
        """How much of the sixth picture shows in frame i: a mix of the pictures before and after it."""
        if self.ALONE[0] <= i <= self.ALONE[-1]:
            return 1.0
        part = slice(self.PICTURE[0] + 2, self.PICTURE[1] - 2), slice(4, 150)
        other = self.frame(self.FADES[0] - 40 if i < self.ALONE[0] else self.FADES[1] + 30)[0][part]
        a, b = self.splash[0][0][part] - other, self.frame(i)[0][part] - other
        return float(np.clip((a * b).sum() / (a * a).sum(), 0, 1))

    def wanted(self):
        return range(self.ZERO, self.ZERO + int(self.rows[-1]["bottom"]) + 4)

    def covered(self, i):
        """Screen rows of frame i under Japanese."""
        out = np.zeros(self.h, bool)
        at = np.arange(self.h) + i - self.ZERO
        ok = (at >= 0) & (at < len(self.busy))
        out[ok] = self.busy[at[ok]]
        return out

    def draw(self, i):
        img = self.frame(i)
        top, bottom, edge = self.PICTURE
        hid = self.covered(i)
        for plane, half in zip(img, (1, 2, 2)):
            black = 0 if half == 1 else 128
            plane[:, edge // half:] = black
            plane[:top // half, self.LEFT // half:] = plane[bottom // half:, self.LEFT // half:] = black
        # a picture row under a line: between the nearest frames before and after that show it
        for y in np.nonzero(hid[top:bottom])[0] + top:
            a = next(k for k in range(1, 60) if not self.covered(i - k)[y])
            b = next(k for k in range(1, 60) if not self.covered(i + k)[y])
            before, after = self.frame_row(i - a, y), self.frame_row(i + b, y)
            for plane, half, u, v in zip(img, (1, 2, 2), before, after):
                plane[y // half, self.LEFT // half:edge // half] = ((u * b + v * a) / (a + b))[self.LEFT // half:edge // half]
        if self.FADES[0] < i < self.FADES[1] and (much := self.fade(i)) > 0.03:
            for plane, change in zip(img, self.splash[1]):
                plane += change * much
                plane.clip(0, 255, out=plane)
        at = i - self.ZERO
        for roll, rgb in ((self.rim, (0, 0, 0)), (self.roll, (255, 255, 255))):
            mask = np.zeros((self.h, self.w))
            mask[self.TOP:self.BOTTOM] = roll[at + self.TOP:at + self.BOTTOM]
            self.put(img, mask, rgb)
        return img

    @functools.lru_cache(4096)  # noqa: B019  one object per process
    def frame_row(self, i, y):
        n, c, w = self.w * self.h, self.w * self.h // 4, self.w // 2
        f = self.film[i]
        return (f[y * self.w:(y + 1) * self.w].astype(float), f[n + y // 2 * w:n + (y // 2 + 1) * w].astype(float),
                f[n + c + y // 2 * w:n + c + (y // 2 + 1) * w].astype(float))


def names():
    """ENDING, and each tools/movie_<name>.py: a module with a class `Film(movies.Movie)`."""
    return ["ENDING", *sorted(p.stem[6:].upper() for p in (ROOT / "tools").glob("movie_*.py"))]


def movie_of(name):
    return Ending() if name == "ENDING" else importlib.import_module(f"movie_{name.lower()}").Film()


# ---- all frames of a movie ----

_job = {}


def _start(name):
    _job["movie"] = movie_of(name)
    _job["data"] = (TREE / f"{name}.STR").read_bytes()
    _job["frames"] = list(mdec.frames(_job["data"]))


def one(i):
    """(frame, new frame bytes or None, how much detail was dropped)."""
    movie, data = _job["movie"], _job["data"]
    new = movie.changed(i, movie.draw(i))
    if not new:
        return i, None, 0
    old = b"".join(data[o + 32:o + 32 + mdec.PAYLOAD] for o in _job["frames"][i][1])
    return i, *mdec.splice(old, movie.w // 16 * (movie.h // 16), new, len(old), movie.trim_from)


def redraw(name, only=None):
    """The movie's new bytes, same size and sectors."""
    _start(name)
    todo = [i for i in _job["movie"].wanted() if only is None or i in only]
    data, frames, drops = bytearray(_job["data"]), _job["frames"], []
    with ProcessPoolExecutor(6, initializer=_start, initargs=(name,)) as pool:
        for i, raw, drop in pool.map(one, todo, chunksize=16):
            if raw is None:
                continue
            drops.append(drop)
            chunks = frames[i][1]
            raw = raw.ljust(len(chunks) * mdec.PAYLOAD, b"\0")
            used = max(n for n in range(4, len(raw) + 4, 4) if raw[n - 4:n] != b"\0\0\0\0") if raw[-4:] == b"\0\0\0\0" else len(raw)
            for n, o in enumerate(chunks):
                data[o + 12:o + 16] = used.to_bytes(4, "little")
                data[o + 20:o + 28] = raw[:8]  # the STR header repeats the frame's
                data[o + 32:o + 32 + mdec.PAYLOAD] = raw[n * mdec.PAYLOAD:(n + 1) * mdec.PAYLOAD]
    print(f"{name}: {len(drops)} frames, detail dropped (median, most) {int(np.median(drops))}, {max(drops)}", flush=True)
    return bytes(data)


def patches(which=None):
    """{disc file: bytes} of every movie here, kept until a source file changes."""
    out = {}
    for name in which or names():
        key, own = hashlib.sha1(), ROOT / f"tools/movie_{name.lower()}.py"
        for path in [Path(__file__), ROOT / "tools/mdec.py", own if own.exists() else ROOT / "tbl/credits.tsv",
                     *sorted(ROOT.glob("fonts/*.ttf"))]:
            key.update(path.read_bytes())
        kept, mark = WORK / f"en/{name}.STR", WORK / f"en/{name}.sha1"
        if not (kept.exists() and mark.exists() and mark.read_text() == key.hexdigest()):
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(redraw(name))
            mark.write_text(key.hexdigest())
        out[f"{name}.STR"] = kept.read_bytes()
    return out


def sheet(name, out, wanted):
    """Original over English (decoded again from the new stream), side by side."""
    movie = movie_of(name)
    data = redraw(name, set(wanted))
    tmp = WORK / f"sheet_{name}.STR"
    tmp.write_bytes(b"".join(data[o - 8:o - 8 + mdec.SECTOR] for i in wanted for o in list(mdec.frames(data))[i][1]))
    from skill import SKILL
    subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/str2352.py", str(tmp), str(tmp) + ".raw"], check=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "psxstr", "-i", str(tmp) + ".raw", "-an", "-fps_mode", "passthrough",
                          "-pix_fmt", "yuvj420p", "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    new = np.frombuffer(raw, np.uint8).reshape(-1, movie.w * movie.h * 3 // 2)

    def picture(flat):
        y, cb, cr = movie.split(flat)
        parts = [Image.fromarray(y.astype(np.uint8))] + [Image.fromarray(p.astype(np.uint8)).resize((movie.w, movie.h))
                                                          for p in (cb, cr)]
        return Image.merge("YCbCr", parts).convert("RGB")
    im = Image.new("RGB", (len(wanted) * (movie.w + 4), movie.h * 2 + 4))
    for n, i in enumerate(wanted):
        im.paste(picture(movie.film[i]), (n * (movie.w + 4), 0))
        im.paste(picture(new[n]), (n * (movie.w + 4), movie.h + 4))
    im.save(out)


def main(argv):
    if argv[:1] == ["sheet"]:
        return sheet(argv[1], argv[2], [int(a) for a in argv[3:]])
    patches(argv)


if __name__ == "__main__":
    import movies  # so that a movie_*.py module and this script share one Movie class
    movies.main(sys.argv[1:])
