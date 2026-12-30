"""Rewrite build/terms_bNNN.txt from today's glossary for every batch that has no output yet.

    python -X utf8 tools/terms_refresh.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batches  # noqa: E402


def main():
    terms, n = batches.glossary(), 0
    for path in batches.existing():
        if (batches.TL / f"{path.stem}.out.tsv").exists():
            continue
        text = " ".join(batches.TOKEN.sub("", f"{r[1]} {r[4]}") for r in batches.read_tsv(path))
        rows = [f"{j}\t{' / '.join(ens)}" for jps, ens, _ in terms for j in jps if j in text and batches.has_term(text, j)]
        (batches.ROOT / f"build/terms_{path.stem}.txt").write_text("".join(r + "\n" for r in rows) or "(none)\n",
                                                                   encoding="utf-8", newline="\n")
        n += 1
    print(n, "term lists")


if __name__ == "__main__":
    main()
