"""Author's grey preview of the solver rest shapes (sim/*.npz) on the measured bed. One image per run.

blender --python h18_peek.py -- <package dir> <out png> <eye x,y,z> <aim x,y,z> <fov> [width height samples]
"""
from pathlib import Path
import math
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector


def add(name, verts, faces, colour):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((np.asarray(verts) * [1, -1, 1]).tolist(), [], [list(map(int, f)) for f in faces])
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Roughness"].default_value = 0.8
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)


def grid(ny, nx):
    return [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]


def main():
    rest = sys.argv[sys.argv.index("--") + 1:]
    package, out = Path(rest[0]).resolve(), Path(rest[1]).resolve()
    eye, aim = ([float(c) for c in rest[k].split(",")] for k in (2, 3))
    fov = float(rest[4])
    width, height, samples = (int(c) for c in rest[5:8]) if len(rest) >= 8 else (1280, 720, 24)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    back = np.load(package / "context/readback.npz")
    for ident, colour in (("part_00146", (0.5, 0.52, 0.55)), ("part_00153", (0.3, 0.33, 0.22)), ("part_00156", (0.4, 0.36, 0.3)), ("part_00150", (0.5, 0.52, 0.55))):
        add(ident, back[ident + "_v"], back[ident + "_t"], colour)
    sim = package / "sim"
    if (sim / "sheet.npz").is_file():
        sheet = np.load(sim / "sheet.npz")["outer"]
        add("sheet", sheet.reshape(-1, 3), grid(*sheet.shape[:2]), (0.75, 0.75, 0.72))
    if (sim / "pillow.npz").is_file():
        data = np.load(sim / "pillow.npz")
        index = data["index"]
        faces = []
        for k in (0, 1):
            nb, na = index[k].shape
            faces += [(index[k][b][a], index[k][b][a + 1], index[k][b + 1][a + 1], index[k][b + 1][a]) for b in range(nb - 1) for a in range(na - 1)]
        add("pillow", data["verts"], faces, (0.6, 0.52, 0.4))
    if (sim / "duvet.npz").is_file():
        duvet = np.load(sim / "duvet.npz")["verts"]
        add("duvet", duvet.reshape(-1, 3), grid(*duvet.shape[:2]), (0.72, 0.68, 0.55))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, 100
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
    scene.world = world
    cam = bpy.data.cameras.new("c")
    node = bpy.data.objects.new("c", cam)
    scene.collection.objects.link(node)
    cam.sensor_fit, cam.angle, cam.clip_start, cam.clip_end = "HORIZONTAL", math.radians(fov), 1.0, 9000.0
    a, b = Vector((eye[0], -eye[1], eye[2])), Vector((aim[0], -aim[1], aim[2]))
    node.location = a
    node.rotation_euler = (b - a).to_track_quat("-Z", "Y").to_euler()
    scene.camera = node
    lamp = bpy.data.lights.new("l", "AREA")
    lamp.size, lamp.energy = 120, 90 * 1.0e4
    holder = bpy.data.objects.new("l", lamp)
    holder.location = Vector((200, 120, 240))
    holder.rotation_euler = (Vector((220, 240, 80)) - holder.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(holder)
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    print("PEEK", out.name)


if __name__ == "__main__":
    main()
