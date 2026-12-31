"""Boot every script that talks, on the English and the Japanese disc, with the same buttons, and compare how far each gets.

    python -X utf8 tools/tour.py run [sNNNNN ..] [--disc en|jp|both] [--jobs 4]   frames under work/qa/sweep/<disc>/<script>/
    python -X utf8 tools/tour.py compare                                         texts reached; exit 1 when English stops short
    python -X utf8 tools/tour.py sheets                                          work/qa/sweep/sheets/<script>.png, EN over JP

Each run is a cold boot straight into one script (tools/debug/warp.lua with WARP_DREF), circle every 40 frames with a
"down" now and then, a picture every 400. Scripts that show nothing on the Japanese disc either need another script to
start them: they are listed, and tools/cover.py has drawn their text. A run already done on the same disc is kept.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import units  # noqa: E402
import verify  # noqa: E402
from archive import SECTOR  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/sweep"
DISCS = {"en": ROOT / "build/gochachiru_en.cue", "jp": ROOT / f"rom/{build.ROM}.cue"}
TALK = {"house", "story", "narration", "help", "bonus", "exam", "poster", "convert", "notice", "reader"}
ROUTE = "1500 -;" + ";".join("6 circle;34 -" if n % 6 else "6 down;14 -;6 circle;34 -" for n in range(1, 126))
FRAMES = 6600


def scripts():
    """{script: {"en": (sector, size), "jp": (sector, size)}}."""
    build.unpack()
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="tour-", ignore_cleanup_errors=True) as tmp:
        subprocess.run([str(build.ISO_TOOLS / "dumpsxiso.exe"), "-x", f"{tmp}/tree", "-s", f"{tmp}/layout.xml",
                        str(DISCS["en"].with_suffix(".bin"))], cwd=tmp, check=True, capture_output=True)
        exe, dat = (Path(tmp, "tree", n).read_bytes() for n in (verify.EXE, verify.DAT))
    tree = build.DISC / "tree"
    blocks = verify.pairs((tree / verify.EXE).read_bytes(), (tree / verify.DAT).read_bytes(), exe, dat)
    talk = {path.stem for path, _, us in units.load() if any(u["en"] and u["box"] in TALK for u in us)} - {"exe"}
    return {f"s{s:05d}": {"jp": (s, len(was)), "en": (at, len(now))}
            for s, (was, at, now) in sorted(blocks.items()) if f"s{s:05d}" in talk}


def one(job):
    name, disc, (sector, size), stamp = job
    there = OUT / disc / name
    done = there / "done.txt"
    if done.exists() and done.read_text() == stamp:
        return ""
    there.mkdir(parents=True, exist_ok=True)
    for old in there.glob("*.png"):
        old.unlink()
    dref = -(-size // SECTOR) << 24 | sector
    with (there / "out.txt").open("w") as log:
        code = subprocess.run(
            [sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", str(DISCS[disc]), "--out", str(there), "--route-str",
             ROUTE, "--script", "tools/debug/warp.lua", "--script", "tools/debug/seen.lua", "--var", f"SCENE='{name}'",
             "--var", f"WARP_DREF={dref:#x}", "--var", f"WARP_SIZE={size}", "--shot-every", "400", "--frames", str(FRAMES)],
            cwd=ROOT, stdout=log, stderr=log).returncode
    if code == 0:
        done.write_text(stamp)
    return f"{disc} {name}: exit {code}"


def run(names, discs, jobs):
    todo, known = [], scripts()
    for disc in discs:
        stamp = build.sha1(DISCS[disc].with_suffix(".bin"))
        for name, where in known.items():
            if not names or name in names:
                todo.append((name, disc, where[disc], stamp))
    print(len(todo), "runs", flush=True)
    with ThreadPoolExecutor(jobs) as pool:
        for n, said in enumerate(pool.map(one, todo), 1):
            if said and not said.endswith("exit 0") or n % 50 == 0:
                print(n, said, flush=True)
    return 0


def reached(there):
    log = there / "log.txt"
    if not log.exists():
        return None
    text = log.read_text(errors="replace")
    return len(re.findall(r"^SHOWN ", text, re.M)) if re.search(r"^WARP s", text, re.M) else -1


def compare():
    bad, kinds = [], Counter()
    for there in sorted((OUT / "jp").iterdir()):
        jp, en = reached(there), reached(OUT / "en" / there.name)
        if en is None:
            kinds["no English run"] += 1
            bad.append(f"{there.name}: no English run")
        elif jp <= 1:
            kinds["silent alone in both"] += 1
        elif en < jp * 0.6 - 1:
            kinds["short"] += 1
            bad.append(f"{there.name}: {en} texts, Japanese {jp}")
        else:
            kinds["ok"] += 1
    print("\n".join(bad))
    print(dict(kinds))
    return bool(bad)


def sheets():
    from PIL import Image, ImageDraw
    (OUT / "sheets").mkdir(exist_ok=True)
    for there in sorted((OUT / "en").iterdir()):
        rows = [sorted((OUT / d / there.name).glob("f[0-9]*.png")) for d in ("en", "jp")]
        rows = [[p for p in row if int(re.search(r"\d+", p.stem)[0]) >= 1500][:14] for row in rows]
        if (reached(OUT / "jp" / there.name) or 0) <= 1 or not rows[0]:
            continue
        cols = 7
        lines = [row[k:k + cols] for k in (0, cols) for row in rows]
        sheet = Image.new("RGB", (cols * 324, len(lines) * 256))
        d = ImageDraw.Draw(sheet)
        for y, line in enumerate(lines):
            for x, p in enumerate(line):
                sheet.paste(Image.open(p).convert("RGB").resize((320, 240)), (x * 324, y * 256 + 14))
                d.text((x * 324 + 2, y * 256 + 1), f"{'EN' if y % 2 == 0 else 'JP'} {there.name} {p.stem}", fill="yellow")
        sheet.save(OUT / f"sheets/{there.name}.png")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("run", "compare", "sheets"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--disc", choices=("en", "jp", "both"), default="both")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    if a.cmd == "run":
        return run(set(a.names), ("jp", "en") if a.disc == "both" else (a.disc,), a.jobs)
    return compare() if a.cmd == "compare" else sheets()


if __name__ == "__main__":
    sys.exit(main())
