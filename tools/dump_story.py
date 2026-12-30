"""Plain reading copy of the script: python -X utf8 tools/dump_story.py FIRST LAST OUT (sectors, e.g. 40638 46072).

One line per display unit, `speaker: Japanese`, a heading per script; English beside it once it is merged.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import units  # noqa: E402


def main(first, last, out):
    text = []
    for path, _, us in units.load():
        if path.stem == "exe" or not int(first) <= int(path.stem[1:]) <= int(last):
            continue
        text.append(f"\n## {path.stem}")
        for u in us:
            if u["box"] in ("nameplate", "speaker"):
                continue
            line = u["jp"].replace("[n]", "").replace("[wait]", " ")
            text.append((f"{u['speaker']}: " if u["speaker"] else f"({u['box']}) ") + line
                        + (f" = {u['en']}" if u["en"] else ""))
    Path(out).write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    print(out, len(text), "lines")


if __name__ == "__main__":
    main(*sys.argv[1:])
