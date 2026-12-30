"""This game's side of tools/batches.py (its ADAPTER names): entries are display units from tools/units.py."""
import json
import re

import units

TOKEN = units.TOKEN
FREE = {"[n]", "[wait]", "{space_icon}"}
VARIABLE = r"\[[RGN]\d\d\]"
NEWLINE = "[n]"
HONORIFICS = {"さん": "-san", "ちゃん": "-chan", "くん": "-kun", "君": "-kun", "さま": "-sama", "様": "-sama",
              "センパイ": "-senpai", "先輩": "-senpai"}
LISTS = {"choice", "lower-choice", "story-choice", "pause-list", "debug-menu"}  # one option a line
SIZE = units.boxes()
SIZE["speaker"] = (104, 1)  # docs/boxes.tsv measured to the bevel (80); the game's own マウンテンラット runs over it to here
# Waves: names and item tables first (dialogue quotes them), then menus, the Gochachiru episodes, the crossover
# stories and the quiz.
NAMES = ("nameplate", "speaker", "player", "item-name", "card-name", "convert-item", "shop-name", "menu-dish",
         "fish-name", "storage-name", "save-slot", "card-title", "weekday", "fish-count", "help-index")
STORY = ("story", "story-choice", "narration")
# The same item in the inventory, card book, shops, fishing and storage: one English, fitted to the tightest list.
SHARED = {"item-name", "card-name", "convert-item", "shop-name", "menu-dish", "fish-name", "storage-name"}


def wave(unit):
    box = unit["box"]
    if box in NAMES:
        return NAMES.index(box)
    return 40 if box in ("question", "answer") else 30 if box in STORY else 20


def docs():
    """(path, {rows, units}, units) per script file. `rep` is the first unit in story order with the same text."""
    first, tight, loaded = {}, {}, units.load()
    for path, _, us in loaded:
        for n, u in enumerate(us):
            u["jp"] = u["jp"].strip("　 ")
            u["same"] = ("names" if u["box"] in SHARED else u["box"], u["speaker"], u["jp"], u["first"])
            if u["box"] == "answer":  # judged beside its question and the other three, even where the word repeats
                u["same"] = (u["id"],)
            u["order"] = (wave(u), int(path.stem[1:]) if path.stem != "exe" else 0, n)
            tight[u["same"]] = min(tight.get(u["same"], 999), SIZE[u["box"]][0])
    for _, _, us in loaded:
        for u in us:
            u["px"] = tight[u["same"]]
    for u in sorted((u for _, _, us in loaded for u in us), key=lambda u: u["order"]):
        u["rep"] = first.setdefault(u["same"], u["id"])
    for path, rows, us in loaded:
        yield path, dict(rows=rows, units=us), us


def write_doc(path, doc):
    for u in doc["units"]:
        u["rows"][0]["en"] = u["en"]
        for r in u["rows"]:
            r["status"] = "todo" if not u["en"] else "done" if r is u["rows"][0] else "joined"
    path.write_text(json.dumps(doc["rows"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def expand(new):
    """English for a unit also goes to every other unit with the same text, speaker and box."""
    all_units = [u for _, _, us in docs() for u in us]
    by_text = {u["same"]: new[u["id"]] for u in all_units if u["id"] in new}
    return {u["id"]: new.get(u["id"], by_text.get(u["same"])) for u in all_units if u["same"] in by_text}


def group_of(entry):
    """A quiz question stays with its four answers."""
    if entry["box"] in ("question", "answer"):
        stem, n = entry["order"][1:]
        return f"q{stem}-{n // 5}"
    return entry["id"]


def limit_label(entry):
    if entry["box"] in ("player", "card-title"):
        return f"{cells(entry)} letters"
    return f"{entry['px'] * 10 // 62}x{room(entry)}"  # an average letter is 6.2 pixels with its gap


def cells(entry):
    return 8 if entry["box"] == "player" else 24  # card title: "(  )" and the 20 cells after it


def room(entry):
    """Lines between two waits: the box's, or the Japanese's own count where that is more (scrolled lists)."""
    return max(entry["lines"], *(p.count("[n]") + 1 for p in entry["jp"].split("[wait]")))


def lines(en):
    return TOKEN.sub("", en.replace(NEWLINE, "\n")).split("\n")


def width(line, entry):
    return units.width(line)


def width_problems(entry, en):
    if entry["box"] in ("player", "card-title"):  # a fixed slot of two-byte cells
        longest = max(len(line) for line in lines(en))
        return [f"over {cells(entry)} letters"] if longest > cells(entry) else []
    px = entry["px"]
    if (entry["box"] in SHARED or entry["box"] == "answer") and units.tight(en) <= px:
        return []  # one pixel a letter less with ^PC000, which units.layout() puts in front where it is needed
    if entry["box"] in units.OPTIONS and "[wait]" not in en and any(units.width(x) > px for x in en.split("[n]")) \
            and all(units.tight(x) <= px for x in en.split("[n]")) and en.count("[n]") < room(entry):
        return []
    wrapped = units.wrap(en, px)
    out = [f"over {px} pixels: {line!r}" for line in wrapped if units.width(line) > px]
    if entry["box"] in LISTS and len(wrapped) != en.count("[n]") + en.count("[wait]") + 1 and not out:
        out.append(f"an option wraps at {px} pixels")
    if entry["box"] in units.PAGED:
        return out  # layout() adds the waits
    runs, run = [], 0
    for line in wrapped:
        run += 1
        if line.endswith(("[wait]", "[page]")):
            runs.append(run)
            run = 0
    most = max(runs + [run])
    if most > room(entry):
        out.append(f"{most} lines of {px} pixels, box has {room(entry)}: " + " / ".join(TOKEN.sub("", x) for x in wrapped))
    return out


def story(synopsis):
    """Chapters by script sector: `scripts: s01186-s02512 s32015 ..` under a `## heading` of the synopsis."""
    out, heading, loaded = [], None, [(p, us) for p, _, us in docs()]
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        elif heading and line.startswith("scripts: "):
            entries = []
            for part in line[9:].split():
                a, _, b = part.partition("-")
                entries += [u for p, us in loaded if a <= p.stem <= (b or a) for u in us]
            out.append((heading, entries))
    return out


def encodable(char):
    return " " <= char <= "~" or char in units.SYMBOLS
