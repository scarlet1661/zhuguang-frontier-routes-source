"""Show the real modelled spring clip, paper overlap and wall clearance in two views."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def render(blend, out):
    out = out.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve(strict=True)))
    scene = bpy.context.scene
    corners = {}
    normals = []
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        for face in obj.data.polygons:
            mat = obj.material_slots[face.material_index].material
            if mat and mat.name in ("K01_Print02", "K01_Print03"):
                corners.setdefault(mat.name, []).extend(
                    obj.matrix_world @ obj.data.vertices[v].co for v in face.vertices)
                normals.append((obj.matrix_world.to_3x3().inverted().transposed() @ face.normal).normalized())
    assert len(corners) == 2, corners.keys()
    centers = [sum(corners[k], Vector()) / len(corners[k]) for k in sorted(corners)]
    right = (centers[1] - centers[0]).normalized()
    front = sum(normals, Vector()).normalized()
    up = front.cross(right).normalized()
    if up.z < 0:
        up.negate()
    points = [v for group in corners.values() for v in group]
    width = max(p.dot(right) for p in points) - min(p.dot(right) for p in points)
    center = (centers[0] + centers[1]) * .5 + up * (.045 * width)

    for mat in bpy.data.materials:
        mat.use_nodes = True
        tree = mat.node_tree
        tree.nodes.clear()
        shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
        value = .57 if mat.name.startswith("K01_Print") else .29
        shader.inputs["Base Color"].default_value = (value, value, value, 1)
        shader.inputs["Roughness"].default_value = .59
        output = tree.nodes.new("ShaderNodeOutputMaterial")
        tree.links.new(shader.outputs[0], output.inputs[0])
    scene.world = bpy.data.worlds.new("Dining wall grey studio")
    scene.world.use_nodes = True
    background = next(node for node in scene.world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs[0].default_value = (.17, .17, .17, 1)
    for pos, power, size in ((front*.75-right*.55+up*.85, 105, 1.0),
                             (front*.49+right*.8+up*.21, 42, .62)):
        light = bpy.data.lights.new("Print assembly softbox", "AREA")
        light.size, light.energy = width * size, power * width**2
        obj = bpy.data.objects.new(light.name, light)
        scene.collection.objects.link(obj)
        obj.location = center + width * pos
        obj.rotation_euler = (center-obj.location).to_track_quat("-Z", "Y").to_euler()
    camera = bpy.data.objects.new("Print inspection", bpy.data.cameras.new("Print inspection"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type, camera.data.clip_start, camera.data.clip_end = "ORTHO", width/1000, width*6
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 840, 510
    scene.render.resolution_percentage = 100
    out.mkdir(exist_ok=True, parents=True)
    for name, direction, framing in (("print-front", front+up*.07, 1.21),
                                     ("print-oblique", front+right*.92+up*.4, 1.14)):
        camera.location = center + width * direction
        camera.rotation_euler = (center-camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = width * framing
        scene.render.filepath = str(out / (name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render(*map(Path, sys.argv[sys.argv.index("--")+1:]))
