"""Compare the two exported pillow-side skins at their shared edge and stage the delta."""
import json
from pathlib import Path
import shutil
import sys

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import berth_fold_clearance as mesh
import sliding_fronts as geo

OLD = geo.STUDY / "berth-reading-zone-b-joints"
OUT = geo.STUDY / "berth-reading-zone-b-pillow-joint"
READ = "part_00156"
PAD = "part_00153"


def contacts(parts):
    def tree(tag):
        vertices, faces = parts[tag]
        return BVHTree.FromPolygons(vertices.tolist(), [face.tolist() for face in faces])

    def coordinates(tag, face):
        vertices, faces = parts[tag]
        return tuple(sorted(tuple(p) for p in vertices[faces[face]].round(4)))

    pairs = tree(READ).overlap(tree(PAD))
    return {(coordinates(READ, i), coordinates(PAD, j)) for i, j in pairs}


def run():
    addon, = Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py")
    sys.path.insert(0, str(addon.parent))
    baseline = mesh.read(OLD / "geometry.json")["assets"]
    old, new, assets, copies = {}, {}, {}, []
    for directory, tag in (("metal", READ), ("soft", PAD)):
        root = OUT / directory
        row = mesh.read(root / "geometry.json")["assets"][tag]
        oldrow = baseline[tag]
        assert all(row[f] == oldrow[f] for f in ["asset", "pivot", "slots", "bindings", "uvChannels"])
        fbx = Path(row["asset"]).name + ".fbx"
        for target, path, spec in ((old, OLD / "fbx" / fbx, oldrow), (new, root / "fbx" / fbx, row)):
            assert mesh.digest(path) == spec["sha256"]
            contents = dict(mesh.raw_fbx(path, {tag: geo.rows[tag]}))
            assert contents.keys() == {tag}
            target.update(contents)
        assert row["sha256"] != oldrow["sha256"]
        assets[tag] = row
        copies.append(root / "fbx" / fbx)
    before = contacts(old)
    after = contacts(new)
    added = after - before
    assert not added, (len(before), len(after), list(added)[:1])
    (OUT / "fbx").mkdir(exist_ok=True)
    for source in copies:
        shutil.copyfile(source, OUT / "fbx" / source.name)
    result = dict(assets=assets, testOnly=True, desktopInstalled=False, addCollision=False,
                  baselineMountSha256=mesh.digest(OLD / "mounted/files.json"),
                  columnPadContacts=dict(before=len(before), after=len(after), new=len(added)))
    (OUT / "geometry.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print("Exported FBXs: bedside column and upholstery", result["columnPadContacts"], flush=True)


if __name__ == "__main__":
    run()
