"""Measures K01-HAB-H22-frame.blend against the baseline neighbours and the H22 cushion through its load walk.

blender K01-HAB-H22-frame.blend --python frame_check.py -- <package dir>

Reads the seat-load package beside this one for the baseline arrays (context/) and the cushion and strip (loads/).
Every unordered pair is counted once. "crossing" is one triangle passing through another; "touching" and "coplanar"
are contact (seat_geom.py). Writes check.json; exits 1 when a new part crosses anything not listed in ALLOWED.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
import seat_geom as g

TICKET = "ZG-K01-HAB-H22-SEAT-FRAME-R2"
OLD = ["H23 | Table retained | mat_0233", "H23 | Table retained | mat_0002", "H14 | Dining | seat rim"]
SEAT_OLD = ["H23 | Table retained | mat_0023", "H14 | Dining | upholstery welt"]
LO, HI = np.array([196.0, 146.0, 38.0]), np.array([260.0, 246.0, 80.0])      # the stool's pan, links and their table end
STEPS = [round(k / 20, 2) for k in range(21)]
# Pairs that cross in the baseline between things this order leaves as they are, and still do.
ALLOWED = [("link bar", "part_00181 | HabitatMesh_0199", "read-only table pedestal: the links' table ends run into it, as in the baseline"),
           ("link bar", "H22 | Table retained | mat_0233", "table-end hanger plates stand 0.16 to 0.23 cm into the bars' faces, as in the baseline (table side, not rebuilt)"),
           ("link bar", "H22 | Table retained | mat_0002", "table-end pivot bosses run through the bars, as in the baseline (table side, not rebuilt)"),
           ("seat pan", "H22 | Table retained | mat_0233", "fixed joint: the two leg sockets are set 0.4 cm into the pan underside, as in the baseline; hidden inside the plate"),
           ("seat pan", "H14 | Dining | fold hinge", "fixed joint: the hinge leaves are set up to 1.03 cm into the pan underside, as in the baseline; hidden inside the plate")]
LINKS = ["H14 | Dining | locking link", "H14 | Dining | locking link.001"]          # moving joints: must not meet the pan at all

def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def near(a, b, margin=0.05):
    return not ((a["hi"] < b["lo"] - margin).any() or (a["lo"] > b["hi"] + margin).any())


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    seat = package.parent / "candidate-h22-seat-load"
    changes = json.loads((package / "changes-h22-frame.json").read_text(encoding="utf8"))
    library = package / changes["library"]
    fails = []
    if digest(library) != changes["librarySHA256"]:
        fails.append("library hash differs from the change list")
    seat_receipt = json.loads((seat / "receipt.json").read_text(encoding="utf8"))
    if digest(seat / "receipt.json") != changes["dependsOn"]["receiptSHA256"] or seat_receipt["baseline"] != changes["baseline"]:
        fails.append("seat-load receipt or baseline differs")

    new, integrity = {}, {}
    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        mesh = obj.data
        mesh.calc_loop_triangles()
        verts = np.array([tuple(v.co) for v in mesh.vertices]) * [1, -1, 1]
        tris = np.array([tuple(t.vertices) for t in mesh.loop_triangles])
        new[obj.name] = g.mesh(verts, tris)
        shut = g.closed(new[obj.name])
        integrity[obj.name] = dict(vertices=len(verts), triangles=len(tris), closed=bool(shut[0]), openEdges=shut[1], shapeKeys=0 if not mesh.shape_keys else len(mesh.shape_keys.key_blocks),
                                   materials=[m.name for m in mesh.materials], uvLayers=[l.name for l in mesh.uv_layers])
        if mesh.shape_keys or (not shut[0] and "Table retained" not in obj.name):
            fails.append("integrity: " + obj.name)
    if sorted(new) != sorted(changes["append"]):
        fails.append("library objects differ from the append list")
    parts = {k: v for k, v in new.items() if "Table retained" not in k}

    base = json.loads((seat / "context/baseline.json").read_text(encoding="utf8"))
    arrays = np.load(seat / "context/baseline.npz")
    neighbours, old = {}, {}
    for row in base["objects"]:
        name = row["object"]
        if name.startswith("keep-out") or name in SEAT_OLD:
            continue
        if (np.array(row["boundsMax"]) < LO).any() or (np.array(row["boundsMin"]) > HI).any():
            continue
        if not (row["inChanges"] or name.startswith("part_00181")):
            continue
        m = g.mesh(arrays[row["key"] + "_v"].astype(float), arrays[row["key"] + "_t"])
        if name in OLD:
            old.update(g.parts(name, m, lambda lo, hi, n: f"X {lo[0]:.2f}-{hi[0]:.2f} Y {lo[1]:.1f}-{hi[1]:.1f} Z {lo[2]:.1f}-{hi[2]:.1f}"))
        else:
            neighbours[name] = m
    cut_boxes = [(np.array(c["boundsMin"]), np.array(c["boundsMax"])) for r in changes["changes"] for c in r.get("cut", {}).values()]
    removed = {k: v for k, v in old.items() if k.startswith(OLD[2]) or any(np.abs(v["lo"] - lo).max() < .02 and np.abs(v["hi"] - hi).max() < .02 for lo, hi in cut_boxes)}
    if len(removed) != len(cut_boxes) + 1:
        fails.append(f"removed shells {len(removed)} against {len(cut_boxes) + 1}")

    cushion_tris = {}
    with bpy.data.libraries.load(str(seat / seat_receipt["library"]), link=False) as (src, dst):
        dst.objects = list(src.objects)
    for obj in dst.objects:
        obj.data.calc_loop_triangles()
        cushion_tris[obj.name] = np.array([tuple(t.vertices) for t in obj.data.loop_triangles])
    loads = {name: np.load(seat / path) for name, path in seat_receipt["load"]["files"].items()}

    def soft(t):
        return {name: g.mesh(a["position"] + (a["loaded"] - a["position"]) * t, cushion_tris[name]) for name, a in loads.items()}
    rest = soft(0.0)

    def survey(group, others, same_group=True):
        """Pairs of group x (group + others), each once; only those whose triangles meet."""
        out, names = {}, list(group)
        for i, a in enumerate(names):
            for b in (names[i + 1:] if same_group else []) + list(others):
                mb = group[b] if b in group else others[b]
                if near(group[a], mb):
                    hit = g.classify(group[a], mb)
                    if hit["pairs"] and (hit["crossing"] or hit["coplanar"] or hit["touching"]):
                        out[f"{a} / {b}"] = hit
        return out

    stay = {k + " (kept)": v for k, v in old.items() if k not in removed}
    before = survey(removed, {**stay, **neighbours, **rest})
    kept = {k: v for k, v in new.items() if "Table retained" in k}
    after = survey(parts, {**kept, **neighbours, **rest})
    total = lambda table: dict(pairsOfObjects=sum(1 for v in table.values() if v["crossing"]), crossingTriangles=sum(v["crossing"] for v in table.values()),
                               cutLengthCm=round(sum(v["cutLengthCm"] for v in table.values()), 2))
    still, unexpected = {}, {}
    for pair, hit in after.items():
        if not hit["crossing"]:
            continue
        other = pair.split(" / ")[1]
        first = pair.split(" / ")[0]
        why = next((reason for kind, prefix, reason in ALLOWED if kind in first and other.startswith(prefix)), None)
        (still if why else unexpected)[pair] = dict(hit, reason=why) if why else hit
    if unexpected:
        fails.append("new parts cross: " + "; ".join(unexpected))

    walk, worst = [], {}
    for phase, steps in (("loading", STEPS), ("rebound", STEPS[::-1])):
        for t in steps:
            crossing = 0
            for name, m in soft(t).items():
                for part, pm in parts.items():
                    if near(pm, m):
                        hit = g.classify(pm, m)
                        crossing += hit["crossing"]
                        if hit["crossing"]:
                            worst[f"{part} / {name}"] = max(worst.get(f"{part} / {name}", 0), hit["crossing"])
            walk.append([phase, t, crossing])
    if any(row[2] for row in walk):
        fails.append("frame crosses the cushion or strip during the load walk")
    back = soft(0.0)
    returned = max(float(np.abs(back[n]["v"] - rest[n]["v"]).max()) for n in rest)

    pan = parts["H22 | Folding seat | seat pan"]
    top = pan["v"][np.abs(pan["v"][:, 2] - 47.0) < 1e-6]
    support = {}
    for name, m in rest.items():
        under = m["v"][np.abs(m["v"][:, 2] - 47.0) < 0.002]
        hits = np.array([pan["tree"].ray_cast(tuple(p + [0, 0, .5]), (0, 0, -1), 1.0)[0] is not None for p in under])
        off = under[~hits]
        support[name] = dict(undersideVertices=len(under), overThePan=int(hits.sum()), overTheCornerReliefs=len(off),
                             where=[np.round(off.min(0), 2).tolist(), np.round(off.max(0), 2).tolist()] if len(off) else None)
    # The pan as a solid, and the two moving link eyes against it.
    tri = pan["v"][pan["t"]][:, ::-1]                                           # the library stores y = -ship Y: winding back to outward
    volume = float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6)
    weld = {}
    ids = np.array([weld.setdefault(tuple(np.round(p, 4)), len(weld)) for p in pan["v"]])[pan["t"]][:, ::-1]
    directed = [(int(f[k]), int(f[(k + 1) % 3])) for f in ids for k in range(3)]
    oriented = len(set(directed)) == len(directed) and all((b, a) in set(directed) for a, b in directed)
    itself = g.classify(pan, pan, same=True)
    changes_pan = next(r for r in changes["changes"] if r["object"].endswith("| seat pan"))
    spec = changes_pan["reliefSlots"]
    pin, radius = np.array(spec["pin"]["yz"]), float(spec["section"].split()[3])
    under = pan["v"][pan["v"][:, 2] < 46.2]
    thick = []
    for p in under:                                                             # plate above every underside and slot vertex
        hit = pan["tree"].ray_cast(tuple(p + [0, 0, 0.01]), (0, 0, 1), 5.0)
        thick.append(hit[3] + 0.01 if hit[0] is not None else 0.0)
    solid = dict(closed=bool(g.closed(pan)[0]), signedVolumeCm3=round(volume, 3), consistentlyOriented=bool(oriented), flippedFaces=0 if oriented and volume > 0 else "unknown",
                 selfCrossingTriangles=int(itself["crossing"]), thinnestPlateOverUndersideCm=round(float(min(thick)), 4),
                 thinnestAt=np.round(under[int(np.argmin(thick))], 3).tolist())
    if not solid["closed"] or volume <= 0 or not oriented or itself["crossing"] or min(thick) <= 0:
        fails.append("pan is not a sound solid")
    eyes = {}
    for name in LINKS:
        link = neighbours[name]
        hit = g.classify(link, pan)
        deep = g.depth(link, pan)
        end = link["v"][np.linalg.norm(link["v"][:, 1:] - pin, axis=1) < 2.5]
        sweep = float(np.linalg.norm(end[:, 1:] - pin, axis=1).max())
        slot = next(s for s in spec["slots"] if s["x"][0] - 0.2 < end[:, 0].min() and end[:, 0].max() < s["x"][1] + 0.2)
        eyes[name] = dict(crossingTriangles=int(hit["crossing"]), touching=int(hit["touching"]), coplanar=int(hit["coplanar"]), verticesInsideThePan=int(deep["verticesInside"]),
                          gapAtRestCm=round(g.gap(link, pan), 3), endTopZ=round(float(end[:, 2].max()), 3), slotRoofZ=slot["roofZ"],
                          endFarthestFromPinCm=round(sweep, 3), slotRadiusCm=radius, radialAllowanceCm=round(radius - sweep, 3),
                          sideAllowanceCm=[round(float(end[:, 0].min() - slot["x"][0]), 3), round(float(slot["x"][1] - end[:, 0].max()), 3)],
                          plateLeftAboveRoofCm=slot["plateLeftAboveRoofCm"])
        if hit["crossing"] or hit["touching"] or hit["coplanar"] or radius - sweep <= 0:
            fails.append("locking link meets the pan: " + name)

    clear = {}
    for a, b in (("link bar, long, aft", "seat pan"), ("link bar, short, aft", "seat pan"), ("link bar, long, aft", "link bracket, aft"),
                 ("link bar, short, aft", "link bracket, aft"), ("link bar, long, aft", "seat rim, aisle side"), ("link bar, short, aft", "seat rim, table side"),
                 ("pivot hardware, aft", "seat pan"), ("pivot hardware, aft", "seat rim, table side"), ("link bracket, aft", "seat pan"),
                 ("link bar, long, forward", "seat pan"), ("link bar, short, forward", "seat pan"), ("link bar, long, forward", "link bracket, forward"),
                 ("link bar, short, forward", "link bracket, forward"), ("pivot hardware, forward", "seat rim, table side"), ("link bracket, forward", "seat pan")):
        clear[f"{a} / {b}"] = round(g.gap(parts["H22 | Folding seat | " + a], parts["H22 | Folding seat | " + b]), 3)
    for bar in ("link bar, long, aft", "link bar, short, aft", "link bar, long, forward", "link bar, short, forward"):
        for name, m in rest.items():
            clear[f"{bar} / {name} (rest)"] = round(g.gap(parts["H22 | Folding seat | " + bar], m), 3)
        for name, m in soft(1.0).items():
            clear[f"{bar} / {name} (full load)"] = round(g.gap(parts["H22 | Folding seat | " + bar], m), 3)

    result = dict(ticket=TICKET, library=library.name, librarySHA256=changes["librarySHA256"], integrity=integrity,
                  method="every unordered pair once; crossing = a triangle passing through another, touching/coplanar = contact (source/seat_geom.py); gaps are vertex-to-surface, both ways (upper bound)",
                  testedAgainst=dict(neighbours=len(neighbours), box=dict(lo=LO.tolist(), hi=HI.tolist()), cushionAndStrip="seat-load library at rest; load walk below",
                                     leftOut="keep-out boxes; objects outside the box"),
                  removedShells=sorted(removed), before=dict(total=total(before), pairs={k: v for k, v in before.items() if v["crossing"]}),
                  after=dict(total=total(after), stillCrossing=still, unexpected=unexpected,
                             contacts={k: dict(coplanar=v["coplanar"], touching=v["touching"]) for k, v in after.items() if not v["crossing"]}),
                  loadWalk=dict(steps=len(walk), blend=seat_receipt["load"]["blend"], crossingByStep=walk, worstPairs=worst, cushionBackAtRestCm=returned),
                  cushionSupport=support, clearancesCm=clear, panSolid=solid, lockingLinkEyes=eyes,
                  foldMotion=dict(verified=False, reason="no fold axis, angle or track for this stool exists in the repository (changes.json rows carry movesWith = null); "
                                                          "pivot axes and bar lengths are unchanged, the swing itself was not run"),
                  fails=fails)
    (package / "check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("before", result["before"]["total"])
    print("after", result["after"]["total"])
    for k, v in still.items():
        print("still", k, v["crossing"], v["cutLengthCm"], v["where"])
    for k, v in unexpected.items():
        print("UNEXPECTED", k, v["crossing"], v["cutLengthCm"], v["where"])
    print("walk max", max(r[2] for r in walk), worst, "support", support)
    print("clear", clear)
    print("pan", solid)
    for k, v in eyes.items():
        print("eye", k, v)
    print("FRAME CHECK", "PASSED" if not fails else "FAILED " + " | ".join(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
