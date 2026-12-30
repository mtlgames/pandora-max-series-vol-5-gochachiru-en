"""build.py: rebuild the disc with the English files -> build/gochachiru_en.bin + .cue.

    python -X utf8 tools/build.py              patched build
    python -X utf8 tools/build.py --identity   no patches; must equal the dump byte for byte (exit 1 if not)

The dump is unpacked once to work/disc/ (tree/ + layout.xml) and never edited there: every build works on its own copy,
so a patched tree can't leak into the next build. The copy hardlinks unchanged files: never open one for writing."""
import argparse
import hashlib
import os
import pickle
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_rom  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ROM = "Pandora Max Series Vol. 5 - Gochachiru (Japan)"
DISC = ROOT / "work/disc"
ISO_TOOLS = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
NAME = "gochachiru_en"


def run(*cmd, cwd):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"{Path(cmd[0]).name} failed ({r.returncode}):\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def unpack():
    """work/disc/tree + layout.xml from the dump; layout.xml is written last, so a cut-off unpack is redone."""
    if (DISC / "layout.xml").is_file():
        return
    DISC.mkdir(parents=True, exist_ok=True)
    # -x stays relative: it is written into layout.xml, and an absolute path would pack this tree from every copy
    run(ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", "-s", "layout.xml", ROOT / f"rom/{ROM}.cue", cwd=DISC)


def patched_files(draft=False):
    """{disc file path, e.g. "DATA00.DAT": new bytes}: Latin fonts, redrawn images, then the text (it may move scripts)."""
    import insert
    import latin
    tree = DISC / "tree"
    dat, exe = (bytearray((tree / name).read_bytes()) for name in ("DATA00.DAT", "SLPS_029.44"))
    for sec, count in latin.FONTS.items():
        a, b = sec * 2048, (sec + count) * 2048
        dat[a:b] = latin.patch_font(dat[a:b], fixed=sec == 38025)
    images = pictures(draft)
    for at, raw in images:
        dat[at:at + len(raw)] = raw
    notes, said = insert.insert(dat, exe)
    (ROOT / "work/insert.txt").write_text("".join(n + "\n" for n in notes), encoding="utf-8")
    print(f"{len(images)} images; {said}; {len(notes)} notes in work/insert.txt")
    if notes and not draft:
        sys.exit("text that doesn't fit: work/insert.txt")
    return {"DATA00.DAT": bytes(dat), "SLPS_029.44": bytes(exe), **films(draft)}


def films(draft=False):
    """The movies with English text; draft: one that can't be drawn yet is named and left Japanese."""
    import movies
    out = {}
    for name in movies.names():
        try:
            out.update(movies.patches([name]))
        except Exception as e:  # noqa: BLE001
            if not draft:
                raise
            print(f"left out: {name}.STR: {e!r}"[:200])
    return out


def pictures(draft=False):
    """gfx.patches() of every group, drawn side by side. draft: a group that can't be drawn yet is named and left out."""
    import gfx
    out, owner = [], {}
    with ProcessPoolExecutor(4) as pool:
        for group, (got, error) in zip(gfx.groups(), pool.map(drawn, gfx.groups())):
            if error and not draft:
                sys.exit(f"gfx/{group}.tsv: {error}")
            if error:
                print(f"left out: gfx/{group}.tsv: {error[:200]}")
            for at, raw in got:
                if owner.setdefault(at, group) != group:
                    sys.exit(f"DATA00.DAT+{at:x} is drawn by {owner[at]} and {group}")
                out.append((at, raw))
    return out


def drawn(group):
    """(patches, error) of one group, kept in work/ until its files change."""
    import gfx
    own, todo = set(), [f"gfx_{group}"]
    while todo:  # the group's drawing module and the ones it borrows from
        path = ROOT / f"tools/{todo.pop()}.py"
        if path.exists() and path not in own:
            own.add(path)
            todo += re.findall(r"(?m)^\s*(?:from|import) (gfx_\w+)", path.read_text(encoding="utf-8"))
    seen = hashlib.sha1()
    for path in [ROOT / f"gfx/{group}.tsv", *sorted(own), *sorted(ROOT.glob("fonts/*.ttf")), ROOT / "tools/gfx.py",
                 ROOT / "tools/latin.py", ROOT / "tbl/tims.tsv"]:
        seen.update(path.name.encode() + path.read_bytes())
    kept = ROOT / f"work/gfx/patches/{group}.pickle"
    if kept.exists():
        key, out = pickle.loads(kept.read_bytes())
        if key == seen.hexdigest():
            return out, ""
    try:
        out = gfx.patches([group])
    except Exception as e:  # noqa: BLE001  reported by the caller, with the group's name
        return [], repr(e)
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(pickle.dumps((seen.hexdigest(), out)))
    return out, ""


def pack(files, out_bin):
    """Pack the pristine tree with `files` replaced into out_bin + .cue."""
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "work").mkdir(exist_ok=True)
    # Windows won't delete a link while another program (a gfx.py run) has the disc file mapped: leave it, and sweep up
    # the trees older builds left once they are an hour old
    for old in (ROOT / "work").glob("pack-*"):
        if time.time() - old.stat().st_mtime > 3600:
            shutil.rmtree(old, ignore_errors=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="pack-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        shutil.copy(DISC / "layout.xml", tmp)
        shutil.copytree(DISC / "tree", tmp / "tree", copy_function=os.link)  # links, not 360 MB of copies per build
        for name, data in files.items():
            path = tmp / "tree" / name
            if not path.is_file():
                sys.exit(f"{name}: not a file on the disc")
            path.unlink()  # drop the link first: writing through it would edit the pristine tree
            path.write_bytes(data)
        run(ISO_TOOLS / "mkpsxiso.exe", "-y", "-o", out_bin, "-c", out_bin.with_suffix(".cue"), "layout.xml", cwd=tmp)


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--identity", action="store_true", help="pack without patches and compare with the dump")
    modes.add_argument("--marker", action="store_true", help="pack the width-test image")
    ap.add_argument("--draft", action="store_true", help="build with what fits; unfinished groups and lines are only named")
    a = ap.parse_args()
    check_rom.check()
    unpack()
    out = ROOT / "build" / ("identity.bin" if a.identity else f"{NAME}.bin")
    if a.marker:
        from marker import mark
        out = ROOT / "build/marker.bin"
        pack(mark(), out)
    else:
        pack({} if a.identity else patched_files(a.draft), out)
    got = sha1(out)
    print(f"{out.relative_to(ROOT).as_posix()}  sha1 {got}")
    if a.identity and got != sha1(ROOT / f"rom/{ROM}.bin"):
        sys.exit("identity build differs from the dump")


if __name__ == "__main__":
    main()
