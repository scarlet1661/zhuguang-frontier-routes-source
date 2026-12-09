"""Build the R28 repair on top of the cooked R27 scene and record its manifests."""
import importlib
import os
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

R27 = room.OUT.parent / "R27"
OUT = room.OUT.parent / "R28"
SOURCE = R27 / "K01-R27.blend"
CANDIDATE = OUT / "K01-R28.blend"
BASE_SHA = "b10c61aea376b13298b30ae1e03b761dcff054b039b4b13e8cbc664d34f838a6"


def build():
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError("R28 requires the cooked R27 scene")
    if room.preview.digest(SOURCE) != BASE_SHA:
        raise ValueError("R27 baseline differs from the recorded revision")
    room.preview.select_visor(False)
    rows = importlib.import_module("r28_detail").build()
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    OUT.mkdir(parents=True, exist_ok=True)
    temporary = CANDIDATE.with_name("new-K01-R28.blend")
    if temporary.exists():
        raise ValueError("Unfinished previous save")
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary), compress=True)
    os.replace(temporary, CANDIDATE)
    ident = room.preview.digest(CANDIDATE)
    retire = room.read_json(room.preview.EVIDENCE / "K01HelmIntegration/craft-r22/assembly.json")["retireVisuals"]
    for variant in ("A", "B"):
        previous = room.read_json(R27 / f"assembly-{variant}.json")
        if previous["sha256"] != BASE_SHA:
            raise ValueError("Wrong R27 assembly for the R28 merge")
        room.save_json(OUT / f"assembly-{variant}.json",
                       dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE),
                            baseSourceSHA256=BASE_SHA, changes=room.merge_changes(previous["changes"], rows),
                            variant=variant, defaultVariant="A", requiresSelectionBeforeExport=variant != "A",
                            previewBaselineSHA256=BASE_SHA, retireVisuals=retire))
    room.save_json(OUT / "changes-r28.json",
                   dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE), baseSourceSHA256=BASE_SHA,
                        changes=rows, authorship={name: room.preview.digest(HERE / (name + ".py"))
                                                  for name in ("r28_detail", "r27_detail")}))
    print("R28", ident, len(rows))


def photograph(names):
    room.OUT = OUT
    room.CANDIDATE = CANDIDATE
    room.photograph(names, False)


if __name__ == "__main__":
    import argparse
    if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1:
        photograph(sys.argv[sys.argv.index("--") + 1:])
    else:
        build()
