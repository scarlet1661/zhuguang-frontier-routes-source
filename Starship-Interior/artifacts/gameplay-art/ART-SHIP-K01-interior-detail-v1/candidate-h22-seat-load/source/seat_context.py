"""Read-only survey of the H08R3DHab14F18K19B22C21C22DEF23E24B25AB baseline around the folding stool.

blender <baseline .blend> --python seat_context.py -- <package dir>

Writes context/baseline.npz (every mesh that reaches into the habitat box, ship cm, +Y starboard) with
context/baseline.json (names, zone and finish of the row in changes.json, UV layers, bounds, input hashes) and
context/readback.npz / .json (client readback parts in the same box that the baseline does not retire).
The baseline file is opened and never saved.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

BOX_LO = np.array([150.0, 100.0, -5.0])          # the folding stool with the table edge, deck and wall around it
BOX_HI = np.array([310.0, 250.0, 140.0])
TARGETS = ["H23 | Table retained | mat_0023", "H14 | Dining | upholstery welt"]


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    lab = source.parents[4]
    sys.path.insert(0, str(lab / "Tools/K01Interior"))
    from surface1030 import transforms

    changes_path = source.with_name("changes.json")
    changes = json.loads(changes_path.read_bytes())
    retire = set(changes["retire"])
    by_name = {row["object"]: row for row in changes["changes"]}
    arrays, rows = {}, []
    for k, obj in enumerate(sorted(bpy.data.objects, key=lambda o: o.name)):
        if obj.type != "MESH" or not len(obj.data.vertices):
            continue
        mesh = obj.data
        co = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices]) * [1, -1, 1]
        lo, hi = co.min(0), co.max(0)
        if (hi < BOX_LO).any() or (lo > BOX_HI).any():
            continue
        mesh.calc_loop_triangles()
        tri = np.array([t.vertices[:] for t in mesh.loop_triangles], dtype=np.int32)
        key = f"m{k:05d}"
        arrays[key + "_v"], arrays[key + "_t"] = co.astype(np.float32), tri
        row = by_name.get(obj.name, {})
        uv_span = {}
        for layer in mesh.uv_layers:
            uv = np.array([tuple(d.uv) for d in layer.data], dtype=np.float32)
            uv_span[layer.name] = [np.round(uv.min(0), 3).tolist(), np.round(uv.max(0), 3).tolist()] if len(uv) else None
        rows.append(dict(key=key, object=obj.name, inChanges=obj.name in by_name, zone=row.get("zone"), finish=row.get("finish"),
                         support=row.get("support"), movesWith=row.get("movesWith"),
                         collections=[c.name for c in obj.users_collection],
                         materials=[m.name if m else None for m in mesh.materials],
                         uvLayers=[l.name for l in mesh.uv_layers], activeUV=mesh.uv_layers.active.name if mesh.uv_layers.active else None,
                         uvSpan=uv_span, vertices=len(mesh.vertices), triangles=len(tri), polygons=len(mesh.polygons),
                         smoothShare=round(sum(p.use_smooth for p in mesh.polygons) / max(1, len(mesh.polygons)), 3),
                         identity=bool(np.allclose(np.array(obj.matrix_world), np.eye(4), atol=1e-6)),
                         custom={k2: str(obj[k2]) for k2 in obj.keys()},
                         boundsMin=[round(float(c), 4) for c in lo], boundsMax=[round(float(c), 4) for c in hi]))
    materials = {mat.name: dict(diffuse=[round(c, 4) for c in mat.diffuse_color], users=mat.users,
                                nodes=len(mat.node_tree.nodes) if mat.node_tree else 0) for mat in bpy.data.materials}
    (package / "context").mkdir(exist_ok=True)
    np.savez_compressed(package / "context/baseline.npz", **arrays)
    record = dict(source=source.name, sourceSHA256=digest(source), changesSHA256=digest(changes_path),
                  sweepSHA256=digest(source.with_name("sweep.json")),
                  box=dict(lo=BOX_LO.tolist(), hi=BOX_HI.tolist()), frame="ship cm, +X nose, +Y starboard, Z up",
                  collections=[dict(name=c.name, objects=len(c.objects)) for c in bpy.data.collections],
                  objectsInFile=len(bpy.data.objects), rowsInChanges=len(changes["changes"]), objects=rows, materials=materials,
                  retire=sorted(retire))
    (package / "context/baseline.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("BASELINE", len(rows), "meshes in box of", len(bpy.data.objects))
    full = {}
    for k, name in enumerate(TARGETS):                               # the two objects of the order, loop for loop
        obj = bpy.data.objects[name]
        mesh = obj.data
        full[f"t{k}_v"] = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices]) * [1, -1, 1]
        full[f"t{k}_loop"] = np.array([l.vertex_index for l in mesh.loops], dtype=np.int32)
        full[f"t{k}_start"] = np.array([p.loop_start for p in mesh.polygons], dtype=np.int32)
        full[f"t{k}_total"] = np.array([p.loop_total for p in mesh.polygons], dtype=np.int32)
        full[f"t{k}_smooth"] = np.array([p.use_smooth for p in mesh.polygons], dtype=bool)
        full[f"t{k}_slot"] = np.array([p.material_index for p in mesh.polygons], dtype=np.int32)
        for layer in mesh.uv_layers:
            full[f"t{k}_uv_{layer.name}"] = np.array([tuple(d.uv) for d in layer.data], dtype=np.float32)
        full[f"t{k}_sharp"] = np.array([e.use_edge_sharp for e in mesh.edges], dtype=bool)
        full[f"t{k}_edge"] = np.array([e.vertices[:] for e in mesh.edges], dtype=np.int32)
        print("TARGET", name, len(mesh.vertices), len(mesh.polygons), [m.name for m in mesh.materials], [l.name for l in mesh.uv_layers],
              [a.name for a in mesh.attributes], dict(obj.items()), [m.type for m in obj.modifiers], obj.parent)
    np.savez_compressed(package / "context/targets.npz", **full)
    evidence = source.parents[2]
    files = [evidence / "K01Interior1030" / (job + "-M02R2-H02R1") / "geometry.json" for job in ("mesh", "table")]
    files += [evidence / "K01Interior1031" / (s + "/geometry.json") for s in ("probe-M02R2-H03R2-C02", "proberail-M02R2-H05R2-C02")]
    files += [evidence / "K01Interior1032" / (s + "/geometry.json") for s in
              ("utensil-M02R2-H06R3-C02", "cookmap-M02R2-H07R2-C02", "cookmap2-M02R2-H07R2-C02", "utensil-M02R2-H07R2-C02",
               "probe37-M02R2-H08R3DHab14F-C02", "probeside-M02R2-H08R3DHab14F18A-C02", "probe37-M02R2-H08R3DHab14F18K-C02",
               "probeside-M02R2-H08R3DHab14F18K-C02", "probe42-M02R2-H08R3DHab14F18K19B22C21C22DE-C02")]
    out, parts, inputs = {}, {}, {}
    for path in files:
        if not path.is_file():
            inputs[str(path.relative_to(evidence))] = None
            continue
        inputs[str(path.relative_to(evidence))] = digest(path)
        for item in json.loads(path.read_bytes())["items"]:
            if not item.get("visible") or not item.get("lod0Indices"):
                continue
            ident = item["queryId"]
            co = transforms(item)
            lo, hi = co.min(0), co.max(0)
            if (hi < BOX_LO).any() or (lo > BOX_HI).any():
                continue
            out[ident + "_v"] = co.astype(np.float32)                      # later files replace earlier ones, as the lab scripts do
            out[ident + "_t"] = np.array(item["lod0Indices"], dtype=np.int32).reshape(-1, 3)
            parts[ident] = dict(owner=item.get("owner"), mesh=item.get("meshPath"), materials=item.get("materialSlots"),
                                retired=ident in retire, from_=path.parent.name, triangles=len(item["lod0Indices"]) // 3,
                                boundsMin=[round(float(c), 4) for c in lo], boundsMax=[round(float(c), 4) for c in hi])
    np.savez_compressed(package / "context/readback.npz", **out)
    (package / "context/readback.json").write_text(json.dumps(dict(inputs=inputs, parts=parts), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("READBACK", len(parts), "parts in box;", sum(p["retired"] for p in parts.values()), "retired by baseline")


if __name__ == "__main__":
    main()
