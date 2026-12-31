"""Read the built disc back and compare it with the dump, without trusting what the build says it wrote.

    python -X utf8 tools/verify.py [IMAGE.bin]     default build/gochachiru_en.bin; exit 0 = all of this holds

- every file but DATA00.DAT, the EXE and the redrawn movies is the original's, byte for byte; the movies keep their size
- DATA00.DAT differs only in the two fonts, the images of gfx/*.tsv and the sectors of scripts
- the EXE differs only by names.asm, the names of script/exe.json and the boot script's locations of moved scripts
- the boot VM reaches the same scripts as in the original; in each, only listed strings, their pointer words, locations of
  moved scripts and the size word changed
- every English line is found through the pointers the game follows, ends with a zero, and has only known control codes
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive  # noqa: E402
import build  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import movies  # noqa: E402
import names  # noqa: E402
import units  # noqa: E402
from archive import BOOT, SECTOR, word  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXE, DAT = "SLPS_029.44", "DATA00.DAT"
BOOT_SIZE = 0x1b6c


def outside(old, new, spans):
    """Offsets (first of each changed run) where `new` differs from `old` outside the (start, end) spans."""
    bad, at = [], 0
    for a, z in [*sorted(spans), (len(old), len(old))]:
        a = min(a, len(old))
        if at < a and old[at:a] != new[at:a]:
            bad.append(next(n for n in range(at, a) if old[n] != new[n]))
        at = max(at, z)
    return bad


def pairs(old_exe, old, new_exe, new):
    """{original sector: (its block, new sector, new block)}, both discs' script graphs walked in step."""
    out = {}

    def add(a, ca, b, cb):
        size, now = word(old, a * SECTOR), word(new, b * SECTOR)
        if a in out or not 4 <= size <= ca * SECTOR:
            return
        if not 4 <= now <= cb * SECTOR:
            raise ValueError(f"s{a:05d}: {now} bytes at sector {b}, but {cb} sectors are loaded")
        out[a] = (old[a * SECTOR:a * SECTOR + size], b, new[b * SECTOR:b * SECTOR + now])
        todo.append(a)

    def walk(x, y):
        one, two = list(archive.children(x)), list(archive.children(y, len(new) // SECTOR))
        if len(one) != len(two):
            raise ValueError(f"{len(one)} loads, now {len(two)}")
        for (a, ca), (b, cb) in zip(one, two):
            add(a, ca, b, cb)

    todo = deque()
    walk(old_exe[BOOT:BOOT + BOOT_SIZE], new_exe[BOOT:BOOT + BOOT_SIZE])
    while todo:
        s = todo.popleft()
        try:
            walk(out[s][0], out[s][2])
        except ValueError as e:
            raise ValueError(f"s{s:05d}: {e}") from None
    gaps = {s: old[s * SECTOR:s * SECTOR + word(old, s * SECTOR)] for s in archive.GAPS if s not in out}
    refs = insert.descriptors({**{s: b[0] for s, b in out.items()}, **gaps})
    for s, was in gaps.items():  # outside the graph: where the locations that named it lead now
        to = {word(out[o][2], p) & 0xffffff for (t, _), places in refs.items() if t == s for o, p in places if o in out}
        if len(to) > 1:
            raise ValueError(f"s{s:05d}: loaded from sectors {to}")
        at = to.pop() if to else s
        out[s] = (was, at, new[at * SECTOR:at * SECTOR + word(new, at * SECTOR)])
    return out


def script(s, was, now, rows, us, places):
    """What is wrong with one script's new block."""
    bad = []
    spans = [(0, 4)] + [(p, p + 4) for p in places]
    for r in rows:
        spans.append((r["offset"], r["offset"] + r["max"]))
        spans += [(p, p + 4) for p in r["ptr"] + r["candidates"]]
    bad += [f"s{s:05d}+{at:#x} changed" for at in outside(was, now, spans)]
    kb = insert.keyboard(rows)
    want = {**insert.lay_out(us, []), **kb, **insert.ellipses(rows, kb)}
    for r in rows:
        raw = want.get(r["id"])
        if raw is None:
            continue
        if r["box"] == "pool" and not r["ptr"] and not r["candidates"] and len(raw) > r["max"]:
            continue  # insert.py: a leftover copy nothing points at stays Japanese
        there = lambda at: (now[at:at + len(raw) + 1] == raw + b"\0"  # noqa: E731
                            or len(raw) == r["max"] and now[at:at + len(raw)] == raw)
        ats = {word(now, p) for p in r["ptr"]}
        loose = {word(now, p) for p in r["candidates"]} if not ats else set()  # one of them is the table's cell
        if lost := [at for at in ats if not there(at)] or not ats and not any(map(there, loose | {r["offset"]})):
            at = lost[0] if ats else r["offset"]
            bad.append(f"{r['id']}: its pointer leads to {bytes(now[at:at + 24])!r}, not {raw[:24]!r}")
        if odd := [c for c in re.findall(rb"[\x81-\x9f\xe0-\xfc].|\^(.)", raw, re.S) if c and c not in KNOWN]:
            bad.append(f"{r['id']}: control codes {odd}")
    return bad


def codes():
    """The letters that follow ^ anywhere in the Japanese script."""
    out = set()
    for path in (ROOT / "script").glob("*.json"):
        for r in json.loads(path.read_text(encoding="utf-8")):
            out |= {c.encode() for c in re.findall(r"\^([!-~])", r["jp"])}
    return out


KNOWN = codes()


def main(argv):
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    image = Path(argv[0] if argv else ROOT / "build/gochachiru_en.bin").resolve()
    build.unpack()
    tree, bad = build.DISC / "tree", []
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="verify-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        subprocess.run([str(build.ISO_TOOLS / "dumpsxiso.exe"), "-x", str(tmp / "tree"), "-s", str(tmp / "layout.xml"),
                        str(image)], cwd=tmp, check=True, capture_output=True)
        files = {p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()}
        got = {p.relative_to(tmp / "tree").as_posix() for p in (tmp / "tree").rglob("*") if p.is_file()}
        if files != got:
            bad.append(f"files differ: {sorted(files ^ got)}")
        films = {f"{n}.STR" for n in movies.names()}
        same = 0
        for name in sorted(files & got):
            a, b = tree / name, tmp / "tree" / name
            if Path(name).name in films:
                if a.stat().st_size != b.stat().st_size:
                    bad.append(f"{name}: {a.stat().st_size} bytes, now {b.stat().st_size}")
            elif name not in (EXE, DAT):
                same += 1
                if build.sha1(a) != build.sha1(b):
                    bad.append(f"{name} changed")
        old_exe, old = (tree / EXE).read_bytes(), (tree / DAT).read_bytes()
        new_exe, new = (tmp / "tree" / EXE).read_bytes(), (tmp / "tree" / DAT).read_bytes()
        shutil.rmtree(tmp / "tree", ignore_errors=True)
    print(f"{same} files as on the dump, {len(films)} redrawn movies")

    listed = {path.stem: (rows, us) for path, rows, us in units.load()}
    blocks = pairs(old_exe, old, new_exe, new)
    olds = {s: bytes(b[0]) for s, b in blocks.items()}
    boot = old_exe[BOOT:BOOT + word(old_exe, BOOT)]
    places = {}
    for (s, _), refs in insert.descriptors({**olds, 0: boot}).items():
        for owner, p in refs:
            if blocks[s][1] != s:
                places.setdefault(owner, []).append(p)

    spans = [(s * SECTOR, (s + n) * SECTOR) for s, n in latin.FONTS.items()]
    images = 0
    for group in gfx.groups():
        for img in gfx.recipes(group):
            for k in gfx.copies(img):
                t = gfx.tim(k)
                spans.append((t.at, t.at + (t.w * t.h if t.bpp == 8 else t.w * t.h // 2)))
                images += 1
    moved = 0
    for s, (was, at, now) in blocks.items():
        if at == s:
            spans.append((s * SECTOR, s * SECTOR + max(len(was), len(now))))
        else:
            moved += 1
    bad += [f"{DAT}+{at:#x} (sector {at // SECTOR}) changed" for at in outside(old, new, spans)]
    lines = 0
    for s, (was, at, now) in sorted(blocks.items()):
        rows, us = listed.get(f"s{s:05d}", ([], []))
        lines += sum(1 for r in rows if r["en"])
        bad += script(s, was, now, rows, us, places.get(s, []))
    print(f"{DAT}: {images} images, {len(blocks)} scripts ({moved} moved), {lines} English lines read back")

    want = names.patch(old_exe)
    rows = listed["exe"][0]
    spans = [(r["offset"], r["offset"] + r["max"]) for r in rows]
    spans += [(BOOT + p, BOOT + p + 4) for p in places.get(0, [])]
    bad += [f"{EXE}+{at:#x} changed" for at in outside(bytes(want), new_exe, spans)]
    if len(old_exe) != len(new_exe):
        bad.append(f"{EXE}: {len(old_exe)} bytes, now {len(new_exe)}")
    for line in bad[:60]:
        print("BAD", line)
    print(f"{len(bad)} problems")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
