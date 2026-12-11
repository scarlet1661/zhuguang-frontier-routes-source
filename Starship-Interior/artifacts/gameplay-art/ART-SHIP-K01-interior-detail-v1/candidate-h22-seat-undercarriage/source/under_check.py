"""Measures K01-HAB-H22-undercarriage.blend against the baseline neighbours, and against the H22 cushion through its load walk.

blender K01-HAB-H22-undercarriage.blend --python under_check.py -- <package dir> [pedestal library]

Reads context/baseline.npz (written by under_build.py from the read-only baseline) and, beside this package, the
seat-load package's loads/ for the cushion and strip. Every unordered pair is counted once. "crossing" is one triangle
passing through another; "touching" and "coplanar" are contact (seat_geom.py). Each pair that still crosses must be
listed in ALLOWED with its class: "fixed" (a rigid joint, one part set into another, hidden) or "real" (two things that
should not share space). Writes check.json (or check-with-pedestal.json when the optional pedestal library is given, in
which case part_00181 is taken from that library); exits 1 on an unlisted crossing.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
import numpy as np
import seat_geom as g

TICKET = "ZG-K01-HAB-H22-SEAT-UNDERCARRIAGE"
PEDESTAL, TABLE_UNDER, DECK = "part_00181 | HabitatMesh_0199", "H23 | Table retained | mat_0020", "part_00740"
STEPS = [round(k / 20, 2) for k in range(21)]
ALLOWED = [
    ("| leg,", "H22 | Undercarriage retained | mat_0233", "fixed", "the leg's top stands in its socket block under the pan, as the old tube did"),
    ("| leg,", "H14 | Dining | pivot shoulder", "fixed", "the fold barrel is set across the leg's top, as in the baseline"),
    ("| leg,", "H14 | Dining | pivot retainer", "fixed", "the fold barrel's retainer on the leg's top, as in the baseline"),
    ("| leg,", "H14 | Dining | pivot hex", "fixed", "the fold barrel's hex on the leg's top, as in the baseline"),
    ("| leg,", "H14 | Dining | fold hinge", "fixed", "the hinge leaf wraps the leg's top, as in the baseline"),
    ("| leg,", "H14 | Dining | swage", "fixed", "swage rings are solid discs on the tube, as in the baseline"),
    ("| foot,", "H14 | Dining | swage", "fixed", "swage ring above the boot's collar, as in the baseline"),
    ("lower rail ends", "H14 | Dining | foot stop", "fixed", "the rail runs into the stop disc"),
    ("lower rail ends", "H14 | Dining | rubber sleeve", "fixed", "the rail runs into the sleeve"),
    ("| link bar,", PEDESTAL, "real", "read-only table pedestal: the bars' table ends run into its shoulder, as in the baseline"),
    ("| table hanger,", PEDESTAL, "real", "read-only table pedestal: the lug shoulders reach into its top, as the old hanger plate did"),
    ("| table pivot pins,", PEDESTAL, "real", "read-only table pedestal: the pivot axes lie inside its shoulder, as the old bosses did"),
]


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def near(a, b, margin=0.05):
    return not ((a["hi"] < b["lo"] - margin).any() or (a["lo"] > b["hi"] + margin).any())


def load_meshes(objects):
    out = {}
    for obj in objects:
        obj.data.calc_loop_triangles()
        out[obj.name] = g.mesh(np.array([tuple(v.co) for v in obj.data.vertices]) * [1, -1, 1], np.array([tuple(t.vertices) for t in obj.data.loop_triangles]))
    return out


def main():
    rest_args = sys.argv[sys.argv.index("--") + 1:]
    package = Path(rest_args[0]).resolve()
    pedestal_library = Path(rest_args[1]).resolve() if len(rest_args) > 1 else None
    seat = package.parent / "candidate-h22-seat-load"
    changes = json.loads((package / "changes-h22-undercarriage.json").read_text(encoding="utf8"))
    library = package / changes["library"]
    fails = []
    if digest(library) != changes["librarySHA256"]:
        fails.append("library hash differs from the change list")

    new, integrity = {}, {}
    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        mesh = obj.data
        new.update(load_meshes([obj]))
        m = new[obj.name]
        shut = g.closed(m)
        itself = g.classify(m, m, same=True)["crossing"] if "retained" not in obj.name else None
        integrity[obj.name] = dict(vertices=len(m["v"]), triangles=len(m["t"]), closed=bool(shut[0]), openEdges=shut[1], selfCrossingTriangles=itself,
                                   shapeKeys=0 if not mesh.shape_keys else len(mesh.shape_keys.key_blocks), materials=[x.name for x in mesh.materials], uvLayers=[l.name for l in mesh.uv_layers])
        if mesh.shape_keys or ("retained" not in obj.name and (not shut[0] or itself)):
            fails.append("integrity: " + obj.name)
    if sorted(new) != sorted(changes["append"]):
        fails.append("library objects differ from the append list")
    parts = {k: v for k, v in new.items() if "retained" not in k}
    kept = {k: v for k, v in new.items() if "retained" in k}

    base = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    if base["sourceSHA256"] != changes["baseline"]["modelSHA256"]:
        fails.append("context was taken from another baseline")
    arrays = np.load(package / "context/baseline.npz")
    seat_receipt = json.loads((seat / "receipt.json").read_text(encoding="utf8"))
    loads = {name: np.load(seat / path) for name, path in seat_receipt["load"]["files"].items()}
    gone = {d["object"]: d for d in changes["delete"]}
    cut_boxes = [(np.array(c["boundsMin"]), np.array(c["boundsMax"])) for r in changes["changes"] for c in r.get("cut", {}).values()]
    neighbours, removed, stay = {}, {}, {}
    for row in base["objects"]:
        name = row["object"]
        if name in loads or row.get("retired"):
            continue
        m = g.mesh(arrays[row["key"] + "_v"].astype(float), arrays[row["key"] + "_t"])
        if name in gone and gone[name].get("replacedBy") and not any(r.get("replaces") == name and "cut" in r for r in changes["changes"]):
            removed[name] = m
        elif name in gone:
            for label, piece in g.parts(name, m, lambda lo, hi, n: f"X {lo[0]:.2f}-{hi[0]:.2f} Y {lo[1]:.1f}-{hi[1]:.1f} Z {lo[2]:.1f}-{hi[2]:.1f}").items():
                hit = any(np.abs(piece["lo"] - lo).max() < .02 and np.abs(piece["hi"] - hi).max() < .02 for lo, hi in cut_boxes)
                (removed if hit else stay)[label if hit else label + " (kept)"] = piece
        else:
            neighbours[name] = m
    if sum(1 for k in removed if "[" in k) != len(cut_boxes):
        fails.append(f"cut shells found {sum(1 for k in removed if '[' in k)} against {len(cut_boxes)}")
    pedestal_note = "baseline part_00181 (read only)"
    if pedestal_library:
        with bpy.data.libraries.load(str(pedestal_library), link=False) as (src, dst):
            dst.objects = list(src.objects)
        relieved = load_meshes(dst.objects)
        assert len(relieved) == 1
        neighbours[PEDESTAL] = next(iter(relieved.values()))
        pedestal_note = f"optional relieved pedestal {pedestal_library.name} sha256 {digest(pedestal_library)}"

    cushion_tris = {}
    with bpy.data.libraries.load(str(seat / seat_receipt["library"]), link=False) as (src, dst):
        dst.objects = list(src.objects)
    for obj in dst.objects:
        obj.data.calc_loop_triangles()
        cushion_tris[obj.name] = np.array([tuple(t.vertices) for t in obj.data.loop_triangles])

    def soft(t):
        return {name: g.mesh(a["position"] + (a["loaded"] - a["position"]) * t, cushion_tris[name]) for name, a in loads.items()}
    rest = soft(0.0)

    def survey(group, others):
        out, names = {}, list(group)
        for i, a in enumerate(names):
            for b in names[i + 1:] + list(others):
                mb = group[b] if b in group else others[b]
                if near(group[a], mb):
                    hit = g.classify(group[a], mb)
                    if hit["pairs"] and (hit["crossing"] or hit["coplanar"] or hit["touching"]):
                        out[f"{a} / {b}"] = hit
        return out

    baseline_pedestal = g.mesh(arrays[next(r["key"] for r in base["objects"] if r["object"] == PEDESTAL) + "_v"].astype(float),
                               arrays[next(r["key"] for r in base["objects"] if r["object"] == PEDESTAL) + "_t"])
    before = survey(removed, {**stay, **{**neighbours, PEDESTAL: baseline_pedestal}, **rest})
    after = survey(parts, {**kept, **neighbours, **rest})
    total = lambda table, cls=None: dict(pairsOfObjects=sum(1 for v in table.values() if v["crossing"] and (cls is None or v.get("class") == cls)),
                                         crossingTriangles=sum(v["crossing"] for v in table.values() if cls is None or v.get("class") == cls),
                                         cutLengthCm=round(sum(v["cutLengthCm"] for v in table.values() if cls is None or v.get("class") == cls), 2))
    still, unexpected = {}, {}
    for pair, hit in after.items():
        if not hit["crossing"]:
            continue
        first, other = pair.split(" / ")
        rule = next(((cls, why) for kind, prefix, cls, why in ALLOWED if kind in first and other.startswith(prefix)), None)
        if rule:
            inside = g.depth(parts[first], neighbours[other]) if other == PEDESTAL else None
            still[pair] = dict(hit, **{"class": rule[0]}, reason=rule[1], **({"verticesInside": inside["verticesInside"], "deepestCm": inside["deepestCm"]} if inside else {}))
        else:
            unexpected[pair] = hit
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
        fails.append("a new part crosses the cushion or strip during the load walk")
    loaded = soft(1.0)

    P = lambda label: parts["H22 | Seat undercarriage | " + label]
    asm = changes["assembly"]
    holes = {}
    for side, flip in (("aft", False), ("forward", True)):
        pins = P(f"table pivot pins, {side}")
        for kind in ("long", "short"):
            axis = np.array(asm["tablePivots"][kind])
            for label in (f"link bar, {kind}, {side}", f"table hanger, {side}"):
                m = P(label)
                r = np.linalg.norm(m["v"][:, 1:] - axis, axis=1)
                rim = r[r < 0.6]
                pr = np.linalg.norm(pins["v"][:, 1:] - axis, axis=1)
                span = (pins["v"][:, 0] > m["lo"][0] - 1e-6) & (pins["v"][:, 0] < m["hi"][0] + 1e-6) & (pr < 0.45)
                hit = g.classify(pins, m)
                inside = g.depth(pins, m)
                holes[f"{label} / {kind} pin"] = dict(holeVertices=int(len(rim)), holeRadiusCm=round(float(rim.max()), 4), holeFlatsRadiusCm=round(float(rim.min() * np.cos(np.pi / 20)), 4),
                                                      shankRadiusCm=round(float(pr[span].max()), 4), radialClearanceCm=round(float(rim.min() * np.cos(np.pi / 20) - pr[span].max()), 4),
                                                      crossingTriangles=int(hit["crossing"]), faceContacts=int(hit["coplanar"]), pinVerticesInsideThePart=int(inside["verticesInside"]))
                if not len(rim) or hit["crossing"] or inside["verticesInside"]:
                    fails.append("pin through a solid face: " + label)
        legm, hw = P(f"leg, {side}"), P(f"leg hardware, {side}")
        axis = np.array(asm["lockingLinkPinYZ"])
        r = np.linalg.norm(legm["v"][:, 1:] - axis, axis=1)
        pr = np.linalg.norm(hw["v"][:, 1:] - axis, axis=1)
        hit = g.classify(hw, legm)
        holes[f"leg, {side} / locking link pin"] = dict(holeVertices=int((r < 0.6).sum()), holeRadiusCm=round(float(r[r < 0.6].max()), 4), shankRadiusCm=round(float(pr[pr < 0.45].max()), 4),
                                                        radialClearanceCm=round(float(r[r < 0.6].min() * np.cos(np.pi / 20) - pr[pr < 0.45].max()), 4),
                                                        crossingTriangles=int(hit["crossing"]), faceContacts=int(hit["coplanar"]))

    def ray(m, p, d, far=3.0):
        hit = m["tree"].ray_cast(Vector(p), Vector(d), far)
        return None if hit[0] is None else float(hit[3])
    table, deck = neighbours[TABLE_UNDER], next(v for k, v in neighbours.items() if k.startswith(DECK))
    contact = {}
    for side in ("aft", "forward"):
        h = P(f"table hanger, {side}")
        top = h["v"][np.abs(h["v"][:, 2] - h["hi"][2]) < 1e-6]
        up = [ray(table, p - [0, 0, 0.5], (0, 0, 1)) for p in top]
        contact[f"table hanger, {side}"] = dict(flangeTopZ=round(float(h["hi"][2]), 4), flangeTopVertices=len(top), underTheTablePlane=int(sum(u is not None for u in up)),
                                                gapToTableUndersideCm=round(float(max(abs(u - 0.5) for u in up if u is not None)), 4) if any(u is not None for u in up) else None,
                                                flangeFootprint=[np.round(top.min(0)[:2], 2).tolist(), np.round(top.max(0)[:2], 2).tolist()])
        if sum(u is not None for u in up) != len(top):
            fails.append("hanger flange is not wholly under the table plane: " + side)
        f = P(f"foot, {side}")
        sole = f["v"][np.abs(f["v"][:, 2] - f["lo"][2]) < 1e-6]
        down = [ray(deck, p + [0, 0, 0.5], (0, 0, -1)) for p in sole]
        legm = P(f"leg, {side}")
        contact[f"foot, {side}"] = dict(soleZ=round(float(f["lo"][2]), 4), soleVertices=len(sole), overTheDeck=int(sum(d is not None for d in down)),
                                        gapToDeckCm=round(float(max(abs(d - 0.5) for d in down if d is not None)), 4) if any(d is not None for d in down) else None,
                                        legEndZ=round(float(legm["lo"][2]), 4), legToBootCm=round(g.gap(legm, f), 4), legCrossesBoot=int(g.classify(legm, f)["crossing"]))
    old_feet = [v for k, v in removed.items() if "elastomer foot" in k or "Z 1.6-4.3" in k]
    contact["touchdownHeight"] = dict(oldLowestZ=round(float(min(m["lo"][2] for m in old_feet)), 4), newLowestZ=round(float(min(P(f"foot, {s}")["lo"][2] for s in ("aft", "forward"))), 4))

    links = {}
    for name, side in (("H14 | Dining | locking link", "aft"), ("H14 | Dining | locking link.001", "forward")):
        link, legm, hw = neighbours[name], P(f"leg, {side}"), P(f"leg hardware, {side}")
        if abs(link["v"][:, 0].mean() - legm["v"][:, 0].mean()) > 5:
            side = "forward" if side == "aft" else "aft"
            legm, hw = P(f"leg, {side}"), P(f"leg hardware, {side}")
        pin = np.array(asm["lockingLinkPinYZ"])
        slot = asm["slotX"] if side == "aft" else [456 - asm["slotX"][1], 456 - asm["slotX"][0]]
        hit, hit_hw = g.classify(link, legm), g.classify(link, hw)
        end = link["v"][np.linalg.norm(link["v"][:, 1:] - pin, axis=1) < 1.2]
        back = end[(end[:, 1:] - pin) @ np.array([0.74, 0.673]) < 0]
        links[name] = dict(leg=side, crossingTheLeg=int(hit["crossing"]), touchingOrCoplanarWithLeg=int(hit["coplanar"]), verticesInsideTheLeg=int(g.depth(link, legm)["verticesInside"]),
                           gapToLegCm=round(g.gap(link, legm), 4), sideAllowanceCm=[round(float(link["v"][:, 0].min() - slot[0]), 3), round(float(slot[1] - link["v"][:, 0].max()), 3)],
                           eyeSweepRadiusCm=round(float(np.linalg.norm(back[:, 1:] - pin, axis=1).max()), 3) if len(back) else None,
                           knuckleWallAtCm=round(float(pin[0] - (asm["knuckle"]["y"][0] + asm["knuckle"]["wall"])), 3), knuckleBridgeAtCm=round(float(pin[1] - (asm["knuckle"]["z"][0] + asm["knuckle"]["bridge"])), 3),
                           pinStubs=dict(crossing=int(hit_hw["crossing"]), faceContacts=int(hit_hw["coplanar"]), gapCm=round(g.gap(link, hw), 4)))
        if hit["crossing"] or links[name]["verticesInsideTheLeg"]:
            fails.append("locking link meets the leg: " + name)

    clear = {}
    for side in ("aft", "forward"):
        for a, b in ((f"link bar, long, {side}", f"table hanger, {side}"), (f"link bar, short, {side}", f"table hanger, {side}"), (f"link bar, long, {side}", f"link bar, short, {side}"),
                     (f"link bar, long, {side}", f"table pivot pins, {side}"), (f"link bar, short, {side}", f"table pivot pins, {side}"),
                     (f"leg hardware, {side}", f"leg, {side}"), (f"foot, {side}", f"leg hardware, {side}")):
            clear[f"{a} / {b}"] = round(g.gap(P(a), P(b)), 3)
        for label in (f"link bar, long, {side}", f"link bar, short, {side}", f"table hanger, {side}", f"table pivot pins, {side}"):
            clear[f"{label} / pedestal"] = round(g.gap(P(label), neighbours[PEDESTAL]), 3)
        for label in (f"link bar, long, {side}", f"link bar, short, {side}", f"leg, {side}"):
            for name in rest:
                clear[f"{label} / {name} (rest)"] = round(g.gap(P(label), rest[name]), 3)
                clear[f"{label} / {name} (full load)"] = round(g.gap(P(label), loaded[name]), 3)
    old_all = np.concatenate([m["v"] for m in removed.values()])
    new_all = np.concatenate([m["v"] for m in parts.values()])
    legs_old = np.concatenate([m["v"] for k, m in removed.items() if m["hi"][1] < 170])
    legs_new = np.concatenate([m["v"] for k, m in parts.items() if m["hi"][1] < 170])
    envelope = dict(removed=[np.round(old_all.min(0), 3).tolist(), np.round(old_all.max(0), 3).tolist()], new=[np.round(new_all.min(0), 3).tolist(), np.round(new_all.max(0), 3).tolist()],
                    legsRemoved=[np.round(legs_old.min(0), 3).tolist(), np.round(legs_old.max(0), 3).tolist()], legsNew=[np.round(legs_new.min(0), 3).tolist(), np.round(legs_new.max(0), 3).tolist()],
                    note="X is along the aisle, lower Y is the aisle side of the legs; the new legs, feet and hardware stay inside the box of what they replace")
    if (legs_new.min(0) < legs_old.min(0) - 1e-6).any() or (legs_new.max(0) > legs_old.max(0) + 1e-6).any():
        envelope["note"] = "the new legs, feet or hardware reach outside the box of what they replace"
        fails.append("leg envelope grew")

    result = dict(ticket=TICKET, library=library.name, librarySHA256=changes["librarySHA256"], pedestal=pedestal_note, integrity=integrity,
                  method="every unordered pair once; crossing = a triangle passing through another, touching/coplanar = contact (source/seat_geom.py); gaps are vertex-to-surface, both ways (upper bound)",
                  testedAgainst=dict(neighbours=len(neighbours), box=base["box"], cushionAndStrip="seat-load arrays at rest; load walk below", leftOut=base["leftOut"] + "; retired factory parts (not drawn)"),
                  removed=sorted(removed), before=dict(total=total(before), pairs={k: v for k, v in before.items() if v["crossing"]}),
                  after=dict(total=total(still | unexpected), fixed=total(still, "fixed"), real=total(still, "real"), stillCrossing=still, unexpected=unexpected,
                             contacts={k: dict(coplanar=v["coplanar"], touching=v["touching"]) for k, v in after.items() if not v["crossing"]}),
                  holesAndPins=holes, contact=contact, lockingLinks=links,
                  loadWalk=dict(steps=len(walk), blend=seat_receipt["load"]["blend"], crossingByStep=walk, worstPairs=worst),
                  clearancesCm=clear, envelope=envelope,
                  foldMotion=dict(verified=False, reason="no fold axis, angle or track for this stool exists in the repository; pivot axes and bar outlines are unchanged, the swing itself was not run"),
                  fails=fails)
    name = "check-with-pedestal.json" if pedestal_library else "check.json"
    (package / name).write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("before", result["before"]["total"])
    for k, v in result["before"]["pairs"].items():
        print("  was", k, v["crossing"], v["cutLengthCm"])
    print("after", result["after"]["total"], "fixed", result["after"]["fixed"], "real", result["after"]["real"])
    for k, v in still.items():
        print("  still", v["class"], k, v["crossing"], v["cutLengthCm"], v["where"], v.get("verticesInside"), v.get("deepestCm"))
    for k, v in unexpected.items():
        print("  UNEXPECTED", k, v["crossing"], v["cutLengthCm"], v["where"])
    for k, v in result["after"]["contacts"].items():
        print("  contact", k, v)
    for k, v in holes.items():
        print("hole", k, v)
    for k, v in contact.items():
        print("contact", k, v)
    for k, v in links.items():
        print("link", k, v)
    print("walk max", max(r[2] for r in walk), worst)
    print("clear", clear)
    print("envelope", envelope)
    print("UNDER CHECK", "PASSED" if not fails else "FAILED " + " | ".join(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
