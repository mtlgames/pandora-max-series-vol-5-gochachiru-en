"""Phase 5. Recreate missing evidence and reject stale or incomplete width records."""
import hashlib
from pathlib import Path
import subprocess
import sys

import build
import measure
import windows
from debug import save
from marker import OUT
from skill import SKILL

PY = [sys.executable, "-X", "utf8"]
IMAGE = Path("build/marker.bin")
CUE = IMAGE.with_suffix(".cue")
CARD = OUT/"card.mcd"


def run(*args):
    subprocess.run([*PY, *args], check=True)


def signature(paths):
    digest = hashlib.sha256()
    for path in paths:
        with Path(path).open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


def current(name, key, files, action):
    stamp = OUT/f"{name}.sha256"
    if not (stamp.exists() and all(f.is_file() for f in files)
            and stamp.read_text() == key+signature(files)):
        action()
        stamp.write_text(key+signature(files))
    print(f"{name} verified")


def tour():
    run("tools/skill.py", "scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", CUE,
        "--warp", "tools/debug/warp.lua", "--out", OUT/"tour", "--jobs", "4", "--resume")


def check_layouts(routes):
    # Check the native windows independently of the adjustable viewer.
    required = {
        "name_entry": ("24,56 160x128 pc=0", "216,56 160x128 pc=0"),
        "card_book": ("39,21 200x160", "181,21 200x160"),
        "shop_super": ("40,160 300x160",),
        "saveload": ("125,58 300x48",),
        "crossover_dkg": ("18,160 272x48", "16,138 160x16"),
        "chiru_house": ("30,162 272x48", "38,48 300x140"),
        "data_convert": ("8,8 240x80",),
        "minigame_butchi_quiz": ("80,12 200x160", "198 200x160"),
        "minigame_quiz": ("54,162 300x72",),
        "help": ("256,14 320x160", "32,28 320x160", "32,200 320x160"),
    }
    for scene in routes:
        log = (OUT/"live"/scene/"log.txt").read_text(encoding="utf8")
        for value in (f"WARP {scene} frame", *required.get(scene, ())):
            if value not in log:
                raise ValueError(f"{scene}: missing {value} in live window trace")


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    run("tools/extract.py", "--check")
    sources = ["tools/build.py", "tools/latin.py", "tools/marker.py", "tools/extract.py", "tbl/jp.tbl"]
    current("disc", signature(sources+sorted(Path("script").glob("*.json"))),
            [IMAGE, CUE, OUT/"map.tsv"], lambda: run("tools/build.py", "--marker"))
    key = build.sha1(IMAGE)
    print("Marker SHA-1", key)
    windows.export()
    current("title", key, [OUT/"smoke/final.png"], lambda: run(
        "tools/skill.py", "emu.py", CUE, "--out", OUT/"smoke", "--frames", "3200", "--smoke"))
    warp = key+signature(["tools/debug/warp.lua"])
    current("save", warp+signature(["tools/debug/save.py"]), [CARD], lambda: run(
        "tools/debug/save.py", "capture-base", "--rom", CUE, "--out", CARD))
    mcd = CARD.read_bytes()
    title = mcd[0x2004:0x2044].decode("cp932")
    if save.verify_mcd(mcd) or "（０１）" not in title or "Ｍａｒｋｅｒ" not in title:
        raise ValueError("invalid marker card")
    scenes = Path("tools/debug/scenes.tsv")
    ids = [l.split("\t")[0] for l in scenes.read_text().splitlines() if l and not l.startswith("#")]
    assert len(ids) >= 53
    current("scenes", warp+signature([scenes]), [OUT/f"tour/{s}.png" for s in ids], tour)
    from debug.marker_layouts import ROUTES
    current("layouts", warp+signature(["tools/debug/measure.lua", "tools/debug/marker_layouts.py", CARD]),
            [OUT/f"live/{name}/{file}" for name in ROUTES for file in ("log.txt", "final.png")],
            lambda: run("tools/debug/marker_layouts.py"))
    check_layouts(ROUTES)
    current("limits", key+signature(["tools/debug/string_viewer.lua", "docs/boxes.tsv", "tools/measure.py"]),
            [measure.PROOF/"log.txt", *(measure.PROOF/f"{k}.png" for k, *_ in measure.cases())], measure.run)
    measure.check()
    run(Path(SKILL)/"scripts/boxes.py", OUT/"text.tsv", "docs/boxes.tsv")


if __name__ == "__main__":
    main()
