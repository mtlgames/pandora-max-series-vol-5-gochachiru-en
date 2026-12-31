"""The phase 6 gates see what is missing, and the crossover's chapters run in the order the game plays them."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import review  # noqa: E402
import routes_story  # noqa: E402


def test_a_picture_nobody_looked_at_is_reported():
    pics = {"1_00": (0, 8, 8, "a"), "1_01": (0, 8, 8, "b"), "2_00": (0, 8, 8, "b"), "2_01": (0, 8, 8, "c")}
    assert gfx.uncovered(pics, {"1_00"}, {"2_00": "art", "2_01": "art"}) == []
    assert [x.split(":")[0] for x in gfx.uncovered(pics, {"1_00"}, {"2_01": "art"})] == ["1_01"]
    assert len(gfx.uncovered(pics, {"1_00", "2_00"}, {"1_01": "art", "2_01": ""})) == 2


def test_a_chapter_outside_the_manifest_is_reported():
    assert review.unlisted({"01_a", "24_quiz_1"}, "01_a\tpath\tsha\ttime\n") == ["24_quiz_1"]


def test_alfred_is_recruited_before_his_ending():
    route = routes_story.routes()[42664]
    assert route.index(50841) < route.index(51780) < route.index(50775)
