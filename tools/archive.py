"""Read the verified Mode 2 image and follow script loads from the boot VM."""
from collections import deque
from struct import Struct

import build
import check_rom

SECTOR = 2048
BOOT = 0x485E4
# Script-like files in gaps outside the boot graph (docs/re/archives.md).
GAPS = (670, 38146, 38156, 38260, 40540, 40584, 52979, 53893, 53930, 60351, 76147)
WORD = Struct("<I")
REF = Struct("<II")


def word(buf, pos):
    return WORD.unpack_from(buf, pos)[0]


def original():
    check_rom.check()
    with (build.ROOT / f"rom/{build.ROM}.bin").open("rb") as f:
        def payload(lba, count):
            f.seek(lba * 2352)
            return b"".join(f.read(2352)[24:2072] for _ in range(count))

        return payload(23, 166), payload(190, 79063)


def children(buf, end=79063):
    """Yield (sector, count) for direct loads and indexed descriptor lists. end: sectors of DATA00.DAT."""
    seen = set()
    for pc in range(4, len(buf) - 11, 4):
        if buf[pc] != 9 or buf[pc+1] != 1 or buf[pc+2] > 1:
            continue
        index, base = REF.unpack_from(buf, pc+4)
        if index > 255 or not base or base % 4:
            continue
        indirect = buf[pc+2]
        if (indirect, base) in seen:
            continue
        seen.add((indirect, base))
        while base + 4 <= len(buf):
            pos = word(buf, base) if indirect else base
            if not pos or pos % 4 or pos + 8 > len(buf):
                break
            archive, loc = REF.unpack_from(buf, pos)
            sec, count = loc & 0xffffff, loc >> 24
            if archive or not count or sec + count > end:
                break
            yield sec, count
            if not indirect:
                break
            base += 4


def scripts(exe, dat):
    todo = deque(children(exe[BOOT:BOOT+0x1b6c]))
    blocks = {}
    while todo:
        sec, count = todo.popleft()
        start = sec * SECTOR
        size = word(dat, start)
        if sec in blocks or not 4 <= size <= count * SECTOR:
            continue
        blocks[sec] = dat[start:start+size]
        todo.extend(children(blocks[sec]))
    for sec in GAPS:
        start = sec * SECTOR
        blocks[sec] = dat[start:start+word(dat, start)]
    return blocks
