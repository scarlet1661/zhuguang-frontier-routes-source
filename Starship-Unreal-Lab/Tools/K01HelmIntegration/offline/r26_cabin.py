"""Build the R26 cabin on top of the accepted R25 scene and record its manifests."""
import importlib
import json
import os
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

R25 = room.OUT.parent / "R25"
OUT = room.OUT.parent / "R26"
SOURCE = R25 / "K01-R25.blend"
CANDIDATE = OUT / "K01-R26.blend"
R22 = room.preview.EVIDENCE / "K01HelmIntegration/craft-r22/assembly.json"
BASE_SHA = "57741a30e5dc5be2083bc90a7f6256b46e3c7f7b03385e75ff1bdf62726e09a2"


def build():
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError("R26 requires the accepted R25 scene")
    if room.preview.digest(SOURCE) != BASE_SHA:
        raise ValueError("R25 baseline differs from the accepted revision")
    room.preview.select_visor(False)
    rows = importlib.import_module("r26_detail").build()
    bpy.context.view_layer.update()
    base = room.read_json(R22)
    bpy.context.preferences.filepaths.save_version = 0
    OUT.mkdir(parents=True, exist_ok=True)
    temporary = CANDIDATE.with_name("new-K01-R26.blend")
    if temporary.exists():
        raise ValueError("Unfinished previous save")
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary), compress=True)
    os.replace(temporary, CANDIDATE)
    ident = room.preview.digest(CANDIDATE)
    for variant in ("A", "B"):
        previous = room.read_json(R25 / f"assembly-{variant}.json")
        if previous["sha256"] != BASE_SHA:
            raise ValueError("Wrong R25 assembly for the R26 merge")
        changes = room.merge_changes(previous["changes"], rows)
        room.save_json(OUT / f"assembly-{variant}.json",
                       dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE),
                            baseSourceSHA256=BASE_SHA, changes=changes, variant=variant,
                            defaultVariant="A", requiresSelectionBeforeExport=variant != "A",
                            previewBaselineSHA256=BASE_SHA,
                            retireVisuals=base["retireVisuals"]))
    room.save_json(OUT / "changes-r26.json",
                   dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE),
                        baseSourceSHA256=BASE_SHA, changes=rows,
                        authorship={name: room.preview.digest(HERE / (name + ".py"))
                                    for name in ("r26_detail",)}))
    print("R26", ident, len(rows))


def photograph(names):
    room.OUT = OUT
    room.CANDIDATE = CANDIDATE
    room.photograph(names, False)


if __name__ == "__main__":
    build()
