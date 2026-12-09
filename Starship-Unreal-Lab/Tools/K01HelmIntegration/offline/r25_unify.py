"""R25: put every cabin addition into one of three real finish families.

The cabin shell (walls, liners, ceiling, door gear, bulkheads) uses warm grey trim,
dark olive recesses, champagne retainers and the compressed shadow seal. Instrument
parts keep the binnacle family. Hand and foot controls use the quadrant cast,
charcoal rubber and honed nickel already used by the throttles and selectors.

Only material slots change. No vertex, normal, UV or polygon is touched.
"""
import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

OUT = room.OUT.parent / "R25"

SHELL = {
    "Binnacle | bead-blasted cut aluminium": "Cabin | champagne anodised retainer",
    "Binnacle | field-grey stoved enamel": "Cabin | warm grey glass-reinforced trim",
}
INSTRUMENT = {
    "Binnacle | bead-blasted cut aluminium": "Binnacle | warm charcoal anodised aluminium",
}
CONTROL = {
    "Binnacle | field-grey stoved enamel": "K01 quadrant | graphite blue cast enamel",
    "Binnacle | bead-blasted cut aluminium": "K01 quadrant | honed nickel guide bevel",
    "R23 | sage grey extractor overmould": "K01 quadrant | replaceable charcoal rubber",
}
FLOOR = {"Retainer | hard satin edge": "Frame | anthracite anodised aluminium"}
WEB = {
    # The recessed mouth is already the cabin's dark olive service paint. Only
    # the outer face had to return to the wall's warm trim; no rubber belongs here.
}


def group_of(name):
    if name.startswith("R24 windscreen | "):
        return "instrument", INSTRUMENT
    if name.startswith("R24 | "):
        return "shell", SHELL
    if name.startswith(("R24 Deck | ", "R24 Pedal | bed retainer")):
        return "floor", FLOOR
    if name.startswith(("R23 instrument | flight keyed mounting shoe",
                        "R23 instrument | berth keyed mounting shoe",
                        "R23 instrument | flight forged pull",
                        "R23 instrument | berth forged pull")):
        return "control", CONTROL
    if name in ("Sidewall | pierced continuous inner web.001",
                "Starboard | inner liner and returns to the retained outer facing"):
        return "shell", WEB
    return None, None


def remap(obj, table):
    slots = [m for m in obj.data.materials]
    if not slots or any(m is None for m in slots):
        raise ValueError(("Unresolved slot", obj.name))
    names = [m.name for m in slots]
    if not any(n in table for n in names):
        return None
    wanted = [table.get(n, n) for n in names]
    # Keep first occurrence of each finish; remap every polygon index to it.
    unique = []
    index = {}
    for name in wanted:
        if name not in index:
            index[name] = len(unique)
            unique.append(name)
    for name in unique:
        if name not in bpy.data.materials:
            raise ValueError(("Missing cabin finish", name))
    before = {}
    for poly in obj.data.polygons:
        before[poly.index] = poly.material_index
    transitions = {}
    for poly in obj.data.polygons:
        old = names[before[poly.index]]
        new = wanted[before[poly.index]]
        transitions[(old, new)] = transitions.get((old, new), 0) + 1
    obj.data.materials.clear()
    for name in unique:
        obj.data.materials.append(bpy.data.materials[name])
    for poly in obj.data.polygons:
        poly.material_index = index[wanted[before[poly.index]]]
    obj.data.update()
    return dict(before=names, after=unique,
                transitions=[dict(from_=a, to=b, faces=c)
                             for (a, b), c in sorted(transitions.items()) if a != b])


def build():
    if Path(bpy.data.filepath).resolve() != room.CANDIDATE:
        raise ValueError("Open the saved R24 scene")
    plan = room.read_json(room.OUT / "assembly-A.json")
    rows, report = [], {}
    for change in plan["changes"]:
        if change["action"] == "remove":
            continue
        obj = bpy.data.objects.get(change["object"])
        if obj is None or obj.type != "MESH":
            continue
        family, table = group_of(change["object"])
        if table is None:
            continue
        result = remap(obj, table)
        if result is None:
            # Already in a cabin finish family (for example the charcoal rails).
            report[change["object"]] = dict(family=family, skipped=True,
                                            slots=[m.name for m in obj.data.materials])
            continue
        report[change["object"]] = dict(family=family, **result)
        rows.append(dict(object=change["object"], module=change["module"], action="edit"))
    bpy.context.view_layer.update()
    if not rows:
        raise ValueError("No finish slots were remapped")
    return rows, report


if __name__ == "__main__":
    rows, report = build()
    OUT.mkdir(parents=True, exist_ok=True)
    room.save_json(OUT / "unify-r25.json", dict(changes=rows, slots=report))
    print("REMAPPED", len(rows))
    for name, row in report.items():
        print(name, "->", row["after"])
