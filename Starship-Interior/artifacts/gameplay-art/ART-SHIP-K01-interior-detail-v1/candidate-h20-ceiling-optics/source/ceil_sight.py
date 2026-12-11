"""Sight lines and wiring facts, measured in the baseline with and without the H20 libraries.

blender <baseline .blend> --python ceil_sight.py -- <package dir>          (the baseline is read, never saved)

1. How much of each lit face a player can see: rays from the three tour20D48 client eyes, and from a grid of standing
   eyes along the aisle, to points on the diffuser's underside - before (H24 trough) and after (H20 trough).
2. How much of the side cove strips and of the two strips aft of the habitat can be seen from the aisle grid.
3. Where the aisle raceway and the tray feed conduits begin, end and are carried (baseline facts, for the wiring list).
Retired factory parts and keep-out boxes are left out. Writes sight.json and section/meshes.npz (the meshes that
ceil_section_draw.py slices).
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

GROUPS = ["troughs", "entry", "downlight", "raceway"]
EYES = {"overhead": (342, 30, 158), "from-helm": (485, -18, 162), "from-hold": (-165, 14, 162)}
GRID = [(x, y, 165.0) for x in range(-180, 401, 20) for y in (-70, -35, 0, 35, 70)]
OTHER = ["part_00767 | HabitatMesh_0794", "part_00777 | HabitatMesh_0804", "part_00787 | HabitatMesh_0814", "part_00797 | HabitatMesh_0824", "part_00859 | HabitatMesh_0886",
          "part_00961 | CargoMesh_0988", "part_00962 | CargoMesh_0989"]
SLICE = {"trough": ("x", 300.0, (52.0, 72.0, 246.5, 256.0)), "downlight": ("y", -140.0, (91.0, 109.0, 251.0, 256.0))}


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def ship(obj):
    return np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]) * [1, -1, 1]


class Scene:
    def __init__(self, objects):
        self.verts, self.tris, self.owner, self.names = [], [], [], []
        for name, (v, t) in objects.items():
            base = len(self.verts)
            self.verts += v.tolist()
            self.tris += (t + base).tolist()
            self.owner += [len(self.names)] * len(t)
            self.names.append(name)
        self.tree = BVHTree.FromPolygons(self.verts, self.tris, all_triangles=True)

    def seen(self, eye, point, target):
        """True when the first thing a ray from eye meets on the way to point is the target (or nothing before the point)."""
        eye, point = Vector(eye), Vector(point)
        d = point - eye
        far = d.length
        hit = self.tree.ray_cast(eye, d.normalized(), far - 0.02)
        return hit[0] is None or self.names[self.owner[hit[2]]] == target


def underside(v, n=(24, 4)):
    lo, hi = v.min(0), v.max(0)
    return [(lo[0] + (hi[0] - lo[0]) * (i + .5) / n[0], lo[1] + (hi[1] - lo[1]) * (j + .5) / n[1], lo[2]) for i in range(n[0]) for j in range(n[1])]


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    base_hash = digest(source)
    retire = set(json.loads(source.with_name("changes.json").read_bytes())["retire"])
    before = {}
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not len(ob.data.vertices) or ob.name.startswith("keep-out") or ob.name.split(" | ")[0] in retire:
            continue
        v = ship(ob)
        if v[:, 0].max() < -400 or v[:, 0].min() > 560:
            continue
        ob.data.calc_loop_triangles()
        before[ob.name] = (v, np.array([tuple(t.vertices) for t in ob.data.loop_triangles]))
    after, changes = dict(before), {}
    for grp in GROUPS:
        ch = json.loads((package / f"changes-h20-{grp}.json").read_text(encoding="utf8"))
        changes[grp] = ch
        assert ch["baseline"]["modelSHA256"] == base_hash and digest(package / ch["library"]) == ch["librarySHA256"], grp
        for row in ch["delete"]:
            del after[row["object"]]
        with bpy.data.libraries.load(str(package / ch["library"]), link=False) as (src, dst):
            dst.objects = list(src.objects)
        for ob in dst.objects:
            ob.data.calc_loop_triangles()
            after[ob.name] = (ship(ob), np.array([tuple(t.vertices) for t in ob.data.loop_triangles]))
    was, now = Scene(before), Scene(after)
    report = dict(baseline=source.name, baselineSHA256=base_hash, libraries={g: changes[g]["librarySHA256"] for g in GROUPS},
                  method="ray from the eye to each sample point; a point counts as seen when the first surface met is the diffuser itself", eyes=EYES, aisleGrid=dict(points=len(GRID), z=165.0, x=[-180, 400], y=[-70, 70]))

    # ---- 1. lit faces
    lit = {}
    for lamp in list(changes["troughs"]["optics"]) + list(changes["entry"]["optics"]):
        zone = "Light trough" if lamp in changes["troughs"]["optics"] else "Entry light"
        new_name, old_name = f"H20 | {zone} | diffuser, {lamp}", f"H24 | Light trough | diffuser, {lamp}"
        row = {}
        for label, scene, name in (("before", was, old_name), ("after", now, new_name)):
            if name not in before and name not in after:
                row[label] = None                                # the entry light had no diffuser: its bare lamp face is measured instead
                name = changes["entry"]["lampFaces"][lamp]["part"]
            pts = underside((before if label == "before" else after)[name][0])
            per_eye = {eye: round(100 * sum(scene.seen(at, p, name) for p in pts) / len(pts), 1) for eye, at in EYES.items()}
            grid = [sum(scene.seen(at, p, name) for p in pts) / len(pts) for at in GRID]
            row[label] = dict(surface=name, samplePoints=len(pts), seenPercentFromClientEyes=per_eye, aisleGridSeenPercent=dict(mean=round(100 * float(np.mean(grid)), 1), least=round(100 * float(np.min(grid)), 1),
                                                                                                                         eyesSeeingNone=int(sum(1 for q in grid if q == 0))))
        lit[lamp] = row
    report["litFaces"] = lit
    down = {}
    for label, scene, name, z in (("before", was, changes["downlight"]["delete"][0]["object"], 254.0), ("after", now, "H20 | Downlight | lens", changes["downlight"]["optics"]["lensZ"])):
        cx, cy = changes["downlight"]["optics"]["axis"]
        r = 3.4
        pts = [(cx + r * a * np.cos(t), cy + r * a * np.sin(t), z) for a in (0.3, 0.65, 1.0) for t in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
        grid = [sum(scene.seen(at, p, name) for p in pts) / len(pts) for at in GRID]
        down[label] = dict(surface=name, samplePoints=len(pts), lensDiscRadiusSampledCm=r, seenPercentFromClientEyes={eye: round(100 * sum(scene.seen(at, p, name) for p in pts) / len(pts), 1) for eye, at in EYES.items()},
                           aisleGridSeenPercent=dict(mean=round(100 * float(np.mean(grid)), 1), eyesSeeingNone=int(sum(1 for q in grid if q == 0))))
    report["downlightLens"] = down

    # ---- 2. the other strips: how much of each is in sight
    hidden = {}
    for name in OTHER:
        v = before[name][0]
        lo, hi = v.min(0), v.max(0)
        pts = [tuple(lo + (hi - lo) * np.array([(i + .5) / 12, (j + .5) / 3, (k + .5) / 3])) for i in range(12) for j in range(3) for k in range(3)]
        per = [(sum(1 for p in pts if now.seen(at, p, name)), at) for at in GRID]
        client = {eye: round(100 * sum(1 for p in pts if now.seen(at, p, name)) / len(pts), 1) for eye, at in EYES.items()}
        sees = [q for q in per if q[0]]
        hidden[name] = dict(boundsMin=np.round(lo, 2).tolist(), boundsMax=np.round(hi, 2).tolist(), samplePoints=len(pts), aisleEyesThatSeeAnyOfIt=len(sees), aisleEyes=len(GRID),
                            seenPercentFromBestAisleEye=round(100 * max(q[0] for q in per) / len(pts), 1), bestAisleEye=list(max(per)[1]),
                            aisleEyesXRange=[min(q[1][0] for q in sees), max(q[1][0] for q in sees)] if sees else None, seenPercentFromClientEyes=client)
    report["otherStrips"] = hidden

    # ---- 3. wiring facts
    wires = dict(raceway=[], feeds=[])
    race = ["H02 | ceiling | port aisle raceway length %d" % k for k in (1, 2, 3, 4)]
    saddles = sorted((float(v[:, 0].mean()), n) for n, (v, t) in before.items() if n.startswith("H24 | Raceway hangers | saddle at"))
    for n in race:
        v = before[n][0]
        on = [round(x, 1) for x, s in saddles if v[:, 0].min() <= x <= v[:, 0].max()]
        wires["raceway"].append(dict(object=n, x=[round(float(v[:, 0].min()), 2), round(float(v[:, 0].max()), 2)], y=[round(float(v[:, 1].min()), 2), round(float(v[:, 1].max()), 2)],
                                     z=[round(float(v[:, 2].min()), 2), round(float(v[:, 2].max()), 2)], saddlesAtX=on, longestUnsupportedSpanCm=round(float(np.diff([v[:, 0].min()] + on + [v[:, 0].max()]).max()), 1)))
    for n, (v, t) in sorted(before.items()):
        if "light tray feed conduit" not in n:
            continue
        housing = "part_02349 | Tray_n00946_housing" if v[:, 0].mean() > 200 else "part_02353 | Tray_n00962_housing"
        wires["feeds"].append(dict(object=n, y=[round(float(v[:, 1].min()), 2), round(float(v[:, 1].max()), 2)], z=[round(float(v[:, 2].min()), 2), round(float(v[:, 2].max()), 2)],
                                   trayEnd=dict(conduitEndY=round(float(v[:, 1].max()), 2), housingSideY=round(float(before[housing][0][:, 1].min()), 2), housing=housing),
                                   racewayEnd=dict(conduitEndY=round(float(v[:, 1].min()), 2), racewayBodySideY=-101.5, racewayCollarSideY=-101.0),
                                   clampsAtY=[-96.5, -89.0], topZ=round(float(v[:, 2].max()), 2), linerFaceZ=254.5))
    report["wiring"] = wires
    (package / "sight.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    # ---- meshes for the section drawing
    out = {}
    index = []
    for label, pool in (("before", before), ("after", after)):
        for key, (axis, at, (u0, u1, z0, z1)) in SLICE.items():
            k = "xyz".index(axis)
            other = 1 if axis == "x" else 0
            for name, (v, t) in pool.items():
                if v[:, k].min() > at or v[:, k].max() < at or v[:, other].max() < u0 or v[:, other].min() > u1 or v[:, 2].max() < z0 or v[:, 2].min() > z1 or (v.max(0) - v.min(0)).max() > 700:
                    continue
                tag = f"m{len(index)}"
                out[tag + "_v"], out[tag + "_t"] = v, t
                index.append(dict(key=tag, object=name, state=label, slice=key))
    (package / "section").mkdir(exist_ok=True)
    np.savez_compressed(package / "section/meshes.npz", **out)
    (package / "section/meshes.json").write_text(json.dumps(dict(slices={k: dict(axis=a, at=x, window=w) for k, (a, x, w) in SLICE.items()}, meshes=index, baselineSHA256=base_hash), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    assert digest(source) == base_hash, "baseline changed"
    for lamp, row in lit.items():
        print("LIT", lamp, {k: (v["seenPercentFromClientEyes"], v["aisleGridSeenPercent"]) for k, v in row.items() if v})
    print("DOWN", down)
    print("OTHER", {k.split(" | ")[0]: (v["aisleEyesThatSeeAnyOfIt"], v["seenPercentFromBestAisleEye"], v["bestAisleEye"], v["aisleEyesXRange"], v["seenPercentFromClientEyes"]) for k, v in hidden.items()})
    print("WIRES", json.dumps(wires, ensure_ascii=False))
    print("SIGHT DONE")


if __name__ == "__main__":
    main()
