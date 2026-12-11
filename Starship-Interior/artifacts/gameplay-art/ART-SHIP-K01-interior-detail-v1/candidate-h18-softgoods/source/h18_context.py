"""Read-only survey of the H08R3DHab14F baseline around the berth.

blender <baseline .blend> --python h18_context.py -- <package dir>

Writes context/baseline.npz (every mesh that reaches into the berth box, ship cm, +Y starboard),
context/baseline.json (names, materials, UV layers, bounds, counts, input hashes) and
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

BOX_LO = np.array([95.0, -312.0, 0.0])
BOX_HI = np.array([350.0, -160.0, 245.0])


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
        soft = obj.name.split(" | ")[-1].split(".")[0] in ("duvet", "pillow", "gather", "piped seam")
        if soft:
            arrays[key + "_poly"] = np.array([list(p.vertices[:]) + [-1] * (4 - len(p.vertices)) for p in mesh.polygons], dtype=np.int32)
            for layer in mesh.uv_layers:
                tri_loops = np.array([t.loops[:] for t in mesh.loop_triangles], dtype=np.int32)
                uv = np.array([tuple(d.uv) for d in layer.data], dtype=np.float32)
                arrays[key + "_uv_" + layer.name] = uv[tri_loops]
        rows.append(dict(key=key, object=obj.name, collections=[c.name for c in obj.users_collection],
                         materials=[m.name if m else None for m in mesh.materials],
                         uvLayers=[l.name for l in mesh.uv_layers], activeUV=mesh.uv_layers.active.name if mesh.uv_layers.active else None,
                         vertices=len(mesh.vertices), triangles=len(tri), polygons=len(mesh.polygons),
                         smooth=bool(sum(p.use_smooth for p in mesh.polygons) > len(mesh.polygons) / 2),
                         custom={k2: str(obj[k2]) for k2 in obj.keys()},
                         boundsMin=[round(float(c), 4) for c in lo], boundsMax=[round(float(c), 4) for c in hi]))
    materials = {}
    for mat in bpy.data.materials:
        nodes = []
        if mat.use_nodes and mat.node_tree:
            for node in mat.node_tree.nodes:
                entry = dict(type=node.bl_idname, name=node.name)
                if node.bl_idname == "ShaderNodeTexImage" and node.image:
                    entry["image"], entry["colorspace"] = node.image.filepath, node.image.colorspace_settings.name
                if node.bl_idname == "ShaderNodeUVMap":
                    entry["uv"] = node.uv_map
                nodes.append(entry)
        materials[mat.name] = dict(diffuse=[round(c, 4) for c in mat.diffuse_color], nodes=nodes, users=mat.users)
    (package / "context").mkdir(exist_ok=True)
    np.savez_compressed(package / "context/baseline.npz", **arrays)
    record = dict(source=source.name, sourceSHA256=digest(source), changesSHA256=digest(changes_path),
                  box=dict(lo=BOX_LO.tolist(), hi=BOX_HI.tolist()), frame="ship cm, +X nose, +Y starboard, Z up",
                  collections=[dict(name=c.name, objects=len(c.objects)) for c in bpy.data.collections],
                  objectsInFile=len(bpy.data.objects), objects=rows, materials=materials,
                  retire=sorted(retire))
    (package / "context/baseline.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("BASELINE", len(rows), "meshes in box of", len(bpy.data.objects))

    evidence = source.parents[2]
    files = [evidence / "K01Interior1030" / (job + "-M02R2-H02R1") / "geometry.json" for job in ("mesh", "table")]
    files += [evidence / "K01Interior1031" / (s + "/geometry.json") for s in ("probe-M02R2-H03R2-C02", "proberail-M02R2-H05R2-C02")]
    files += [evidence / "K01Interior1032" / (s + "/geometry.json") for s in ("utensil-M02R2-H06R3-C02", "cookmap-M02R2-H07R2-C02", "cookmap2-M02R2-H07R2-C02")]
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
            out[ident + "_v"] = co.astype(np.float32)
            out[ident + "_t"] = np.array(item["lod0Indices"], dtype=np.int32).reshape(-1, 3)
            parts[ident] = dict(owner=item.get("owner"), mesh=item.get("meshPath"), materials=item.get("materialSlots"),
                                retired=ident in retire, from_=path.parent.name,
                                boundsMin=[round(float(c), 4) for c in lo], boundsMax=[round(float(c), 4) for c in hi])
    np.savez_compressed(package / "context/readback.npz", **out)
    (package / "context/readback.json").write_text(json.dumps(dict(inputs=inputs, parts=parts), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("READBACK", len(parts), "parts in box;", sum(p["retired"] for p in parts.values()), "retired by baseline")


if __name__ == "__main__":
    main()
