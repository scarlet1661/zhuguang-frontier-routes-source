"""Survey helper over context/*.npz (plain Python, no Blender). Ship cm, +Y starboard.

python -B h22_query.py box x0 x1 y0 y1 z0 z1 [base|added|read|all] [full]   objects whose triangles reach into the box
python -B h22_query.py planes <object or part name> [x0 x1 y0 y1 z0 z1]      axis-aligned faces of one mesh (area by plane)
python -B h22_query.py ray  x y z  dx dy dz                                  first surfaces met along a ray

"base" = ship parts kept in the baseline file, "added" = rows of changes.json, "read" = client readback parts.
"""
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
import numpy as np

PACKAGE = Path(__file__).resolve().parents[1]


def load():
    base = json.loads((PACKAGE / "context/baseline.json").read_text(encoding="utf8"))
    read = json.loads((PACKAGE / "context/readback.json").read_text(encoding="utf8"))
    bz, rz = np.load(PACKAGE / "context/baseline.npz"), np.load(PACKAGE / "context/readback.npz")
    out = []
    for row in base["objects"]:
        kind = "added" if row["inChanges"] else "base"
        out.append(dict(name=row["object"], kind=kind, finish=row.get("finish") or ",".join(str(m) for m in row["materials"]), zone=row.get("zone"),
                        lo=np.array(row["boundsMin"]), hi=np.array(row["boundsMax"]), get=(lambda k=row["key"]: (bz[k + "_v"].astype(float), bz[k + "_t"]))))
    for ident, part in read["parts"].items():
        if part["retired"]:
            continue
        out.append(dict(name=ident, kind="read", finish=",".join(part["materials"] or []), zone=part["from_"], lo=np.array(part["boundsMin"]),
                        hi=np.array(part["boundsMax"]), get=(lambda k=ident: (rz[k + "_v"].astype(float), rz[k + "_t"]))))
    return out


def tri_in_box(v, t, lo, hi):
    p = v[t]
    return ~((p.max(1) < lo).any(1) | (p.min(1) > hi).any(1))


def main():
    mode, rest = sys.argv[1], sys.argv[2:]
    items = load()
    if mode == "box":
        lo, hi = np.array([float(rest[i]) for i in (0, 2, 4)]), np.array([float(rest[i]) for i in (1, 3, 5)])
        want = rest[6] if len(rest) > 6 else "all"
        full = len(rest) > 7
        groups = {}
        for it in items:
            if want != "all" and it["kind"] != want:
                continue
            if (it["hi"] < lo).any() or (it["lo"] > hi).any():
                continue
            v, t = it["get"]()
            keep = tri_in_box(v, t, lo, hi)
            if not keep.any():
                continue
            p = v[t[keep]].reshape(-1, 3)
            key = it["name"] if full else re.sub(r"\.\d+$", "", it["name"])
            g = groups.setdefault(key, [0, 0, p.min(0), p.max(0), it["kind"], it["finish"], it["lo"], it["hi"]])
            g[0] += 1; g[1] += int(keep.sum()); g[2] = np.minimum(g[2], p.min(0)); g[3] = np.maximum(g[3], p.max(0))
            g[6] = np.minimum(g[6], it["lo"]); g[7] = np.maximum(g[7], it["hi"])
        for key, g in sorted(groups.items(), key=lambda kv: (kv[1][4], kv[0])):
            print(f"{g[4]:5s} {key[:64]:64s} x{g[0]:<3d} t{g[1]:<6d} in {np.round(g[2], 2).tolist()} {np.round(g[3], 2).tolist()} whole {np.round(g[6], 1).tolist()} {np.round(g[7], 1).tolist()} {g[5][:40]}")
    elif mode == "planes":
        name = rest[0]
        box = [float(c) for c in rest[1:7]] if len(rest) >= 7 else None
        for it in items:
            if it["name"] != name:
                continue
            v, t = it["get"]()
            if box:
                t = t[tri_in_box(v, t, np.array(box[0::2]), np.array(box[1::2]))]
            p = v[t]
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            area = np.linalg.norm(n, axis=1) / 2
            n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            print(it["kind"], name, "tris", len(t), "bounds", np.round(p.reshape(-1, 3).min(0), 3).tolist(), np.round(p.reshape(-1, 3).max(0), 3).tolist(), it["finish"])
            for axis, label in enumerate("XYZ"):
                sel = np.abs(n[:, axis]) > 0.999
                table = {}
                for k in np.nonzero(sel)[0]:
                    key = (round(float(p[k, 0, axis]), 2), int(np.sign(n[k, axis])))
                    e = table.setdefault(key, [0.0, np.full(3, 1e9), np.full(3, -1e9)])
                    e[0] += area[k]; e[1] = np.minimum(e[1], p[k].min(0)); e[2] = np.maximum(e[2], p[k].max(0))
                for key, e in sorted(table.items()):
                    if e[0] >= (float(rest[7]) if len(rest) > 7 else 4.0):
                        print(f"  {label}={key[0]:8.2f} n{key[1]:+d} area {e[0]:9.1f}  {np.round(e[1], 2).tolist()} {np.round(e[2], 2).tolist()}")
            other = ~((np.abs(n) > 0.999).any(1))
            print("  oblique area", round(float(area[other].sum()), 1))
    elif mode == "ray":
        o, d = np.array([float(c) for c in rest[:3]]), np.array([float(c) for c in rest[3:6]])
        d = d / np.linalg.norm(d)
        hits = []
        for it in items:
            pad = 1e-6
            with np.errstate(divide="ignore", invalid="ignore"):
                t1, t2 = (it["lo"] - pad - o) / d, (it["hi"] + pad - o) / d
            near, far = np.nanmax(np.minimum(t1, t2)), np.nanmin(np.maximum(t1, t2))
            if far < max(near, 0):
                continue
            v, t = it["get"]()
            a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
            e1, e2 = b - a, c - a
            h = np.cross(d, e2)
            det = (e1 * h).sum(1)
            ok = np.abs(det) > 1e-12
            inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            s = o - a
            u = (s * h).sum(1) * inv
            q = np.cross(s, e1)
            w = (q * d).sum(1) * inv
            dist = (e2 * q).sum(1) * inv
            good = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (dist > 1e-6)
            if good.any():
                hits.append((float(dist[good].min()), it["kind"], it["name"], it["finish"]))
        for dist, kind, name, finish in sorted(hits)[:12]:
            print(f"{dist:8.3f} at {np.round(o + d * dist, 3).tolist()} {kind:5s} {name} {finish[:40]}")


if __name__ == "__main__":
    main()
