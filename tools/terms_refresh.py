"""Rewrite build/terms_bNNN.txt from today's glossary for every batch that has no output yet.

    python -X utf8 tools/terms_refresh.py

After the glossary rows: names the text shares with the translated name lists (b001-b003), marked "name list".
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batches  # noqa: E402

NAMES = ("b001", "b002", "b003")


def listed():
    """{JP: EN} of the name lists; short names would match inside ordinary words."""
    out = {}
    for name in NAMES:
        english = dict(line.split("\t", 1) for line in
                       (batches.TL / f"{name}.out.tsv").read_text(encoding="utf-8").splitlines() if "\t" in line)
        for r in batches.read_tsv(batches.TL / f"{name}.tsv"):
            jp = batches.TOKEN.sub("", r[4]).strip("　 ")
            if len(jp) >= 3 and r[0] in english:
                out.setdefault(jp, english[r[0]])
    return out


def main():
    terms, names, n = batches.glossary(), listed(), 0
    known = {j for jps, _, _ in terms for j in jps}
    for path in batches.existing():
        if (batches.TL / f"{path.stem}.out.tsv").exists():
            continue
        text = " ".join(batches.TOKEN.sub("", f"{r[1]} {r[4]}") for r in batches.read_tsv(path))
        rows = [f"{j}\t{' / '.join(ens)}" for jps, ens, _ in terms for j in jps if j in text and batches.has_term(text, j)]
        rows += [f"{j}\t{en}\tname list" for j, en in names.items() if j not in known and j in text]
        (batches.ROOT / f"build/terms_{path.stem}.txt").write_text("".join(r + "\n" for r in rows) or "(none)\n",
                                                                   encoding="utf-8", newline="\n")
        n += 1
    print(n, "term lists")


if __name__ == "__main__":
    main()
