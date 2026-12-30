"""One line per translation batch: python -X utf8 tools/batch_status.py [open]

name:form:entries:characters:first script, then `=` when its output exists and covers every id. `open`: only the rest.
"""
import sys
from collections import Counter
from pathlib import Path

TL = Path(__file__).resolve().parents[1] / "work/tl"


def main(only_open):
    shown = []
    for path in sorted(TL.glob("b[0-9][0-9][0-9].tsv")):
        rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line]
        out = TL / f"{path.stem}.out.tsv"
        done = out.exists() and [line.split("\t")[0] for line in out.read_text(encoding="utf-8").splitlines() if line] \
            == [r[0] for r in rows]
        if done and only_open:
            continue
        form = Counter(r[2] for r in rows).most_common(1)[0][0]
        shown.append(f"{path.stem}:{form}:{len(rows)}:{sum(len(r[4]) for r in rows)}:{rows[0][0].split('_')[0]}"
                     + ("=" if done else ""))
    print(len(shown), " ".join(shown))


if __name__ == "__main__":
    main("open" in sys.argv[1:])
