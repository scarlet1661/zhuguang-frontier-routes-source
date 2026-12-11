"""Appends the H24 passage fittings into an open K session, in the baseline scripts' own terms.

For the integrator, inside a model script (after `parts`, `coll` exist, as in model_hab1037.py):

    exec(Path(".../candidate-h24-passage-fittings/source/h24_append.py").read_text(encoding="utf8"))
    done = append_h24(Path(".../candidate-h24-passage-fittings"), parts, coll)

append_h24 deletes what changes-h24.json lists under "delete" (nothing in this delivery), appends the library
objects at their stored coordinates, points them at the finishes that already exist in the session (no ".001"
copies) and adds their rows to `parts`. All five finishes exist in the baseline. It saves nothing.

As a command it is a dry run on the baseline, to prove the library goes in; the file is never saved:

    blender <K01-HAB-H08R3DHab14F18K19B22C21C22DE.blend> --python h24_append.py -- <package dir>
"""
import json
from pathlib import Path
import sys

import bpy


def append_h24(package, parts, coll):
    package = Path(package)
    change = json.loads((package / "changes-h24.json").read_text(encoding="utf8"))
    gone = []
    for entry in change["delete"]:
        obj = bpy.data.objects.get(entry["object"])
        assert obj is not None, entry["object"] + " is not in this session"
        bpy.data.objects.remove(obj, do_unlink=True)
        gone.append(entry["object"])
    parts[:] = [row for row in parts if row["object"] not in gone]
    present = {m.name for m in bpy.data.materials}
    taken = {o.name for o in bpy.data.objects}
    assert not taken & set(change["append"]), "an H24 object name is already used in this session"
    with bpy.data.libraries.load(str(package / change["library"]), link=False) as (src, dst):
        assert sorted(src.objects) == sorted(change["append"]), "library and changes-h24.json disagree"
        dst.objects = list(change["append"])
    rows = {row["object"]: row for row in change["changes"]}
    for obj in dst.objects:
        assert obj.name in rows, obj.name + " was renamed on append"
        coll.objects.link(obj)
        finish = change["materialMap"][obj.name]["finish"]
        came = obj.data.materials[0]
        if came.name != finish:                       # Blender renamed the incoming copy; use the session's finish
            assert finish in present, finish
            obj.data.materials[0] = bpy.data.materials[finish]
            if came.users == 0:
                bpy.data.materials.remove(came)
        parts.append(dict(rows[obj.name]))
    return dict(removed=gone, added=len(dst.objects))


if __name__ == "__main__" and "--" in sys.argv:
    target = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    old = json.loads(source.with_name("changes.json").read_bytes())
    expected = json.loads((target / "changes-h24.json").read_text(encoding="utf8"))["finishesNotInBaselineFile"]
    rows = old["changes"]
    before = (len(bpy.data.objects), len(bpy.data.materials), len(rows))
    names_before = {m.name for m in bpy.data.materials}
    collection = bpy.data.collections.new("H24 | passage fittings (dry run)")
    bpy.context.scene.collection.children.link(collection)
    result = append_h24(target, rows, collection)
    assert len({r["object"] for r in rows}) == len(rows)
    finishes = sorted({o.data.materials[0].name for o in collection.objects})
    new_materials = sorted({m.name for m in bpy.data.materials} - names_before)
    assert new_materials == expected, new_materials
    zones = {}
    for row in rows[before[2]:]:
        zones[row["zone"]] = zones.get(row["zone"], 0) + 1
    print("H24 APPEND DRY RUN", json.dumps(dict(baseline=source.name, objects=[before[0], len(bpy.data.objects)],
                                                materials=[before[1], len(bpy.data.materials)], rows=[before[2], len(rows)],
                                                finishesUsed=finishes, newMaterials=new_materials, rowsAddedByZone=zones,
                                                removed=result["removed"], added=result["added"])))
    print("baseline not saved")
