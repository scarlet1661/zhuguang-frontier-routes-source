"""Bake reproducible, centimetre-scaled finish samples from the actual K-01 shader graphs."""
from pathlib import Path
import json
import sys
import bpy
import numpy as np


MATERIALS = {
    "brow": "Binnacle | deep green-grey grained glare skin",
    "pressed_enamel": "Binnacle | field-grey stoved enamel",
    "carrier": "Binnacle | extruded blue-black carrier",
    "vent": "Binnacle | dark microporous hard anodise",
    "palm": "K01 hand | moulded graphite rubber",
}
ROOT = Path(sys.argv[sys.argv.index("--")+1])
ROOT.mkdir(parents=True, exist_ok=True)
RESOLUTION = 512
TILE_CM = 8


def seamless(values):
    # At either edge use the centre of the other half-period sample. At the
    # centre use the unshifted sample. Slope vanishes at both boundaries.
    x = np.arange(RESOLUTION, dtype=np.float32) + .5
    blend = np.sin(np.pi*x/RESOLUTION)**2
    for axis, weight in ((0, blend[:, None, None]), (1, blend[None, :, None])):
        values = values*weight + np.roll(values, RESOLUTION//2, axis=axis)*(1-weight)
    return values


def image_sample(obj, material, mode, file):
    mat = material.copy()
    tree = mat.node_tree
    sink = tree.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.new(file.stem, RESOLUTION, RESOLUTION, alpha=False, is_data=True)
    img.colorspace_settings.name = "Non-Color"
    sink.image = img
    tree.nodes.active = sink
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if mode == "rough":
        shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
        source = shader.inputs["Roughness"]
        out = next(node for node in tree.nodes if node.type == "OUTPUT_MATERIAL")
        emit = tree.nodes.new("ShaderNodeEmission")
        if source.is_linked:
            tree.links.new(source.links[0].from_socket, emit.inputs["Color"])
        else:
            emit.inputs["Color"].default_value = (source.default_value,)*3+(1,)
        tree.links.new(emit.outputs[0], out.inputs["Surface"])
    bpy.ops.object.bake(type="EMIT" if mode=="rough" else "NORMAL", margin=0,
                        normal_space="TANGENT", normal_g="NEG_Y", use_clear=True)
    pixels = np.empty(RESOLUTION*RESOLUTION*4, dtype=np.float32)
    img.pixels.foreach_get(pixels)
    pixels = seamless(pixels.reshape(RESOLUTION, RESOLUTION, 4))
    if mode == "normal":
        vec = pixels[:, :, :3]*2-1
        vec /= np.maximum(np.linalg.norm(vec, axis=2, keepdims=True), 1.e-7)
        pixels[:, :, :3] = .5+.5*vec
    img.pixels.foreach_set(pixels.reshape(-1))
    img.filepath_raw = str(file.resolve())
    img.file_format = "PNG"
    img.save()
    stats = [round(float(v), 5) for v in np.percentile(pixels[:, :, 0], (1, 50, 99))]
    bpy.data.images.remove(img)
    bpy.data.materials.remove(mat)
    if stats[2] <= stats[0]:
        raise ValueError(f"flat baked channel {file}: {stats}")
    return stats


scene = bpy.data.scenes.new("Material witness")
bpy.context.window.scene = scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 1
bpy.ops.mesh.primitive_plane_add(size=TILE_CM, location=(0, 0, 0))
plane = bpy.context.object
manifest = {}
for key, name in MATERIALS.items():
    material = bpy.data.materials[name]
    bsdf = next(node for node in material.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
    report = {"sourceMaterial":name, "tileCm": TILE_CM, "normalFormat":"DirectX (-Y)",
              "baseColorLinear":list(bsdf.inputs["Base Color"].default_value)[:3],
              "metallic":bsdf.inputs["Metallic"].default_value}
    for mode in ("rough","normal"):
        report[mode+"RChannelP1P50P99"] = image_sample(plane,material,mode,ROOT/(key+"-"+mode+".png"))
    manifest[key] = report
(ROOT/"materials.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2),encoding="utf-8")
