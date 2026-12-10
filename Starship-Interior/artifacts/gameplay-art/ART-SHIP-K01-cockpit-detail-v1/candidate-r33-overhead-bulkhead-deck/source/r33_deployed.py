"""Offline study for R33: the sun visor (an unchanged R32 part) swung down, to show its deployed attitude.

Run on the saved K01-R33.blend. Nothing is saved back: the deployed copies exist only in this session,
so the delivered scene and its renderable collection are unchanged (the model has the stowed visor only). Writes deployed/deployed.json and
two author CPU offline previews into this package.
"""
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
sys.path.insert(0, str(HERE))
import r33_cabin as cab

TAG = "R32 | sun visor | "
PANEL = TAG + "quilted visor panel with bound edge, hinge tube and pull tab"
ARMS = (TAG + "port stowing arm", TAG + "starboard stowing arm")
EYE = Vector((725, 0, 187))
CHORD = 26.2


def soup(obj, matrix=None):
    mesh = obj.data
    mesh.calc_loop_triangles()
    m = matrix or obj.matrix_world
    verts = [m @ v.co for v in mesh.vertices]
    return verts, [tuple(t.vertices) for t in mesh.loop_triangles]


def turn(pivot, angle):
    return Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, "Y") @ Matrix.Translation(-pivot)


def heading(v):
    return math.atan2(v.z, v.x)


def study():
    if Path(bpy.data.filepath).resolve() != cab.CANDIDATE.resolve():
        raise ValueError("Open the saved R33 scene")
    changes = json.loads((PACKAGE / "changes-r33.json").read_text(encoding="utf8"))
    if changes["sha256"] != cab.digest(cab.CANDIDATE):
        raise ValueError("Change list belongs to another scene")
    measured = changes["measured"]
    hinge = Vector(measured["sun visor stow"]["hinge"])
    face = measured["crown rail face y=11.0"]
    n = Vector(face["normal"])
    s = Vector((-n.z, 0, n.x)).normalized()
    pivot = Vector(face["origin"]) + s * -0.2 + n * 2.5
    pivot.y = 0
    arm = hinge - pivot
    aft = (Vector(measured["sun visor stow"]["aftEdge"]) - hinge).normalized()
    new = {r["object"] for r in changes["changes"]}
    moving = {PANEL, *ARMS}
    scene = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.hide_render or obj.name in moving or not len(obj.data.polygons):
            continue
        box = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        if max(p.x for p in box) < 690 or min(p.z for p in box) > 262 or max(p.z for p in box) < 150:
            continue
        verts, tris = soup(obj)
        scene.append((obj.name, BVHTree.FromPolygons(verts, tris, all_triangles=True)))
    rows = []
    for arm_deg in (-90, -105, -120, -135, -150, -165):
        a1 = math.radians(arm_deg)
        swing = turn(pivot, heading(arm) - a1)
        low = pivot + Vector((math.cos(a1), 0, math.sin(a1))) * arm.length
        for panel_deg in (-70, -80, -90, -100, -110):
            p1 = math.radians(panel_deg)
            hang = Matrix.Translation(low - hinge) @ turn(hinge, heading(aft) - p1)
            hits = set()
            for name, matrix in ((PANEL, hang), (ARMS[0], swing), (ARMS[1], swing)):
                verts, tris = soup(bpy.data.objects[name], matrix @ bpy.data.objects[name].matrix_world)
                tree = BVHTree.FromPolygons(verts, tris, all_triangles=True)
                for other, other_tree in scene:
                    if other in new and other.startswith(TAG):
                        continue      # its own carriages and clip
                    if tree.overlap(other_tree):
                        hits.add(other)
            bottom = low + Vector((math.cos(p1), 0, math.sin(p1))) * CHORD
            top_el = math.degrees(math.atan2(low.z - EYE.z, low.x - EYE.x))
            bottom_el = math.degrees(math.atan2(bottom.z - EYE.z, bottom.x - EYE.x))
            rows.append(dict(armHeadingDeg=arm_deg, panelHeadingDeg=panel_deg,
                             upperEdge=[round(v, 2) for v in low], lowerEdge=[round(v, 2) for v in bottom],
                             upperEdgeElevationDeg=round(top_el, 2), lowerEdgeElevationDeg=round(bottom_el, 2),
                             eyeToLowerEdgeCm=round((bottom - EYE).length, 1),
                             halfWidthAzimuthDeg=round(math.degrees(math.atan2(23.0, bottom.x - EYE.x)), 1),
                             intersects=sorted(hits), swing=swing, hang=hang))
    clear = [r for r in rows if not r["intersects"]]
    best = min(clear, key=lambda r: r["lowerEdgeElevationDeg"]) if clear else None
    out = PACKAGE / "deployed"
    out.mkdir(exist_ok=True)
    frames = {}
    if best:
        group = bpy.data.collections.new("deployed visor study (session only)")
        bpy.context.scene.collection.children.link(group)
        for name, matrix in ((PANEL, best["hang"]), (ARMS[0], best["swing"]), (ARMS[1], best["swing"])):
            src = bpy.data.objects[name]
            copy = bpy.data.objects.new("study | " + name, src.data)
            copy.matrix_world = matrix @ src.matrix_world
            group.objects.link(copy)
            src.hide_render = True
        render = cab.room.preview.render_setup()
        render.cycles.device = "CPU"
        cab.room.preview.select_visor(False)
        cam = bpy.data.cameras.new("study camera")
        obj = bpy.data.objects.new(cam.name, cam)
        render.collection.objects.link(obj)
        cam.sensor_fit = "HORIZONTAL"
        cam.clip_start, cam.clip_end = .15, 9000
        render.camera = obj
        for name, (eye, aim, fov) in {"seated-eye-up": ((725, 0, 187), (800, 0, 222), 80),
                                      "side": ((760, -70, 215), (790, 0, 232), 62)}.items():
            obj.location = eye
            obj.rotation_euler = (Vector(aim) - obj.location).to_track_quat("-Z", "Y").to_euler()
            cam.angle = math.radians(fov)
            render.render.filepath = str(out / (name + ".png"))
            bpy.ops.render.render(write_still=True)
            frames[name] = dict(eye=eye, aim=aim, fov=fov)
    for r in rows:
        del r["swing"], r["hang"]
    result = dict(
        modelSHA256=changes["sha256"], savedIntoScene=False,
        note="Author-side study only. The deployed copies live in this Blender session and were not saved.",
        eye=list(EYE), armPivot=[round(v, 2) for v in pivot], stowedHinge=[round(v, 2) for v in hinge],
        armLengthCm=round(arm.length, 2), panelChordCm=CHORD, panelWidthCm=46.4,
        windscreenUpperEdgeElevationDeg=39.5,
        candidates=rows, chosen=({k: v for k, v in best.items()} if best else None), frames=frames,
        renderer="author offline preview: Blender Cycles, CPU, 48 samples, denoised, 1920x1080",
        scope="Rigid rotation of the arms about the carriage pivot and of the panel about its hinge tube, "
              "triangle intersection against retained and new parts near the windscreen; no joint limits, "
              "no friction, no sliding along the rail, no client check.")
    (out / "deployed.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print("DEPLOYED", json.dumps(result["chosen"], ensure_ascii=False))
    print("CLEAR", len(clear), "OF", len(rows))


if __name__ == "__main__":
    study()
