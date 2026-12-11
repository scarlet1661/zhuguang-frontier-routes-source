"""Optional, separate library: the table pedestal part_00181 with two clearance slots for the stool's table-end links.

blender <baseline .blend> --python under_pedestal.py -- <package dir>          (the baseline is read, never saved)

The pedestal is copied and two prisms are subtracted from the copy (exact boolean). Nothing else is moved: the result
must be closed, every face away from the two slots must be a baseline face, and every new face must lie either in the
plane of a baseline face it replaces or on a slot wall. Writes optional-pedestal/K01-HAB-H22-pedestal-relief.blend,
optional-pedestal/changes-h22-pedestal.json and optional-pedestal/kept.json.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np

TICKET, NAME, NEW = "ZG-K01-HAB-H22-SEAT-UNDERCARRIAGE", "part_00181 | HabitatMesh_0199", "H22 | Pedestal relieved | part_00181"
CX = 228.0
LOWER, P_LONG = (185.3, 43.1), (238.3, 72.3)                 # the long bar's two pivot axes (Y, Z)
BAR_HALF, ROOM = 1.65, 0.80                                  # bar half width; room left under its lower edge
SLOT_X = (201.60, 205.90)                                    # aft; pin heads end at 202.02 and 205.45
Y0, Y1, TOP = 210.0, 241.30, 76.0                            # the prism starts outside the pedestal, ends 0.72 cm past the lug shoulder, and rises above its top (Z 73)


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def floor_z(y):
    slope = (P_LONG[1] - LOWER[1]) / (P_LONG[0] - LOWER[0])
    return LOWER[1] + slope * (y - LOWER[0]) - (BAR_HALF + ROOM) * float(np.hypot(1.0, slope))


def faces(mesh, flip=True):
    out = []
    for poly in mesh.polygons:
        pts = [tuple(round(c, 4) for c in mesh.vertices[i].co) for i in poly.vertices]
        out.append((tuple(sorted(pts)), poly.use_smooth, mesh.materials[poly.material_index].name.split(".")[0] if mesh.materials else None))
    return out


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    out_dir = package / "optional-pedestal"
    out_dir.mkdir(exist_ok=True)
    source = Path(bpy.data.filepath)
    base_hash = digest(source)
    src = bpy.data.objects[NAME]
    info = dict(materialSlots=[m.name for m in src.data.materials], uvLayers=[l.name for l in src.data.uv_layers], origin=[round(c, 4) for c in src.location],
                rotation=[round(c, 6) for c in src.rotation_euler], scale=[round(c, 6) for c in src.scale], parent=src.parent.name if src.parent else None,
                collections=[c.name for c in src.users_collection], customProperties={k: (src[k] if isinstance(src[k], (int, float, str)) else str(src[k])) for k in src.keys()},
                polygons=len(src.data.polygons), triangles=sum(len(p.vertices) - 2 for p in src.data.polygons), vertices=len(src.data.vertices),
                colorAttributes=[a.name for a in src.data.color_attributes], shapeKeys=0 if not src.data.shape_keys else len(src.data.shape_keys.key_blocks))
    assert src.matrix_world.is_identity or np.allclose(np.array(src.matrix_world), np.eye(4), atol=1e-7), "the pedestal carries a transform"
    print("PEDESTAL was", info)

    cutter_bm = bmesh.new()
    slots = {}
    for side, (x0, x1) in (("aft", SLOT_X), ("forward", (2 * CX - SLOT_X[1], 2 * CX - SLOT_X[0]))):
        profile = [(Y0, floor_z(Y0)), (Y1, floor_z(Y1)), (Y1, TOP), (Y0, TOP)]
        ring0 = [cutter_bm.verts.new((x0, -y, z)) for y, z in profile]
        ring1 = [cutter_bm.verts.new((x1, -y, z)) for y, z in profile]
        cutter_bm.faces.new(ring0)
        cutter_bm.faces.new(ring1[::-1])
        for i in range(4):
            j = (i + 1) % 4
            cutter_bm.faces.new((ring0[j], ring0[i], ring1[i], ring1[j]))
        slots[side] = dict(x=[round(x0, 3), round(x1, 3)], floorLine=f"Z = {floor_z(0.0):.4f} + {(P_LONG[1] - LOWER[1]) / (P_LONG[0] - LOWER[0]):.5f} * Y", endWallY=Y1,
                           floorZAtEndWall=round(floor_z(Y1), 3))
    bmesh.ops.recalc_face_normals(cutter_bm, faces=list(cutter_bm.faces))
    cutter_mesh = bpy.data.meshes.new("cutter")
    cutter_bm.to_mesh(cutter_mesh)
    cutter_bm.free()
    cutter = bpy.data.objects.new("cutter", cutter_mesh)
    bpy.context.scene.collection.objects.link(cutter)

    work = bpy.data.objects.new("work", src.data.copy())
    bpy.context.scene.collection.objects.link(work)
    mod = work.modifiers.new("relief", "BOOLEAN")
    mod.operation, mod.object, mod.solver = "DIFFERENCE", cutter, "EXACT"
    result = bpy.data.meshes.new_from_object(work.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    result.name = NEW

    def solid(mesh):
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)          # the baseline keeps one set of corners per triangle
        closed = all(e.is_manifold for e in bm.edges)
        volume = abs(bm.calc_volume(signed=True))
        bm.free()
        return closed, volume
    (was_closed, was_volume), (now_closed, now_volume) = solid(src.data), solid(result)
    bm = bmesh.new()                                           # corners split again, as in the baseline: shading stays per polygon
    bm.from_mesh(result)
    bmesh.ops.split_edges(bm, edges=list(bm.edges))
    bm.to_mesh(result)
    bm.free()

    was, now = Counter(faces(src.data)), Counter(faces(result))
    missing, extra = was - now, now - was
    planes = []
    for face in missing:
        pts = np.array(face[0])
        normal = None
        for i in range(1, len(pts) - 1):
            n = np.cross(pts[i] - pts[0], pts[i + 1] - pts[0])
            if np.linalg.norm(n) > 1e-6:
                normal = n / np.linalg.norm(n)
                break
        planes.append((normal, float(normal @ pts[0]), pts.min(0) - 0.01, pts.max(0) + 0.01))
    on_old, on_wall, stray = 0, 0, 0
    for face, count in extra.items():
        pts = np.array(face[0])
        if any(np.abs(pts @ n - d).max() < 0.002 and (pts >= lo).all() and (pts <= hi).all() for n, d, lo, hi in planes):
            on_old += count
            continue
        ship = pts * [1, -1, 1]
        wall = False
        for s in slots.values():
            in_x = (ship[:, 0] >= s["x"][0] - 0.002).all() and (ship[:, 0] <= s["x"][1] + 0.002).all()
            if in_x and (np.abs(ship[:, 0] - s["x"][0]).max() < 0.002 or np.abs(ship[:, 0] - s["x"][1]).max() < 0.002 or np.abs(ship[:, 1] - Y1).max() < 0.002
                         or max(abs(z - floor_z(y)) for _, y, z in ship) < 0.002):
                wall = True
        on_wall += wall
        stray += not wall
    untouched_outside = 0
    for face, count in missing.items():
        ship = np.array(face[0]) * [1, -1, 1]
        lo, hi = ship.min(0), ship.max(0)
        if not any(hi[0] >= s["x"][0] and lo[0] <= s["x"][1] and hi[1] >= Y0 and lo[1] <= Y1 and hi[2] >= floor_z(max(lo[1], Y0)) - 0.01 for s in slots.values()):
            untouched_outside += count
    kept = dict(baselinePolygons=sum(was.values()), relievedPolygons=sum(now.values()), identicalPolygons=sum((was & now).values()), baselinePolygonsCut=sum(missing.values()),
                baselinePolygonsCutAwayFromTheSlots=untouched_outside, newPolygonsInAPlaneOfACutBaselinePolygon=on_old, newPolygonsOnASlotWall=on_wall, newPolygonsElsewhere=stray,
                closed=dict(baseline=was_closed, relieved=now_closed), volumeCm3=dict(baseline=round(was_volume, 2), relieved=round(now_volume, 2), removed=round(was_volume - now_volume, 2)),
                compared="polygon corner positions (1e-4 cm), smooth flag, material slot name; closed = every edge shared by two polygons after welding corners at 1e-4 cm")
    kept["passed"] = bool(now_closed and not stray and not untouched_outside and was_volume > now_volume > 0)
    print("PEDESTAL kept", kept)

    obj = bpy.data.objects.new(NEW, result)
    for key in src.keys():
        obj[key] = src[key]
    obj["h22_ticket"] = TICKET
    slot_names = info["materialSlots"]
    verts = np.array([tuple(v.co) for v in result.vertices]) * [1, -1, 1]
    old_verts = np.array([tuple(v.co) for v in src.data.vertices]) * [1, -1, 1]
    row = dict(object=NEW, action="add", stockMaterial=slot_names[0] if slot_names else None, materialSlots=slot_names, uvLayers=[l.name for l in result.uv_layers], origin=info["origin"],
               vertices=len(result.vertices), triangles=sum(len(p.vertices) - 2 for p in result.polygons), polygons=len(result.polygons), shapeKeys=0,
               boundsMin=np.round(verts.min(0), 4).tolist(), boundsMax=np.round(verts.max(0), 4).tolist(), replaces=NAME, support="part_00181 with two link slots", moves=False,
               purpose="the factory pedestal with one clearance slot per pair of table-end links; everything else of it is the baseline mesh")
    for other in list(bpy.data.objects):
        if other is not obj:
            bpy.data.objects.remove(other, do_unlink=True)
    for item in list(bpy.data.collections):
        bpy.data.collections.remove(item)
    coll = bpy.data.collections.new("H22 | pedestal relief (optional)")
    bpy.context.scene.collection.children.link(coll)
    coll.objects.link(obj)
    for mesh in list(bpy.data.meshes):
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        if not mat.users:
            bpy.data.materials.remove(mat)
    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles,
                  bpy.data.node_groups, bpy.data.actions, bpy.data.texts):
        for item in list(block):
            block.remove(item)
    out = out_dir / "K01-HAB-H22-pedestal-relief.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, copy=True)
    assert digest(source) == base_hash, "baseline changed"
    record = dict(ticket=TICKET, author="Claude", installed=False, optional=True, library=out.name, librarySHA256=digest(out), collection=coll.name,
                  frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline)",
                  baseline=dict(model=source.name, modelSHA256=base_hash),
                  partialReplacement=dict(of=NAME, was=info, how="retire part_00181 and append the object below, or leave part_00181 as it is and do not use this library",
                                          unchanged="origin, bounds, material slot, every polygon away from the two slots (kept.json)",
                                          changed="two slots through the pedestal's top and shoulder, one under each pair of links", slots=slots,
                                          notChecked="collision, navigation, anything that addresses part_00181 by its id or by its triangle count; no UVs exist on this part, none were added"),
                  append=[NEW], retire=["part_00181"], changes=[row],
                  triangles=dict(added=row["triangles"], retired=info["triangles"]))
    (out_dir / "changes-h22-pedestal.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    (out_dir / "kept.json").write_text(json.dumps(dict(ticket=TICKET, librarySHA256=record["librarySHA256"], object=NEW, **kept), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("PEDESTAL", "PASSED" if kept["passed"] else "FAILED", row["triangles"], row["boundsMin"], row["boundsMax"], "was", np.round(old_verts.min(0), 4).tolist(), np.round(old_verts.max(0), 4).tolist())
    sys.exit(0 if kept["passed"] else 1)


if __name__ == "__main__":
    main()
