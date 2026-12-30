"""Extract original PS1 text into script/ or verify the tracked source columns."""
import argparse
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from archive import GAPS, REF, WORD, original, scripts, word
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
SPACE = b"\x81@"
NUMBERS = "".join(f"{i:02}" for i in range(1, 16)).translate(
    str.maketrans("0123456789", "０１２３４５６７８９")).encode("cp932")
# The compiler also emits debug messages in a mixture of ASCII and Shift-JIS.
PADDED = re.compile(rb"[\x20-\xfc]+\x00(?:\x01|\x02\x02|\x03\x03\x03)")
GLYPH = rb"[\x81-\x84\x87-\x9f\xe0-\xea\xfa\xfb][\x40-\xfc]"
CONTROL = rb"\^(?:[BbeLlMmOoS]|[AFGNRT]\d\d|C[\da-fA-F]{6}|P[CL]\d{3}|W\w{4}|w[\da-fA-F]{2})"
TEXT = re.compile(rb"(?:" + GLYPH + rb"|" + CONTROL + rb"|[LR]1|\*\*|--|  |m\^)+")
COMMAND = re.compile(CONTROL.decode("ascii"))
EXE_RANGES = ((0x12fc, 0x138c), (0x4a02c, 0x4a0f4), (0x4a47c, 0x4a4bc), (0x52a9c, 0x52ae0))


def codec():
    lines = (ROOT / "tbl/jp.tbl").read_text(encoding="utf8").splitlines()
    for lead in (*range(0x81, 0x85), *range(0x88, 0xa0), *range(0xe0, 0xeb)):
        for trail in range(0x40, 0xfd):
            pair = bytes((lead, trail))
            try:
                char = pair.decode("cp932")
            except UnicodeDecodeError:
                continue
            if pair != b"\x81\x97":
                lines.append(f"{pair.hex()}={char}")
    # Consume the two-byte command BEFORE single ASCII. Otherwise the
    # R1 of ^R11 becomes a shoulder button, or ^m^L eats a reversed m^.
    lines.extend(f"5E{ord(c):02X}=^{c}" for c in "ABbCeFGLlMmNOoPRSTWw")
    lines.extend(f"{i:02x}={chr(i)}" for i in range(33, 127))
    lines.append(r"20=\s")
    return Table(lines)


def vm_refs(buf):
    """Record the address of the pointer itself, including table cells."""
    refs = defaultdict(dict)
    seen = set()
    for match in re.finditer(rb"\x30[\x0b\x17\x1d]|\x15\x01", buf):
        pc = match.start()
        if pc % 4 or pc + 12 > len(buf):
            continue
        sub, mode = buf[pc+1:pc+3]
        base, src = REF.unpack_from(buf, pc+4)
        if not 4 <= base < len(buf):
            continue
        if sub == 1 and not (mode & 128 and buf[pc+3] & 128):
            continue
        if sub in (23, 29):
            if mode & 128 and 4 <= src < len(buf):
                refs[src][pc+8] = f"append{sub:02x}"
                refs[base][pc+4] = "stage"
        elif mode == 0:
            refs[base][pc+4] = "direct"
        elif (mode == 1 or sub == 1) and base not in seen:
            seen.add(base)
            while base + 4 <= len(buf):
                target = word(buf, base)
                if target < 4 or target >= len(buf) or target % 2:
                    break
                refs[target][base] = "lookup" if sub == 1 else "indexed"
                base += 4
        # Mode 2 reads a local containing a byte offset. The backing lists
        # are found independently by the pool scan, including op 15/01.
    return refs


def padded(buf):
    """Scan the whole script, including pools behind ffffffff sentinels."""
    for m in PADDED.finditer(buf):
        start = (m.start()+3) & ~3
        end = m.end()
        if end % 4 or start >= end-2:
            continue
        n = buf.index(0, start, end)
        raw = buf[start:n]
        if not raw or (max(raw) < 128 and not TEXT.fullmatch(raw)):
            continue
        yield start, raw


def records(buf, sec):
    refs = vm_refs(buf)
    items = {}
    for pos, raw in padded(buf):
        if raw.startswith(NUMBERS):
            continue
        if len(raw) == 5616 and raw[800:802] == b"^l":
            # A single padded allocation holds multiple string destinations.
            # Only split at proven staging addresses, not every integer match.
            cuts = {pos, pos+800, pos+len(raw)}
            cuts.update(o for o, uses in refs.items()
                        if pos < o < pos+len(raw) and "stage" in uses.values())
            for a, b in zip(sorted(cuts), sorted(cuts)[1:]):
                items[a] = (buf[a:b], "stage")
        elif TEXT.fullmatch(raw):
            items[pos] = (raw, "pool")
        elif re.search(rb"[\x82\x83][\x40-\xfc]", raw):
            # Includes an odd-sized CATCH fishing label in the debug menu.
            items[pos] = (raw, "direct" if "direct" in refs.get(pos, {}).values() else "debug")
    # Some lists use zero-fill rather than pad counts. Help pages can
    # even start at byte 2 of a word. Do not read through fixed slots.
    for pos in refs:
        if pos in items or pos % 2 or not buf[pos]:
            continue
        n = buf.find(b"\0", pos)
        raw = buf[pos:n]
        if n > pos and TEXT.fullmatch(raw) and (len(raw) > 2 or buf[n:n+2] == b"\0\1"):
            items[pos] = (raw, "vm")
    # An odd-length dev label without padding and a fixed-width default
    # glued directly to the first display slot of the save screen.
    if sec == 31731:
        items[0x48c0] = (buf[0x48c0:0x48d3], "debug")
    if sec == 32374:
        items[0xec8] = (buf[0xec8:0xed8], "name")
    for match in re.finditer(re.escape(NUMBERS), buf):
        for i in range(match.start(), match.end(), 4):
            items[i] = (buf[i:i+4], "slot_number")
    for match in re.finditer(rb"SC\x13\x01\x81@", buf):
        pos = match.start()+4
        items[pos] = (buf[pos:pos+64], "card_title")
    # Match other address words separately. Candidates are for inspection,
    # not a blanket licence to relocate coincident integer operands.
    words = defaultdict(list)
    for i, (value,) in enumerate(WORD.iter_unpack(buf[:len(buf)//4*4])):
        if value in items:
            words[value].append(4*i)
    end = 0
    for pos, (raw, kind) in sorted(items.items()):
        if pos < end:
            raise ValueError(f"{sec}+{pos:x}: overlapping {kind}, previous ends at {end:x}")
        end = pos+len(raw)
        ptr = refs.get(pos, {})
        if kind in ("pool", "vm"):
            if len(raw) == 2 and not ptr and not words[pos]:
                kind = "operand"
            elif re.fullmatch(rb"(?:\^l)?(?:\x81@)+", raw):
                kind = "stage" if "stage" in ptr.values() else "blank"
            elif buf[pos-16:pos-12] == b"\0\x0c\0\0" or raw == "フェードウェイトおしまい".encode("cp932"):
                kind = "debug"
            elif ptr:
                kind = "+".join(sorted(set(ptr.values())))
        yield pos, raw, kind, ptr, [p for p in words[pos] if p not in ptr]


def exe_records(buf):
    for start, stop in EXE_RANGES:
        pos = start
        while pos < stop:
            n = buf.index(0, pos, stop)
            raw = buf[pos:n]
            kind = "blank" if raw == SPACE else "name"
            yield pos, raw, kind, {}, []
            pos = (n+4) & ~3
        if pos != stop:
            raise ValueError(f"bad name range {start:x}..{stop:x}")


def rows(bank, buf, entries, decode, lang):
    for pos, raw, kind, pointers, candidates in entries:
        sid = f"{bank}_{pos:05x}"
        jp, encoded = decode(raw)
        if encoded != raw or buf[pos:pos+len(raw)] != raw:
            raise ValueError(f"{sid}: roundtrip failed for {jp!r}")
        if kind not in ("debug", "operand") and ("[" in jp or "^" in COMMAND.sub("", jp)):
            raise ValueError(f"{sid}: unrecognized glyph or command in {jp!r}")
        yield dict(id=sid, offset=pos, ptr=sorted(pointers), candidates=candidates,
                   jp=jp, **{lang: ""}, max=len(raw), box=kind,
                   status="data" if kind in ("slot_number", "blank", "debug", "stage", "operand") else "todo", notes="")


KANA = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]){2,}")


def coverage(bank, buf, entries):
    mask = bytearray(len(buf))
    for row in entries:
        start = row["offset"]
        stop = start + row["max"]
        if any(mask[start:stop]):
            raise ValueError(f"{row['id']}: overlapping range")
        mask[start:stop] = b"x" * row["max"]
        for pointer in row["ptr"] + row["candidates"]:
            if word(buf, pointer) != start:
                raise ValueError(f"{row['id']}: bad pointer at {pointer:x}")
    if bank == "exe":
        for start, stop in EXE_RANGES:
            if any(byte and byte != 3 and not mask[i] for i, byte in enumerate(buf[start:stop], start)):
                raise ValueError(f"uncovered EXE name at {start:x}")
        return
    for m in KANA.finditer(buf):
        if not all(mask[m.start():m.end()]):
            raise ValueError(f"{bank}+{m.start():x}: uncovered kana {m[0].hex()}")


def compare(path, expected, lang):
    """Lock source columns while allowing translation and editorial changes."""
    actual = json.loads(path.read_text(encoding="utf8"))
    if len(actual) != len(expected):
        raise ValueError(f"{path}: expected {len(expected)} records, found {len(actual)}")
    for a, b in zip(actual, expected):
        for key in ("id", "offset", "ptr", "candidates", "jp", "max", "box"):
            if a.get(key) != b[key]:
                raise ValueError(f"{b['id']}: {key} differs from original")
        if not isinstance(a.get(lang), str) or (b["status"] == "data" and a.get("status") != "data"):
            raise ValueError(f"{b['id']}: missing {lang} or lost data marker")


def extract(lang):
    exe, dat = original()
    blocks = scripts(exe, dat)
    if len(blocks) != 1082 + len(GAPS):
        raise ValueError(f"incomplete script inventory: {len(blocks)}")
    table = codec()

    @lru_cache(None)
    def decode(raw):
        jp, used = table.decode(raw, length=len(raw))
        if used != len(raw):
            raise ValueError(f"partial decode: {jp!r}")
        return jp, table.encode(jp)

    banks = {}
    for sec, buf in sorted(blocks.items()):
        bank = f"s{sec:05d}"
        entries = list(rows(bank, buf, records(buf, sec), decode, lang))
        coverage(bank, buf, entries)
        if entries:
            banks[bank] = entries
    banks["exe"] = list(rows("exe", exe, exe_records(exe), decode, lang))
    coverage("exe", exe, banks["exe"])
    print(f"{len(blocks)} scripts scanned, {len(banks)} banks, {decode.cache_info().currsize} distinct strings")
    counts = Counter(r["box"] for entries in banks.values() for r in entries)
    size = sum(r["max"] for entries in banks.values() for r in entries)
    todo = sum(r["status"] == "todo" for entries in banks.values() for r in entries)
    print(f"{sum(counts.values())} records ({todo} translatable), {size} bytes", counts)
    if (len(banks), sum(counts.values()), todo, size) != (505, 71254, 51944, 3623106):
        raise ValueError("unexpected source inventory, see docs/re/text.md")
    return banks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    op = parser.add_mutually_exclusive_group(required=True)
    op.add_argument("--check", action="store_true", help="verify existing JSON against the original image")
    op.add_argument("--dump", action="store_true", help="write only missing JSON files")
    parser.add_argument("--lang", default="en")
    parser.add_argument("--out", type=Path, default=ROOT / "script")
    args = parser.parse_args()
    banks = extract(args.lang)
    if args.dump:
        args.out.mkdir(parents=True, exist_ok=True)
    for bank, entries in banks.items():
        path = args.out / f"{bank}.json"
        if args.dump and not path.exists():
            with path.open("x", encoding="utf8", newline="\n") as f:
                json.dump(entries, f, ensure_ascii=False, indent=1)
                f.write("\n")
        compare(path, entries, args.lang)
    extra = {p.stem for p in args.out.glob("*.json")} - banks.keys()
    if extra:
        raise ValueError(f"unexpected banks: {sorted(extra)}")
    print("Source text, pointers, coverage and byte roundtrips OK")


if __name__ == "__main__":
    main()
