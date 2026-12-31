"""tbl/units.tsv covers every string a player reads, and the token form of a unit gives the stored codes back."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import units  # noqa: E402

LOADED = units.load()


def test_every_row_with_text_is_in_one_unit():
    made = {line.split("\t")[0] for line in (ROOT / "tbl/generated.tsv").read_text(encoding="utf-8").splitlines()[1:]}
    for path, rows, us in LOADED:
        ids = [r["id"] for u in us for r in u["rows"]]
        assert len(ids) == len(set(ids)), path.stem
        left = [r["id"] for r in rows if r["status"] != "data" and r["id"] not in set(ids) | made
                and units.text_in(r["jp"])]
        assert not left, (path.stem, left[:5])


def test_tokens_round_trip():
    for _, _, us in LOADED:
        for u in us:
            raw = "".join(r["jp"] for r in u["rows"])
            assert u["head"] + units.to_raw(u["jp"]) + u["tail"] == raw or u["jp"].lower() != u["jp"], u["id"]


def test_a_new_page_starts_with_a_whole_line():
    unit = dict(box="antique", lines=3, first=None, head="", tail="")
    raw = units.layout(unit, "Gold Shachihoko[page]A Nagoya specialty. You can't cook with this one, though.", 236)
    assert raw == "Gold Shachihoko^LA Nagoya specialty. You can't^mcook with this one, though."


def test_a_long_name_closes_up_only_as_far_as_it_must():
    unit = dict(box="answer", lines=1, first=None, head="", tail="")
    for text, codes in (("Snow White", ""), ("The Tale of the Soga Brothers", "^PC000"),
                        ("A Portrait of the Artist as a Young Man", "^PC255")):
        assert units.layout(unit, text, 196) == (f"{codes}{text}^PC001" if codes else text)


def test_layout_waits_before_a_line_scrolls_away():
    unit = dict(box="house", lines=3, first=2, head="", tail="^L")
    raw = units.layout(unit, " ".join(["Mmmo-mo-mo and a few more words."] * 12), 256)
    runs = raw.removesuffix("^L").split("^M")
    assert runs[0].count("^m") <= 1 and all(r.count("^m") <= 2 for r in runs[1:])
