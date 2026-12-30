"""Independent text reviews by the review agent of docs/decisions.md (codex), and what comes back from them.

    python -X utf8 tools/review.py batches b002 b003 .. [--jobs 5]   pairs file, review, work/review/bNNN.report.md
    python -X utf8 tools/review.py story [CHAPTER ..] [--jobs 5]     every chapter without a current verdict
    python -X utf8 tools/review.py quiz quizNN ..                    question sheets of `quiz.py sheets`
    python -X utf8 tools/review.py rest NAME                       `batches.py pairs --rest` as one more review
    python -X utf8 tools/review.py fixes NAME ..                     the reports' Fixes to work/review/fix_NAME.tsv,
                                                                     each checked; rows the check refuses are listed
    python -X utf8 tools/review.py polish NAME ..                    batch reports' Minors into docs/polish.md
    python -X utf8 tools/review.py check                             every batch has a finished review

A review that already has a report is not run again (delete the report to repeat it).
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill import SKILL  # noqa: E402

REVIEW = ROOT / "work/review"
STORY = ROOT / "work/qa/story"
AGENT = "codex"
PY = [sys.executable, "-X", "utf8"]


def ask(brief, path, extra, out):
    if out.exists() and "### Assessment" in out.read_text(encoding="utf-8"):
        return f"{out.name}: already done"
    prompt = (f"Work read-only in the repository at {ROOT}. Follow docs/{brief} exactly.\nInput file: {path}\n{extra}"
              "Shell output can be cut: read long files in parts of at most 150 lines until the END line. Judge every "
              "entry yourself; no scripts that guess. Your last message is the whole report, starting with '### Issues'"
              " and ending with the Fixes block.\n")
    run = subprocess.run([*PY, f"{SKILL}/scripts/review_agent.py", AGENT, "--out", str(out), "--timeout", "2400"],
                         input=prompt.encode("utf-8"), cwd=ROOT, capture_output=True)
    text = out.read_text(encoding="utf-8") if out.exists() else ""
    said = re.search(r"### Assessment\s*\n+(.+)", text)
    return f"{out.name}: exit {run.returncode} {len(rows(text))} fixes; {said[1][:160] if said else 'NO ASSESSMENT'}"


def rows(text):
    """The id<TAB>English rows of a report's Fixes section."""
    part = text.rpartition("### Fixes")[2] if "### Fixes" in text else ""
    out = []
    for line in part.splitlines():
        if m := re.match(r"((?:s\d{5}|exe)_[0-9a-f]{5})(?:\t+| {2,}|\\t)(.+?)\s*$", line.strip("` ")):
            out.append((m[1], m[2]))
    return out


def each(jobs, work):
    with ThreadPoolExecutor(jobs) as pool:
        for line in pool.map(lambda w: ask(*w), work):
            print(line, flush=True)


def batches(names, jobs):
    work = []
    for b in names:
        subprocess.run([*PY, "tools/batches.py", "pairs", b, "--out", f"work/review/{b}.txt"], cwd=ROOT, check=True,
                       capture_output=True)
        work.append(("reviewer-brief.md", f"work/review/{b}.txt", "", REVIEW / f"{b}.report.md"))
    each(jobs, work)


def story(names, jobs):
    chosen = [p for p in sorted((STORY / "chapters").glob("*.txt")) if not names or p.stem in names]
    (STORY / "reports").mkdir(parents=True, exist_ok=True)
    each(jobs, [("story-reviewer-brief.md", p.relative_to(ROOT).as_posix(), "", STORY / f"reports/{p.stem}.md")
                for p in chosen])


def report_of(name):
    path = REVIEW / f"{name}.report.md"
    return path if path.exists() else STORY / f"reports/{name}.md"


def fixes(names):
    import batches as b
    entries, terms = b.index(), b.glossary()
    bad = 0
    for name in names:
        good = []
        for i, en in rows(report_of(name).read_text(encoding="utf-8")):
            why = b.problems(entries[i], en, terms) if i in entries else ["unknown id"]
            if why:
                bad += 1
                print(f"{name}: {i}: {'; '.join(why)[:260]}\n    now {entries.get(i, {}).get('en', '')}\n    fix {en}")
            else:
                good.append((i, en))
        out = REVIEW / f"fix_{name}.tsv"
        out.write_text("".join(f"{i}\t{en}\n" for i, en in good), encoding="utf-8", newline="\n")
        print(f"{name}: {len(good)} fixes to {out.name}")
    return bad


def minors(text):
    part = re.split(r"\n#+ ", text.partition("#### Minor")[2], maxsplit=1)[0]
    return [m[1] for m in re.finditer(r"(?m)^\s*(?:[-*]|\d+\.)\s+(.+)$", part) if re.search(r"[0-9a-f]{5}", m[1])]


def polish(names):
    path = ROOT / "docs/polish.md"
    text = path.read_text(encoding="utf-8") if path.exists() else (
        "# Polish\n\nMinor notes from the reviews. One pass ticks each: fixed, or `waived: reason`.\n")
    for name in names:
        found = [n for n in minors(report_of(name).read_text(encoding="utf-8")) if n not in text]
        if found and f"## {name}\n" not in text:
            text += f"\n## {name}\n" + "".join(f"- [ ] {n}\n" for n in found)
        print(f"{name}: {len(found)} minors")
    path.write_text(text, encoding="utf-8", newline="\n")


def check():
    """A batch counts when each of its ids is a `>>` line in a file (batch, quiz sheet, rest) with a finished report
    whose fixes were read."""
    seen = set()
    for path in REVIEW.glob("*.txt"):
        report, fixed = REVIEW / f"{path.stem}.report.md", REVIEW / f"fix_{path.stem}.tsv"
        if fixed.exists() and report.exists() and "### Assessment" in report.read_text(encoding="utf-8"):
            seen |= set(re.findall(r"(?m)^>> (\S+)", path.read_text(encoding="utf-8")))
    missing, total = [], 0
    for path in sorted((ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv")):
        ids = {line.split("\t")[0] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}
        total += 1
        if left := ids - seen - {"id"}:
            missing.append(f"{path.stem} ({len(left)} lines)")
    print(f"{total - len(missing)} of {total} batches reviewed" + (f", missing: {', '.join(missing)}" if missing else ""))
    return bool(missing) or not total


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    jobs = 5
    if "--jobs" in argv:
        at = argv.index("--jobs")
        jobs = int(argv[at + 1])
        del argv[at:at + 2]
    REVIEW.mkdir(parents=True, exist_ok=True)
    cmd, names = argv[0], argv[1:]
    if cmd == "batches":
        return batches(names, jobs)
    if cmd == "story":
        return story(names, jobs)
    if cmd == "quiz":
        return each(jobs, [("quiz-reviewer-brief.md", f"work/review/{n}.txt", "", REVIEW / f"{n}.report.md")
                           for n in names])
    if cmd == "rest":
        subprocess.run([*PY, "tools/batches.py", "pairs", "--rest", "--out", f"work/review/{names[0]}.txt"], cwd=ROOT,
                       check=True)
        return each(1, [("reviewer-brief.md", f"work/review/{names[0]}.txt", "", REVIEW / f"{names[0]}.report.md")])
    return {"fixes": lambda: fixes(names) and 0, "polish": lambda: polish(names), "check": check}[cmd]()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
