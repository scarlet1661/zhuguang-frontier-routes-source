"""Reference scene of one Kestrel bay, generated from the import source. Reusable for any X range.

blender --background --factory-startup --python ship_base.py -- <out.blend> <x0> <x1> <report.json> [client-state.json]
    e.g.  ... -- K01-HAB-BASE.blend -300 600 base-report.json      (habitat)
          ... -- K01-HOLD-BASE.blend -720 -280 base-report.json    (hold; next order)

Every visual part and label of import-manifest.json whose box overlaps [x0, x1] on X becomes one mesh
object named "<id> | <name>" (ids are unique, names are not), with the manifest row kept in custom
properties (ship_id, ship_name, ship_path, ship_slots). Materials are named after the manifest material
id ("mat_0002") and carry its name, colour, metallic, roughness, emission; no texture is loaded.

Frame of the .blend: Blender (x, y, z) = ship (X, -Y, Z) centimetres. The manifest and the client are
left-handed (+Y starboard); Blender is right-handed, so Y is negated to keep the scene unmirrored -
the same choice as K01-R29b.blend. +X is toward the nose in both. to_ship()/from_ship() convert.

The report lists, for every object, the largest difference between its box (converted back to ship cm)
and the manifest box, measured on the saved Blender mesh, not on the source arrays.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ship_source as src

FLIP = np.array([1.0, -1.0, 1.0])


def from_ship(points):
    return np.asarray(points, dtype="f8") * FLIP


to_ship = from_ship


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def finish(row):
    """One Blender material per manifest material; plain principled shader, no texture."""
    mat = bpy.data.materials.new(row["id"])
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    # The manifest colour is used as the base colour as given (no sRGB decoding): decoded, the dark paints
    # fall below 1 % reflectance and nothing can be read in a preview. A preview choice, not a client value.
    colour = [row["color"][k] for k in "rgb"]
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Metallic"].default_value = row["metallic"]
    shader.inputs["Roughness"].default_value = row["roughness"]
    glow = [row["emission"][k] for k in "rgb"]
    if max(glow) > 0:
        peak = max(glow)
        shader.inputs["Emission Color"].default_value = (*[g / peak for g in glow], 1.0)
        shader.inputs["Emission Strength"].default_value = peak
    if row.get("transparent"):
        shader.inputs["Alpha"].default_value = row["color"]["a"]
    mat.diffuse_color = (*colour, 1.0)
    mat["ship_material_name"] = row["name"]
    mat["ship_shader"] = row.get("shader", "")
    mat["ship_textures"] = json.dumps([t["file"] for t in row.get("textures", [])])
    mat["ship_colour_srgb"] = [row["color"][k] for k in "rgb"]
    mat["ship_emission"] = glow
    return mat


def group_of(row):
    parts = row["sourcePath"].split("/")
    if row["list"] == "labels":
        return "labels"
    return parts[1] if len(parts) > 2 else "Kestrel root"


def build(out, x0, x1, report, client=None):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.01
    scene.unit_settings.length_unit = "CENTIMETERS"
    doc = src.manifest()
    rows = src.select(doc, x0, x1)
    geo = src.geometry(rows)
    known = {m["id"]: m for m in doc["materials"]}
    made, groups, boxes, slot_notes = {}, {}, [], []
    pose_file = HERE / "ship_poses.json"
    poses = json.loads(pose_file.read_text(encoding="utf8"))["poses"] if pose_file.is_file() else []
    posed = {}
    root = bpy.data.collections.new(f"Kestrel base | X {x0:g} to {x1:g}")
    scene.collection.children.link(root)
    for row in rows:
        g = geo[row["id"]]
        mesh = bpy.data.meshes.new(row["id"])
        # Blender (x, y, z) = ship (X, -Y, Z) = raw file coordinates * 100 + origin: the file is right-handed
        # like Blender, so the stored winding and corner normals are used as they are.
        tris = g["triangles"]
        mesh.from_pydata(from_ship(g["vertices"]).tolist(), [], tris.tolist())
        slots = list(row["slots"]) or ["unassigned"]
        if g["fileSlots"] and g["fileSlots"] != list(row["slots"]):
            slot_notes.append(dict(id=row["id"], manifest=row["slots"], file=g["fileSlots"]))
            slots = g["fileSlots"]
        for name in slots:
            if name not in made:
                made[name] = finish(known[name]) if name in known else bpy.data.materials.new(name)
            mesh.materials.append(made[name])
        mesh.polygons.foreach_set("material_index", np.minimum(g["slot"], len(slots) - 1))
        if g["normals"] is not None:
            mesh.polygons.foreach_set("use_smooth", [True] * len(tris))
            mesh.normals_split_custom_set((g["normals"] * FLIP).reshape(-1, 3).tolist())
        mesh.update()
        obj = bpy.data.objects.new(f"{row['id']} | {row['name']}", mesh)
        obj["ship_id"], obj["ship_name"], obj["ship_path"] = row["id"], row["name"], row["sourcePath"]
        obj["ship_slots"], obj["ship_list"] = json.dumps(row["slots"]), row["list"]
        if "text" in row:
            obj["ship_text"] = row["text"]
        key = group_of(row)
        if key not in groups:
            groups[key] = bpy.data.collections.new("base | " + key)
            root.children.link(groups[key])
        groups[key].objects.link(obj)
        for pose in poses:
            if pose["pathContains"] in row["sourcePath"] + "/":
                obj.location = from_ship(pose["closedOffset"]).tolist()
                obj["ship_pose_leaf"], obj["ship_pose_closed_offset"] = pose["leaf"], pose["closedOffset"]
                obj["ship_pose_open_offset"] = pose["openOffset"]
                posed[obj.name] = pose
    # Optional: what the client shows today instead (client_state.py). Listed parts are tagged; their keep-out
    # boxes and the extra zones become wire boxes that are never rendered. No base mesh is altered by this.
    state = json.loads(Path(client).read_text(encoding="utf8")) if client else None
    tagged = 0
    if state:
        keep = bpy.data.collections.new("client keep-out (not in the manifest; boxes only)")
        root.children.link(keep)
        keep.hide_render = True

        def wire(name, lo, hi, note):
            lo, hi = from_ship(lo), from_ship(hi)
            lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
            corners = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
            faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(corners, [], faces)
            box = bpy.data.objects.new(name, mesh)
            box.display_type, box.hide_render = "WIRE", True
            box.visible_camera = False
            box["client_keep_out"], box["client_note"] = True, note
            keep.objects.link(box)
        for pid, row in state["parts"].items():
            name = f"{pid} | {row['name']}"
            if name in bpy.data.objects:
                bpy.data.objects[name]["ship_client_state"] = row["state"]
                tagged += 1
                wire(f"keep-out | {pid}", row["keepOutMin"], row["keepOutMax"], row["state"])
        for zone in state["zones"]:
            wire("keep-out | zone | " + zone["name"][:40], zone["lo"], zone["hi"], zone["kind"])
        scene["ship_client_state"] = Path(client).name
    bpy.context.view_layer.update()
    scene["ship_frame"] = "Blender (x, y, z) = ship (X, -Y, Z) cm; +X nose; ship +Y starboard"
    scene["ship_x_range"] = [x0, x1]
    scene["ship_manifest_sha256"] = digest(src.MANIFEST)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    # Measure on what was saved: evaluated mesh vertices, converted back to ship cm.
    worst = 0.0
    for row in rows:
        obj = bpy.data.objects[f"{row['id']} | {row['name']}"]
        co = np.empty(len(obj.data.vertices) * 3, dtype="f4")
        obj.data.vertices.foreach_get("co", co)
        pts = to_ship(co.reshape(-1, 3))
        lo, hi = pts.min(0), pts.max(0)
        diff = float(max(np.abs(lo - row["boundsMin"]).max(), np.abs(hi - row["boundsMax"]).max()))
        worst = max(worst, diff)
        boxes.append(dict(object=obj.name, id=row["id"], name=row["name"], list=row["list"],
                          triangles=len(obj.data.polygons), manifestTriangles=row["triangles"],
                          boundsMin=[round(float(v), 4) for v in lo], boundsMax=[round(float(v), 4) for v in hi],
                          manifestBoundsMin=row["boundsMin"], manifestBoundsMax=row["boundsMax"],
                          maxDifferenceCm=round(diff, 5), collection=group_of(row),
                          **({"posedOffsetCm": posed[obj.name]["closedOffset"], "leaf": posed[obj.name]["leaf"],
                              "scenePoseBoundsMin": [round(float(a + b), 4) for a, b in zip(lo, posed[obj.name]["closedOffset"])],
                              "scenePoseBoundsMax": [round(float(a + b), 4) for a, b in zip(hi, posed[obj.name]["closedOffset"])]}
                             if obj.name in posed else {})))
    result = dict(
        source=Path(out).name, sha256=digest(out), xRange=[x0, x1],
        manifest="Starship-Unreal-Lab/SourceData/import-manifest.json", manifestSHA256=digest(src.MANIFEST),
        manifestVersion=doc["version"],
        posedObjects=len(posed),
        poseNote="door leaves stand in the client's closed pose as an object translation (source/ship_poses.json); "
                 "their mesh data are at the manifest position and are what is compared below; scenePoseBounds "
                 "give where they stand in the scene",
        frame="objects are stored as Blender (x, y, z) = ship (X, -Y, Z) cm; the boxes below are converted "
              "back to ship cm (the manifest frame) before comparing",
        objects=len(boxes), visualParts=sum(b["list"] == "parts" for b in boxes),
        labels=sum(b["list"] == "labels" for b in boxes), triangles=sum(b["triangles"] for b in boxes),
        triangleCountMismatches=[b["object"] for b in boxes if b["triangles"] != b["manifestTriangles"]],
        materials=sorted(made), slotOrderNotes=slot_notes,
        clientState=dict(file=Path(client).name, sha256=digest(client), taggedObjects=tagged,
                         zones=len(state["zones"])) if state else None,
        maxBoxDifferenceCm=round(worst, 5),
        objectsOver0p01Cm=[dict(object=b["object"], maxDifferenceCm=b["maxDifferenceCm"]) for b in boxes
                           if b["maxDifferenceCm"] > 0.01],
        batches={name: digest(src.SOURCE / "FBX" / name) for name in sorted({r["fbx"] for r in rows})},
        boxes=boxes)
    Path(report).write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("BASE", result["sha256"], "OBJECTS", len(boxes), "TRIS", result["triangles"], "WORST_CM", worst,
          "TRI_MISMATCH", len(result["triangleCountMismatches"]), "SLOT_NOTES", len(slot_notes), "POSED", len(posed))
    print("BASE BUILD DONE")


if __name__ == "__main__":
    rest = sys.argv[sys.argv.index("--") + 1:]
    build(Path(rest[0]).resolve(), float(rest[1]), float(rest[2]), Path(rest[3]).resolve(),
          Path(rest[4]).resolve() if len(rest) > 4 else None)
