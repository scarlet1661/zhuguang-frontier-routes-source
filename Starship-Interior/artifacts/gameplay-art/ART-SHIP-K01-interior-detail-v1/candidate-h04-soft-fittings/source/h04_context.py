"""Copies the client mesh readbacks this order needs out of the main developer's evidence (read only).

python -B h04_context.py

Reads   Starship-Unreal-Lab/Automation/Evidence/K01Interior1030/mesh-M02R2-H02R1/geometry.json
        Starship-Unreal-Lab/Automation/Evidence/K01Interior1031/probe-M02R2-H03R2-C02/geometry.json
        Starship-Unreal-Lab/Automation/Evidence/K01Interior1031/proberail-M02R2-H05R2-C02/geometry.json
Writes  context/readback.npz   vertices (ship cm, +Y starboard) and triangles per part
        context/readback.json  owner, mesh path, material slots, bounds, per-section triangle counts, input hashes

Only the listed parts are copied: the towel rail and what hangs on it, the cabinet side it is fixed to,
the worktop above, the four books, the shelf niche, the tape roll and the wall behind them.
Nothing here is a whole-ship import.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np

PACKAGE = Path(__file__).resolve().parents[1]
EVIDENCE = PACKAGE.parents[4] / "Starship-Unreal-Lab" / "Automation" / "Evidence"
INPUTS = [
    "K01Interior1030/mesh-M02R2-H02R1/geometry.json",
    "K01Interior1031/probe-M02R2-H03R2-C02/geometry.json",
    "K01Interior1031/proberail-M02R2-H05R2-C02/geometry.json",
]
WANT = {
    "part_01415": "towel rail",
    "part_00201": "old towel slab",
    "part_01416": "old towel line, aft",
    "part_01417": "old towel line, forward",
    "part_00162": "sink cabinet carcass (side panel at X 17.5)",
    "part_00164": "worktop section",
    "part_00165": "worktop section",
    "part_00167": "worktop skin with sink",
    "part_01307": "book 4 (forward)",
    "part_01308": "book 3",
    "part_01309": "book 2",
    "part_01310": "book 1 (aft)",
    "part_00155": "shelf niche",
    "part_02638": "tape roll",
    "part_00153": "backrest pad",
    "part_00152": "panel behind the niche",
    "part_00199": "berth and galley wall assembly",
}


def world(item):
    t = item["shipRelativeTransform"]
    p, y, r = np.radians(t["rotationDeg"])
    a, b, c = np.cos([p, y, r])
    d, e, f = np.sin([p, y, r])
    axes = np.array(((a * b, a * e, d), (f * d * b - c * e, f * d * e + c * b, -f * a),
                     (-c * d * b - f * e, -c * d * e + f * b, c * a)))
    return np.array(item["lod0VerticesLocalCm"], dtype=np.float64).reshape(-1, 3) * t["scale3D"] @ axes + t["locationCm"]


def main():
    out = PACKAGE / "context"
    out.mkdir(exist_ok=True)
    arrays, rows, hashes = {}, {}, {}
    for name in INPUTS:
        path = EVIDENCE / name
        raw = path.read_bytes()
        hashes[name] = hashlib.sha256(raw).hexdigest()
        for item in json.loads(raw)["items"]:
            ident = item.get("queryId")
            if ident not in WANT or ident in rows or not item.get("lod0Indices"):
                continue
            verts = world(item)
            tris = np.array(item["lod0Indices"], dtype=np.int32).reshape(-1, 3)
            lo, hi = np.array(item["shipBoundsCm"])
            assert tris.min() >= 0 and tris.max() < len(verts), ident
            assert np.all(verts >= lo - 0.03) and np.all(verts <= hi + 0.03), ident
            arrays[ident + "_v"] = verts.astype(np.float32)
            arrays[ident + "_t"] = tris
            rows[ident] = dict(
                what=WANT[ident], owner=item["owner"], component=item["component"], meshPath=item["meshPath"],
                materialSlots=item["materialSlots"], visible=item["visible"], hiddenInGame=item["hiddenInGame"],
                isInstanced=item["isInstanced"], runtimeOverridden=item["runtimeOverridden"],
                cpuDataState=item["cpuDataState"], shipBoundsCm=[[round(float(x), 3) for x in r] for r in (lo, hi)],
                vertices=len(verts), triangles=len(tris), readFrom=name,
                extraKeys=sorted(k for k in item if k.startswith("lod0") and k not in ("lod0VerticesLocalCm", "lod0Indices")))
    missing = sorted(set(WANT) - set(rows))
    np.savez_compressed(out / "readback.npz", **arrays)
    (out / "readback.json").write_text(json.dumps(dict(
        frame="ship cm, +X nose, +Y starboard, Z up (the client observer's frame)",
        inputs=hashes, parts=rows, notFound=missing), indent=1, ensure_ascii=False), encoding="utf-8")
    for ident, row in sorted(rows.items()):
        print(ident, row["what"], row["owner"], row["materialSlots"], row["shipBoundsCm"], row["triangles"], row["extraKeys"])
    print("missing", missing)
    print("CONTEXT DONE", len(rows))


if __name__ == "__main__":
    main()
