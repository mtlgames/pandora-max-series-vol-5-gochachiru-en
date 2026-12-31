"""Display units: the 0x30/0x17 appends that build one message, joined so a translator sees all of it.

    python -X utf8 tools/units.py build    write tbl/units.tsv (needs work/marker/text.tsv: tools/windows.py)
    python -X utf8 tools/units.py stats    size of the job, and how the Japanese itself fits the layout rules

script/*.json keeps one row per stored string. Appends whose instructions follow each other directly (20 bytes apart
plus the inline string) fill one buffer before it is shown, so English flows freely across them: the unit's English
lives in its first row's `en`, and the other rows (status "joined") are emitted empty by the build. Any other
distance is a branch or a second instruction (31731+7ad0 "my steady" / 7b0c "my best friend"), so it starts a new unit.

tbl/units.tsv: unit id (its first row), box group, lines per page, speaker row, cont, row ids. `cont` is 1 when the
text goes on in the message the previous unit left open. A house message's first row is the coloured name of its
speaker: a unit of its own, group "nameplate".
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import latin  # noqa: E402

SCRIPT = ROOT / "script"
UNITS = ROOT / "tbl/units.tsv"
BOXES = ROOT / "docs/boxes.tsv"
LAYOUT = ROOT / "work/marker/text.tsv"
# Glyph tables of the name entry and its default names: made by the build (tools/marker.py grid_rows), not prose.
GENERATED = {"keyboard", "alphabet", "key-tab"}

CODE = r"\^(?:C[0-9a-fA-F]{6}|[AFGNRT]\d\d|P[CL]\d{3}|W\w{4}|w[0-9a-fA-F]{2}|[A-Za-z])"
HEAD = re.compile(r"(?:\^l|\^W\w{4}|\^P[CL]\d{3}|\^m)+")
TAIL = re.compile(r"(?:\^[mMLlS]|\^w[0-9a-fA-F]{2}|\^W\w{4})+$")
PLATE = re.compile(r"(?:\^l)?\^C[0-9a-fA-F]{6}[^^]{1,20}\^C808080(?:\^m)?|(?:\^l)?\^C[0-9a-fA-F]{6}\^N\d\d\^C808080(?:\^m)?")

TOKENS = [("^C808080", "[/]"), ("^N00", "[family]"), ("^N01", "[name]"), ("^N02", "[nick]"), ("^m", "[n]"),
          ("^M", "[wait]"), ("^S", "[sync]"), ("^L", "[page]"), ("^l", "[clear]")]
SYMBOLS = {"♥": 15, "◇": 15, "；": 15, "▽": 15, "｜": 15, "♪": 15, "☆": 15, "★": 15, "○": 15, "◎": 15, "□": 15,
           "△": 15, "×": 15, "■": 15, "♂": 15, "♀": 15, "÷": 15, "°": 15, "※": 15, "→": 15}
TOKEN = re.compile(r"\[[^\]\n]*\]|\{[^}\n]*\}")


NAMED = dict(TOKENS)
ANY_CODE = re.compile("|".join([*(re.escape(code) for code, _ in TOKENS), CODE]))


def to_tokens(raw):
    """Game codes to the bracket tokens of the batches. Reversible: see to_raw."""
    return ANY_CODE.sub(lambda m: NAMED.get(m[0]) or f"[{m[0][1:]}]", raw)


def to_raw(text):
    back = {token: code for code, token in TOKENS}
    return TOKEN.sub(lambda m: m[0] if m[0][0] == "{" else back.get(m[0]) or "^" + m[0][1:-1], text)


def split_codes(raw):
    """(head, body, tail): codes around the text that English keeps without anyone typing them."""
    tail = m[0] if (m := TAIL.search(raw)) else ""
    raw = raw[:len(raw) - len(tail)]
    head = m[0] if (m := HEAD.match(raw)) else ""
    return head, raw[len(head):], tail


def token_width(token):
    if token in ("[name]", "[family]", "[nick]") or re.fullmatch(r"\[[NG]\d\d\]", token):
        return 72  # eight cells of the widest usual letters
    if re.fullmatch(r"\[R\d\d\]", token):
        return 32
    return 15 if token[0] == "{" else 0


def width(text):
    """Pixels of one line of tokens and characters."""
    total = sum(token_width(t) for t in TOKEN.findall(text))
    for c in TOKEN.sub("", text):
        total += latin.WIDTH[c] + 1 if c in latin.WIDTH else SYMBOLS.get(c, 15) + 1
    return total


def wrap(text, limit, used=0):
    """Lines of at most `limit` pixels, the first one `used` pixels less. [n] is a hard break; [wait], [page] end theirs."""
    out = []
    for para in re.split(r"\[n\]|(?<=\[wait\])|(?<=\[page\])", text):
        line = ""
        for word in para.strip().split(" "):
            if (line or used) and width(f"{line} {word}" if line else word) > limit - used:
                out.append(line)
                line, used = word, 0
            else:
                line = f"{line} {word}" if line else word
        out.append(line)
        used = 0
    if len(out) > 1 and not out[-1]:
        out.pop()  # nothing after a closing [wait]
    return out


# ^M waits for a button; the box then scrolls a line at a time (work/qa/pm: 55062's prologue), so a long message
# may stop anywhere as long as no more lines than the box holds come between two waits.
PAGED = {"house", "story"}
OPTIONS = {"choice", "lower-choice", "story-choice"}  # one option a line: never wrapped
SPEAKER = 108  # the name strip's bevel is at 80; the game's own マウンテンラット runs over it to 104, the art ends later


def tight(line, by=1):
    """Pixels of a line whose letters stand `by` pixels closer: 1 (^PC000), or 2 (^PC255, which the game reads as -1:
    the dark edges of two letters share a pixel, the letters themselves stay one apart)."""
    return width(line) - by * len(TOKEN.sub("", line))


def pages(text, limit, count, first=None, x=0):
    """Wrapped lines of one unit in runs of at most `count` (`first` for the first run), each ended by a wait.
    The first line starts `x` pixels in."""
    runs, run = [], []
    for line in wrap(text, limit, x):
        run.append(line)
        if line.endswith("[wait]"):
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    result = []
    for run in runs:
        while len(run) > (room := first if first and not result else count):
            need = -(-(len(run) - room) // count)  # stop at a sentence end when that costs no extra wait
            cut = next((n for n in range(room, 0, -1) if re.search(r"[.!?♥♪)\"]$", TOKEN.sub("", run[n - 1]))
                        and -(-(len(run) - n) // count) <= need), room)
            result.append(run[:cut])
            run = run[cut:]
        result.append(run)
    return result


def layout(unit, en, limit, start=None):
    """The stored text of a unit's English: codes back in, wrapped with ^m, stopped with ^M where the box is full.
    start: (pixels, line) where the last unit stopped, if this one goes on in the same message."""
    x, used = start or (0, unit["lines"] - unit["first"] if unit["first"] else 0)
    turn = ""
    gap = " " if en.startswith(" ") and not x else ""  # follows a name the game puts in front ("Shrimp caught!")
    if x:
        if not re.match(r"[,.!?;:)~ ]", TOKEN.sub("", en)):
            gap = " "
            x += width(" ")
        if width(wrap(en, limit, x)[0]) == 0:  # not even the first word fits beside the last unit
            x, used, turn, gap = 0, used + 1, "[n]", ""
    if unit["box"] in PAGED:
        if used >= unit["lines"]:
            x, used, turn, gap = 0, 0, "[wait]", ""
        text = [[line.removesuffix("[wait]") for line in run]
                for run in pages(en, limit, unit["lines"], unit["lines"] - used, x)]
        body = "[wait]".join("[n]".join(run) for run in text)
    elif width(en) > limit and "[n]" not in en and unit["lines"] == 1 or unit["box"] in OPTIONS and any(
            width(option) > limit for option in en.split("[n]")):
        # a list name or options: letters one pixel closer, two if that is not enough, then the usual spacing again
        most = SPEAKER if unit["box"] == "speaker" else limit
        body = f"[PC{'000' if max(map(tight, en.split('[n]'))) <= most else '255'}]{en}[PC001]"
    else:
        body = "[n]".join(wrap(en, limit, x)).replace("[wait][n]", "[wait]").replace("[page][n]", "[page]")
    return unit["head"] + to_raw(turn + gap + body) + unit["tail"]


def boxes():
    """group -> (pixels, lines)."""
    out = {}
    for line in BOXES.read_text(encoding="utf-8").splitlines()[1:]:
        c = line.split("\t")
        out[c[0]] = (int(c[2]), int(c[5]))
    out["nameplate"] = (out["house"][0], 1)
    return out


def text_in(raw):
    return bool(re.search(r"[^\s　]", re.sub(r"\{[^}]*\}", "", re.sub(CODE, "", raw))))


def build():
    group = {}
    for line in LAYOUT.read_text(encoding="utf-8").splitlines()[1:]:
        sid, key = line.split("\t")[:2]
        group.setdefault(sid.split("#")[0], key)
    size = boxes()
    out, generated, skipped = [], [], Counter()
    for path in sorted(SCRIPT.glob("*.json")):
        rows = [r for r in json.loads(path.read_text(encoding="utf-8")) if r["status"] != "data"]
        rows.sort(key=lambda r: r["ptr"][0] if r["box"].startswith("append") else r["offset"])
        unit = prev = None
        speaker, is_open, fresh = "", False, True
        for r in rows:
            g = group.get(r["id"], "")
            append = r["box"].startswith("append")
            if r["jp"].startswith("^l") or r["box"] == "append1d":
                speaker, is_open, fresh = "", False, True
            if g in GENERATED or not g or not text_in(r["jp"]) and not re.search(r"\^[NGR]", r["jp"]):
                skipped[g or "code"] += 1
                if text_in(r["jp"]):
                    generated.append(f"{r['id']}\t{g or 'input-table'}\n")
                if append and re.search(r"\^[L]$", r["jp"]):
                    speaker, is_open, fresh = "", False, True
                    unit = None
                continue
            if g == "house" and fresh and append and PLATE.fullmatch(r["jp"]):
                speaker, fresh, is_open, unit, prev = r["id"], False, False, None, None
                out.append([r["id"], "nameplate", 1, "", 0, [r["id"]]])
                continue
            fresh = False
            if append and unit and prev and g == unit[1] and r["box"] == prev["box"] == "append17" \
                    and not re.search(r"\^[Ll]$", prev["jp"]) \
                    and r["ptr"][0] - prev["ptr"][0] - (prev["max"] + 4) // 4 * 4 == 20:
                unit[5].append(r["id"])
            else:
                if g == "speaker":
                    speaker = r["id"]
                told = speaker if g in ("house", "story") else ""
                unit = [r["id"], g, size[g][1], told, int(is_open), [r["id"]]]
                out.append(unit)
            prev = r
            if g != "speaker":
                is_open = append and not re.search(r"\^[Ll]$", r["jp"])
                if append and not is_open:
                    speaker, fresh = "", True
    UNITS.write_text("unit\tgroup\tlines\tspeaker\tcont\trows\n" + "".join(
        "\t".join([*map(str, u[:5]), " ".join(x.split("_")[1] for x in u[5])]) + "\n" for u in out),
        encoding="utf-8", newline="\n")
    # glyph tables the build writes itself (name entry); reviewed here, not by translators
    (ROOT / "tbl/generated.tsv").write_text("id\tgroup\n" + "".join(generated), encoding="utf-8", newline="\n")
    print(f"{len(out)} units, {sum(len(u[5]) for u in out)} rows; not units: {dict(skipped)}")


def load():
    """[(path, rows, units)] in file order; a unit is a dict with the batch fields and its stored rows."""
    listed = {}
    for line in UNITS.read_text(encoding="utf-8").splitlines()[1:]:
        uid, group, lines, speaker, cont, rows = line.split("\t")
        stem = uid.split("_")[0]
        listed.setdefault(stem, []).append((uid, group, int(lines), speaker, cont == "1",
                                            [f"{stem}_{x}" for x in rows.split()]))
    out = []
    for path in sorted(SCRIPT.glob("*.json")):
        rows = json.loads(path.read_text(encoding="utf-8"))
        by_id = {r["id"]: r for r in rows}
        units = []
        for uid, group, lines, speaker, cont, ids in listed.get(path.stem, []):
            head, body, tail = split_codes("".join(by_id[i]["jp"] for i in ids))
            if group == "nameplate":  # the colour of the name stays in the codes around it
                colour = re.match(r"\^C\w{6}", body)[0]
                head, body, tail = head + colour, body[len(colour):].removesuffix("^C808080"), "^C808080" + tail
            plate = bool(speaker) and group == "house" and not cont
            units.append(dict(id=uid, stem=path.stem, box=group, lines=lines, cont=cont, head=head, tail=tail,
                              first=lines - 1 if plate else None,
                              speaker=name_of(by_id[speaker]["jp"]) if speaker else "",
                              jp=to_tokens(body), en=by_id[uid]["en"], rows=[by_id[i] for i in ids]))
        out.append((path, rows, units))
    return out


def name_of(raw):
    return re.sub(r"\[(?:C\w{6}|/)\]", "", to_tokens(split_codes(raw)[1])).strip("　 ")


def stats():
    size = boxes()
    keys, chars, groups, over, names = Counter(), Counter(), Counter(), Counter(), Counter()
    for _, _, units in load():
        for u in units:
            key = (u["box"], u["speaker"], u["jp"], u["lines"])
            keys[key] += 1
            if keys[key] == 1:
                chars[u["box"]] += len(TOKEN.sub("", u["jp"]))
                if u["speaker"]:
                    names[u["speaker"]] += 1
            groups[u["box"]] += 1
            n = max(p.count("[n]") + 1 for p in u["jp"].split("[wait]"))
            over[u["box"]] += n > u["lines"]
            raw = split_codes("".join(r["jp"] for r in u["rows"]))[1]
            assert to_raw(u["jp"]).lower() == raw.lower(), u["id"]
    print(len(keys), "distinct of", sum(keys.values()), "units;", sum(chars.values()), "characters")
    print(", ".join(f"{g} {groups[g]}/{chars[g]}c over{over[g]}" for g in groups))
    print(len(names), "speakers:", ", ".join(f"{k} {v}" for k, v in names.most_common(150)))


if __name__ == "__main__":
    {"build": build, "stats": stats}[sys.argv[1]]()
