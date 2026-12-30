"""Assign display sites from VM staging destinations and the script's list tables."""
import json
import re
from collections import Counter, defaultdict

import build
from archive import word
from extract import COMMAND
from marker import GRID, OUT
from latin import WIDTH


def staging(buf, entries, peak):
    """Check append runs by destination, including the trailing NUL.

    The marker keeps all encoded lengths. Stage 1d resets the index before
    each speaker. In 57111 the digit and dish helpers are alternative VM
    subroutines after the last body. Each ends in 04 02 (return).
    """
    sizes = {r["offset"]: r["max"] for r in entries if r["box"] == "stage"}
    streams = defaultdict(list)
    for r in entries:
        if r["box"].startswith("append"):
            for p in r["ptr"]:
                streams[word(buf, p-4)].append((p, r))
    for dest, ops in streams.items():
        cap = sizes[dest]
        size = 0
        for p, r in sorted(ops):
            speaker = r["box"] == "append1d"
            if speaker:
                assert buf[p-16:p-12] == b"\x07\x01\x00\xbf"
            if r["jp"].startswith("^l") or speaker:
                size = 0
            if r["id"].startswith("s57111_") and p >= 0x8e6c:
                # A jump over the literal to a return. Count a single
                # choice here, not the sum of all the branches.
                end = word(buf, p+8)
                if buf[p+4:p+8] == b"\x04\0\0\0" and buf[end:end+4] == b"\x04\x02\0\0":
                    size = 0
            size += 16 if speaker and r["jp"].startswith("^N") else r["max"]
            if size >= cap:
                raise ValueError(f"{r['id']} needs {size+1} bytes at {dest:x}, capacity {cap}")
            peak[cap] = max(peak[cap], size)


def lint(lines):
    budgets = {c[0]: int(c[2]) for c in (s.split("\t") for s in
               (build.ROOT/"docs/boxes.tsv").read_text(encoding="utf8").splitlines()[1:])}
    used = set()
    for row in lines[1:]:
        sid, key, jp, text = row.split("\t")
        used.add(key)
        for line in text.split(r"\n"):
            if key in ("keyboard", "player"):
                width = 15*len(line)
            elif key in ("card-title", "alphabet", "key-tab"):
                width = 16*len(line)
            else:
                width = sum(WIDTH.get(c, 15)+1 for c in line)
            if width > budgets[key]:
                raise ValueError(f"{sid} {key}: {width}px > {budgets[key]}px")
    if used != budgets.keys():
        raise ValueError(f"unexercised groups: {used ^ budgets.keys()}")


def stages(buf):
    # 30 0a 00 00 x,y,w,h creates a window. 30 0b 00 00 installs
    # a script-relative string. Match its destination to the append ops.
    sites = {}
    for m in re.finditer(rb"\x30\x0a\0\0", buf):
        pc = m.start()
        if pc % 4:
            continue
        for q in range(pc+12, min(pc+60, len(buf)-7), 4):
            if buf[q:q+4] == b"\x30\x0b\0\0":
                sites[word(buf, q+4)] = tuple(int.from_bytes(buf[i:i+2], "little")
                                               for i in range(pc+4, pc+12, 2))
                break
    return sites


def group(sec, entries, i, buf, sites):
    r = entries[i]
    kind, jp = r["box"], r["jp"]
    if kind == "card_title":
        return "card-title"
    if kind == "name":
        return "player"
    if kind.startswith("append"):
        targets = {sites[word(buf, p-4)][:2] for p in r["ptr"]}
        assert len(targets) == 1, r["id"]
        return {(30, 162): "house", (18, 160): "story", (16, 138): "speaker",
                (46, 16): "story-choice", (24, 16): "narration"}[targets.pop()]
    if sec in GRID:
        if kind == "indexed" or jp.startswith("^PC001"):
            return "alphabet"
        if jp.startswith("^PC000"):
            return "keyboard"
        if kind == "direct":
            return "key-help"
        if r["max"] >= 170:
            return "input-table"
        return "key-tab" if r["max"] == 4 else "player"
    if entries[0]["jp"].startswith("^l^R11"):
        return ("help-index", "help-keys")[i] if i < 2 else "help"
    if sec in (1029, 1170, 32270, 32315, 3219, 3225, 3232, 3254, 31661, 32263):
        return "debug-menu"
    if sec in (31712, 32374, 40625, 52011, 75957, 75972):
        if kind in ("pool", "indexed"):
            return "save-slot"
        return "save-prompt"
    if sec in (31887, 62203):
        return "pause-list" if kind == "pool" else "pause-tip"
    if sec == 3239:
        return "card-side" if 1 <= i <= 120 else "card-name"
    if sec == 75939:
        return "item-detail" if i < 264 else "item-name"
    if sec == 1246:
        return "item-name"
    if sec in (31759, 56926):
        return "antique"
    if sec in (32322, 38146, 38164, 38186, 38207, 38234):
        if kind == "lookup":
            return "convert-item"
        if i >= 39 and sec not in (32322, 38146):
            return "convert-detail"
        return "convert"
    if sec == 38156:
        return "weekday" if kind == "lookup" else "weekday-note"
    if sec in (53998, 61102, 58896):
        n = i - (sec == 58896)
        if n == 0:
            return "fish-count"
        if 1 <= n <= 138:
            return "storage-name" if sec == 58896 else "fish-name"
        return "fish-detail" if 139 <= n <= 276 else "fish-prompt"
    if sec == 57236:
        return "menu-dish" if i < 101 else "menu-detail"
    if sec in (56425, 56441, 56455, 56909, 57218, 57228):
        split = {56425: 99, 56441: 99, 56455: 111, 56909: 10}
        return "shop-name" if i < split.get(sec, len(entries)) else "shop-detail"
    if 61620 <= sec <= 61655:
        return "notice"
    if sec == 61661:
        return "reader"
    if sec == 74698:
        return "bonus"
    if sec in (77324, 77327):
        return "exam"
    if sec == 32046 and kind == "indexed":
        return "poster"
    if 70000 <= sec <= 71445 and len(entries) == 250:
        return "question" if i % 5 == 0 else "answer"
    if kind in ("direct", "pool"):
        if b"\x30\x0a\0\0\x36\0\xa2\0" in buf and jp.count("^m") <= 3 and not jp.startswith("なんでやねん"):
            return "lower-choice"
        return "choice"
    raise ValueError(f"no window for {r['id']}")


def visible(text, key):
    def value(m):
        op = m[0][1]
        if op in "lLmM":
            return r"\n"
        if op in "NRTGA":
            if key == "help-index":
                return "9"  # 1..6 pages
            return "-32768" if op in "RA" else "WWWWWWWW"
        return ""
    return re.sub(r"\{[^}]+\}", "◆", COMMAND.sub(value, text))


def export():
    labels = {}
    for line in (OUT/"map.tsv").read_text(encoding="utf8").splitlines()[1:]:
        sid, kind, jp, text = line.split("\t")
        labels[sid] = (kind, text)
    data = (build.DISC/"tree/DATA00.DAT").read_bytes()
    counts = Counter()
    peak = Counter()
    lines = ["id\tgroup\tjp\ten"]
    for path in sorted((build.ROOT/"script").glob("*.json")):
        sec = 0 if path.stem == "exe" else int(path.stem[1:])
        start = 2048*sec
        buf = data[start:start+word(data, start)] if sec else b""
        sites = stages(buf)
        entries = json.loads(path.read_text(encoding="utf8"))
        staging(buf, entries, peak)
        rows = [r for r in entries if r["status"] != "data"]
        for i, r in enumerate(rows):
            kind, text = labels.pop(r["id"])
            key = group(sec, rows, i, buf, sites)
            if kind == "structural" and not re.search(r"\^[NGART]", text):
                key = "command"
            counts[key] += 1
            if key in ("command", "input-table"):
                continue
            for j, layout in enumerate([key]+{"card-side": ["card-detail"], "reader": ["reader-bottom"]}.get(key, [])):
                sid = r["id"] + ("#2" if j else "")
                lines.append("\t".join((sid, layout, visible(r["jp"], key), visible(text, key))))
    assert not labels and sum(counts.values()) == 51944
    lint(lines)
    print("Peak staged bytes by capacity:", peak)
    (OUT/"text.tsv").write_text("\n".join(lines)+"\n", encoding="utf8")
    print(counts)


if __name__ == "__main__":
    export()
