"""Print the existing K-01 route ticket at its actual 30.95 × 6.18 cm size."""
import hashlib
import json
from pathlib import Path

PAPER = "Field | matt rag paper"


def prepare(base, target):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    target.mkdir(parents=True, exist_ok=True)
    bindings = json.loads((base / "native-surface-bindings.json").read_bytes())[PAPER]
    table = json.loads((base / "material-plan.json").read_bytes())
    code, recipe = next((k, r) for k, r in table.items() if r["source"] == PAPER)
    if not recipe.get("baseMap") or recipe.get("metal") != 0:
        raise ValueError("The paper must use its printed UV set and dielectric parent")
    width, height = 2160, 432
    rng = np.random.default_rng(8101)
    grain = rng.normal(0, 1.65, (height, width)).astype("float32")
    # The two clamped ends remain clear. The arrow is ink on the printed job
    # slip, and does not depend on the player's active destination.
    stock = np.array([73, 84, 78], dtype="float32") + grain[:, :, None]
    black = np.array([13, 19, 19], dtype="float32") + .4 * grain[:, :, None]
    mask = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(mask)
    font = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 212)
    for centre, name in ((530, "启明港"), (1463, "石脊矿港")):
        x0, y0, x1, y1 = draw.textbbox((0, 0), name, font=font)
        draw.text((centre - (x1 + x0) / 2, 211 - (y1 + y0) / 2), name, font=font, fill=255)
    draw.line([(903, 216), (989, 216)], fill=255, width=16)
    draw.line([(956, 181), (991, 216), (956, 251)], fill=255, width=16)
    ink = np.asarray(mask, dtype="float32")[:, :, None] / 255
    authored = np.rint(stock * (1 - ink) + black * ink).clip(0, 255).astype("uint8")
    # Original UV0 supplies the physical aspect ratio. The power-of-two source
    # allows mip filtering when this angled slip is seen from the main seat.
    pixels = np.asarray(Image.fromarray(authored).resize((2048, 512), Image.Resampling.LANCZOS))
    name = "T_K01_R20_Dispatch_" + hashlib.sha256(pixels.tobytes()).hexdigest()[:16]
    path = target / (name + ".png")
    Image.fromarray(pixels).save(path)
    return {PAPER: {"instance": "MI_" + code[2:], "maps": {"BaseColor": {
        "before": bindings["BaseColor"], "after": name, "file": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}}}}


def bind_print(record):
    import bpy
    mat = bpy.data.materials[PAPER]
    obj = bpy.data.objects["Survey | replaceable flight dispatch slip"]
    if mat.name not in obj.data.materials or "Printed stock" not in obj.data.uv_layers:
        raise ValueError("Printed stock lost its original material or UV")
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    entry = record["maps"]["BaseColor"]
    path = Path(entry["file"])
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError("Print source differs from native recipe")
    image = bpy.data.images.load(str(path), check_existing=False)
    image.name = entry["after"]
    image.colorspace_settings.name = "sRGB"
    image.pack()
    if not image.packed_file:
        raise ValueError("Print is not packed")
    image["sourceFileSHA256"] = entry["sha256"]
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "Printed stock"
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.extension = "EXTEND"
    tex.label = "Route ticket on the clamped original sheet"
    uv.location = (shader.location.x-560, shader.location.y+300)
    tex.location = (shader.location.x-340, shader.location.y+300)
    links.new(uv.outputs["UV"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    return {"instance": record["instance"], "mapping": "Printed stock UV0", "packed": True,
            "maps": {"BaseColor": entry["sha256"]}}
