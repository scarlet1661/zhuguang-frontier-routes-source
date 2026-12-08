"""Build the thin folded door and recessed compression latch in K-01 ship centimetres."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01CockpitSideCabinetStudy/paddle-a"
sys.path.insert(0, str(LAB / "Tools/PilotSeat756"))
from sections import mesh_object, ring_rect, rod, solid

STOCK_PAINT = "--" in sys.argv and sys.argv[-1] == "stock-paint"
if STOCK_PAINT:
    OUT = OUT / "paint-match"
FBX = OUT / "fbx"
FBX.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
parts = {r["id"]: r for r in json.loads((LAB / "SourceData/import-manifest.json").read_bytes())["parts"]}
materials = {}
for key, color in {"mat_0234": (.63, .65, .61), "mat_0233": (.21, .24, .245),
                   "mat_0000": (.08, .09, .095), "mat_0009": (.39, .40, .40)}.items():
    m = bpy.data.materials.new(key)
    m.diffuse_color = (*color, 1.)
    materials[key] = m

def ring(x, z, width, height, radius, y):
    return [(u, y, v) for u, v in ring_rect(x, z, width / 2, height / 2, radius, 4)]

def closed_section(name, rings, material):
    n = len(rings[0])
    faces = []
    for a in range(len(rings)):
        b = (a + 1) % len(rings)
        for k in range(n):
            j = (k + 1) % n
            faces.append((a*n+k, a*n+j, b*n+j, b*n+k))
    vertices = np.asarray(rings).reshape(-1, 3) * (1, -1, 1)
    return solid(name, vertices, faces, materials[material])

def outer(w, h, r, y):
    return ring(691, 58, w, h, r, y)

def latch(w, h, r, y, z=72.5):
    return ring(691, z, w, h, r, y)

# Follow the sheet continuously from the pierced front across the face, around
# the folded returns and back to the underside of the punched aperture.
skin = closed_section("Folded door with through aperture", [
    latch(16.52, 12.72, 1.06, 170.70),
    outer(85.82, 57.82, 1.55, 170.70), outer(86.54, 58.54, 1.79, 170.83),
    outer(86.89, 58.89, 1.94, 171.10), outer(87, 59, 2.0, 171.31),
    outer(87, 59, 2.0, 172.95), outer(86.86, 58.86, 1.94, 173.15),
    outer(86.54, 58.54, 1.79, 173.27), outer(85.60, 57.60, 1.47, 173.27),
    outer(85.60, 57.60, 1.47, 173.07), outer(86.42, 58.42, 1.74, 173.07),
    outer(86.60, 58.60, 1.82, 172.92), outer(86.60, 58.60, 1.82, 171.32),
    outer(86.36, 58.36, 1.72, 171.04), outer(85.80, 57.80, 1.54, 170.90),
    latch(16.52, 12.72, 1.06, 170.90)], "mat_0234")

# Integral mounting flange, rolled sight edge, then a dark bowl. The deformed
# cup back is deepest just below the paddle, where fingers enter.
flange = closed_section("Pressed mounting flange", [
    latch(17.98, 14.18, 1.36, 170.67), latch(18.00, 14.20, 1.37, 170.56),
    latch(17.86, 14.06, 1.31, 170.43), latch(17.57, 13.77, 1.21, 170.37),
    latch(16.28, 12.48, .94, 170.37), latch(16.01, 12.21, .87, 170.47),
    latch(15.87, 12.07, .83, 170.63), latch(15.87, 12.07, .83, 171.02),
    latch(16.23, 12.43, .94, 171.02), latch(16.23, 12.43, .94, 170.67)], "mat_0233")
# Keep the lip annular, and use independent rear and front cup surfaces joined
# by their edge. No face bridges the open front of the finger well.
rim = latch(15.84, 12.04, .82, 170.88)
rim_back = latch(16.08, 12.28, .90, 170.88)
well_sections = [rim, latch(15.58, 11.74, .94, 171.10),
                 latch(14.75, 10.10, 1.16, 172.24, 72.72),
                 latch(13.62, 8.84, 1.33, 172.92, 72.85)]
outer_back = latch(13.86, 9.08, 1.39, 173.11, 72.85)
well_shell = closed_section("Deep drawn finger cup walls", well_sections + [
    outer_back, latch(14.99, 10.40, 1.22, 172.42, 72.72), rim_back], "mat_0000")
# Back wall is a solid pressed pad; it seats inside the final ring of the cup.
well_back = mesh_object("Finger cup back", [
    latch(13.68, 8.90, 1.34, 172.91, 72.85),
    latch(13.66, 8.88, 1.33, 173.095, 72.85)], materials["mat_0000"])

def lever_ring(w, h, r, front_y, z, slope):
    pts = ring(691, z, w, h, r, front_y)
    return [(x, y + (height-z)*slope, height) for x,y,height in pts]

lever = mesh_object("Separate curled paddle", [
    lever_ring(14.08, 5.58, .71, 170.55, 75.13, .035),
    lever_ring(14.62, 6.04, .91, 170.72, 75.13, .035),
    lever_ring(14.83, 6.26, 1.0, 170.93, 75.13, .035),
    lever_ring(14.84, 6.26, 1.0, 171.18, 75.13, .038),
    lever_ring(14.58, 6.01, .90, 171.47, 75.17, .035)], materials["mat_0233"])

hardware = []
for sign in (-1, 1):
    x1, x2 = sorted((691 + sign*7.36, 691 + sign*7.91))
    hardware.append(rod("Pivot knuckle " + str(sign), [(x1,171.78,77.05),(x2,171.78,77.05)],
                        .43, materials["mat_0233"], 12))
    head = 691 + sign*7.91
    hardware.append(rod("Hinge pin " + str(sign), [(head-sign*.09,171.78,77.05),(head+sign*.06,171.78,77.05)],
                        .31, materials["mat_0009"], 12))
hardware.append(rod("Continuous paddle spindle",[(683.18,171.78,77.05),(698.82,171.78,77.05)],
                    .32, materials["mat_0009"], 12))
for x in (684.6,697.4):
    hardware.append(rod("Paddle hinge web",
                        [(x,171.22,76.96),(x,171.78,77.05)],.48,materials["mat_0233"],12))

assets = {}
def join_part(key, objects):
    row = parts[key]
    first = next(o for o in objects if o.data.materials[0].name == row["slots"][0])
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        group = obj.vertex_groups.new(name=obj.name)
        group.add(list(range(len(obj.data.vertices))), 1, "REPLACE")
        obj.select_set(True)
    bpy.context.view_layer.objects.active = first
    if len(objects)>1:
        bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = obj.data.name = key
    obj.data.calc_loop_triangles()
    assert min(t.area for t in obj.data.loop_triangles)>1.e-7, key
    pts = np.array([tuple(v.co) for v in obj.data.vertices])*(1,-1,1)
    local = pts - np.asarray(row["origin"])
    asset = "/Game/Wayfarer/Meshes/" + Path(row["fbx"]).stem + "_" + key
    slots = [m.name for m in obj.data.materials]
    assert slots[0]==row["slots"][0] and len(slots)==len(set(slots))
    assets[key] = dict(asset=asset, sourceTriangles=row["triangles"], triangles=len(obj.data.loop_triangles),
                       slots=slots, uvChannels=2, pivot=row["origin"],
                       bounds=[local.min(0).tolist(),local.max(0).tolist()])
    return obj

if STOCK_PAINT:
    sys.path.insert(0, str(Path(__file__).parent))
    from stock_uv import match_face_uv
    match_face_uv(skin, LAB, parts["part_02273"])
door = join_part("part_02273",[skin])
lock = join_part("part_01213",hardware + [flange,well_shell,well_back,lever])
assert max(v.co[1]*-1 for v in lock.data.vertices) < 173.50
assert max(v.co[1]*-1 for v in door.data.vertices) < 173.50
(OUT/"geometry.json").write_text(json.dumps(dict(assets=assets,
    originalFrameFrontY=173.50, doorFaceY=170.70, lipY=170.37, wellBackY=173.11,
    outerLatchCm=[18,14.2], clearFingerMouthHeightCm=4.9,
    protected=["part_02269","part_02272","part_02274","part_02275","part_01214"]), indent=2), encoding="utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-StarboardLocker-A.blend"))
for obj in (door, lock):
    geo = assets[obj.name]
    if STOCK_PAINT and obj == lock:
        import shutil
        existing = OUT.parent / "fbx" / (Path(geo["asset"]).name+".fbx")
        shutil.copy2(existing, FBX / existing.name)
        continue
    pivot = np.array(geo["pivot"])*(1,-1,1)
    for v in obj.data.vertices:
        v.co = (np.array(v.co)-pivot)/100
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(FBX/(Path(geo["asset"]).name+".fbx")), use_selection=True,
        object_types={"MESH"}, axis_forward="-Y", axis_up="Z", apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="OFF", bake_anim=False)
print("Locker assets", assets, flush=True)
