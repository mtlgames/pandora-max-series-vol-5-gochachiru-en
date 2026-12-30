"""In-place marker image. IDs in work/marker/map.tsv resolve compact on-screen labels."""
import json
import re
import string
from collections import Counter
from functools import lru_cache

import build
import latin
from extract import COMMAND, SPACE, codec

OUT = build.ROOT / "work/marker"
GRID = {40544, 40564, 40584, 40604, 77486}
ALNUM = string.ascii_uppercase + string.ascii_lowercase + string.digits
TOKENS = re.compile("(" + COMMAND.pattern + r"|\{[^}]+\})")
NAMES = {"みょうじ": "Family", "なまえ": "Given", "チル": "Jo", "トンプソン": "Tommy",
         "ダイク": "Dan", "アルフレッド": "Alf", "カタルーシ": "Kitty", "秋山": "Ax",
         "圭介": "Cy", "里見": "Bo", "英彦": "Ed", "プリル": "Mae", "アル": "Al",
         "ベロゲンチョ": "Belly", "ゲリドラス": "Jerry", "ウンチョザエモン": "Winston",
         "ボンボリアン": "Bonny", "ぱんどらぼっくす": "Pandora"}


def label(n, size):
    code = ""
    for _ in range(min(size, 3)):
        n, rem = divmod(n, len(ALNUM))
        code = ALNUM[rem]+code
    if size >= 5:
        code = "[" + code + "]"
    return (code+" Quick brown fox jumps over the lazy dog." * 6)[:size]


def grid_rows(entries):
    """Keep backing cells and their displayed columns in lockstep."""
    cols = [r for r in entries if r["jp"].startswith("^PC000")]
    tables = [r for r in entries if r["box"] == "pool" and r["max"] >= 170]
    assert len(cols) == 6 and len(tables) == 3
    mapping = {}
    for k, table in enumerate(tables):
        chars = (ALNUM, ALNUM[26:52]+ALNUM[:26]+ALNUM[52:], ALNUM)[k]
        chars = (chars+".,!?").ljust(table["max"]//2)
        mapping[table["id"]] = chars
        if k == 2:
            page = next(r for r in entries if r["jp"].startswith("^PC001"))
            mapping[page["id"]] = "^PC001^PL001"+"^m".join(
                chars[i:i+17] for i in range(0, 68, 17))+"^m"+chars[68:page["max"]//2-10]
        else:
            for i, col in enumerate(cols[3*k:3*k+3]):
                values = "".join(chars[15*j+5*i:15*j+5*i+5]+"^m" for j in range(6))
                mapping[col["id"]] = ("^PC000^PL000"+values)[:len(col["jp"])]
    return mapping


def render(r, sec, number, grids, encode_token):
    jp, size = r["jp"], r["max"]
    if r["box"] == "card_title":
        text = f"[{number:05}] Marker".ljust(20)
        return text, None  # the card browser uses BIOS SJIS, outside op 30
    if r["box"] == "name" or sec in GRID and jp.rstrip() in NAMES:
        name = NAMES[jp.rstrip()]
        return name, latin.encode(name) + SPACE*(size//2-len(name))
    if sec in GRID and r["id"] in grids:
        text = grids[r["id"]]
        return text, b"".join(part.encode() if COMMAND.fullmatch(part) else
                              b"".join(SPACE if c == " " else latin.CODES[c] for c in part)
                              for part in TOKENS.split(text))
    if sec in GRID and r["box"] == "indexed":
        text = label(number, size//2)
        return text, latin.encode(text)
    text = []
    raw = bytearray()
    for part in TOKENS.split(jp):
        if not part:
            continue
        if COMMAND.fullmatch(part) or part.startswith("{") or not part.strip():
            text.append(part)
            raw.extend(encode_token(part))
        else:
            # One mixed ASCII debug label is odd-sized. Retain its existing trailing NUL.
            tag = label(number, len(encode_token(part))//2)
            text.append(tag)
            raw.extend(latin.encode(tag))
    return "".join(text), bytes(raw)


def mark():
    table = codec()
    encode_token = lru_cache(None)(table.encode)
    data = {name: bytearray((build.DISC / "tree" / name).read_bytes())
            for name in ("DATA00.DAT", "SLPS_029.44")}
    dat = data["DATA00.DAT"]
    for sec, count in latin.FONTS.items():
        a, b = sec*2048, (sec+count)*2048
        dat[a:b] = latin.patch_font(dat[a:b], fixed=sec == 38025)
    OUT.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    lines = ["id\tkind\tjp\tmarker"]
    for file in sorted((build.ROOT / "script").glob("*.json")):
        sec = 0 if file.stem == "exe" else int(file.stem[1:])
        buf = dat if sec else data["SLPS_029.44"]
        entries = json.loads(file.read_text(encoding="utf8"))
        grids = grid_rows(entries) if sec in GRID else {}
        for r in entries:
            if r["status"] == "data":
                counts["data"] += 1
                continue
            a = sec*2048 + r["offset"]
            b = a + r["max"]
            if buf[a:b] != encode_token(r["jp"]):
                raise ValueError(f"{r['id']} differs from source")
            text, raw = render(r, sec, len(lines), grids, encode_token)
            if raw is None:
                raw = buf[a:a+24] + "".join(chr(ord(c)+0xfee0) if c != " " else "　"
                                             for c in text).encode("cp932")
            if len(raw) != r["max"] and r["jp"] != "CATCH釣り":
                raise ValueError(f"{r['id']} {text!r} {len(raw)} vs {r['max']}")
            buf[a:b] = raw.ljust(r["max"], b"\0")
            kind = "structural" if text == r["jp"] else r["box"]
            counts[kind] += 1
            lines.append("\t".join((r["id"], kind, r["jp"], text)))
    assert len(lines) == 51945 and counts["data"] == 19310
    (OUT / "map.tsv").write_text("\n".join(lines)+"\n", encoding="utf8")
    print("Marker inventory", counts)
    return data
