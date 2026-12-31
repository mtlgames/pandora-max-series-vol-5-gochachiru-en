"""The crossover's scenes in the order the game plays them, read from its own scripts.

    python -X utf8 tools/routes_story.py        the route of each viewpoint, and scenes no route reaches

Script 32336 lets the player pick a viewpoint, puts the number of its first scene in a global and runs scenes until that
number is 400. Each scene writes the next number before it ends (`07 01 00 84 n` then `0b 05 84 00`). A viewpoint's first
scene writes several: the last is the scene that follows, those before it are places to resume the route from.
"""
import sys
from functools import lru_cache
from pathlib import Path
from struct import pack, unpack_from

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive  # noqa: E402

HUB, TABLE, END = 32336, 0xa48, 400


def following(block):
    """The numbers a script hands on, in script order."""
    out = []
    for p in range(4, len(block) - 11, 4):
        if block[p:p + 4] == b"\x07\x01\x00\x84" and block[p + 8:p + 12] == b"\x0b\x05\x84\x00":
            n = unpack_from("<I", block, p + 4)[0] >> 16
            if n not in out:
                out.append(n)
    return out


def graph():
    """([first scene of each viewpoint], {scene: [next scenes]}), scenes by sector; the end of a route is left out."""
    blocks = {s: bytes(b) for s, b in archive.scripts(*map(bytes, archive.original())).items()}
    hub, table, p = blocks[HUB], [], TABLE
    while hub[p:p + 4] != pack("<I", 0) and 0xe00 < (at := unpack_from("<I", hub, p)[0]) < 0x1700:
        table.append(unpack_from("<I", hub, at + 4)[0] & 0xffffff)
        p += 4
    starts = [table[n] for n in following(hub) if n < len(table)]
    return starts, {s: [table[n] for n in following(blocks[s]) if n < len(table)] for s in table}


@lru_cache(None)
def routes():
    """{first scene: [its route, scene by scene]}; every scene of the hub is in exactly one."""
    starts, after = graph()
    out = {}
    for start in starts:
        out[start] = [start]
        while after[out[start][-1]]:
            out[start].append(after[out[start][-1]][-1])
    assert sorted(s for r in out.values() for s in r) == sorted(after), "a scene in no route, or in two"
    return out


def main():
    for route in routes().values():
        print(*route)
    print(len(routes()), "routes,", sum(map(len, routes().values())), "scenes")


if __name__ == "__main__":
    main()
