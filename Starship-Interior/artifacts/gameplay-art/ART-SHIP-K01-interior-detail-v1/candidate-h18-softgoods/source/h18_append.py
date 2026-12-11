"""Appends the H18 soft goods into an open baseline session, in the baseline scripts' own terms.

For the integrator, inside a model script (after `parts`, `coll` exist, as in model_hab1036.py):

    exec(Path(".../candidate-h18-softgoods/source/h18_append.py").read_text(encoding="utf8"))
    append_h18(Path(".../candidate-h18-softgoods"), parts, coll)

append_h18 removes the four baseline objects listed in changes-h18.json (and their rows in `parts`), appends
the four library objects, points them at the finishes that already exist in the session (no ".001" copies)
and adds their rows to `parts`. It saves nothing.

As a command it is a dry run on the baseline, to prove the library goes in; the file is never saved:

    blender <baseline .blend> --python h18_append.py -- <package dir>
"""
import json
from pathlib import Path
import sys

import bpy


def append_h18(package, parts, coll):
    package = Path(package)
    change = json.loads((package / "changes-h18.json").read_text(encoding="utf8"))
    gone = []
    for entry in change["delete"]:
        obj = bpy.data.objects.get(entry["object"])
        assert obj is not None, entry["object"] + " is not in this session"
        assert obj.data.materials[0].name == entry["finish"], entry["object"]
        bpy.data.objects.remove(obj, do_unlink=True)
        gone.append(entry["object"])
    parts[:] = [row for row in parts if row["object"] not in gone]
    present = {m.name for m in bpy.data.materials}
    with bpy.data.libraries.load(str(package / change["library"]), link=False) as (src, dst):
        assert sorted(src.objects) == sorted(change["append"]), "library and changes-h18.json disagree"
        dst.objects = list(change["append"])
    rows = {row["object"]: row for row in change["changes"]}
    for obj in dst.objects:
        assert obj.name in rows, obj.name + " was renamed on append: an object of that name already exists"
        coll.objects.link(obj)
        finish = change["materialMap"][obj.name]["finish"]
        came = obj.data.materials[0]
        if came.name != finish:                       # Blender renamed the incoming copy; use the session's finish
            assert finish in present
            obj.data.materials[0] = bpy.data.materials[finish]
            if came.users == 0:
                bpy.data.materials.remove(came)
        parts.append(dict(rows[obj.name]))
    return dict(removed=gone, added=[o.name for o in dst.objects])


if __name__ == "__main__" and "--" in sys.argv:
    target = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    old = json.loads(source.with_name("changes.json").read_bytes())
    rows = old["changes"]
    before = (len(bpy.data.objects), len(bpy.data.materials), len(rows))
    collection = bpy.data.collections.new("H18 | soft goods (dry run)")
    bpy.context.scene.collection.children.link(collection)
    result = append_h18(target, rows, collection)
    names = {o.name for o in bpy.data.objects}
    assert all(n in names for n in result["added"]) and not any(n in names for n in result["removed"])
    assert len({r["object"] for r in rows}) == len(rows)
    finishes = {o.name: o.data.materials[0].name for o in collection.objects}
    stray = [m.name for m in bpy.data.materials if "." in m.name and m.name.split(".")[0] in ("Canvas1036", "Twill1036", "Ivory1036")]
    assert not stray, stray
    print("H18 APPEND DRY RUN", json.dumps(dict(baseline=source.name, objects=[before[0], len(bpy.data.objects)],
                                                materials=[before[1], len(bpy.data.materials)], rows=[before[2], len(rows)],
                                                finishes=finishes, **result)))
    print("baseline not saved")
