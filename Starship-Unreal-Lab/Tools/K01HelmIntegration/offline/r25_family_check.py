"""Check that the R25 re-assignment kept each surface's physical class and reduced the palette.

Painted stays painted, bare metal stays bare metal, rubber stays rubber: only the
family palette changes. The distinct-finish count across the added parts is also
reported, which is the measurable part of "one cabin".
"""
import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

OUT = room.OUT.parent / "R25"
PAINT, METAL, RUBBER = "paint", "metal", "rubber"


RUBBER_HINTS = ("seal", "rubber", "welt", "elastomer", "gasket", "compound", "tread", "bush")


def classify(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        # A finish removed by the pass can no longer be read; the extractor
        # overmould is the only one and it is a rubber by construction.
        if "overmould" in name:
            return RUBBER, None, None
        raise ValueError(("Missing finish", name))
    shader = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    metal = shader.inputs["Metallic"].default_value
    rough = shader.inputs["Roughness"].default_value
    if any(hint in name.lower() for hint in RUBBER_HINTS):
        return RUBBER, round(metal, 2), round(rough, 2)
    if metal >= .55:
        return METAL, round(metal, 2), round(rough, 2)
    return PAINT, round(metal, 2), round(rough, 2)


doc = room.read_json(OUT / "changes-r25.json")
rows, before_set, after_set, failures = [], set(), set(), []
for name, record in doc["slots"].items():
    if record.get("skipped"):
        continue
    for change in record["transitions"]:
        old, new = change["from_"], change["to"]
        kind_old, m_old, r_old = classify(old)
        kind_new, m_new, r_new = classify(new)
        before_set.add(old)
        after_set.add(new)
        if kind_old != kind_new:
            failures.append(dict(object=name, from_=old, to=new, classFrom=kind_old, classTo=kind_new,
                                 faces=change["faces"]))
        rows.append(dict(object=name, from_=old, to=new, faces=change["faces"],
                         classFrom=kind_old, classTo=kind_new,
                         metallic=[m_old, m_new], roughness=[r_old, r_new]))
result = dict(modelSHA256=room.preview.digest(Path(bpy.data.filepath)),
              remappedSlots=len(rows), classChanges=failures,
              finishesBefore=len(before_set), finishesAfter=len(after_set),
              families=dict(shell=0, control=0, instrument=0, floor=0))
for record in doc["slots"].values():
    if not record.get("skipped"):
        result["families"][record["family"]] = result["families"].get(record["family"], 0) + 1
room.save_json(OUT / "family-check.json", dict(result, rows=rows))
print(json.dumps({k: v for k, v in result.items()}, ensure_ascii=False))
if failures:
    raise ValueError(("Physical class changed", failures))
