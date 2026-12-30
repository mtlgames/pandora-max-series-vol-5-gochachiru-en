"""Glossary rows of the Vol. 1-4 translation repos whose Japanese term occurs in this script.

    python -X utf8 tools/series_terms.py [--rows]   summary and conflicts; --rows prints glossary table rows

Read-only on the sibling repos. The crossover chapters must spell the cast as those games do.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import units  # noqa: E402

SIBLINGS = sorted(ROOT.parent.glob("pandora-max-series-vol-[1-4]-*/glossary.md"))
# D9: a guest is spelled as in the game it comes from. Vol. 2's file met these Rubbish Blazon names first.
HOME = {"フォルキュアス": "3", "イフレー村": "3", "カーレイル王国": "3"}
# Everyday words, or terms that mean something else in this game: no binding row.
SKIP = set("ノース ライター 竜士 森に惑わされ 院長 村長 食堂 神経衰弱 オールマイティ ゴールド かな マイ 地竜 空竜 "
           "ハンカチ 差込口 コンバート ノーマル 服２着 クルミ 会長 スライム ちび スラム カカスのくちばし 知力 "
           "守護神 １日目 管理人 三種の神器 勇者様 長老様 勇者 会合 外伝 別荘 生徒会長 副会長 書記".split())


def corpus():
    """All text, a separator between units and speakers; [n] removed so a term split over lines is found."""
    seen = []
    for _, _, us in units.load():
        for u in us:
            seen += [u["speaker"], units.TOKEN.sub("", u["jp"].replace("[n]", ""))]
    return "\n".join(dict.fromkeys(seen))


def rows():
    """(vol, jp, en, notes, avoid) of each table row; a JP cell may list forms split by ' / '."""
    for path in SIBLINGS:
        vol = re.search(r"vol-(\d)", str(path.parent))[1]
        for line in path.read_text(encoding="utf-8").splitlines():
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(c) >= 2 and re.search(r"[぀-ヿ一-鿿]", c[0]) and c[1]:
                c += [""] * (5 - len(c))
                for jp in c[0].split(" / "):
                    yield vol, jp.strip("` "), c[1], c[3], c[4]


def main():
    text = corpus()
    ours = (ROOT / "glossary.md").read_text(encoding="utf-8").split("## Guests")[0]
    own = {jp.strip() for line in ours.splitlines() if line.startswith("|") for jp in line.split("|")[1].split("/")}
    found, clash = {}, []
    for vol, jp, en, notes, avoid in rows():
        if len(jp) < 2 or jp not in text or jp in SKIP or jp in own or HOME.get(jp, vol) != vol:
            continue
        first = found.get(jp)
        if not first:
            found[jp] = (vol, en, notes, avoid)
        elif first[1].split(" / ")[0].lower() != en.split(" / ")[0].lower():
            clash.append(f"{jp}: Vol. {first[0]} {first[1]!r}, Vol. {vol} {en!r}")
    if "--rows" in sys.argv:
        for jp, (vol, en, notes, avoid) in found.items():
            print(f"| {jp} | {en} | | {'; '.join(x for x in (notes, 'Vol. ' + vol) if x and x != '-')} | {avoid} |")
        return
    print(len(found), "terms;", len(clash), "conflicts")
    print("\n".join(clash))


if __name__ == "__main__":
    main()
