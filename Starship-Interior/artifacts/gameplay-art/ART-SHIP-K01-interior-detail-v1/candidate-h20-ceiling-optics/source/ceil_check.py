"""Measures the four H20 libraries against the baseline neighbours and against each other.

blender --python ceil_check.py -- <package dir>          (empty scene; the libraries are appended, nothing is saved)

Reads context/baseline.npz (written by ceil_build.py from the read-only baseline). Every pair is counted once.
"crossing" is one triangle passing through another; "touching" and "coplanar" are contact (seat_geom.py).
"inside" against a factory or earlier add-on mesh is a winding test that assumes its faces all point outward; such
meshes are not all built that way, so one shallow vertex is reported and two or more deeper than 0.05 cm fail.
No crossing is allowed between a new part and anything that stays. Each group is measured as mounted alone (only its
own deletions applied) and all four together. Section numbers in the change lists are re-measured with rays.
Writes check.json; exits 1 on any failure.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
import numpy as np
import seat_geom as g

TICKET = "ZG-K01-HAB-H20-CEILING-OPTICS"
GROUPS = ["troughs", "entry", "downlight", "raceway"]
CONTACTS = [  # (new part, what it must touch, gap limit cm)
    ("| body, {lamp}", "{seat}", 0.001), ("| reflector bead, {lamp}", "| diffuser, {lamp}", 0.001), ("| diffuser, {lamp}", "| body, {lamp}", 0.001),
]
FIXED = [("H20 | Downlight | can", "H02 | ceiling | liner panel P3 inboard"), ("H20 | Downlight | trim ring", "H20 | Downlight | can"), ("H20 | Downlight | trim ring", "H20 | Downlight | glare baffle"),
         ("H20 | Downlight | glare baffle", "H20 | Downlight | can"), ("H20 | Downlight | lens", "H20 | Downlight | can"), ("H20 | Downlight | flange fixings", "H20 | Downlight | can"),
         ("H20 | Raceway | joint bridge at X -42", "H02 | ceiling | port aisle raceway length 1"), ("H20 | Raceway | joint bridge at X -42", "H02 | ceiling | port aisle raceway length 2"),
         ("H20 | Raceway | joint bridge at X 127", "H02 | ceiling | port aisle raceway length 2"), ("H20 | Raceway | joint bridge at X 127", "H02 | ceiling | port aisle raceway length 3"),
         ("H20 | Raceway | joint bridge at X 313", "H02 | ceiling | port aisle raceway length 3"), ("H20 | Raceway | joint bridge at X 313", "H02 | ceiling | port aisle raceway length 4"),
         ("H20 | Raceway | forward end shoe", "H02 | ceiling | port aisle raceway length 4"), ("H20 | Raceway | forward end shoe", "H24 | Head seam | forward bulkhead cornice, port")]


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stem(name):
    """A material's name without the .001 that Blender adds when four libraries holding the same name are appended into one scene."""
    return name[:-4] if len(name) > 4 and name[-4] == "." and name[-3:].isdigit() else name


def near(a, b, margin=0.05):
    return not ((a["hi"] < b["lo"] - margin).any() or (a["lo"] > b["hi"] + margin).any())


def free_angle(tree, origin, axis, lo=0.0, hi=89.9):
    """Largest angle from straight down, tilting toward axis (+-x or +-y unit), at which a ray from origin is not stopped."""
    def clear(deg):
        t = math.radians(deg)
        d = Vector((axis[0] * math.sin(t), axis[1] * math.sin(t), -math.cos(t)))
        return tree.ray_cast(Vector(origin) + d * 1e-4, d, 400.0)[0] is None
    if clear(hi):
        return hi
    if not clear(lo):
        return None
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if clear(mid) else (lo, mid)
    return lo


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    fails, report = [], dict(ticket=TICKET, groups={})
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    arrays = np.load(package / "context/baseline.npz")
    context = {}
    for row in base["objects"]:
        if not row.get("retired"):
            context[row["object"]] = (row, g.mesh(arrays[row["key"] + "_v"].astype(float), arrays[row["key"] + "_t"]))
    changes, new, owner = {}, {}, {}
    for grp in GROUPS:
        ch = json.loads((package / f"changes-h20-{grp}.json").read_text(encoding="utf8"))
        changes[grp] = ch
        library = package / ch["library"]
        if digest(library) != ch["librarySHA256"]:
            fails.append(f"{grp}: library hash differs from the change list")
        if ch["baseline"]["modelSHA256"] != base["sourceSHA256"]:
            fails.append(f"{grp}: context was taken from another baseline")
        with bpy.data.libraries.load(str(library), link=False) as (src, dst):
            dst.objects = list(src.objects)
            listed = sorted(src.objects)
        if listed != sorted(ch["append"]):
            fails.append(f"{grp}: library objects differ from the append list")
        integrity = {}
        for obj in dst.objects:
            mesh = obj.data
            mesh.calc_loop_triangles()
            m = g.mesh(np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices]) * [1, -1, 1], np.array([tuple(t.vertices) for t in mesh.loop_triangles]))
            new[obj.name], owner[obj.name] = m, grp
            row = next(r for r in ch["changes"] if r["object"] == obj.name)
            shut = g.closed(m)
            itself = g.classify(m, m, same=True)["crossing"]
            uv = np.array([tuple(d.uv) for d in mesh.uv_layers[0].data]) if mesh.uv_layers else np.zeros((0, 2))
            flat = 0
            for poly in mesh.polygons:                          # a face whose UVs collapse to a line or a point
                p = uv[list(poly.loop_indices)]
                e1, e2 = p[1] - p[0], p[2] - p[0]
                if abs(e1[0] * e2[1] - e1[1] * e2[0]) < 1e-12 and np.ptp(p, 0).min() < 1e-9:
                    flat += 1
            integrity[obj.name] = dict(vertices=len(m["v"]), triangles=len(m["t"]), closed=bool(shut[0]), openEdges=shut[1], selfCrossingTriangles=itself, shapeKeys=0 if not mesh.shape_keys else len(mesh.shape_keys.key_blocks),
                                       materials=[stem(x.name) for x in mesh.materials], uvLayers=[l.name for l in mesh.uv_layers], uvFacesCollapsed=flat, sharpEdges=sum(1 for e in mesh.edges if e.use_edge_sharp),
                                       smoothFaces=sum(1 for p in mesh.polygons if p.use_smooth), faces=len(mesh.polygons), boundsMin=np.round(m["lo"], 4).tolist(), boundsMax=np.round(m["hi"], 4).tolist(),
                                       origin=[round(c, 6) for c in obj.location], ticket=obj.get("h20_ticket"))
            bad = (not shut[0] or itself or mesh.shape_keys or len(m["t"]) != row["triangles"] or [stem(x.name) for x in mesh.materials] != row["materialSlots"] or len(mesh.uv_layers) != 1 or flat
                   or np.abs(m["lo"] - row["boundsMin"]).max() > 1e-3 or np.abs(m["hi"] - row["boundsMax"]).max() > 1e-3 or obj.get("h20_ticket") != TICKET or any(abs(c) > 1e-9 for c in obj.location))
            if bad:
                fails.append("integrity: " + obj.name)
        report["groups"][grp] = dict(library=ch["library"], librarySHA256=ch["librarySHA256"], objects=len(integrity), triangles=sum(v["triangles"] for v in integrity.values()), integrity=integrity)

    # ---- every new part against what stays (its own group's deletions applied), and against every other new part
    for grp in GROUPS:
        gone = {d["object"] for d in changes[grp]["delete"]}
        for name in gone:
            if name not in context:
                fails.append(f"{grp}: deleted object {name} is not in the baseline context")
        pairs, crossing = [], 0
        for name, m in new.items():
            if owner[name] != grp:
                continue
            for other, (row, n) in context.items():
                if other in gone or not near(m, n):
                    continue
                c = g.classify(m, n)
                if c["pairs"] or g.gap(m, n, 0.3) < 0.3:
                    entry = dict(a=name, b=other, coplanar=c["coplanar"], crossing=c["crossing"], cutLengthCm=c["cutLengthCm"], gapCm=round(g.gap(m, n, 2.0), 4))
                    if g.closed(n)[0]:
                        entry["inside"] = g.depth(m, n)
                        if entry["inside"]["verticesInside"] >= 2 and entry["inside"]["deepestCm"] > 0.05:
                            fails.append(f"inside: {name} in {other}")
                    if c["crossing"]:
                        entry["where"] = c["where"]
                        crossing += c["crossing"]
                        fails.append(f"crossing: {name} x {other}")
                    pairs.append(entry)
            for other, n in new.items():
                if other <= name or not near(m, n):
                    continue
                c = g.classify(m, n)
                entry = dict(a=name, b=other, coplanar=c["coplanar"], crossing=c["crossing"], cutLengthCm=c["cutLengthCm"], gapCm=round(g.gap(m, n, 2.0), 4), inside=[g.depth(m, n), g.depth(n, m)])
                if c["crossing"] or entry["inside"][0]["verticesInside"] or entry["inside"][1]["verticesInside"]:
                    crossing += c["crossing"]
                    fails.append(f"crossing or inside: {name} x {other}")
                pairs.append(entry)
        before = []
        for name in sorted(gone):
            m = context[name][1]
            for other, (row, n) in context.items():
                if other == name or other in gone and other < name or not near(m, n):
                    continue
                c = g.classify(m, n)
                if c["crossing"]:
                    before.append(dict(a=name, b=other, crossing=c["crossing"], cutLengthCm=c["cutLengthCm"]))
        report["groups"][grp].update(crossingTrianglePairs=crossing, pairs=pairs, deletedObjectsCrossingsBefore=before,
                                     lowestZ=round(min(float(new[k]["lo"][2]) for k in new if owner[k] == grp), 3))

    # ---- stated contacts
    contacts = []
    everything = {k: v for k, v in new.items()}
    everything.update({k: v[1] for k, v in context.items()})
    for grp in ("troughs", "entry"):
        for lamp, face in changes[grp]["lampFaces"].items():
            for a, b, limit in CONTACTS:
                na = next(k for k in new if k.endswith(a.format(lamp=lamp)[1:]))
                nb = face["seat"] if b == "{seat}" else next(k for k in new if k.endswith(b.format(lamp=lamp)[1:]))
                gap = g.gap(new[na], everything[nb], 2.0)
                contacts.append(dict(a=na, b=nb, gapCm=round(gap, 5)))
                if gap > limit:
                    fails.append(f"no contact: {na} on {nb}")
    for a, b in FIXED:
        gap = g.gap(new[a], everything[b], 2.0)
        contacts.append(dict(a=a, b=b, gapCm=round(gap, 5)))
        if gap > 0.001:
            fails.append(f"no contact: {a} on {b}")
    report["contacts"] = contacts

    # ---- the section numbers, measured again with rays (diffusers pass light and are left out)
    optics = {}
    for grp in ("troughs", "entry"):
        gone = {d["object"] for d in changes[grp]["delete"]}
        for lamp, o in changes[grp]["optics"].items():
            blockers = [new[k] for k in new if k.endswith(", " + lamp) and "| diffuser" not in k]
            blockers += [m for k, (row, m) in context.items() if k not in gone and k != changes[grp]["lampFaces"][lamp]["part"] and near(m, dict(lo=np.array([o["mouthAtLip"]["x"][0], o["mouthAtLip"]["y"][0], o["lowestZ"] - 5]),
                                                                                                                                     hi=np.array([o["mouthAtLip"]["x"][1], o["mouthAtLip"]["y"][1], o["lampFace"]["z"]])))]
            verts, tris = [], []
            for m in blockers:
                tris += (m["t"] + len(verts)).tolist()
                verts += m["v"].tolist()
            tree = g.tree(verts, tris)
            (x0, x1), (y0, y1), z = o["lampFace"]["x"], o["lampFace"]["y"], o["lampFace"]["z"]
            xm, ym, eps = (x0 + x1) / 2, (y0 + y1) / 2, 1e-4
            grid = [(x0 + (x1 - x0) * (i + .5) / 40, y0 + (y1 - y0) * (j + .5) / 8) for i in range(40) for j in range(8)]
            down = sum(1 for x, y in grid if tree.ray_cast(Vector((x, y, z - 1e-4)), Vector((0, 0, -1)), 60.0)[0] is None)
            got = dict(lampFaceStraightDownOpenPercent=round(100 * down / len(grid), 2),
                       whollyOpenAcross=round(min(free_angle(tree, (xm, y0 + eps, z), (0, -1)), free_angle(tree, (xm, y1 - eps, z), (0, 1))), 2),
                       cutOffAcross=round(max(free_angle(tree, (xm, y1 - eps, z), (0, -1)), free_angle(tree, (xm, y0 + eps, z), (0, 1))), 2),
                       cutOffAlong=round(max(free_angle(tree, (x1 - eps, ym, z), (-1, 0)), free_angle(tree, (x0 + eps, ym, z), (1, 0))), 2))
            want = dict(whollyOpenAcross=o["lampFaceWhollyOpenWithinDeg"], cutOffAcross=o["lampFaceCutOffAcrossDeg"], cutOffAlong=o["lampFaceCutOffAlongDeg"])
            optics[lamp] = dict(measured=got, stated=want, blockers=len(blockers))
            if down != len(grid) or any(abs(got[k] - want[k]) > 0.2 for k in want):
                fails.append("optics: " + lamp)
    d = changes["downlight"]["optics"]
    lens = new["H20 | Downlight | lens"]
    stops = [new[k] for k in new if owner[k] == "downlight" and "lens" not in k]
    verts, tris = [], []
    for m in stops:
        tris += (m["t"] + len(verts)).tolist()
        verts += m["v"].tolist()
    tree = g.tree(verts, tris)
    r = d["lensDiameterCm"] / 2 - 1e-3
    cut = free_angle(tree, (d["axis"][0] - r, d["axis"][1], d["lensZ"]), (1, 0))
    open_down = all(tree.ray_cast(Vector((d["axis"][0] + r * math.cos(t), d["axis"][1] + r * math.sin(t), d["lensZ"] - 1e-4)), Vector((0, 0, -1)), 60.0)[0] is None for t in np.linspace(0, 6.2, 24))
    optics["downlight"] = dict(measured=dict(lensHiddenBeyondDeg=round(cut, 2), lensStraightDownOpen=bool(open_down)), stated=dict(lensHiddenBeyondDeg=d["lensHiddenBeyondDeg"]),
                               clientLampBelowLowestPartCm=round(d["lowestZ"] - 240.0, 3))
    if not open_down or abs(cut - d["lensHiddenBeyondDeg"]) > 0.3:
        fails.append("optics: downlight")
    report["optics"] = optics

    # ---- how low: against the lowest thing already hanging over the aisle
    deleted = {d["object"] for c in changes.values() for d in c["delete"]}
    aisle = [(k, float(m["lo"][2])) for k, (row, m) in context.items() if k not in deleted and m["lo"][2] > 240 and abs((m["lo"][1] + m["hi"][1]) / 2) < 112 and m["hi"][2] - m["lo"][2] < 12]
    low = min(aisle, key=lambda p: p[1])
    report["headroom"] = dict(lowestExistingOverAisle=dict(object=low[0], z=round(low[1], 3)), lowestNew=round(min(float(m["lo"][2]) for m in new.values()), 3),
                              lowestNewByGroup={grp: report["groups"][grp]["lowestZ"] for grp in GROUPS},
                              oldTroughFrameLowestZ=248.7, oldDownlightLowestZ=changes["downlight"]["optics"]["oldLowestZ"])
    if report["headroom"]["lowestNew"] < low[1] - 1e-6:
        fails.append("something new hangs lower than anything already over the aisle")
    report["triangles"] = dict(added=sum(c["triangles"]["added"] for c in changes.values()), deleted=sum(c["triangles"]["deleted"] for c in changes.values()),
                               byGroup={grp: changes[grp]["triangles"] for grp in GROUPS})
    report["baselineSHA256"] = base["sourceSHA256"]
    report["fails"] = fails
    report["passed"] = not fails
    (package / "check.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    for grp in GROUPS:
        r = report["groups"][grp]
        print(grp, "objects", r["objects"], "tris", r["triangles"], "crossing", r["crossingTrianglePairs"], "pairs", len(r["pairs"]), "lowestZ", r["lowestZ"], "old crossings", len(r["deletedObjectsCrossingsBefore"]))
    for k, v in optics.items():
        print("optics", k, v)
    print("headroom", report["headroom"])
    print("contacts max gap", max(c["gapCm"] for c in contacts))
    print("CEIL CHECK", "PASSED" if not fails else "FAILED", fails[:30])
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
