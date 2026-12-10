"""Build K01-HOLD-C01.blend = K01-HOLD-BASE.blend + the C01 parts (and the cargo stand-ins), and write changes.json.

blender K01-HOLD-BASE.blend --background --python c01_build.py
The base objects are fingerprinted before and after; any difference stops the build before saving.
A fixed new part whose box reaches into a client keep-out box stops the build as well. Crate-borne parts
(zone "crate-borne securing") live with the cargo: for them the cargo, load-path and upgrade boxes are not tested.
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
import c01_detail
import c01_cargo
import kit
from base_print import fingerprint, materials_print

PKG = HERE.parent
BASE, OUT = PKG / "K01-HOLD-BASE.blend", PKG / "K01-HOLD-C01.blend"
TICKET = "ZG-K01-HOLD-C01-FULL-DENSITY"


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def keep_out_boxes():
    out = {}
    for obj in bpy.data.objects:
        if obj.get("client_keep_out"):
            p = np.array([list(obj.matrix_world @ __import__("mathutils").Vector(c)) for c in obj.bound_box]) * [1, -1, 1]
            out[obj.name] = (p.min(0), p.max(0))
    return out


def main():
    if Path(bpy.data.filepath).resolve() != BASE.resolve():
        raise ValueError(("Open the base scene", bpy.data.filepath))
    base_hash = file_hash(BASE)
    before, mats_before = fingerprint(), materials_print()
    state = c01_detail.build(c01_cargo.build)
    after, mats_after = fingerprint(), materials_print()
    if "--draft" in sys.argv:
        print("LEFT_OUT", json.dumps(c01_detail.SKIPPED, ensure_ascii=False))
    if before != after or mats_before != mats_after:
        changed = [k for k in before if before[k] != after.get(k)] + [k for k in mats_before if mats_before[k] != mats_after.get(k)]
        raise ValueError(("Base changed while adding parts", changed[:10]))
    rows = state["rows"]
    boxes, inside = keep_out_boxes(), []
    if len(boxes) < 40:
        raise ValueError(("Keep-out boxes missing from the base", len(boxes)))
    for r in rows:
        lo, hi = np.array(r["boundsMin"]), np.array(r["boundsMax"])
        for name, (a, b) in boxes.items():
            if r["zone"] == c01_detail.CARGO_ZONE and any(k in name for k in ("zone | cargo", "zone | load path", "zone | upgrade")):
                continue
            if np.all(lo < b - 0.01) and np.all(hi > a + 0.01):
                inside.append((r["object"], name))
    print("KEEP_OUT_HITS", len(inside))
    for item in inside[:60]:
        print("  ", item)
    replaced = {o.name for o in bpy.data.objects if o.get("ship_client_state")}
    on_replaced = [(r["object"], s) for r in rows for s in r["support"] if s in replaced]
    print("ON_REPLACED", on_replaced[:20])
    print("LEFT_OUT", json.dumps(c01_detail.SKIPPED, ensure_ascii=False))
    print("NOT_DONE", json.dumps(state["dropped"], ensure_ascii=False))
    if (inside or on_replaced) and "--draft" not in sys.argv:
        raise ValueError("New parts reach into client keep-out boxes or stand on replaced parts")
    (PKG / "base-fingerprints.json").write_text(json.dumps(dict(source="K01-HOLD-BASE.blend", sha256=base_hash, objects=before, materials=mats_before),
                                                           ensure_ascii=False, indent=1), encoding="utf-8")
    scene = bpy.context.scene
    scene["c01_ticket"], scene["c01_base_sha256"] = TICKET, base_hash
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), copy=True, compress=True)
    by_zone, meshes = {}, {}
    for r in rows:
        z = by_zone.setdefault(r["zone"], dict(parts=0, triangles=0, finishTriangles={}))
        z["parts"] += 1
        z["triangles"] += r["triangles"]
        for k, v in r["finishTriangles"].items():
            z["finishTriangles"][k] = z["finishTriangles"].get(k, 0) + v
        if r["instanceOf"]:
            m = meshes.setdefault(r["instanceOf"], dict(triangles=r["triangles"], placements=0))
            m["placements"] += 1
    unique_rows = [r for r in rows if not r["instanceOf"]]
    finish_names = {m.name: m.get("ship_material_name", "") for m in bpy.data.materials if m.name in c01_detail.FINISHES}
    doc = dict(
        ticket=TICKET, frame="ship cm, +X nose, +Y starboard, Z up (the frame of import-manifest.json); the .blend stores y = -ship Y",
        base="K01-HOLD-BASE.blend", baseSHA256=base_hash, model="K01-HOLD-C01.blend", modelSHA256=file_hash(OUT),
        parts=len(rows), triangleDelta=sum(r["triangles"] for r in rows),
        uniqueMeshes=len(meshes) + len(unique_rows),
        uniqueMeshTriangles=sum(m["triangles"] for m in meshes.values()) + sum(r["triangles"] for r in unique_rows),
        instancedMeshes=meshes, zones=by_zone, finishes=finish_names, newFinishes=0,
        instancing="A row with instanceOf shares the mesh 'C01 kit | <instanceOf>' with every other row of that key; "
                   "placement gives its origin and local axes in ship cm (mesh local frame: ship-handed, before the Y flip of the .blend). "
                   "Rows without instanceOf own their mesh, drawn in place.",
        measured=state["measured"], notDone=state["dropped"], leftOutByProbe=c01_detail.SKIPPED,
        groups=dict(fixed="every zone except 'crate-borne securing': always present",
                    crateBorne="zone 'crate-borne securing': rows carry movesWith = the slot and fill condition; drawn for one load state against the "
                               "stand-ins of collection 'C01 stand-in | runtime cargo (not delivered)'; cargo-mounts.json lists every combination",
                    partsFixed=sum(1 for r in rows if r["zone"] != c01_detail.CARGO_ZONE), partsCrateBorne=sum(1 for r in rows if r["zone"] == c01_detail.CARGO_ZONE),
                    trianglesFixed=sum(r["triangles"] for r in rows if r["zone"] != c01_detail.CARGO_ZONE),
                    trianglesCrateBorne=sum(r["triangles"] for r in rows if r["zone"] == c01_detail.CARGO_ZONE)),
        changes=rows)
    meshes_tris = {k: v["triangles"] for k, v in meshes.items()}
    for m in c01_cargo.MOUNTS:
        m["triangles"] = meshes_tris.get(m["part"])
    (PKG / "cargo-mounts.json").write_text(json.dumps(dict(
        ticket=TICKET, frame=doc["frame"], note="Every crate-borne part by slot and fill condition. part = kit mesh 'C01 kit | <part>'; origin and axes "
        "place it in ship cm. drawn = present in K01-HOLD-C01.blend (load state slot 0: 8, slot 1: 6, slot 3: 4 small crates). triangles is null for a kit "
        "mesh that the drawn load state does not use (same shape as its drawn sibling).", mounts=c01_cargo.MOUNTS), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (PKG / "changes.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("PARTS", len(rows), "TRIS", doc["triangleDelta"], "UNIQUE_MESHES", doc["uniqueMeshes"], "UNIQUE_TRIS", doc["uniqueMeshTriangles"])
    print("ZONES", json.dumps({k: (v["parts"], v["triangles"]) for k, v in by_zone.items()}))
    print("C01 BUILD DONE")


main()
