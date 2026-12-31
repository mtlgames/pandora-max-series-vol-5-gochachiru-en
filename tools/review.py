"""Independent text reviews by the review agent of docs/decisions.md (D15), and what comes back from them.

    python -X utf8 tools/review.py batches b002 b003 .. [--jobs 5]   pairs file, review, work/review/bNNN.report.md
    python -X utf8 tools/review.py story [CHAPTER ..] [--jobs 5]     every chapter without a current verdict
    python -X utf8 tools/review.py quiz quizNN ..                    question sheets of `quiz.py sheets`
    python -X utf8 tools/review.py rest NAME                       `batches.py pairs --rest` as one more review
    python -X utf8 tools/review.py fixes NAME ..                     the reports' Fixes to work/review/fix_NAME.tsv,
                                                                     each checked; rows the check refuses are listed
                                                                     (NAME `new`: all finished ones not read yet)
    python -X utf8 tools/review.py polish NAME ..                    batch reports' Minors into docs/polish.md
    python -X utf8 tools/review.py check                             every batch has a finished review, and every note in
                                                                     them is fixed or ruled on (docs/review-rulings.tsv);
                                                                     the story manifest lists every chapter

A chapter with a copy in work/qa/story/reviewed/ (the wording the last reviewer read) gets a pass over its changed lines.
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
RULINGS = ROOT / "docs/review-rulings.tsv"
AGENT = "claude:claude-sonnet-5-6"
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


def lines_of(path):
    """{id: 'speaker | jp' and English} of a chapter file."""
    out = {}
    for block in re.split(r"(?m)^>> ", path.read_text(encoding="utf-8"))[1:]:
        head, _, en = block.partition("\n")
        i, _, jp = head.partition(" | ")
        out[i] = (jp, en.split("\n\n")[0].strip())
    return out


def again(path):
    """What a later pass over a chapter is told: the lines changed since the wording a reviewer last read."""
    old = STORY / f"reviewed/{path.stem}.txt"
    if not old.exists():
        return ""
    before, now = lines_of(old), lines_of(path)
    text = "".join(f">> {i} | {jp}\n   was: {before.get(i, ('', '(not there)'))[1]}\n   now: {en}\n"
                   for i, (jp, en) in now.items() if before.get(i, ("", ""))[1] != en)
    changed = STORY / f"changed/{path.stem}.txt"
    changed.parent.mkdir(exist_ok=True)
    changed.write_text(text + "END\n", encoding="utf-8", newline="\n")
    return (f"This chapter had its full story pass already. The lines changed since are in "
            f"{changed.relative_to(ROOT).as_posix()} (was/now): read that file whole, look up each changed line with the "
            "lines round it in the input file, and judge the new wording: meaning against the Japanese, voice, terms, the "
            "same line elsewhere in the chapter. You need not reread the rest. Under Important put only what is wrong or "
            "confusing for a player, not another way to say it; unchanged lines only if a change broke them.\n")


def story(names, jobs):
    chosen = [p for p in sorted((STORY / "chapters").glob("*.txt")) if not names or p.stem in names]
    (STORY / "reports").mkdir(parents=True, exist_ok=True)
    # first: the gate takes only reports newer than the manifest's note of a chapter's last change
    subprocess.run([*PY, f"{SKILL}/scripts/qa_gate.py", "init", "work/qa/story/manifest.tsv", "work/qa/story/chapters",
                    "--glob", "*.txt"], cwd=ROOT, check=True)
    each(jobs, [("story-reviewer-brief.md", p.relative_to(ROOT).as_posix(), again(p), STORY / f"reports/{p.stem}.md")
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


def flat(en):
    return "".join(en.split()).lower()


def flagged(text):
    """Ids under Critical and Important."""
    part = text.partition("### Assessment")[0].partition("#### Minor")[0]
    return {i for m in re.finditer(r"(?m)^\s*(?:[-*]|\d+\.)\s+(.+)$", part)
            for i in re.findall(r"(?:s\d{5}|exe)_[0-9a-f]{5}", m[1].split(" - ")[0])}


def unresolved():
    """[(report, id, what it asked for)]: Critical and Important notes that are neither in the script as the reviewer
    wrote them nor ruled on in docs/review-rulings.tsv (id, the English kept instead, why) for the English of today."""
    import batches as b
    now = {i: e["en"] or "" for i, e in b.index().items()}
    kept = {c[0]: c[1] for line in RULINGS.read_text(encoding="utf-8").splitlines()[1:] if (c := line.split("\t"))[2:]}
    out = []
    for path in [*sorted(REVIEW.glob("*.report.md")), *sorted((STORY / "reports").glob("*.md"))]:
        text = path.read_text(encoding="utf-8")
        asked = {**dict.fromkeys(flagged(text), ""), **dict(rows(text))}
        out += [(path.stem, i, en) for i, en in asked.items()
                if i in now and flat(en) != flat(now[i]) and flat(kept.get(i, "\0")) != flat(now[i])]
    return out


def check():
    """A batch counts when each of its ids is a `>>` line in a file (batch, quiz sheet, rest) with a finished report
    whose fixes were read, and no report has an unresolved Critical or Important note."""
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
    left = unresolved()
    print(f"{len(left)} unresolved notes" + "".join(f"\n  {name}: {i}: {en or 'no fix given'}" for name, i, en in left))
    gone = unlisted({p.stem for p in (STORY / "chapters").glob("*.txt")},
                    (STORY / "manifest.tsv").read_text(encoding="utf-8"))
    print(f"{len(gone)} story chapters missing from the manifest" + "".join(f"\n  {n}" for n in gone))
    return bool(missing or left or gone) or not total


def unlisted(chapters, manifest):
    """Chapters the story manifest does not hold (an exclusion once hid the quiz from the gate)."""
    return sorted(chapters - {line.split("\t")[0] for line in manifest.splitlines()})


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
    if names == ["new"]:
        done = [p.name.partition(".")[0] for p in sorted(REVIEW.glob("*.report.md"))
                if "### Assessment" in p.read_text(encoding="utf-8")]
        polished = (ROOT / "docs/polish.md").read_text(encoding="utf-8") if (ROOT / "docs/polish.md").exists() else ""
        names = [n for n in done if (not (REVIEW / f"fix_{n}.tsv").exists() if cmd == "fixes" else f"## {n}\n" not in polished)]
        print(" ".join(names) or "nothing new")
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
