"""Build the R27 gasper mechanism on top of the accepted R26 scene and record its manifests."""
import importlib
import os
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

R26 = room.OUT.parent / "R26"
OUT = room.OUT.parent / "R27"
SOURCE = R26 / "K01-R26.blend"
CANDIDATE = OUT / "K01-R27.blend"
BASE_SHA = "d450adcbdc8631769519fce58aa3bc38f4674014b48adeddb1c69c41a9fddad2"


def build():
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError("R27 requires the accepted R26 scene")
    if room.preview.digest(SOURCE) != BASE_SHA:
        raise ValueError("R26 baseline differs from the recorded revision")
    room.preview.select_visor(False)
    rows = importlib.import_module("r27_detail").build()
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    OUT.mkdir(parents=True, exist_ok=True)
    temporary = CANDIDATE.with_name("new-K01-R27.blend")
    if temporary.exists():
        raise ValueError("Unfinished previous save")
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary), compress=True)
    os.replace(temporary, CANDIDATE)
    ident = room.preview.digest(CANDIDATE)
    for variant in ("A", "B"):
        previous = room.read_json(R26 / f"assembly-{variant}.json")
        if previous["sha256"] != BASE_SHA:
            raise ValueError("Wrong R26 assembly for the R27 merge")
        changes = room.merge_changes(previous["changes"], rows)
        room.save_json(OUT / f"assembly-{variant}.json",
                       dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE),
                            baseSourceSHA256=BASE_SHA, changes=changes, variant=variant,
                            defaultVariant="A", requiresSelectionBeforeExport=variant != "A",
                            previewBaselineSHA256=BASE_SHA,
                            retireVisuals=room.read_json(
                                room.preview.EVIDENCE / "K01HelmIntegration/craft-r22/assembly.json"
                            )["retireVisuals"]))
    room.save_json(OUT / "changes-r27.json",
                   dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE),
                        baseSourceSHA256=BASE_SHA, changes=rows,
                        authorship={name: room.preview.digest(HERE / (name + ".py"))
                                    for name in ("r27_detail",)}))
    print("R27", ident, len(rows))


def photograph(names):
    room.OUT = OUT
    room.CANDIDATE = CANDIDATE
    room.photograph(names, False)


if __name__ == "__main__":
    build()
