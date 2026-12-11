"""Measures K01-HAB-H23-reading.blend against the baseline neighbours, the niche and the keeper bar.

blender K01-HAB-H23-reading.blend --python reading_check.py -- <package dir>

Neighbours and the 28 old book objects come from context/baseline.npz (written by reading_build.py from the baseline).
Every unordered pair is counted once. "crossing" is one triangle passing through another; "touching" and "coplanar"
are contact (geom.py). The tray, recess and upholstered back are not meshes in the baseline: they are taken as the
planes NICHE below, from Tools/K01Bedding/reading_zone_b_niche.py. Writes check.json; exits 1 on a fail.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
import geom as g

TICKET = "ZG-K01-HAB-H23-BED-READING"
NICHE = dict(trayTopZ=105.2, trayY=[-305.67, -264.6], recessBackY=-305.92, recessRoofZ=133.8, recessX=[282.9, 372.8], apertureLipY=-284.4,
             source="Tools/K01Bedding/reading_zone_b_niche.py: TRAY_Z, LINER_Y, TOP/BOTTOM and HX0/HX1 less the 1.2 cm liner, lip of the recess")
BAR = dict(y=-277.40, z=113.45, r=1.08)
FIXED = [("book stop", "H18 | Book cradle | bound sleeve", "clamp: the collar's 2.20 cm bore is on the 2.16 cm sleeve")]


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def near(a, b, margin=0.05):
    return not ((a["hi"] < b["lo"] - margin).any() or (a["lo"] > b["hi"] + margin).any())


def apart(a, b):
    """Gap between two bounding boxes (0 when they overlap): exact for the box-like bar and sleeve against a book."""
    return float(max(0.0, np.maximum(a["lo"] - b["hi"], b["lo"] - a["hi"]).max()))


def solid(m):
    tri = m["v"][m["t"]]
    volume = float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6)
    weld = {}
    ids = np.array([weld.setdefault(tuple(np.round(p, 4)), len(weld)) for p in m["v"]])[m["t"]]
    directed = [(int(f[k]), int(f[(k + 1) % 3])) for f in ids for k in range(3)]
    pool = set(directed)
    return volume, len(pool) == len(directed) and all((b, a) in pool for a, b in directed)


def way_out(depth, height, apex_y, max_tilt=90):
    """Can a depth x height rectangle standing on the tray with its spine at apex_y be brought in front of the keeper?

    Rigid motion in the (Y, Z) plane: shift (dy, dz) and tilt about the spine's foot, top toward the aisle positive.
    Obstacles: tray, recess back, recess roof behind the aperture lip, the keeper's sleeve. Flood fill over a grid.
    """
    step, tilt_step = 0.25, 2
    edge = np.concatenate([np.stack([np.linspace(-depth, 0, 48), np.zeros(48)], 1), np.stack([np.linspace(-depth, 0, 48), np.full(48, height)], 1),
                           np.stack([np.zeros(100), np.linspace(0, height, 100)], 1), np.stack([np.full(100, -depth), np.linspace(0, height, 100)], 1)])
    dys, dzs = np.arange(-16, 34 + step, step), np.arange(0, 34 + step, step)
    tilts = np.arange(-max_tilt, max_tilt + tilt_step, tilt_step)
    free = np.zeros((len(tilts), len(dys), len(dzs)), dtype=bool)
    out = np.zeros_like(free)
    for k, tilt in enumerate(np.radians(tilts)):
        y = edge[:, 0] * np.cos(tilt) + edge[:, 1] * np.sin(tilt)
        z = -edge[:, 0] * np.sin(tilt) + edge[:, 1] * np.cos(tilt)
        hit = np.zeros((len(dys), len(dzs)), dtype=bool)
        for py, pz in zip(y, z):
            yy, zz = (apex_y + py + dys)[:, None], (NICHE["trayTopZ"] + pz + dzs)[None, :]
            hit |= (zz < NICHE["trayTopZ"] - 0.02) & (yy < NICHE["trayY"][1])
            hit |= yy < NICHE["recessBackY"]
            hit |= (zz > NICHE["recessRoofZ"]) & (yy < NICHE["apertureLipY"])
            hit |= (yy - BAR["y"]) ** 2 + (zz - BAR["z"]) ** 2 < (BAR["r"] + 0.1) ** 2
        free[k] = ~hit
        out[k] = (apex_y + y.min() + dys > BAR["y"] + BAR["r"])[:, None] & free[k]
    start = (int(np.argmin(np.abs(tilts))), int(np.argmin(np.abs(dys))), 0)
    if not free[start]:
        return dict(reachable=False, note="rest pose collides in the model")
    seen = np.zeros_like(free)
    seen[start] = True
    while True:
        grown = seen.copy()
        for axis in range(3):
            for shift in (1, -1):
                moved = np.roll(seen, shift, axis)
                index = [slice(None)] * 3
                index[axis] = 0 if shift == 1 else -1
                moved[tuple(index)] = False
                grown |= moved
        grown &= free
        if (grown == seen).all():
            break
        seen = grown
    reach = seen & out
    result = dict(reachable=bool(reach.any()))
    if reach.any():
        used = np.argwhere(seen)
        result["tiltsReachedDeg"] = [int(tilts[used[:, 0].min()]), int(tilts[used[:, 0].max()])]
    result["liftStraightUpClearsTheBar"] = bool(height + (BAR["z"] + BAR["r"] - NICHE["trayTopZ"]) <= NICHE["recessRoofZ"] - NICHE["trayTopZ"] or apex_y - depth > NICHE["apertureLipY"])
    return result


def least_tilt(depth, height, apex_y):
    full = way_out(depth, height, apex_y)
    if not full["reachable"]:
        return full
    lo, hi = 0, 90
    while hi - lo > 2:
        mid = (lo + hi) // 4 * 2 if (lo + hi) % 4 else (lo + hi) // 2
        mid = max(lo + 2, min(hi - 2, mid))
        if way_out(depth, height, apex_y, mid)["reachable"]:
            hi = mid
        else:
            lo = mid
    full["leastTiltDeg"] = hi
    return full


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    changes = json.loads((package / "changes-h23-reading.json").read_text(encoding="utf8"))
    library = package / changes["library"]
    fails = []
    if digest(library) != changes["librarySHA256"]:
        fails.append("library hash differs from the change list")
    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    if base["sourceSHA256"] != changes["baseline"]["modelSHA256"]:
        fails.append("context was written from another baseline")
    arrays = np.load(package / "context/baseline.npz")
    neighbours, old = {}, {}
    for row in base["objects"]:
        (old if row["old"] else neighbours)[row["object"]] = g.mesh(arrays[row["key"] + "_v"], arrays[row["key"] + "_t"])
    if sorted(old) != sorted(d["object"] for d in changes["delete"]):
        fails.append("delete list differs from the old book objects")

    new, integrity = {}, {}
    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        mesh = obj.data
        mesh.calc_loop_triangles()
        verts = np.array([tuple(v.co) for v in mesh.vertices]) * [1, -1, 1]
        tris = np.array([tuple(t.vertices) for t in mesh.loop_triangles])[:, ::-1]            # y flipped: winding back to outward
        new[obj.name] = g.mesh(verts, tris)
        shells = g.parts(obj.name, new[obj.name], lambda lo, hi, n: f"{lo[0]:.2f} {lo[1]:.2f} {lo[2]:.2f}")
        facts = [(bool(g.closed(s)[0]),) + solid(s) for s in shells.values()]
        itself = g.classify(new[obj.name], new[obj.name], same=True)
        uv = mesh.uv_layers[0].data
        upright = [p for p in mesh.polygons if abs(p.normal.z) < 0.5 and p.area > 0.05]
        v_up = all(abs((uv[p.loop_indices[0]].uv[1] - uv[p.loop_indices[1]].uv[1]) * 32 - (mesh.vertices[p.vertices[0]].co.z - mesh.vertices[p.vertices[1]].co.z)) < 1e-4 for p in upright)
        integrity[obj.name] = dict(vertices=len(verts), triangles=len(tris), shells=len(shells), everyShellClosed=all(f[0] for f in facts),
                                   smallestShellVolumeCm3=round(min(f[1] for f in facts), 4), everyShellOrientedOutward=all(f[2] and f[1] > 0 for f in facts),
                                   selfCrossingTriangles=int(itself["crossing"]), shellContacts=dict(coplanar=int(itself["coplanar"]), touching=int(itself["touching"])),
                                   shapeKeys=0 if not mesh.shape_keys else len(mesh.shape_keys.key_blocks), materials=[m.name for m in mesh.materials],
                                   uvLayers=[l.name for l in mesh.uv_layers], uvVRunsUpTheBook=bool(v_up), origin=[round(c, 4) for c in obj.location],
                                   boundsMin=np.round(verts.min(0), 4).tolist(), boundsMax=np.round(verts.max(0), 4).tolist())
        row = integrity[obj.name]
        if not (row["everyShellClosed"] and row["everyShellOrientedOutward"] and not row["selfCrossingTriangles"] and not row["shapeKeys"] and v_up):
            fails.append("integrity: " + obj.name)
    if sorted(new) != sorted(changes["append"]):
        fails.append("library objects differ from the append list")

    def survey(group, others):
        out, names = {}, list(group)
        for i, a in enumerate(names):
            for b in names[i + 1:] + list(others):
                mb = group[b] if b in group else others[b]
                if near(group[a], mb):
                    hit = g.classify(group[a], mb)
                    if hit["crossing"] or hit["coplanar"] or hit["touching"]:
                        out[f"{a} / {b}"] = hit
        return out
    total = lambda table: dict(pairsOfObjects=sum(1 for v in table.values() if v["crossing"]), crossingTriangles=sum(v["crossing"] for v in table.values()),
                               cutLengthCm=round(float(sum(v["cutLengthCm"] for v in table.values())), 2))
    before, after = survey(old, neighbours), survey(new, neighbours)
    fixed, unexpected = {}, {}
    for pair, hit in after.items():
        if hit["crossing"]:
            a, b = pair.split(" / ")
            why = next((reason for kind, other, reason in FIXED if kind in a and b.startswith(other)), None)
            (fixed if why else unexpected)[pair] = dict(hit, reason=why) if why else hit
    if unexpected:
        fails.append("new parts cross: " + "; ".join(unexpected))

    seats, removal, clear = {}, {}, {}
    rear = {k: v for k, v in neighbours.items() if k.startswith(("part_01301", "part_01412", "part_00152"))}
    sleeve = neighbours["H18 | Book cradle | bound sleeve"]
    for row in changes["changes"]:
        name, m = row["object"], new[row["object"]]
        if name.endswith(", case"):
            book, tail = row["book"], m["v"][np.abs(m["v"][:, 2] - NICHE["trayTopZ"]) < 1e-5]
            seats[name] = dict(lowestZ=round(float(m["lo"][2]), 4), trayTopZ=NICHE["trayTopZ"], gapCm=round(float(m["lo"][2] - NICHE["trayTopZ"]), 4), verticesOnTheTray=len(tail),
                               footprintOnTheTray=[np.round(tail.min(0)[:2], 3).tolist(), np.round(tail.max(0)[:2], 3).tolist()],
                               insideTheTray=bool(m["lo"][1] > NICHE["trayY"][0] and m["hi"][1] < NICHE["trayY"][1] and m["lo"][0] > NICHE["recessX"][0] and m["hi"][0] < NICHE["recessX"][1]),
                               headBelowRecessRoofCm=round(float(NICHE["recessRoofZ"] - m["hi"][2]), 3), spineToSleeveCm=round(float(sleeve["lo"][1] - m["hi"][1]), 3),
                               foreEdgeToNearestRearPartCm=round(min(apart(m, r) for r in rear.values()), 3),
                               foreEdgeToRecessBackCm=round(float(m["lo"][1] - NICHE["recessBackY"]), 3),
                               headAboveTheBarCm=round(float(m["hi"][2] - (BAR["z"] + BAR["r"])), 3))
            if abs(seats[name]["gapCm"]) > 1e-4 or not seats[name]["insideTheTray"]:
                fails.append("seat: " + name)
            tall = book["heightCm"] + book.get("markerAboveBoardsCm", book.get("slipAboveBoardsCm", 0.0))
            removal[name] = dict(least_tilt(book["depthCm"] + 0.45 if "openAtForeEdgeCm" in book else book["depthCm"], tall, book["spineFrontY"]), profileCm=[book["depthCm"], round(tall, 2)])
            if not removal[name]["reachable"]:
                fails.append("no way out: " + name)
        if "book stop" in name:
            clear[name] = dict(toSleeveCm=round(g.gap(m, sleeve), 3), toKeeperTubeCm=round(g.gap(m, neighbours["H18 | Book cradle | keeper"]), 3),
                               toNearestBookCm=round(min(g.gap(m, new[b]) for b in new if b.endswith(", case")), 3),
                               lowestZ=round(float(m["lo"][2]), 3), aboveTrayCm=round(float(m["lo"][2] - NICHE["trayTopZ"]), 3))
    old_spine = old["H14 | Sleep | rounded spine"]
    old_block = old["H14 | Sleep | paper block"]
    removal["old book (H14 | Sleep | rounded spine and its block), for comparison"] = dict(
        least_tilt(float(old_spine["hi"][1] - old_block["lo"][1]), float(old_spine["hi"][2] - old_spine["lo"][2]), float(old_spine["hi"][1])),
        profileCm=[round(float(old_spine["hi"][1] - old_block["lo"][1]), 2), round(float(old_spine["hi"][2] - old_spine["lo"][2]), 2)])

    cases = [n for n in new if n.endswith(", case")]
    row_gaps = {f"{a} / {b}": round(g.gap(new[a], new[b]), 3) for a, b in zip(cases, cases[1:])}
    result = dict(ticket=TICKET, library=library.name, librarySHA256=changes["librarySHA256"], baseline=changes["baseline"], integrity=integrity,
                  method="every unordered pair once; crossing = a triangle passing through another, touching/coplanar = contact (source/geom.py); gaps are vertex-to-surface, both ways (upper bound)",
                  testedAgainst=dict(neighbours=sorted(neighbours), box=base["box"], notMeshesInTheBaseline="tray, recess, upholstered back, optic pod: taken as the planes in 'niche'", niche=NICHE, keeperSleeve=BAR),
                  before=dict(total=total(before), pairs={k: v for k, v in before.items() if v["crossing"]},
                              floatAboveTrayCm=round(float(min(m["lo"][2] for m in old.values()) - NICHE["trayTopZ"]), 3)),
                  after=dict(total=total(after), fixedJoints=fixed, unexpected=unexpected,
                             contacts={k: dict(coplanar=int(v["coplanar"]), touching=int(v["touching"])) for k, v in after.items() if not v["crossing"]}),
                  seats=seats, rowGapsCm=row_gaps, stops=clear,
                  removal=dict(model="rigid rectangle (depth x height, with marker or slip) in the Y-Z plane; shift and tilt about the spine's foot on a 0.25 cm / 2 degree grid; "
                                     "obstacles: tray, recess back, recess roof behind the aperture lip, keeper sleeve + 0.1 cm; the neighbours either side are ignored; "
                                     "goal: the whole rectangle in front of the sleeve. This is a clearance search, not an interaction or an animation.",
                               hand="the niche opens toward +Y (the aisle); the hand comes from +Y above the bar and takes the head of the spine", books=removal),
                  fails=fails)
    (package / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf8")
    print("before", result["before"]["total"], "float", result["before"]["floatAboveTrayCm"])
    for k, v in result["before"]["pairs"].items():
        print("  old crossing", k, v["crossing"], round(float(v["cutLengthCm"]), 2))
    print("after", result["after"]["total"])
    for k, v in fixed.items():
        print("  fixed", k, v["crossing"])
    for k, v in unexpected.items():
        print("  UNEXPECTED", k, v["crossing"], v["where"])
    print("contacts", result["after"]["contacts"])
    for k, v in integrity.items():
        print("solid", k, {x: v[x] for x in ("shells", "everyShellClosed", "everyShellOrientedOutward", "selfCrossingTriangles", "shellContacts", "uvVRunsUpTheBook", "smallestShellVolumeCm3")})
    for k, v in seats.items():
        print("seat", k, v)
    print("row", row_gaps, "stops", clear)
    for k, v in removal.items():
        print("out", k, v)
    print("READING CHECK", "PASSED" if not fails else "FAILED " + " | ".join(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
