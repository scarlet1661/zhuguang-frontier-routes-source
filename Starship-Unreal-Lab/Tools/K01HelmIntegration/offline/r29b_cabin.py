"""Build the revised cumulative R29b cabin on the accepted R25 scene and record its manifests.

Run without arguments to build; pass camera names after "--" on the saved R29 scene to render.
"""
import importlib
import os
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

R25 = room.OUT.parent / "R25"
OUT = room.OUT.parent / "R29b"
SOURCE = R25 / "K01-R25.blend"
CANDIDATE = OUT / "K01-R29b.blend"
BASE_SHA = "57741a30e5dc5be2083bc90a7f6256b46e3c7f7b03385e75ff1bdf62726e09a2"


def build():
    if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        raise ValueError("R29 requires the accepted R25 scene")
    if room.preview.digest(SOURCE) != BASE_SHA:
        raise ValueError("R25 baseline differs from the accepted revision")
    room.preview.select_visor(False)
    detail = importlib.import_module("r29b_detail")
    probe = importlib.import_module("r26_check")
    graph = bpy.context.evaluated_depsgraph_get()
    before = {name: probe.digest_mesh(bpy.data.objects[name], graph) for name in detail.PULLS}
    rows, slots = detail.build()
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    after = {name: probe.digest_mesh(bpy.data.objects[name], graph) for name in detail.PULLS}
    if before != after:
        raise ValueError("The collar edit moved pull geometry or UVs")
    bpy.context.preferences.filepaths.save_version = 0
    OUT.mkdir(parents=True, exist_ok=True)
    temporary = CANDIDATE.with_name("new-K01-R29b.blend")
    if temporary.exists():
        raise ValueError("Unfinished previous save")
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary), compress=True)
    os.replace(temporary, CANDIDATE)
    ident = room.preview.digest(CANDIDATE)
    retire = room.read_json(room.preview.EVIDENCE / "K01HelmIntegration/craft-r22/assembly.json")["retireVisuals"]
    for variant in ("A", "B"):
        previous = room.read_json(R25 / f"assembly-{variant}.json")
        if previous["sha256"] != BASE_SHA:
            raise ValueError("Wrong R25 assembly for the R29 merge")
        room.save_json(OUT / f"assembly-{variant}.json",
                       dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE),
                            baseSourceSHA256=BASE_SHA, changes=room.merge_changes(previous["changes"], rows),
                            variant=variant, defaultVariant="A", requiresSelectionBeforeExport=variant != "A",
                            previewBaselineSHA256=BASE_SHA, retireVisuals=retire))
    room.save_json(OUT / "changes-r29b.json",
                   dict(source=str(CANDIDATE), sha256=ident, baseSource=str(SOURCE), baseSourceSHA256=BASE_SHA,
                        changes=rows, slots=slots, editedGeometryDigests=after,
                        authorship={"r29b_detail": room.preview.digest(HERE / "r29b_detail.py")}))
    # Camera table for the client capture, bound to this source. The capture no longer waits for
    # offline renders; offline frames are checked against the same table when they are compared.
    room.save_json(OUT / "cameras.json",
                   dict(sourceSHA256=ident, frames={name: dict(eye=list(eye), aim=list(aim), fov=fov)
                                                   for name, (eye, aim, fov) in room.CAMERAS.items()}))
    print("R29b", ident, len(rows))


def photograph(names):
    room.OUT = OUT
    room.CANDIDATE = CANDIDATE
    setup = room.preview.render_setup

    def keep_scene_between_frames():
        scene = setup()
        scene.render.use_persistent_data = True  # only the camera moves; do not rebuild the scene per frame
        return scene

    room.preview.render_setup = keep_scene_between_frames
    room.photograph(names, False)


if __name__ == "__main__":
    if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1:
        photograph(sys.argv[sys.argv.index("--") + 1:])
    else:
        build()
        # Same process, same saved scene: run the self-check without a second Blender launch.
        importlib.import_module("r29b_check").verify(just_saved=True)
