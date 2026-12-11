"""Diagnosis of the baseline stool cushion from its own triangles. Writes analysis.json.

blender --python seat_analyse.py -- <package dir>

For the old cushion ('H23 | Table retained | mat_0023') and the old welt ('H14 | Dining | upholstery welt'): shells,
what each overlap with itself and with every neighbour in the stool box consists of (seat_geom.classify), how deep
vertices lie inside the other mesh, and the sections the replacement is fitted to.
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import seat_geom as g

CUSHION, WELT = "H23 | Table retained | mat_0023", "H14 | Dining | upholstery welt"
BOX = (np.array([196.0, 146.0, 30.0]), np.array([260.0, 201.0, 62.0]))


def pan_label(lo, hi, triangles):
    """Names the shells of the frame group 'mat_0233' by what they are in the stool."""
    if abs(lo[2] - 45.0) < .01 and abs(hi[2] - 47.0) < .01:
        return "pan plate"
    if hi[2] > 70 and hi[0] - lo[0] < 1:
        return f"table link bar X {lo[0]:.2f}-{hi[0]:.2f}"
    return f"X {lo[0]:.1f}-{hi[0]:.1f} Y {lo[1]:.1f}-{hi[1]:.1f} Z {lo[2]:.1f}-{hi[2]:.1f}"

def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    arrays = np.load(package / "context/baseline.npz")
    rows = {r["object"]: r for r in base["objects"]}
    meshes = {}
    for r in base["objects"]:
        lo, hi = np.array(r["boundsMin"]), np.array(r["boundsMax"])
        if r["object"].startswith("keep-out") or (hi < BOX[0]).any() or (lo > BOX[1]).any() or r["triangles"] > 6000 and not r["object"].startswith("H"):
            continue
        meshes[r["object"]] = g.mesh(arrays[r["key"] + "_v"], arrays[r["key"] + "_t"])
    whole_pan = meshes.pop("H23 | Table retained | mat_0233")                 # one material group of the old table: 22 separate shells
    for label, piece in g.parts("H23 | Table retained | mat_0233", whole_pan, pan_label).items():
        if not ((piece["hi"] < BOX[0]).any() or (piece["lo"] > BOX[1]).any()):
            meshes[label] = piece
    result = dict(baseline=base["source"], baselineSHA256=base["sourceSHA256"], method=g.__doc__.strip().splitlines()[2:], objects={})
    for name in (CUSHION, WELT):
        m = meshes[name]
        ok, open_edges, many = g.closed(m)
        own = g.classify(m, m, same=True)
        entry = dict(row={k: rows[name][k] for k in ("zone", "finish", "materials", "uvLayers", "triangles", "boundsMin", "boundsMax", "collections")},
                     closedShell=ok, openEdges=open_edges, edgesWithMoreThanTwoFaces=many, againstItself=own, neighbours={})
        for other, o in meshes.items():
            if other == name or (m["hi"] < o["lo"]).any() or (m["lo"] > o["hi"]).any():
                continue
            c = g.classify(m, o)
            if not c["pairs"]:
                continue
            other_closed = g.closed(o)[0]
            c["otherIsClosed"] = other_closed
            c["otherInsideThis"] = g.depth(o, m, closed=ok)
            c["thisInsideOther"] = g.depth(m, o, closed=other_closed)
            entry["neighbours"][other] = c
        result["objects"][name] = entry
        print(name, "closed", ok, "self", own)
        for other, c in entry["neighbours"].items():
            print("   ", other, json.dumps(c))

    # sections the replacement is fitted to
    v = meshes[CUSHION]["v"]
    cx, cy = (v[:, 0].min() + v[:, 0].max()) / 2, (v[:, 1].min() + v[:, 1].max()) / 2
    levels = {}
    for z in np.unique(np.round(v[:, 2], 1)):
        ring = v[np.abs(v[:, 2] - z) < .06]
        levels[f"{z:.1f}"] = [len(ring), np.round(ring[:, :2].min(0), 3).tolist(), np.round(ring[:, :2].max(0), 3).tolist()]
    result["cushion"] = dict(centre=[round(float(cx), 3), round(float(cy), 3)], top=float(v[:, 2].max()), underside=float(v[:, 2].min()), extentByLevel=levels)
    pipe = meshes["H23 | Table retained | mat_0019"]["v"]
    result["piping"] = dict(z=[float(pipe[:, 2].min()), float(pipe[:, 2].max())], boundsMin=np.round(pipe.min(0), 3).tolist(), boundsMax=np.round(pipe.max(0), 3).tolist(),
                            closed=g.closed(meshes["H23 | Table retained | mat_0019"]))
    pan = whole_pan
    a, b, c = (pan["v"][pan["t"][:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1) / 2
    n /= np.maximum(2 * area[:, None], 1e-12)
    mid = (a + b + c) / 3
    box = ((mid > BOX[0]) & (mid < BOX[1])).all(1)
    tops = {}
    for k in np.where(box & (np.abs(n[:, 2]) > .99))[0]:
        key = f"{mid[k, 2]:.2f} {'up' if n[k, 2] * 1 > 0 else 'down'}"
        e = tops.setdefault(key, dict(areaCm2=0.0, lo=[1e9, 1e9], hi=[-1e9, -1e9]))
        e["areaCm2"] += float(area[k])
        tri = pan["v"][pan["t"][k]]
        e["lo"] = np.minimum(e["lo"], tri[:, :2].min(0)).round(2).tolist()
        e["hi"] = np.maximum(e["hi"], tri[:, :2].max(0)).round(2).tolist()
    result["panHorizontalFaces"] = {k: dict(v, areaCm2=round(v["areaCm2"], 1)) for k, v in sorted(tops.items()) if v["areaCm2"] > 2}
    for key in ("cushion", "piping", "panHorizontalFaces"):
        print(key, json.dumps(result[key]))
    (package / "analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
