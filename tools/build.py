"""build.py: rebuild the disc with the English files -> build/gochachiru_en.bin + .cue.

    python -X utf8 tools/build.py              patched build
    python -X utf8 tools/build.py --identity   no patches; must equal the dump byte for byte (exit 1 if not)

The dump is unpacked once to work/disc/ (tree/ + layout.xml) and never edited there: every build works on its own copy,
so a patched tree can't leak into the next build. The copy hardlinks unchanged files: never open one for writing."""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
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


def patched_files():
    """{disc file path, e.g. "DATA00.DAT": new bytes}. Empty until the insertion phase."""
    return {}


def pack(files, out_bin):
    """Pack the pristine tree with `files` replaced into out_bin + .cue."""
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "work").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="pack-") as tmp:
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
    a = ap.parse_args()
    check_rom.check()
    unpack()
    out = ROOT / "build" / ("identity.bin" if a.identity else f"{NAME}.bin")
    if a.marker:
        from marker import mark
        out = ROOT / "build/marker.bin"
        pack(mark(), out)
    else:
        pack({} if a.identity else patched_files(), out)
    got = sha1(out)
    print(f"{out.relative_to(ROOT).as_posix()}  sha1 {got}")
    if a.identity and got != sha1(ROOT / f"rom/{ROM}.bin"):
        sys.exit("identity build differs from the dump")


if __name__ == "__main__":
    main()
