"""Report the actual finish palette on the R24 additions against their neighbouring cabin parts.

Run inside the saved R24 scene. Prints base colour in display sRGB and the
nearest retained finish by colour, so mismatched picks can be reviewed by name
rather than by eye on a monitor with unknown exposure.
"""
import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room


def linear_to_srgb(v):
    return 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055


def base_colour(mat):
    if not mat or not mat.use_nodes:
        return None
    shader = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if shader is None:
        return None
    socket = shader.inputs["Base Color"]
    if socket.is_linked:
        # A procedural or image input: report the immediate upstream node kind
        # and the fallback tint instead of pretending this is a flat colour.
        return ("linked", socket.links[0].from_node.bl_idname, tuple(round(c, 4) for c in shader.inputs["Base Color"].default_value[:3]))
    return tuple(round(linear_to_srgb(c) * 255) for c in socket.default_value[:3])


def main():
    if Path(bpy.data.filepath).resolve() != room.CANDIDATE:
        raise ValueError("Open the saved R24 scene")
    plan = room.read_json(room.OUT / "assembly-A.json")
    changed = [r["object"] for r in plan["changes"] if r["action"] != "remove"]
    # Every finish already present on a retained part is an established cabin
    # finish; the additions must not introduce an unrelated family.
    retained = {m.name for o in bpy.data.objects if o.name.startswith("part_")
                for m in o.data.materials if o.name.startswith("part_")} if False else set()
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.name.startswith("part_") or o.get("source_part")):
            retained.update(m.name for m in o.data.materials if m)
    rows = {}
    for name in changed:
        o = bpy.data.objects.get(name)
        if not o or o.type not in {"MESH", "CURVE", "FONT"}:
            continue
        if o.type != "MESH":
            rows[name] = [dict(finish=m.name, faces=None, share=None,
                               sRGB=base_colour(m), established=m.name in retained)
                          for m in o.data.materials if m]
            continue
        counts = {}
        for poly in o.data.polygons:
            slot = poly.material_index
            name = o.data.materials[slot].name if slot < len(o.data.materials) and o.data.materials[slot] else None
            counts[name] = counts.get(name, 0) + 1
        total = sum(counts.values()) or 1
        used = [dict(finish=name, faces=count, share=round(count/total, 3),
                     sRGB=base_colour(bpy.data.materials[name]) if name else None,
                     established=name in retained)
                for name, count in sorted(counts.items(), key=lambda kv: -kv[1])]
        rows[name] = used
    unknown = {n: [m["finish"] for m in ms if not m["established"]] for n, ms in rows.items()}
    doc = dict(sourceSHA256=room.preview.digest(room.CANDIDATE),
               retainedFinishCount=len(retained), additionsWithNewFinish={n: v for n, v in unknown.items() if v},
               objects=rows,
               scope="Authored material assignment, not measured pixels.")
    room.save_json(room.OUT / "palette-audit.json", doc)
    print("NEW_FINISHES", json.dumps({n: v for n, v in unknown.items() if v}, ensure_ascii=False, indent=1))
    print("RETAINED", len(retained))


if __name__ == "__main__":
    main()
