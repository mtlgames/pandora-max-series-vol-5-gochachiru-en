"""Draw every English line of the built disc with the game's own text renderer, and check where each page ends.

    python -X utf8 tools/cover.py run [--rom build/gochachiru_en.cue] [--jobs 4] [--only BOX,..]   draw, then check
    python -X utf8 tools/cover.py check                                                          the last run's logs

The text is read from the disc through the scripts' pointers (tools/verify.py), split into the pages the player sees and
put into the live text window at the place and width of its box (docs/boxes.tsv) by tools/debug/string_viewer.lua.
A page passes when it stops waiting for a button, its pen is on the line and pixel the layout says (a line the window
had to break by itself ends one row too low) and as many letters were drawn as it has. Every 150th page, and the fullest
page of each box, is shot for the eye: work/qa/cover/shots.tsv lists them.
Writes build/strings.tsv (id, address in DATA00.DAT) for textcover.py, a copy beside the logs.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import latin  # noqa: E402
import units  # noqa: E402
import verify  # noqa: E402
from archive import SECTOR, word  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/cover"
STRINGS = ROOT / "build/strings.tsv"
WIDE = {v: latin.WIDTH[k] for k, v in latin.CODES.items()}
LETTERS = set(WIDE)
CODE = re.compile(rb"\^(?:C[0-9a-fA-F]{6}|[AFGNRT]\d\d|P[CL]\d{3}|W\w{4}|w[0-9a-fA-F]{2}|[A-Za-z])")
ELSEWHERE = {"player", "card-title", "debug-menu"}  # names in the EXE, save titles for the console, the makers' menu
PER_RUN = 3000


def symbols(dat):
    """Widths of the game's own marks (lead bytes 81 and 82), from the font the viewer's scene loads."""
    font = dat[82 * SECTOR:(82 + latin.FONTS[82]) * SECTOR]
    for lead in (0x81, 0x82):
        for trail in (*range(0x40, 0x7f), *range(0x80, 0xfd)):
            offset = word(font, latin.slot((lead, trail)))
            if offset < len(font) - latin.POOL:
                WIDE.setdefault(bytes((lead, trail)), font[latin.POOL + offset] >> 4)


def places():
    """group -> (x, y, window width, rows)."""
    lines = [line.split("\t") for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf-8").splitlines()]
    at = {k: n for n, k in enumerate(lines[0])}
    out = {c[0]: tuple(int(c[at[k]]) for k in ("x", "y", "window", "rows")) for c in lines[1:]}
    out["nameplate"] = out["house"]
    return out


def walk(raw):
    """(code or character bytes) one by one, two bytes a step as the game reads them."""
    i = 0
    while i < len(raw):
        m = CODE.match(raw, i) if raw[i] == 0x5e else None
        piece = m[0] if m else raw[i:i + 2]
        yield piece
        i += len(piece)


def signed(digits):
    """The spacing byte of ^PCnnn as the game reads it: 255 is -1."""
    return (int(digits) + 128) % 256 - 128


class Page:
    def __init__(self, box, line=0, state=b""):
        self.box, self.raw, self.texts, self.known = box, bytearray(b"^m" * line + state), [], True
        self.x, self.line, self.count, self.gap = 0, line, 0, 1
        if m := re.search(rb"\^PC(\d{3})", state):
            self.gap = signed(m[1])

    def add(self, piece):
        if piece[:1] != b"^":
            wide = WIDE.get(bytes(piece), 15)
            self.x += wide + self.gap
            self.count += 1  # the game keeps a sprite for a space too
        elif piece == b"^m":
            self.x, self.line = 0, self.line + 1
        elif piece[:3] == b"^PC":
            self.gap = signed(piece[3:])
        elif piece[1:2] in b"NRAT":
            self.known = False
        elif piece[1:2] in b"GWwS":  # a string or speed the scene sets; waits
            self.known &= piece[1:2] != b"G"
            return
        self.raw += piece


def pages(messages):
    """The pages of messages [(box, first line, [(address, raw)])]."""
    out = []
    for box, line, parts in messages:
        page, state = Page(box, line), b""
        for address, raw in parts:
            fresh = True
            for piece in walk(raw):
                if piece in (b"^l", b"^L", b"^M"):
                    if page.count or not page.known:
                        out.append(page)
                    page = Page(box, 0, state)
                    continue
                if fresh:
                    page.texts.append(address)
                    fresh = False
                if piece[:3] == b"^PC":
                    state = bytes(piece)
                page.add(piece)
        if page.count or not page.known:
            out.append(page)
        elif page.texts and out:
            out[-1].texts += page.texts
    return out


def disc(image):
    """(messages, {id: address}) of the English on a built disc."""
    build.unpack()
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="cover-", ignore_cleanup_errors=True) as tmp:
        subprocess.run([str(build.ISO_TOOLS / "dumpsxiso.exe"), "-x", f"{tmp}/tree", "-s", f"{tmp}/layout.xml", str(image)],
                       cwd=tmp, check=True, capture_output=True)
        exe, dat = (Path(tmp, "tree", n).read_bytes() for n in (verify.EXE, verify.DAT))
    tree = build.DISC / "tree"
    symbols(dat)
    blocks = verify.pairs((tree / verify.EXE).read_bytes(), (tree / verify.DAT).read_bytes(), exe, dat)
    messages, listed = [], {}
    for path, _, us in units.load():
        if path.stem == "exe":
            continue
        _, sector, block = blocks[int(path.stem[1:])]
        last = None
        for u in us:
            if not u["en"] or u["box"] in ELSEWHERE:
                last = None
                continue
            r = u["rows"][0]
            ats = {word(block, p) for p in r["ptr"]} or {word(block, p) for p in r["candidates"]} | {r["offset"]}
            raw = next((s for at in sorted(ats, reverse=True) if at < len(block) and
                        text_of(s := bytes(block[at:block.find(b"\0", at)])) and (found := at)), None)
            if raw is None:
                print("no address on the disc:", u["id"], u["box"], u["en"][:60])
                last = None
                continue
            address = sector * SECTOR + found
            listed[u["id"]] = address
            if u["cont"] and last == u["box"]:
                messages[-1][2].append((address, raw))
            else:
                messages.append((u["box"], u["lines"] - u["first"] if u["first"] else 0, [(address, raw)]))
            last = u["box"]
    return messages, listed


def text_of(raw):
    """Has it our letters (and is it no leftover Japanese at a word that only looks like a pointer)?"""
    chars = [bytes(p) for p in walk(raw) if p[:1] != b"^"]
    return any(c in LETTERS for c in chars) and not any(b"\x82\x9f" <= c <= b"\x83\x96" or c >= b"\x88\x9f" for c in chars)


def run(rom, jobs, only):
    messages, listed = disc(rom.with_suffix(".bin"))
    STRINGS.write_text("".join(f"{i}\t{a:08x}\n" for i, a in sorted(listed.items())), encoding="utf-8", newline="\n")
    todo, box_of = [], places()
    seen = {}
    for page in pages([m for m in messages if not only or m[0] in only]):
        key = page.box, bytes(page.raw)
        if key in seen:
            seen[key].texts += page.texts
        else:
            seen[key] = page
            todo.append(page)
    full = {}
    for n, page in enumerate(todo):
        if page.count > (todo[full[page.box]].count if page.box in full else 0):
            full[page.box] = n
    shots = set(full.values()) | set(range(0, len(todo), 150))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*"):
        if old.is_file():
            old.unlink()
    (OUT / "strings.tsv").write_bytes(STRINGS.read_bytes())
    (OUT / "pages.tsv").write_text("".join(
        f"{n}\t{p.box}\t{p.x if p.known else ''}\t{p.line * 17}\t{p.count if p.known else ''}\t"
        f"{','.join(f'{a:08x}' for a in p.texts)}\n" for n, p in enumerate(todo)), encoding="utf-8", newline="\n")
    (OUT / "shots.tsv").write_text("".join(f"{n}\t{todo[n].box}\n" for n in sorted(shots)), encoding="utf-8", newline="\n")

    def part(k):
        there = OUT / f"run{k:02d}"
        there.mkdir(exist_ok=True)
        lines = ["return {"]
        some = range(k * PER_RUN, min(len(todo), (k + 1) * PER_RUN))
        for n in some:
            p, (x, y, w, rows) = todo[n], box_of[todo[n].box]
            if p.box in units.OPTIONS:  # a list is as tall as its options
                rows = max(rows, p.line + 1)
            texts = ",".join(f"'{a:08x}'" for a in p.texts)
            shot = f"'p{n:05d}'" if n in shots else "false"
            lines.append(f"{{id='{n}',shot={shot},texts={{{texts}}},x={x},y={y},w={w},h={max(rows, 3) * 17},pc=1,pl=2,"
                         f"hex='{bytes(p.raw).hex()}'}},")
        (there / "list.lua").write_text("\n".join(lines + ["}"]), encoding="utf-8", newline="\n")
        with (there / "out.txt").open("w") as log:
            code = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", str(rom), "--out", str(there),
                                   "--script", "tools/debug/string_viewer.lua", "--var",
                                   f"VIEW_LIST='{(there / 'list.lua').as_posix()}'", "--frames",
                                   str(2600 + 12 * len(some)), "--timeout", "3000"], cwd=ROOT, stdout=log, stderr=log).returncode
        return f"run{k:02d}: exit {code}"

    print(len(listed), "lines on", len(todo), "different pages,", len(shots), "shots", flush=True)
    with ThreadPoolExecutor(jobs) as pool:
        for said in pool.map(part, range(-(-len(todo) // PER_RUN))):
            print(said, flush=True)
    return check()


def check():
    got = {}
    for log in OUT.glob("run*/log.txt"):
        for m in re.finditer(r"MEASURE (\d+) x=(\d+) y=(\d+) count=(\d+) flags=(\d+)", log.read_text(errors="replace")):
            got[int(m[1])] = tuple(map(int, m.groups()[1:]))
    bad, kinds, names = [], Counter(), defaultdict(list)
    for line in (OUT / "strings.tsv").read_text(encoding="utf-8").splitlines():
        i, a = line.split("\t")
        names[a].append(i)
    lines = (OUT / "pages.tsv").read_text(encoding="utf-8").splitlines()
    for line in lines:
        n, box, x, y, count, texts = line.split("\t")
        who = f"page {n} {box} {' '.join(names[t][0] for t in texts.split(',') if t in names)}"
        if int(n) not in got:
            bad.append(f"{who}: not drawn")
            kinds["not drawn", box] += 1
            continue
        gx, gy, gcount, flags = got[int(n)]
        why = []
        if not flags & 16:
            why.append("never finished")
        if gy != int(y):
            why.append(f"ends at y {gy}, not {y}")
        if x and gx != int(x):
            why.append(f"ends at x {gx}, not {x}")
        if count and gcount != int(count):
            why.append(f"{gcount} letters, not {count}")
        if why:
            bad.append(f"{who}: {'; '.join(why)}")
            kinds[why[0].split(" ")[0] + " " + why[0].split(" ")[1], box] += 1
    (OUT / "bad.txt").write_text("".join(b + "\n" for b in bad), encoding="utf-8")
    print(f"{len(lines)} pages, {len(bad)} bad (work/qa/cover/bad.txt)", dict(kinds.most_common(12)))
    return bool(bad) or not lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("run", "check"))
    ap.add_argument("--rom", default="build/gochachiru_en.cue")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    return check() if a.cmd == "check" else run((ROOT / a.rom).resolve(), a.jobs, set(filter(None, a.only.split(","))))


if __name__ == "__main__":
    sys.exit(main())
