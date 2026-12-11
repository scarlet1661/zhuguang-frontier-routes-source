"""Appends the H22 curtain and towel into an open K session, in the baseline scripts' own terms.

For the integrator, inside a model script (after `parts`, `coll` exist, as in model_hab1037.py):

    exec(Path(".../candidate-h22-cloth-load/source/h22_append.py").read_text(encoding="utf8"))
    done = append_h22(Path(".../candidate-h22-cloth-load"), parts, coll)

append_h22 deletes what changes-h22.json lists under "delete" (the baseline curtain, its piped seam and the baseline
towel) together with their rows, appends the library objects at their stored coordinates, points them at the finishes
that already exist in the session (no ".001" copies) and adds their rows to `parts`. All four finishes exist in the
baseline. The curtain keeps its vertex group "sway". It saves nothing.

As a command it is a dry run on the baseline, to prove the library goes in; the file is never saved:

    blender <K01-HAB-H08R3DHab14F18K19B22C21C22DEF23D.blend> --python h22_append.py -- <package dir>
"""
import json
from pathlib import Path
import sys

import bpy


def append_h22(package, parts, coll):
    package = Path(package)
    change = json.loads((package / "changes-h22.json").read_text(encoding="utf8"))
    gone = []
    for entry in change["delete"]:
        obj = bpy.data.objects.get(entry["object"])
        assert obj is not None, entry["object"] + " is not in this session"
        bpy.data.objects.remove(obj, do_unlink=True)
        gone.append(entry["object"])
    parts[:] = [row for row in parts if row["object"] not in gone]
    present = {m.name for m in bpy.data.materials}
    taken = {o.name for o in bpy.data.objects}
    assert not taken & set(change["append"]), "an H22 object name is already used in this session"
    with bpy.data.libraries.load(str(package / change["library"]), link=False) as (src, dst):
        assert sorted(src.objects) == sorted(change["append"]), "library and changes-h22.json disagree"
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
    expected = json.loads((target / "changes-h22.json").read_text(encoding="utf8"))["finishesNotInBaselineFile"]
    rows = old["changes"]
    before = (len(bpy.data.objects), len(bpy.data.materials), len(rows))
    names_before = {m.name for m in bpy.data.materials}
    collection = bpy.data.collections.new("H22 | cloth under load (dry run)")
    bpy.context.scene.collection.children.link(collection)
    result = append_h22(target, rows, collection)
    assert len({r["object"] for r in rows}) == len(rows)
    finishes = sorted({o.data.materials[0].name for o in collection.objects})
    new_materials = sorted({m.name for m in bpy.data.materials} - names_before)
    assert new_materials == expected, new_materials
    zones = {}
    for row in rows[before[2] - len(result["removed"]):]:
        zones[row["zone"]] = zones.get(row["zone"], 0) + 1
    print("H22 APPEND DRY RUN", json.dumps(dict(baseline=source.name, objects=[before[0], len(bpy.data.objects)],
                                                materials=[before[1], len(bpy.data.materials)], rows=[before[2], len(rows)],
                                                finishesUsed=finishes, newMaterials=new_materials, rowsAddedByZone=zones,
                                                removed=result["removed"], added=result["added"],
                                                vertexGroups={o.name: [g.name for g in o.vertex_groups] for o in collection.objects if o.vertex_groups})))
    print("baseline not saved")
