"""Author CPU previews of the hold in one of four variants (wrapper round ship_photo.py; nothing is saved to the scene).

blender <scene.blend> --background --python c01_photo.py -- <cameras.json> <renders dir> <width> <height> <samples> <variant> [view ...]

variant         scene                 shown                                             frames (cameras.json load)   folder
before          K01-HOLD-BASE.blend   the base                                          empty                        before
after           K01-HOLD-C01.blend    base + fixed parts (cargo and securing hidden)    empty                        after
loaded-before   K01-HOLD-C01.blend    base + cargo stand-ins (every C01 part hidden)    drawn                        loaded-before
loaded-after    K01-HOLD-C01.blend    everything                                        drawn                        loaded-after
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
import ship_photo

NEW, STAND, CARGO = "C01 |", "C01 stand-in |", "C01 | crate-borne securing |"
SCENE = {"before": "K01-HOLD-BASE.blend", "after": "K01-HOLD-C01.blend", "loaded-before": "K01-HOLD-C01.blend", "loaded-after": "K01-HOLD-C01.blend"}


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    table, out, width, height, samples, variant = Path(rest[0]), Path(rest[1]).resolve() / rest[5], int(rest[2]), int(rest[3]), int(rest[4]), rest[5]
    if Path(bpy.data.filepath).name != SCENE[variant]:
        raise ValueError((variant, "wants", SCENE[variant], "open:", bpy.data.filepath))
    hidden = 0
    for obj in bpy.data.objects:
        name = obj.name
        hide = ((variant == "after" and (name.startswith(STAND) or name.startswith(CARGO)))
                or (variant == "loaded-before" and name.startswith(NEW)))
        if hide:
            obj.hide_render = True
            hidden += 1
    load = "drawn" if variant.startswith("loaded") else "empty"
    frames = json.loads(table.read_text(encoding="utf8"))["frames"]
    names = [n for n in (rest[6:] or sorted(frames)) if frames[n].get("load", "empty") == load]
    print("VARIANT", variant, "hidden", hidden, "frames", len(names), flush=True)
    if not names:
        return
    ship_photo.photograph(table, out, width, height, samples, names)
    receipt = out / "frames.json"
    record = json.loads(receipt.read_text(encoding="utf8"))
    record["variant"], record["hiddenObjects"] = variant, hidden
    receipt.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


main()
