"""Phase 8 QA tour, text export, stress-save generator and cover-sheet builder for Gochachiru (PS1).

    python -X utf8 tools/qa_tour.py export                         write build/text.tsv and work/widths.tsv
    python -X utf8 tools/qa_tour.py stress-saves                   build work/saves/stress_*.mcd from base.mcd
    python -X utf8 tools/qa_tour.py scenes [--disc en|jp|both]     tour all scenes, trailers, graphics & movies
    python -X utf8 tools/qa_tour.py stress-tour                    cold-boot stress saves through menus & dialogue
    python -X utf8 tools/qa_tour.py cover-sheets                   build 2x zoomed dialogue sheets from work/qa/cover
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import latin  # noqa: E402
import units  # noqa: E402
import verify  # noqa: E402
from archive import SECTOR  # noqa: E402
from debug import save as save_mod  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DISCS = {"en": ROOT / "build/gochachiru_en.cue", "jp": ROOT / f"rom/{build.ROM}.cue"}
WARPS = {"en": ROOT / "work/warp_en.lua", "jp": ROOT / "tools/debug/warp.lua"}

# Standard interactive routes for all 53 scenes.tsv entries + extra flow/graphics/trailer/movie scenes.
# Each value is (route_str, shot_every, max_frames, extra_vars_dict_or_None).
# For script-sector warps not in scenes.tsv, extra_vars has {"script_sec": <orig_sec>}.
# For movie warps, extra_vars has {"movie_id": <0..5>}.
# For real boot (no warp), extra_vars has {"no_warp": True}.
DEFAULT_ROUTE = "1500 -;6 circle;180 -;6 down;80 -;6 circle;180 -;6 circle;180 -;6 circle;180 -"

SCENES = {
    # Real menu boot from Title -> Start -> Skip Data Convert -> Name Entry -> Prologue (no warp)
    "title_to_prologue": (
        "1500 -;8 start;300 -;8 start;300 -;8 start;300 -;8 start;300 -;"
        "8 left;80 -;8 circle;350 -;8 down;80 -;8 circle;350 -;"
        "8 start;150 -;8 circle;200 -;8 start;150 -;8 circle;300 -;"
        "8 circle;180 -;8 circle;180 -;8 circle;180 -;8 circle;180 -;8 circle;180 -",
        300, 6200, {"no_warp": True},
    ),
    # Core menus & system screens
    "title": ("1400 -;8 start;400 -;8 start;400 -;8 start;400 -;8 right;120 -;8 left;120 -", 250, 3200, None),
    "pause_menu": ("1450 -;6 down;120 -;6 down;120 -;6 down;120 -;6 down;120 -", 150, 2200, None),
    "options": ("1450 -;6 down;100 -;6 right;100 -;6 down;100 -;6 right;100 -;6 down;100 -", 150, 2200, None),
    "item_menu": ("1450 -;6 circle;180 -;6 down;120 -;6 circle;180 -;6 down;120 -", 180, 2400, None),
    "saveload": ("1450 -;6 circle;250 -;6 down;120 -;6 circle;200 -", 200, 2400, {"sav": "work/saves/case_village.mcd"}),
    "save_screen": ("1450 -;6 circle;250 -;6 circle;200 -;6 down;120 -", 200, 2400, {"sav": "work/saves/case_village.mcd"}),
    "saveload_dkg": ("1450 -;6 circle;250 -;6 down;120 -;6 circle;200 -", 200, 2400, {"sav": "work/saves/case_village.mcd"}),
    "saveload_catch": ("1450 -;6 circle;250 -;6 down;120 -;6 circle;200 -", 200, 2400, {"sav": "work/saves/case_village.mcd"}),
    "data_convert": ("1500 -;6 circle;200 -;6 down;120 -;6 circle;200 -;6 down;120 -", 200, 2500, {"sav": "work/saves/case_village.mcd"}),
    "name_entry": ("1450 -;6 circle;90 -;6 circle;90 -;6 r2;120 -;6 r2;120 -;6 r2;120 -;6 start;120 -", 140, 2300, None),
    "location_warp": ("1450 -;6 down;100 -;6 right;100 -;6 down;100 -;6 right;100 -", 150, 2100, None),
    "help": ("1450 -;6 down;100 -;6 down;100 -;6 down;100 -;6 down;100 -;6 down;100 -", 120, 2100, None),
    "gameover_jp": ("1500 -;6 circle;250 -;6 circle;250 -", 200, 2200, None),

    # Town / District maps
    "map_village": ("1550 -;6 right;120 -;6 right;120 -;6 down;120 -;6 left;120 -", 180, 2300, None),
    "map_downtown": ("1550 -;6 right;120 -;6 right;120 -;6 down;120 -;6 left;120 -", 180, 2300, None),
    "map_residential": ("1550 -;6 right;120 -;6 right;120 -;6 down;120 -;6 left;120 -", 180, 2300, None),
    "map_butchi": ("1550 -;6 right;120 -;6 right;120 -;6 down;120 -;6 left;120 -", 180, 2300, None),

    # Story, hubs & shops
    "prologue": ("1500 -;6 circle;140 -;6 circle;140 -;6 circle;140 -;6 circle;140 -;6 circle;140 -;6 circle;140 -;6 circle;140 -", 200, 2800, None),
    "story_ep1": ("1800 -;6 circle;150 -;6 circle;150 -;6 circle;150 -;6 circle;150 -;6 circle;150 -", 200, 2900, None),
    "chiru_house": ("1800 -;6 circle;180 -;6 circle;180 -;6 down;100 -;6 circle;180 -;6 circle;180 -", 200, 2900, None),
    "shop_super": ("1500 -;6 circle;200 -;6 circle;200 -;6 down;120 -;6 circle;200 -;6 down;120 -", 200, 2600, None),
    "shop_antique": ("1500 -;6 circle;200 -;6 circle;200 -;6 down;120 -;6 circle;200 -", 200, 2500, None),
    "village_hall": ("1800 -;6 circle;180 -;6 circle;180 -;6 circle;180 -;6 circle;180 -", 200, 2800, None),
    "shogo_dojo": ("1800 -;6 circle;180 -;6 circle;180 -;6 circle;180 -;6 circle;180 -", 200, 2800, None),
    "restaurant_chama": ("1800 -;6 circle;180 -;6 circle;180 -;6 down;100 -;6 circle;180 -", 200, 2800, None),
    "sushi_shop": ("1800 -;6 circle;180 -;6 circle;180 -;6 circle;180 -;6 circle;180 -", 200, 2800, None),
    "cinema": ("1800 -;6 circle;180 -;6 circle;180 -;6 down;100 -;6 circle;180 -", 200, 2800, None),
    "manga_cafe": ("1800 -;6 circle;180 -;6 circle;180 -;6 down;100 -;6 circle;180 -", 200, 2800, None),
    "concert_hall": ("1800 -;6 circle;180 -;6 circle;180 -;6 circle;180 -;6 circle;180 -", 200, 2800, None),

    # Minigames
    "minigame_launcher": ("1500 -;6 down;120 -;6 down;120 -;6 down;120 -;6 down;120 -", 150, 2200, None),
    "minigame_awachiru": ("1600 -;6 circle;220 -;6 circle;220 -;6 circle;220 -", 200, 2600, None),
    "minigame_foresight": ("1800 -;6 circle;200 -;6 circle;200 -;6 circle;200 -;6 circle;200 -", 200, 2900, None),
    "minigame_foresight_rb": ("1800 -;6 circle;200 -;6 circle;200 -;6 circle;200 -;6 circle;200 -", 200, 2900, None),
    "minigame_sneak_eat": ("1800 -;6 circle;200 -;6 circle;200 -;6 circle;200 -", 200, 2700, None),
    "minigame_sneak_dkg": ("1800 -;6 circle;200 -;6 circle;200 -;6 circle;200 -", 200, 2700, None),
    "minigame_fishing": ("1800 -;6 circle;200 -;6 circle;200 -;6 circle;200 -;6 circle;200 -", 200, 2900, None),
    "minigame_quiz": ("1800 -;6 circle;200 -;6 circle;200 -;6 circle;200 -;6 circle;200 -", 200, 2900, None),
    "minigame_butchi_job": ("1500 -;6 start;200 -;6 circle;200 -;6 circle;200 -;6 circle;200 -", 200, 2600, None),
    "minigame_butchi_quiz": ("1600 -;6 circle;250 -;6 circle;250 -;6 circle;250 -", 200, 2700, None),

    # Crossovers & bonus launchers
    "crossover_dkg": ("1600 -;6 circle;160 -;6 circle;160 -;6 circle;160 -;6 circle;160 -;6 circle;160 -", 200, 2700, None),
    "crossover_shisha": ("1600 -;6 circle;160 -;6 circle;160 -;6 circle;160 -;6 circle;160 -", 200, 2600, None),
    "crossover_awamisa": ("1800 -;6 circle;200 -;6 circle;200 -;6 circle;200 -;6 circle;200 -", 200, 2900, None),
    "crossover_rubbish": ("1600 -;6 circle;160 -;6 circle;160 -;6 circle;160 -;6 circle;160 -", 200, 2600, None),
    "crossover_catch": ("1600 -;6 circle;160 -;6 circle;160 -;6 circle;160 -;6 circle;160 -", 200, 2600, None),
    "scenario_hub": ("1500 -;6 down;120 -;6 down;120 -;6 down;120 -;6 down;120 -", 150, 2200, None),
    "bonus_tina": ("1450 -;6 circle;200 -;6 down;120 -;6 circle;200 -", 180, 2200, None),
    "bonus_misa": ("1450 -;6 circle;200 -;6 down;120 -;6 circle;200 -", 180, 2200, None),

    # Omake: Sound Test, Card Book, Gallery, Info Corner, VRAM Promo Trailers
    "sound_test": ("1500 -;6 down;100 -;6 down;100 -;6 right;120 -;6 down;100 -;6 right;120 -", 160, 2300, None),
    "card_book": ("1500 -;6 circle;200 -;6 circle;200 -;6 down;120 -;6 circle;200 -", 180, 2500, None),
    "gallery_viewer": ("1500 -;6 circle;200 -;6 triangle;150 -;6 triangle;150 -;6 right;150 -", 180, 2400, None),
    "info_corner": ("1500 -;6 down;100 -;6 circle;200 -;6 circle;200 -;6 down;100 -;6 circle;200 -", 180, 2600, None),
    "trailer_catch": ("1500 -;6 circle;350 -;6 circle;350 -;6 circle;350 -;6 circle;350 -", 350, 3400, None),
    "trailer_shisha": ("1500 -;6 circle;350 -;6 circle;350 -;6 circle;350 -;6 circle;350 -", 350, 3400, {"script_sec": 3414}),
    "trailer_dkg_vram": ("1500 -;6 circle;350 -;6 circle;350 -;6 circle;350 -;6 circle;350 -", 350, 3400, {"script_sec": 3305}),
    "trailer_rubbish": ("1500 -;6 circle;350 -;6 circle;350 -;6 circle;350 -;6 circle;350 -", 350, 3400, {"script_sec": 3560}),
    "trailer_risutora": ("1500 -;6 circle;350 -;6 circle;350 -;6 circle;350 -;6 circle;350 -", 350, 3400, {"script_sec": 3628}),

    # Extra graphics-group proof scripts (reader postcards, card bios, episode titles, DKG prologue strips, end cards)
    "posts_reader": ("1500 -;6 circle;180 -;6 circle;180 -;6 down;120 -;6 circle;180 -;6 circle;180 -", 200, 2800, {"script_sec": 61661}),
    "book_bios": ("1500 -;6 circle;180 -;6 circle;180 -;6 right;150 -;6 right;150 -;6 right;150 -", 180, 2600, {"script_sec": 2914}),
    "ep_titles": ("1500 -;6 down;120 -;6 down;120 -;6 down;120 -;6 circle;200 -", 180, 2400, {"script_sec": 72958}),
    "intro_dkg": ("1500 -;6 circle;250 -;6 circle;250 -;6 circle;250 -;6 circle;250 -", 250, 2900, {"script_sec": 41242}),
    "end_oshimai": ("1500 -;6 circle;250 -;6 circle;250 -;6 circle;250 -", 200, 2500, {"script_sec": 2646}),

    # All 5 translated .STR movies played live in PCSX-Redux
    "movie_oping": ("3600 -", 350, 3600, {"movie_id": 2}),
    "movie_ending": ("5800 -", 550, 5800, {"movie_id": 4}),
    "movie_chiru": ("3200 -", 300, 3200, {"movie_id": 0}),
    "movie_oni": ("6200 -", 550, 6200, {"movie_id": 3}),
    "movie_dkg": ("3800 -", 320, 3800, {"movie_id": 5}),
}


def export_text():
    rows = ["id\tgroup\tjp\ten"]
    for _, _, us in units.load():
        for u in us:
            if not u["en"]:
                continue
            g = "house" if u["box"] == "nameplate" else u["box"]
            jp = u["jp"].replace("\t", " ").replace("\n", " ")
            en = u["en"].replace("\t", " ").replace("\n", " ").replace("[n]", r"\n").replace("[wait]", r"\n")
            en = re.sub(r"\[[^\]]*\]|\{[^}]*\}", "", en)
            rows.append(f"{u['id']}\t{g}\t{jp}\t{en}")
    (ROOT / "build/text.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    wrows = [f"{c}\t{w + 1}" for c, w in latin.WIDTH.items() if c != "\t"]
    (ROOT / "work/widths.tsv").write_text("\n".join(wrows) + "\n", encoding="utf-8", newline="\n")
    print(f"exported {len(rows) - 1} rows -> build/text.tsv, {len(wrows)} widths -> work/widths.tsv")
    return 0


def make_stress_saves():
    base_path = ROOT / "work/saves/base.mcd"
    if not base_path.is_file():
        save_mod.capture_base(DISCS["en"], base_path)
    base = base_path.read_bytes()
    out_dir = ROOT / "work/saves"
    cases = [
        ("stress_maxname.mcd", dict(
            map_id=0, money=32767, speed=2, gvars={0: 9999},
            family="ＷＷＷＷＷＷＷＷ", given="ＷＷＷＷＷＷＷＷ",
            unlock_all=True,
        )),
        ("stress_minname.mcd", dict(
            map_id=0, money=0, speed=2, gvars={0: 0},
            family="Ａ", given="Ｂ",
            unlock_all=False,
        )),
        ("stress_onegold.mcd", dict(
            map_id=1, money=1, speed=2, gvars={0: 1},
            family="Ｐａｎｄｏｒａ", given="Ｃｈｉｒｕ",
            unlock_all=True,
        )),
        ("stress_mid.mcd", dict(
            map_id=2, money=9999, speed=2, gvars={0: 50},
            family="Ｔｈｏｍｐｓｏｎ", given="Ａｌｆｒｅｄ",
            unlock_all=True,
        )),
    ]
    for fname, kw in cases:
        out = out_dir / fname
        data = save_mod.edit_save(base, **kw)
        errs = save_mod.verify_mcd(data)
        if errs:
            raise RuntimeError(f"{fname} failed verify: {errs}")
        out.write_bytes(data)
        print(f"wrote {out}")
    return 0


def script_blocks():
    build.unpack()
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="qat-", ignore_cleanup_errors=True) as tmp:
        subprocess.run(
            [str(build.ISO_TOOLS / "dumpsxiso.exe"), "-x", f"{tmp}/tree", "-s", f"{tmp}/layout.xml",
             str(DISCS["en"].with_suffix(".bin"))],
            cwd=tmp, check=True, capture_output=True,
        )
        exe, dat = (Path(tmp, "tree", n).read_bytes() for n in (verify.EXE, verify.DAT))
    tree = build.DISC / "tree"
    return verify.pairs((tree / verify.EXE).read_bytes(), (tree / verify.DAT).read_bytes(), exe, dat)


def build_sheet(pngs, out_path, cols=4, title_prefix="", crop=None, zoom=1):
    imgs = []
    seen_hash = set()
    for p in pngs:
        im = Image.open(p).convert("RGB")
        if im.size[0] <= 2 or im.size[1] <= 2:
            continue
        if crop:
            x, y, w, h = crop
            im = im.crop((x, y, min(im.width, x + w), min(im.height, y + h)))
        if zoom > 1:
            im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        # Skip exact duplicate frames (black/static repeats) so sheets carry maximum information
        hval = hashlib.md5(im.tobytes()).digest()
        if hval in seen_hash:
            continue
        seen_hash.add(hval)
        imgs.append((p.stem, im))
    if not imgs:
        # fallback: keep at least one frame if all were duplicates/black
        for p in pngs:
            im = Image.open(p).convert("RGB")
            if im.size[0] > 2 and im.size[1] > 2:
                imgs.append((p.stem, im))
                break
    if not imgs:
        return False
    w = max(im.width for _, im in imgs)
    h = max(im.height for _, im in imgs)
    rows = -(-len(imgs) // cols)
    sheet = Image.new("RGB", (cols * (w + 4), rows * (h + 16)), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    for idx, (label, im) in enumerate(imgs):
        r, c = divmod(idx, cols)
        sheet.paste(im, (c * (w + 4) + 2, r * (h + 16) + 14))
        d.text((c * (w + 4) + 4, r * (h + 16) + 1), f"{title_prefix}{label}", fill=(255, 255, 128))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return True


ZOOM_SCENES = {
    "book_bios", "card_book", "chiru_house", "concert_hall", "crossover_shisha", "ep_titles", "gameover_jp", "help",
    "info_corner", "location_warp", "minigame_butchi_quiz", "minigame_fishing", "minigame_launcher", "movie_dkg",
    "name_entry", "posts_reader", "saveload_dkg", "shogo_dojo", "sound_test", "story_ep1", "sushi_shop",
    "trailer_dkg_vram", "trailer_rubbish", "village_hall",
}


def run_scenes(discs, only, jobs):
    blocks = script_blocks()
    stamps = {d: build.sha1(DISCS[d].with_suffix(".bin")) for d in discs}
    todo = []
    for d in discs:
        for name, spec in SCENES.items():
            if only and name not in only:
                continue
            todo.append((d, name, spec))

    def worker(item):
        disc, name, (route, every, frames, extra) = item
        extra = extra or {}
        run_dir = ROOT / f"work/qa/scenes_runs/{disc}/{name}"
        sheet_dir = ROOT / f"work/qa/scenes_{disc}"
        sheet_path = sheet_dir / f"{name}.png"
        sig = f"{stamps[disc]}:{route}:{every}:{frames}:{sorted(extra.items())}"
        done = run_dir / "done.txt"
        if done.exists() and done.read_text() == sig and sheet_path.exists():
            return f"{disc} {name}: cached"
        if run_dir.exists():
            shutil.rmtree(run_dir, ignore_errors=True)
        run_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", str(DISCS[disc]),
            "--out", str(run_dir), "--route-str", route, "--shot-every", str(every), "--frames", str(frames),
        ]
        if not extra.get("no_warp"):
            cmd += ["--script", str(WARPS[disc])]
            if "movie_id" in extra:
                cmd += ["--var", "SCENE='credits'", "--var", f"MOVIE_ID={extra['movie_id']}"]
            elif "script_sec" in extra:
                orig_sec = extra["script_sec"]
                was, at, now = blocks[orig_sec]
                sec, sz = (at, len(now)) if disc == "en" else (orig_sec, len(was))
                dref = (-(-sz // SECTOR) << 24) | sec
                cmd += ["--var", f"SCENE='{name}'", "--var", f"WARP_DREF={dref:#x}", "--var", f"WARP_SIZE={sz}"]
            else:
                cmd += ["--var", f"SCENE='{name}'"]
        if extra.get("sav"):
            cmd += ["--sav", str(ROOT / extra["sav"])]
        with (run_dir / "out.txt").open("w") as log:
            code = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=log).returncode
        pngs = sorted(run_dir.glob("f[0-9]*.png"))
        if (run_dir / "final.png").exists():
            pngs.append(run_dir / "final.png")
        # For warps, skip black boot frames before frame 1100 (except movie runs where playback starts early)
        min_f = 500 if ("movie_id" in extra or extra.get("no_warp")) else 1300
        picked = [p for p in pngs if p.name == "final.png" or int(re.search(r"\d+", p.stem)[0]) >= min_f]
        z = 2 if name in ZOOM_SCENES else 1
        ok = build_sheet(picked or pngs, sheet_path, cols=2, title_prefix=f"{disc.upper()} {name} ", zoom=z)
        if code == 0 and ok:
            done.write_text(sig)
        return f"{disc} {name}: exit {code} ({len(picked)} frames)"

    print(f"scenes: {len(todo)} runs across {discs}", flush=True)
    with ThreadPoolExecutor(jobs) as pool:
        for res in pool.map(worker, todo):
            print(res, flush=True)
    return 0


def run_stress_tour(jobs):
    make_stress_saves()
    stamp = build.sha1(DISCS["en"].with_suffix(".bin"))
    saves = sorted((ROOT / "work/saves").glob("stress_*.mcd"))
    # Boot cold -> skip logo/opening -> Continue -> Load Slot 1 -> map -> Circle (enter Chiru's House -> dialogue with [name]/[nick]) -> Start/Triangle
    route = (
        "1500 -;8 start;400 -;8 start;400 -;8 start;400 -;8 start;400 -;"
        "8 right;40 -;8 circle;500 -;8 circle;500 -;8 circle;200 -;8 up;40 -;8 circle;700 -;"
        "8 circle;400 -;8 circle;250 -;8 circle;250 -;8 circle;250 -;8 circle;250 -;"
        "8 start;200 -;8 down;100 -;8 circle;250 -;8 cross;180 -"
    )
    sheet_dir = ROOT / "work/qa/stress_sheets"
    sheet_dir.mkdir(parents=True, exist_ok=True)

    def worker(sav):
        name = sav.stem
        run_dir = ROOT / f"work/qa/stress_runs/{name}"
        full_sheet = sheet_dir / f"{name}_full.png"
        crop_sheet = sheet_dir / f"{name}_zoom.png"
        sig = f"{stamp}:{build.sha1(sav)}:{route}"
        done = run_dir / "done.txt"
        if done.exists() and done.read_text() == sig and full_sheet.exists() and crop_sheet.exists():
            return f"{name}: cached"
        if run_dir.exists():
            shutil.rmtree(run_dir, ignore_errors=True)
        run_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", str(DISCS["en"]),
            "--out", str(run_dir), "--sav", str(sav), "--route-str", route,
            "--shot-every", "200", "--frames", "7600",
        ]
        with (run_dir / "out.txt").open("w") as log:
            code = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=log).returncode
        pngs = [p for p in sorted(run_dir.glob("f[0-9]*.png")) if int(re.search(r"\d+", p.stem)[0]) >= 3200]
        if (run_dir / "final.png").exists():
            pngs.append(run_dir / "final.png")
        build_sheet(pngs, full_sheet, cols=4, title_prefix=f"{name} ")
        # Zoomed 2x crops of lower dialogue/status region + upper menu/money/slot region
        build_sheet(pngs, crop_sheet, cols=2, title_prefix=f"{name} ", crop=(0, 32, 320, 176), zoom=2)
        if code == 0:
            done.write_text(sig)
        return f"{name}: exit {code} ({len(pngs)} frames)"

    with ThreadPoolExecutor(jobs) as pool:
        for res in pool.map(worker, saves):
            print(res, flush=True)
    return 0


def build_cover_sheets():
    """Assemble 2x zoomed readable sheets from work/qa/cover/ shots (grouped by box type, 6 shots per sheet)."""
    cover_dir = ROOT / "work/qa/cover"
    shots_tsv = cover_dir / "shots.tsv"
    if not shots_tsv.exists():
        sys.exit("run tools/cover.py run first")
    by_box = {}
    for line in shots_tsv.read_text(encoding="utf-8").splitlines():
        n, box = line.split("\t")
        hits = list(cover_dir.glob(f"run*/p{int(n):05d}.png"))
        if hits:
            by_box.setdefault(box, []).append((int(n), hits[0]))
    out_dir = ROOT / "work/qa/cover_sheets"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    # Auto-detect the exact vertical band where cover.py drew text in each box group by comparing against the median
    # Chiru's House host frame across runs, so every box type is framed cleanly at 2x zoom with zero empty/clipped crops.
    import numpy as np
    samples = [np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
               for p in sorted(cover_dir.glob("run00/p*.png"))[:40]]
    host = np.median(samples, axis=0) if samples else None
    written = 0
    for box, items in sorted(by_box.items()):
        # Union of changed y-rows across all shots in this box group (vs host background)
        y0, y1 = 240, 0
        if host is not None:
            for _, p in items:
                arr = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
                diff = np.abs(arr - host).max(axis=2) > 24
                ys = np.nonzero(diff.any(axis=1))[0]
                if len(ys):
                    y0 = min(y0, int(ys.min()))
                    y1 = max(y1, int(ys.max()))
        if y1 <= y0:
            crop = (0, 0, 320, 224)
        else:
            cy = max(0, y0 - 12)
            ch = min(224 - cy, max(88, (y1 - cy) + 14))
            crop = (0, cy, 320, ch)
        for k in range(0, len(items), 6):
            chunk = [p for _, p in items[k:k + 6]]
            out = out_dir / f"cover_{box}_{k // 6:02d}.png"
            z = 3 if box == "storage-name" else 2
            build_sheet(chunk, out, cols=2, title_prefix=f"{box} ", crop=crop, zoom=z)
            written += 1
    print(f"wrote {written} zoomed 2x cover sheets -> {out_dir}")
    return 0


def check_inkboxes():
    """Run inkbox.py on every choice and centred menu box in the latest EN tour runs."""
    checks = [
        ("saveload_dkg Yes", "work/qa/scenes_runs/en/saveload_dkg/final.png",
         ["90,169,66,13", "--ink", "255,255,255", "--diff", "45", "--tol", "2"]),
        ("saveload_dkg No", "work/qa/scenes_runs/en/saveload_dkg/final.png",
         ["160,169,66,13", "--ink", "140,140,140", "--diff", "45", "--tol", "2"]),
        ("saveload_catch Yes/No", "work/qa/scenes_runs/en/saveload_catch/final.png",
         ["150,148,48,17", "150,165,48,16", "--ink", "255,255,255", "--diff", "90", "--tol", "2"]),
        ("saveload Yes/No", "work/qa/scenes_runs/en/saveload/final.png",
         ["149,177,36,16", "149,199,36,16", "--ink", "255,255,255", "--diff", "20", "--tol", "2"]),
        ("saveload title", "work/qa/scenes_runs/en/saveload/final.png",
         ["78,18,166,28", "--ink", "172,74,197", "--diff", "40", "--tol", "2"]),
        ("options title", "work/qa/scenes_runs/en/options/final.png",
         ["92,16,136,24", "--ink", "255,255,0", "--diff", "60", "--tol", "2"]),
        ("minigame_launcher", "work/qa/scenes_runs/en/minigame_launcher/final.png",
         ["165,43,69,18", "165,61,69,18", "165,79,69,18", "165,97,69,18", "--ink", "255,255,255", "--diff", "40", "--tol", "2"]),
        ("scenario_hub", "work/qa/scenes_runs/en/scenario_hub/final.png",
         ["128,140,70,13", "128,156,70,13", "128,171,70,13", "--ink", "40,20,0", "--diff", "45", "--tol", "2"]),
        ("village choice box", "work/qa/sweep/en/s77327/f004800.png",
         ["200,33,80,15", "200,50,80,15", "200,67,80,15", "200,84,80,15", "200,101,80,15", "200,118,80,15",
          "--ink", "255,180,0", "--diff", "80", "--tol", "2"]),
    ]
    failed = 0
    for label, shot, args in checks:
        r = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "inkbox.py", shot, *args],
                           cwd=ROOT, capture_output=True, text=True)
        status = "OK" if r.returncode == 0 else f"FAIL({r.returncode})"
        print(f"inkbox {label:22s}: {status}")
        if r.returncode != 0:
            print(r.stdout + r.stderr)
            failed += 1
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("export", "stress-saves", "scenes", "stress-tour", "cover-sheets", "inkbox"))
    ap.add_argument("only", nargs="*")
    ap.add_argument("--disc", choices=("en", "jp", "both"), default="both")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    if a.cmd == "export":
        return export_text()
    if a.cmd == "stress-saves":
        return make_stress_saves()
    if a.cmd == "scenes":
        return run_scenes(("jp", "en") if a.disc == "both" else (a.disc,), set(a.only), a.jobs)
    if a.cmd == "stress-tour":
        return run_stress_tour(a.jobs)
    if a.cmd == "inkbox":
        return check_inkboxes()
    return build_cover_sheets()


if __name__ == "__main__":
    sys.exit(main())
