"""Default names of the EXE in English: tables and code of tools/asm/names.asm, filled from script/exe.json.

    python -X utf8 tools/names.py     assemble against the original EXE and list the changed ranges
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import latin  # noqa: E402
from extract import SPACE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXE = "SLPS_029.44"
STRIDE, LETTERS = 20, 8
# rows of script/exe.json by offset: family and given name, then ^N03 to ^N12; the village girl and her nicknames
NAMES = ("0133c", "01350", "01364", "52aa8", "52ab0", "52ab8", "01370", "0137c", "52ac0", "52ac8", "52ad0", "52ad8")
NICKS = ("52a9c", "012fc", "0130c", "01318", "0132c")


def entry(name, padded):
    if not 0 < len(name) <= LETTERS:
        raise ValueError(f"name {name!r}: 1 to {LETTERS} letters")
    return (latin.encode(name) + SPACE * (LETTERS - len(name) if padded else 0)).ljust(STRIDE, b"\0")


def include():
    en = {r["id"].split("_")[1]: r["en"] for r in json.loads((ROOT / "script/exe.json").read_text(encoding="utf-8"))}
    out = [f"FAMILY_LETTERS equ {len(en[NAMES[0]])}", f"GIVEN_LETTERS equ {len(en[NAMES[1]])}"]
    for label, ids in (("name_table", NAMES), ("nick_table", NICKS)):
        out.append(f"{label}:")
        for i in ids:
            out.append("    .byte " + ", ".join(f"0x{b:02x}" for b in entry(en[i], i in NAMES[:2])) + f"  ; {en[i]}")
    return "\n".join(out) + "\n"


def patch(exe):
    """The EXE's bytes with the names in place."""
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="names-") as tmp:
        tmp = Path(tmp)
        (tmp / EXE).write_bytes(exe)
        (tmp / "names.inc").write_text(include(), encoding="ascii", newline="\n")
        (tmp / "names.asm").write_text((ROOT / "tools/asm/names.asm").read_text(encoding="utf-8"), encoding="utf-8")
        run = subprocess.run([str(ROOT / "tools/armips/armips.exe"), "names.asm"], cwd=tmp, capture_output=True, text=True)
        if run.returncode:
            raise RuntimeError(f"armips: {run.stdout}{run.stderr}")
        out = (tmp / EXE).read_bytes()
    if len(out) != len(exe):
        raise RuntimeError(f"armips changed the EXE's size: {len(exe)} to {len(out)}")
    return bytearray(out)


def main():
    import archive
    exe = bytes(archive.original()[0])
    new = patch(exe)
    words = [o for o in range(0, len(exe), 4) if exe[o:o + 4] != new[o:o + 4]]
    start = prev = None
    for o in [*words, None]:
        if prev is not None and (o is None or o > prev + 16):
            print(f"{start + 0x80137800:x}..{prev + 0x80137804:x}")
            start = None
        if start is None:
            start = o
        prev = o


if __name__ == "__main__":
    main()
