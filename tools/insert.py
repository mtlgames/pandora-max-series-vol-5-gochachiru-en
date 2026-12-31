"""English text into the scripts of DATA00.DAT and the names of the EXE, for the build (after Vol. 4's insert.py).

    python -X utf8 tools/insert.py check     lay out and store every line, print what doesn't fit; writes work/insert.txt

A script is a block of 32-bit words addressed by offsets, and every string sits behind pointer words the extraction
listed (`ptr`; a `candidates` word counts when it is a cell of a table of strings). English that fits its old place
stays there; the rest goes into places freed in the same script, then to its end. A script that outgrows its sectors
moves to the end of DATA00.DAT and every descriptor of it is rewritten. Text shown with 0x30/0x17 and 0x1d is first
copied into a staging buffer in the script: one that is too small for the English moves to the end too.
"""
import re
import string
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from struct import pack_into

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive  # noqa: E402
import extract  # noqa: E402
import latin  # noqa: E402
import names  # noqa: E402
import units  # noqa: E402
from archive import SECTOR, word  # noqa: E402
from extract import SPACE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PART = re.compile(f"({units.CODE}|" + r"\{[^}]+\})")
NAME = 16  # bytes of a stored player name
KEYS = string.ascii_uppercase + string.ascii_lowercase + string.digits + ".,!?-'&"
# the name entry's three letter pages (tools/marker.py grid_rows) and their two-letter tabs; its kanji page stays
PAGES = (KEYS, KEYS[26:52] + KEYS[:26] + KEYS[52:], KEYS[52:] + KEYS[:52])
TABS = {"かな": "AB", "カナ": "ab", "英数": "12"}
SIZE = units.boxes()


@lru_cache(None)
def table():
    return extract.codec()


def encode(raw):
    """Stored bytes of game text: ^ codes as they are, ASCII in the new letters, the rest in the game's own table."""
    out = bytearray()
    for i, part in enumerate(PART.split(raw)):
        if i % 2:
            out += b"^m" if part == "{reversed_m}" else table().encode(part)
        else:
            for c in part:
                out += latin.CODES[c] if c in latin.CODES else table().encode(c)
    if len(out) % 2:
        raise ValueError(f"odd length: {raw!r}")
    return bytes(out)


def pen(raw, at):
    """(x, line) after `raw` is drawn from `at`; the text is wrapped already."""
    x, line = at
    for part in re.split(r"(\^[mMlL])", raw):
        if part == "^m":
            x, line = 0, line + 1
        elif part in ("^M", "^l", "^L"):
            x, line = 0, 0
        else:
            x += units.width(units.to_tokens(part))
    return x, line


def depth(raw, line):
    """Most lines between two waits of `raw`, which starts on `line`."""
    most = 0
    for page in re.split(r"\^[MlL]", raw):
        most = max(most, line + len(re.findall(r"\^m(?=.)", page, re.S)) + 1)
        line = 0
    return most


def name_field(en, size):
    """A default name in its fixed place, filled up with the full-width spaces the game trims."""
    raw = b"".join((latin.CODES | latin.PAIRS)[c] for c in latin.pairs(en))
    if len(raw) > size:
        raise ValueError(f"name {en!r}: {len(raw)} bytes, place of {size}")
    return raw + SPACE * ((size - len(raw)) // 2)


def card_title(jp, en):
    """64 bytes of Shift-JIS for the console's card browser: the game writes the slot number between the brackets."""
    head = jp[:12]
    if not en.startswith("(  )") or head[8:] != "（　　）":
        raise ValueError(f"card title {en!r}")
    return (head + "".join("　" if c == " " else chr(ord(c) + 0xfee0) for c in en[4:]).ljust(20, "　")).encode("cp932")


def lay_out(us, notes):
    """{row id: stored bytes} for one script's units; units that go on in a message start where the last one stopped."""
    out, at, group, jp_line = {}, (0, 0), None, 0
    for u in us:
        if not u["en"]:
            continue
        jp = "".join(r["jp"] for r in u["rows"])
        if u["box"] == "player":
            out[u["id"]] = name_field(u["en"], u["rows"][0]["max"])
            continue
        if u["box"] == "card-title":
            out[u["id"]] = card_title(jp, u["en"])
            continue
        goes_on = u["cont"] and u["box"] == group
        start = at if goes_on else (0, u["lines"] - u["first"] if u["first"] else 0)
        if u["head"]:
            start = pen(u["head"], start)
        raw = units.layout(u, u["en"], SIZE[u["box"]][0], start)
        try:
            out[u["id"]] = encode(raw)
        except (ValueError, KeyError) as e:
            notes.append(f"{u['id']}: {e!r}")
            continue
        for r in u["rows"][1:]:
            out[r["id"]] = b""
        if u["box"] in ("speaker", "nameplate"):
            continue
        if u["box"] not in units.PAGED and u["lines"] > 1:
            deep, was = depth(raw, start[1]), depth(jp, jp_line if goes_on else 0)
            if goes_on and deep > max(was, u["lines"]):
                notes.append(f"{u['id']} {u['box']}: line {deep}, box has {u['lines']}, Japanese used {was}")
        jp_line = pen(jp, (0, jp_line if goes_on else 0))[1]
        at, group = pen(raw, start), u["box"]
    return out


def keyboard(rows):
    """{row id: stored bytes} of the name entry's letter pages: backing arrays and the columns painted from them."""
    cols = [r for r in rows if r["jp"].startswith("^PC000")]
    tables = [r for r in rows if r["box"] == "pool" and r["max"] >= 170]
    if len(cols) != 6 or len(tables) != 3:
        return {}
    out = {r["id"]: latin.encode(TABS[r["jp"]]) for r in rows if r["jp"] in TABS}
    paint = lambda text: b"".join(  # noqa: E731
        p.encode("ascii") if i % 2 else b"".join(SPACE if c == " " else latin.CODES[c] for c in p)
        for i, p in enumerate(PART.split(text)))
    for k, back in enumerate(tables):
        chars = PAGES[k].ljust(back["max"] // 2)
        out[back["id"]] = paint(chars)
        if k == 2:
            page = next(r for r in rows if r["jp"].startswith("^PC001"))
            text = "^PC001^PL001" + "^m".join(chars[i:i + 17] for i in range(0, 68, 17)) + "^m" + chars[68:page["max"] // 2 - 10]
            out[page["id"]] = paint(text)
        else:
            for i, col in enumerate(cols[3 * k:3 * k + 3]):
                text = "".join(chars[15 * j + 5 * i:15 * j + 5 * i + 5] + "^m" for j in range(6))
                out[col["id"]] = paint(("^PC000^PL000" + text)[:len(col["jp"])])
    return out


def ellipses(rows, skip=()):
    """{row id: stored bytes} for untouched punctuation/ellipsis-only todo rows (……^L, ……^N14！^L, etc.)."""
    out = {}
    for r in rows:
        if r["id"] in skip or r["status"] != "todo" or r["en"] or "…" not in r["jp"]:
            continue
        raw = r["jp"].replace("！", "!").replace("？", "?")
        parts = re.split(r"…+", raw)
        slots = len(parts) - 1
        if slots == 1:
            dots = ["..."]
        elif slots == 2:
            dots = [".", ".."]
        else:
            dots = ["." if i < 3 else "" for i in range(slots)]
        text = "".join(p + d for p, d in zip(parts, dots)) + parts[-1]
        out[r["id"]] = encode(text)
    return out


class Space:
    """Free places inside a script: what moved strings leave behind, then its end."""

    def __init__(self, block):
        self.data, self.free, self.known = bytearray(block), [], {}

    def give(self, start, end):
        start += -start % 4
        if end - start >= 8:
            self.free.append((start, end))

    def store(self, raw):
        if raw in self.known:
            return self.known[raw]
        pad = 3 - len(raw) % 4
        full = raw + b"\0" + bytes([pad]) * pad
        fits = [f for f in self.free if f[1] - f[0] >= len(full)]
        if fits:
            a, z = min(fits, key=lambda f: f[1] - f[0])
            self.free.remove((a, z))
            self.data[a:a + len(full)] = full
            if z - a - len(full) >= 8:
                self.free.append((a + len(full), z))
        else:
            a = self.tail(full)
        self.known[raw] = a
        return a

    def tail(self, full):
        while len(self.data) % 4:
            self.data.append(0)
        self.data += full
        return len(self.data) - len(full)


def commands(block, prefix):
    """The compiler interleaves instructions, literals and tables: every aligned word that starts like `prefix`."""
    pos = block.find(prefix, 4)
    while pos >= 0:
        if pos % 4 == 0 and pos + 12 <= len(block):
            yield pos
        pos = block.find(prefix, pos + 1)


def fills(block, length):
    """{buffer offset: most bytes put in it}: appends in script order, from each reset of the index variable."""
    ops = {pc: ("append", block[pc + 2] & 127) for op in (b"\x30\x17", b"\x30\x1d") for pc in commands(block, op)
           if block[pc + 2] & 128}
    for v in {o[1] for o in ops.values()}:
        ops |= {pc: ("set", v) for pc in commands(block, bytes([7, 1, 0, 128 | v]))}
        ops |= {pc: ("add", v) for pc in commands(block, bytes([7, 2, 0, 128 | v]))}
    at, peak = defaultdict(int), defaultdict(int)
    for pc in sorted(ops):
        kind, v = ops[pc]
        if kind == "append":
            at[v] += length(word(block, pc + 8))
            dst = word(block, pc + 4)
            peak[dst] = max(peak[dst], at[v])
        elif kind == "set":
            at[v] = word(block, pc + 4) >> 16
        else:
            at[v] += word(block, pc + 4) >> 16
    return peak


def script(s, block, rows, us):
    """(new block, notes) for one script."""
    notes = []
    kb = keyboard(rows)
    new = {**lay_out(us, notes), **kb, **ellipses(rows, kb)}
    if not new:
        return block, notes
    room, by_id = Space(block), {r["id"]: r for r in rows}
    texts = {r["offset"] for r in rows}
    cell = lambda p: any(4 <= q <= len(block) - 4 and word(block, q) in texts for q in (p - 4, p + 4))  # noqa: E731
    # Inline GOTO right before a pointer word (e.g. s77327 quiz-venue table: GOTO p+4; <str_offset>)
    goto = lambda p: p >= 8 and word(block, p - 8) == 4 and word(block, p - 4) == p + 4  # noqa: E731
    # append17/append1d rows already carry every real instruction operand in `ptr`; words elsewhere matching their
    # offset (e.g. 0x0b30 = op 0x30/0x0b, 0x0c30 = op 0x30/0x0c) are VM opcodes or constants, never pointer-table cells.
    refs = {r["id"]: r["ptr"] + ([] if r["box"].startswith("append") else
                                 [p for p in r["candidates"] if cell(p) or goto(p) or not r["ptr"] and len(r["candidates"]) == 1])
            for r in rows}
    moved = []
    for i, raw in new.items():
        r, at = by_id[i], by_id[i]["offset"]
        if len(raw) <= r["max"]:
            room.data[at:at + r["max"]] = raw.ljust(r["max"], b"\0")
            if refs[i] and at % 4 == 0:
                room.give(at + len(raw) + 1, at + r["max"])
        elif not refs[i] and not r["candidates"] and r["box"] == "pool":
            continue  # nothing in the script holds its address: a leftover copy the game never shows
        elif not refs[i]:
            notes.append(f"{i} {r['box']}: {len(raw)} bytes, fixed place of {r['max']}")
        else:
            moved.append(i)
            if len(refs[i]) == len(r["ptr"] + r["candidates"]):  # else a constant that equals the offset, most likely:
                room.give(at, at + r["max"])  # the Japanese stays there in case it is a pointer
    size = {r["offset"]: max(len(new.get(r["id"], b"\0" * r["max"])), NAME if r["jp"].startswith("^N") else 0)
            for r in rows}
    peak = fills(block, lambda src: size.get(src, 0))
    for r in rows:
        at = r["offset"]
        if r["box"] != "stage" or peak.get(at, 0) + 2 <= r["max"]:
            continue
        if r["candidates"]:
            notes.append(f"{r['id']} stage: needs {peak[at] + 2} of {r['max']}, and {r['candidates']} may be pointers")
        need = peak[at] + 2
        fill = b"^l" if block[at:at + 2] == b"^l" else b""
        start = room.tail((fill + SPACE * (need // 2 + 1))[:need + need % 2] + b"\0\0")
        for p in r["ptr"]:
            pack_into("<I", room.data, p, start)
    for i in sorted(moved, key=lambda i: -len(new[i])):
        start = room.store(new[i])
        for p in refs[i]:
            if word(block, p) != by_id[i]["offset"]:
                raise ValueError(f"{i}: pointer at {p:#x} changed")
            pack_into("<I", room.data, p, start)
    data = room.data
    while len(data) % 4:
        data.append(0)
    pack_into("<I", data, 0, len(data))
    return bytes(data), notes


def one(job):
    return script(*job)


def descriptors(blocks):
    """{(sector, count): [(owner sector or 0 for the boot script, offset of the location word)]}: every word that
    follows a zero archive number and names a script with the sector count its loads use."""
    out = defaultdict(list)
    for s, b in blocks.items():
        for p in range(8, len(b) - 3, 4):
            loc = word(b, p)
            start = loc & 0xffffff
            if loc >> 24 and start in blocks and not word(b, p - 4) and (loc >> 24) * SECTOR >= len(blocks[start]):
                out[start, loc >> 24].append((s, p))
    return out


def insert(dat, exe):
    """Patch the bytearrays in place; returns (notes, summary). DATA00.DAT grows when scripts move."""
    blocks = {s: bytes(b) for s, b in archive.scripts(bytes(exe), bytes(dat)).items()}
    listed = {path.stem: (rows, us) for path, rows, us in units.load()}
    exe[:] = names.patch(bytes(exe))
    rows, us = listed.pop("exe")
    for u in us:
        r = u["rows"][0]
        if u["en"] and len(u["en"]) * 2 <= r["max"]:  # the short places are read no more: tools/names.py
            exe[r["offset"]:r["offset"] + r["max"]] = name_field(u["en"], r["max"])
    new, notes = {}, []
    jobs = [(s, block, *listed[f"s{s:05d}"]) for s, block in sorted(blocks.items()) if f"s{s:05d}" in listed]
    with ProcessPoolExecutor(4) as pool:
        for (s, *_), (data, said) in zip(jobs, pool.map(one, jobs, chunksize=16)):
            new[s] = data
            notes += said
    boot = bytes(exe[archive.BOOT:archive.BOOT + word(exe, archive.BOOT)])
    refs = descriptors({**blocks, 0: boot})
    counts = defaultdict(set)
    for (s, count), _ in refs.items():
        counts[s].add(count)
    grown, now, moves = 0, {}, []
    for s, data in sorted(new.items()):
        old, need = (-(-len(b) // SECTOR) for b in (blocks[s], data))
        grown += max(0, len(data) - len(blocks[s]))
        if data == blocks[s]:
            continue
        if need <= min(counts[s] or {old}):
            dat[s * SECTOR:s * SECTOR + len(data)] = data
        elif not counts[s]:
            notes.append(f"s{s:05d}: nothing loads it and its English needs {need} sectors, it has {old}: left as is")
        elif need > 255:
            raise ValueError(f"s{s:05d}: {need} sectors")
        else:
            now[s] = len(dat) // SECTOR
            moves.append((s, need))
            dat += data.ljust(need * SECTOR, b"\xff")
    for s, need in moves:
        for count in counts[s]:
            for owner, p in refs[s, count]:
                buf, at = (dat, now.get(owner, owner) * SECTOR) if owner else (exe, archive.BOOT)
                pack_into("<I", buf, at + p, need << 24 | now[s])
    warps({s: (len(b), now.get(s, s), len(new.get(s, b))) for s, b in blocks.items()})
    return notes, f"{len(new)} scripts, {len(moves)} moved to the end, text grew by {grown // 1024} KB"


def warps(scripts):
    """work/warp_en.lua: tools/debug/warp.lua with this build's sectors and sizes. scripts: {sector: (size, new sector,
    new size)}."""
    by_size = {size: s for s, (size, *_) in sorted(scripts.items(), reverse=True)}

    def line(text):
        found = re.search(r"dref = 0x(\w\w)(\w{6})", text)
        s = int(found[2], 16) if found else None
        if s in scripts:
            _, start, size = scripts[s]
            text = text.replace(found[0], f"dref = 0x{max(int(found[1], 16), -(-size // SECTOR)):02x}{start:06x}")
        return re.sub(r"((?:expect_size|MASTER_HUB_SIZE) = )(\d+)", lambda m: m[1] + str(
            scripts[s if s in scripts else by_size[int(m[2])]][2] if s in scripts or int(m[2]) in by_size else m[2]), text)

    source = (ROOT / "tools/debug/warp.lua").read_text(encoding="utf-8")
    (ROOT / "work/warp_en.lua").write_text("\n".join(map(line, source.split("\n"))), encoding="utf-8", newline="\n")


def main():
    exe, dat = map(bytearray, archive.original())
    was = len(dat)
    notes, said = insert(dat, exe)
    (ROOT / "work/insert.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    print(said, f"(DATA00.DAT +{(len(dat) - was) // 1024} KB)")
    print(f"{len(notes)} notes in work/insert.txt")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] != ["check"]:
        sys.exit(__doc__)
    sys.exit(main())
