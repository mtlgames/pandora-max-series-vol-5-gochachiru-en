"""Stress the game's real renderer at each layout's horizontal and vertical limits."""
import re
import subprocess
import sys

from build import ROOT
from latin import WIDTH, encode
from marker import OUT

PROOF = OUT/"proof"


def boxes():
    for line in (ROOT/"docs/boxes.tsv").read_text(encoding="utf8").splitlines()[1:]:
        key, wrap, limit, shot, note, rows, x, y, width = line.split("\t")
        assert wrap == "px" and shot == f"work/marker/proof/{key}.png"
        yield key, int(limit), int(rows), int(x), int(y), int(width)


def advance(text):
    return sum(WIDTH[c]+1 for c in text)


def fill(limit, number):
    """Exact advances including one pixel trailing spacing. Always finish in ink."""
    label = f"[{number:02}] The quick brown fox jumps over the lazy dog."
    line = ""
    for c in label:
        if limit-advance(line+c) < 14:
            break
        line += c
    for a in range(12):
        for b in range(12):
            for c in range(3):
                if advance(line)+8*a+5*b+4*c == limit:
                    return line+"W"*a+"l"*b+"i"*c
    raise ValueError((limit, line))


def cases():
    alphabet = "".join(map(chr, range(32, 127)))+"  "
    for i in range(0, len(alphabet), 25):
        line = alphabet[i:i+25]
        yield f"ascii{i}", (30, 162, 272, 48), encode(line), advance(line), 0, len(line)
    for n, (key, limit, rows, x, y, width) in enumerate(boxes()):
        assert x+limit <= 320 and y+(rows-1)*17+15 <= 224, key
        line = fill(limit, n+1)
        payload = encode(line)
        pitch = {"keyboard": 15, "player": 15, "alphabet": 16, "key-tab": 16, "card-title": 16}.get(key)
        if pitch:
            # Replay the fixed-cell layout in a proportional host by setting
            # each advance explicitly. The original grid and card have their
            # own cold-boot checks in marker_gate.
            line = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ" if key != "card-title" else "[47545] Marker Slots")[:limit//pitch]
            assert len(line)*pitch == limit
            payload = b"".join(f"^PC{pitch-WIDTH[c]:03}".encode()+encode(c) for c in line)
        page = b"^m".join([payload]*rows)
        yield key, (x, y, width, rows*17), page, limit, (rows-1)*17, rows*len(line)
        if key == "house":
            # More than twice the longest 86-byte source fragment. Exercise
            # two clear commands within one buffer and the final short wait.
            last = "[OK] Next!"
            yield "pages", (x, y, width, 48), page+b"^l"+page+b"^l"+encode(last), advance(last), 0, len(last)
    for i, name in enumerate(sorted(set(re.findall(r"\^N\d\d", (OUT/"map.tsv").read_text(encoding="utf8"))))):
        yield "name"+name[2:], (30, 162, 272, 48), encode(f"[{i:02}] ")+name.encode()+encode("!"), None, 0, None


def check():
    log = (PROOF/"log.txt").read_text(encoding="utf8")
    for key, geom, payload, x, y, count in cases():
        if not (PROOF/f"{key}.png").is_file():
            raise ValueError(f"missing shot {key}")
        m = re.search(rf"^MEASURE {key} x=(\d+) y=(\d+) count=(\d+) flags=(\d+)", log, re.M)
        if not m:
            raise ValueError(f"viewer missed {key}")
        end, row, sprites, flags = map(int, m.groups())
        if (row != y or not flags & 16 or
                (x is not None and (end, sprites) != (x, count)) or
                (x is None and (sprites <= 6 or end > 256))):
            raise ValueError(f"{m[0]}, expected x={x} y={y} count={count}")


def run():
    PROOF.mkdir(exist_ok=True)
    script = PROOF/"edges.lua"
    lines = ["return {"]
    for key, (x, y, w, h), payload, *_ in cases():
        assert len(payload)+15 < 4776
        lines.append(f"{{id='{key}',shot='{key}',x={x},y={y},w={w},h={h},pc=1,pl=2,hex='{payload.hex()}'}},")
    script.write_text("\n".join(lines+["}"]), encoding="utf8")
    subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", "build/marker.cue",
                    "--out", str(PROOF), "--script", "tools/debug/string_viewer.lua",
                    "--var", f"VIEW_LIST='{script.as_posix()}'", "--frames", "4800", "--smoke"], check=True)
    check()


if __name__ == "__main__":
    run()
