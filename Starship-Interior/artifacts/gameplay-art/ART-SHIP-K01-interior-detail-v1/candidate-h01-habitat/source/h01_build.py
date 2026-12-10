"""Build K01-HAB-H01.blend = K01-HAB-BASE.blend + the H01 parts, and write changes-h01.json.

blender K01-HAB-BASE.blend --background --python h01_build.py
The base objects are fingerprinted before and after; any difference stops the build before saving.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
import numpy as np
import numpy as np
import h01_detail
from h01_build_print import fingerprint, materials_print

PKG = HERE.parent
BASE, OUT = PKG / "K01-HAB-BASE.blend", PKG / "K01-HAB-H01.blend"


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if Path(bpy.data.filepath).resolve() != BASE.resolve():
        raise ValueError(("Open the base scene", bpy.data.filepath))
    base_hash = file_hash(BASE)
    before, mats_before = fingerprint(), materials_print()
    parts = h01_detail.build()
    after, mats_after = fingerprint(), materials_print()
    if before != after or mats_before != mats_after:
        changed = [k for k in before if before[k] != after.get(k)] + [k for k in mats_before if mats_before[k] != mats_after.get(k)]
        raise ValueError(("Base changed while adding parts", changed[:10]))
    if set(mats_after) != set(mats_before):
        raise ValueError("Material list changed")
    (PKG / "base-fingerprints.json").write_text(json.dumps(dict(source="K01-HAB-BASE.blend", sha256=base_hash, objects=before, materials=mats_before), ensure_ascii=False, indent=1), encoding="utf-8")
    rows, total = [], 0
    for part in parts:
        tris = sum(len(f) - 2 for f, _ in part.faces)
        use, area = {}, {}
        for f, finish in part.faces:
            use[finish] = use.get(finish, 0) + len(f) - 2
            p = np.array([part.verts[i] for i in f])
            area[finish] = area.get(finish, 0.0) + sum(
                0.5 * float(np.linalg.norm(np.cross(p[i] - p[0], p[i + 1] - p[0]))) for i in range(1, len(p) - 1))
        lo = [round(min(v[i] for v in part.verts), 3) for i in range(3)]
        hi = [round(max(v[i] for v in part.verts), 3) for i in range(3)]
        main_finish = max(area, key=area.get)                 # the finish covering most of the surface
        row = dict(object=part.name, action="add", zone=part.zone, finish=main_finish, finishTriangles=use, finishAreaCm2={k: round(v, 1) for k, v in area.items()},
                   triangles=tris, boundsMin=lo, boundsMax=hi, mountedOn=part.mounts)
        if part.moves_with:
            row["movesWith"] = part.moves_with
        rows.append(row)
        total += tris
    names = [r["object"] for r in rows]
    if len(set(names)) != len(names):
        raise ValueError("Duplicate part names")
    scene = bpy.context.scene
    scene["h01_ticket"] = "ZG-K01-HAB-H01-CEILING-DOOR-DECK"
    scene["h01_base_sha256"] = base_hash
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), copy=True, compress=True)
    by_zone = {}
    for r in rows:
        z = by_zone.setdefault(r["zone"], dict(parts=0, triangles=0, finishTriangles={}))
        z["parts"] += 1
        z["triangles"] += r["triangles"]
        for k, v in r["finishTriangles"].items():
            z["finishTriangles"][k] = z["finishTriangles"].get(k, 0) + v
    finish_names = {m.name: m.get("ship_material_name", "") for m in bpy.data.materials if m.name in h01_detail.FINISHES}
    doc = dict(ticket="ZG-K01-HAB-H01-CEILING-DOOR-DECK", frame="ship cm, +X nose, +Y starboard, Z up (the frame of import-manifest.json); "
               "the .blend stores y = -ship Y", base="K01-HAB-BASE.blend", baseSHA256=base_hash, model="K01-HAB-H01.blend",
               modelSHA256=file_hash(OUT), parts=len(rows), triangleDelta=total, newFinishes=0, finishNames=finish_names,
               byZone=by_zone, baseObjects=len(before), baseObjectsUnchanged=True, measured=h01_detail.MEASURED,
               dropped=h01_detail.DROPPED, changes=rows)
    (PKG / "changes-h01.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("H01", len(rows), "parts", total, "triangles", {k: v["triangles"] for k, v in by_zone.items()})
    print("H01 BUILD DONE")


main()
