"""Capture in-context examples in addition to the isolated line-end probes."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

OUT = Path("work/marker/live")
ROUTES = {
    "name_entry": "1450 -;6 circle;80 -;6 circle;60 -;6 right;50 -;6 circle;60 -;6 r1;80 -",
    "card_book": "1500 -;6 circle;220 -;6 circle;280 -",
    "item_menu": "1500 -;6 circle;220 -;6 circle;280 -",
    "shop_super": "1500 -;6 circle;220 -;6 circle;280 -",
    "saveload": "1500 -;6 circle;400 -",
    "crossover_dkg": "2400 -",
    "chiru_house": "2150 -;6 circle;250 -;6 circle;250 -",
    "data_convert": "1550 -;6 circle;240 -",
    "minigame_butchi_quiz": "1800 -;6 circle;400 -;6 circle;400 -",
    "minigame_quiz": "2100 -;6 circle;250 -;6 circle;250 -",
    "pause_menu": "1600 -;6 down;150 -",
    "help": "1500 -;6 down;70 -;6 down;70 -;6 down;70 -;6 down;70 -",
}


def run(pair):
    scene, route = pair
    path = OUT / scene
    cmd = [sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", "build/marker.cue",
           "--out", str(path), "--route-str", route, "--script", "tools/debug/warp.lua",
           "--script", "tools/debug/measure.lua", "--var", f"SCENE='{scene}'",
           "--shot-every", "100", "--smoke"]
    if scene == "saveload":
        cmd.extend(["--sav", "work/marker/card.mcd"])
    subprocess.run(cmd, check=True)
    print(scene, [s for s in (path/"log.txt").read_text().splitlines() if s.startswith("BOX")])


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run, ROUTES.items()))
