"""Print the display-referred base colour of the finishes used around the R24 cabin."""
import bpy

NAMES = [
    "Cabin | warm grey glass-reinforced trim", "Cabin | dark olive service panel",
    "Cabin | compressed shadow seal", "Cabin | charcoal anodised rail",
    "Cabin | champagne anodised retainer", "Binnacle | field-grey stoved enamel",
    "Binnacle | dark microporous hard anodise", "Binnacle | bead-blasted cut aluminium",
    "Binnacle | warm charcoal anodised aluminium", "K01 quadrant | graphite blue cast enamel",
    "Cabin | flax grey pin-grain headliner", "K01 upholstery | petrol graphite facing",
    "K01 forearm pad | grained elastomer skin", "Field | woven graphite palm bolster 1",
    "Sidewall | desaturated enamel", "Frame | anthracite anodised aluminium",
    "Retainer | hard satin edge", "Pedal well | bonded charcoal phenolic grit",
    "K01 pedals | oil resistant tread compound", "K01 seat service | neck bushes and edge welt",
]


def srgb(v):
    return round((12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055) * 255)


for name in NAMES:
    mat = bpy.data.materials.get(name)
    if mat is None:
        print(name, "MISSING")
        continue
    shader = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    color = shader.inputs["Base Color"].default_value[:3]
    print(f"{name} | sRGB {[srgb(c) for c in color]} | metal {shader.inputs['Metallic'].default_value:.2f} "
          f"| rough {shader.inputs['Roughness'].default_value:.2f}")
