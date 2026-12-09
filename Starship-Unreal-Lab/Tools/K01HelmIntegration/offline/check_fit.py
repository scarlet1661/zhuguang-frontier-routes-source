"""Check new visible geometry in the reopened offline assembly against R22 protected surfaces."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "fit"))
import door_glass_clearance as stock
import preview
import seat_shell

from hashlib import file_digest


def verify(deep):
    record = preview.FINAL
    model = record / "K01-R23.blend"
    if Path(bpy.data.filepath).resolve() != model:
        raise ValueError("Expected reopened R23 offline scene")
    with model.open("rb") as f:
        fingerprint = file_digest(f, "sha256").hexdigest()
    r22 = stock.EVIDENCE.parent / "native-r22"
    screens = json.loads((r22 / "screen-planes.json").read_bytes())
    source = json.loads((stock.SOURCE / "import-manifest.json").read_bytes())["parts"]
    glass = stock.native_triangles([r for r in source if r["id"] in stock.WINDSCREENS])
    # The FBX routine returns game coordinates. Source .blend and screen-planes.json
    # use author Y. Convert the retained ship windows, not the editable scene.
    glass = {k: a * [1,-1,1] for k,a in glass.items()}
    glass.update({k: np.array(q)[[[0,1,2],[0,2,3]]] for k,q in screens.items()})
    windows = [(name, stock.bounds(a), stock.tree(a), a) for name,a in glass.items()]
    preview.select_visor(deep)
    graph = bpy.context.evaluated_depsgraph_get()
    for name in (preview.A, preview.B):
        group = bpy.data.collections[name]
        if any(o.hide_render != group.hide_render for o in group.objects):
            raise ValueError("Inactive shade would leak through an object-only exporter")
    eye = Vector((725,0,187))
    all_tris = []
    contacts = []
    names = []
    source_map = {r["object"]:r["module"] for r in json.loads((r22/"source-map.json").read_bytes())["objects"]}
    changes = []
    for obj in bpy.context.scene.objects:
        changed = (obj.name.startswith("R23") or getattr(obj.data,"name","").startswith("R23")
                   or (obj.parent and obj.parent.name.startswith("R23")))
        if not changed or obj.hide_render or obj.type not in {"MESH","FONT","CURVE"}:
            continue
        if all(c.hide_render for c in obj.users_collection):
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            verts = np.array([tuple(evaluated.matrix_world @ v.co) for v in mesh.vertices])
            tris = verts[[list(tri.vertices) for tri in mesh.loop_triangles]]
        finally:
            evaluated.to_mesh_clear()
        names.append(obj.name)
        if obj.name in source_map:
            mod, action = source_map[obj.name], "edit"
        elif obj.name == seat_shell.SHOE:
            mod, action = source_map[seat_shell.SHELL], "add"
        elif obj.name.startswith("R23 | "):
            mod, action = "Wing stations | replaceable flight hardware", "add"
        else:
            mod, action = "R7 | Glare shield and demist", "add"
        if mod not in source_map.values():
            raise ValueError(("Unknown receiving assembly",mod))
        changes.append(dict(object=obj.name,module=mod,action=action))
        all_tris.append(tris)
        bounds = stock.bounds(tris)
        for name, bound, tree, protected in windows:
            if stock.box_distance(bound, bounds) > stock.EPS:
                continue
            for i,j in stock.tree(tris).overlap(tree):
                if stock.intersection(tris[i],protected[j]):
                    contacts.append([obj.name,name])
                    break
    if not names or len(screens) != 4 or len(windows) != 7:
        raise ValueError("Incomplete geometry inputs")
    tree = stock.tree(np.concatenate(all_tris))
    def sightlines(origin):
        reads = {}
        for name, corners in screens.items():
            a,b,_,d = map(Vector,corners)
            hidden = []
            for u in np.linspace(.005,.995,81):
                for v in np.linspace(.005,.995,41):
                    delta = a + (b-a)*u + (d-a)*v - origin
                    hit,_,_,_ = tree.ray_cast(origin,delta.normalized(),delta.length)
                    if hit is not None:
                        hidden.append((round(float(u),4),round(float(v),4)))
            reads[name] = dict(samples=81*41, blocked=len(hidden), first=hidden[:3])
        return reads
    reads = sightlines(eye)
    lean = {str(tuple(d)):sightlines(eye+Vector(d)) for d in [(10,0,6),(0,8,0),(0,-8,0)]}
    for name in ("R7 brow | moulded anti-glare sleeve and skived return",
                 "Power bay | rolled shoulder and inset dark well","Navigation well | flared die-cast throat",
                 "Throttle | thumb shoulder and scalloped elastomer"):
        if not bpy.data.objects[name].hide_render:
            raise ValueError(("Superseded part remains visible",name))
        changes.append(dict(object=name,module=source_map[name],action="remove"))
    result = dict(modelSHA256=fingerprint, inspectedObjects=names, triangles=sum(map(len,all_tris)),
                  protectedIntersections=contacts, newGeometryInEyeToLCD=reads,
                  additionalEyeOffsetsBlenderCm=lean, changes=changes,
                  scope="Offline new, refitted and moved parts; sampled pilot eyes; no engine or input test.")
    variant = "B" if deep else "A"
    (record / f"geometry-check-{variant}.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print("VISIBLE_GEOMETRY",len(names),result["triangles"],contacts,reads)
    if contacts or any(row["blocked"] for row in reads.values()):
        raise ValueError("New geometry reaches a protected surface or covers a screen sample")


if __name__ == "__main__":
    for deep in (False,True):
        verify(deep)
