# ART-FUT-MOD-01 r2 (Claude, answers MAIN-175): K-01 engineer work / standby layout re-checked with the CURRENT player capsule as the
# reference body (WayfarerCharacter.cpp:20 InitCapsuleSize(32, 89): radius 32 cm, half height 89 cm; the foot pivot is 92 cm below the
# centre, so the capsule spans deck + 3 .. deck + 181 cm). The engineer's own capsule is NOT frozen - this is a reference, not an
# approval, and no position is made to pass by shrinking the body.
#   W1 / W2   standing at the engineering / C-02 pump terminals: reported as SHARED with the player's terminal standing space (the r1
#             study exempted that zone - r2 lists it), plus nearest yield spots in the service bay that keep the walkway, every terminal
#             front and the mechanisms clear, for "NPC steps aside when the player comes, returns to standby when done"
#   S2        the r1 55 x 55 cm floor box is smaller than the 64 cm player capsule; checked again with the capsule, and the nearest clear
#             capsule spot is searched (candidate only)
# Sources are separated: snapshot visual parts / snapshot colliders (import-manifest MAIN-124) / installed hardware (runtime-cabin-
# bindings) / mechanism parts at rest (doors, pockets, boarding stair, freight lift - NOT their full travel) / interaction spaces.
# Collision the runtime adds after import is NOT in these files and is not covered. B1 / B2 / B3 bunks stay unreleased (not re-run).
# Usage: python mod01_r2.py <Starship-Unreal-Lab dir> <out json> <overlay json>
import sys, os, json, re, math, hashlib
LAB, OUTJ, OVJ = sys.argv[1:4]; SD = os.path.join(LAB, "SourceData")
CHAR = os.path.join(LAB, "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime", "Private", "WayfarerCharacter.cpp")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
jl = lambda f: json.loads(open(os.path.join(SD, f), "rb").read().decode("utf-8-sig"))
src = open(CHAR, encoding="utf-8").read(); m = re.search(r"InitCapsuleSize\((\d+)\s*,\s*(\d+)\)", src); R, HH = float(m.group(1)), float(m.group(2))
Z0, Z1 = 92 - HH, 92 + HH                                                                # capsule above the deck (foot pivot 92 cm below centre)
im = jl("import-manifest.json"); cb = jl("runtime-cabin-bindings.json")
SKIP = re.compile(r"Exterior|Hull_|HullArmor|Drive|Fairing|FormedSkin|FixedSkin|ContinuousPressureLiner|Calibration|CoverCal|P4aCal|GearCover|RCS_|Cowl_|Glazing|Canopy|Label|label")
MECH = re.compile(r"FlightPressureDoor|BoardingPressureDoor|CockpitDoorPockets|ShipBoarding|ShipFreight|CargoLift|LandingMechanisms|Boarding(Jamb|Return|Threshold|Landing)")
LINER = ((-982, -332, -8), (428, 332, 298))
def inside(b0, b1): return all(b1[k] > LINER[0][k] and b0[k] < LINER[1][k] for k in range(3))
OBJ = []
for p in im["parts"]:
    if SKIP.search(p["sourcePath"]) or not inside(p["boundsMin"], p["boundsMax"]): continue
    OBJ.append(("mechanism-at-rest" if MECH.search(p["sourcePath"]) else "snapshot-visual", p["sourcePath"], p["boundsMin"], p["boundsMax"]))
for c in im["colliders"]:
    if c.get("trigger") or SKIP.search(c["sourcePath"]) or not inside(c["boundsMin"], c["boundsMax"]): continue
    OBJ.append(("mechanism-at-rest" if MECH.search(c["sourcePath"]) else "snapshot-collider", c["sourcePath"], c["boundsMin"], c["boundsMax"]))
for it in cb["items"]:
    sp = it.get("sourcePath") or it.get("path", "")
    if re.search(r"InstalledHardware|CargoBerths/Berth[24]", sp) and inside(it["boundsMin"], it["boundsMax"]): OBJ.append(("installed-hardware", sp, it["boundsMin"], it["boundsMax"]))
TERM = {"engineering": (-835, 177), "pump C-02": (-835, -177), "cargo control": (-310, -77), "spares": (-137, 238), "trade / contracts": (-24, -203), "crew journal": (230, -177), "life support": (319, 277)}
PROT = {"main walkway |y|<45": ((-946, -45), (428, 45)), "captain bunk": ((90, -308), (340, -183)), "captain bunk access side": ((90, -183), (340, -123)),
        "airlock vestibule": ((-90, 180), (90, 330)), "cockpit doorway + pockets": ((399, -320), (460, 320)), "cargo bays + racks (port)": ((-650, -291), (-293, -139)),
        "cargo bay P-02 + rack 2": ((-467, 139), (-293, 291)), "检修留空 service clearance": ((-667, 152), (-503, 297)),
        # r2: one zone per opening (+-20 cm about each bulkhead); r1 drew ONE box from x -760 to -180 that blocked the whole cargo centre
        "bulkhead opening x -740": ((-760, -101), (-720, 101)), "bulkhead opening x -200": ((-220, -101), (-180, 101))}
for k, (x, y) in TERM.items():
    s = -1 if y > 0 else 1; y0, y1 = sorted((y + s * 15, y + s * 95)); PROT["terminal standing space: " + k] = ((x - 40, y0), (x + 40, y1))
CART = {"POWER A": (-840, 199), "POWER B": (-891, 199), "FILTER A": (-840, -199), "FILTER B": (-891, -199)}       # service cartridges (labels at z 107 / 165): the repair targets
for k, (x, y) in CART.items():
    s = -1 if y > 0 else 1; y0, y1 = sorted((y + s * 15, y + s * 95)); PROT["cartridge service space: " + k] = ((x - 25, y0), (x + 25, y1))
def d2(c, lo, hi):                                                                        # distance from a point to a rectangle in plan
    dx = max(lo[0] - c[0], 0, c[0] - hi[0]); dy = max(lo[1] - c[1], 0, c[1] - hi[1]); return math.hypot(dx, dy)
STEP = float(re.search(r"MaxStepHeight\s*=\s*(\d+)", src).group(1))                       # floor-like parts no taller than a walkable step
def seg_gap(c, b0, b1):                                                                   # exact distance from the capsule axis segment to the box, minus R
    dz = max(b0[2] - (Z1 - R), 0, (Z0 + R) - b1[2]); return math.hypot(d2(c, b0, b1), dz) - R
def capsule(c, ignore_terms=()):
    obj = [{"kind": k, "path": p, "gapCm": round(seg_gap(c, b0, b1), 1)} for k, p, b0, b1 in OBJ if b1[2] > STEP and seg_gap(c, b0, b1) < -.5]
    prot = [k for k, (lo, hi) in PROT.items() if d2(c, lo, hi) < R - .5 and not any(k.endswith(t) for t in ignore_terms)]
    return obj, prot
rep = {"capsule": {"radiusCm": R, "halfHeightCm": HH, "zAboveDeckCm": [Z0, Z1], "source": "Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCharacter.cpp:20", "sourceSha256": sha(CHAR),
                   "note": "current PLAYER capsule used as the reference body; the engineer NPC capsule is not frozen",
                   "test": "exact capsule (vertical axis segment + radius) against each part / collider box; parts whose top is <= MaxStepHeight (%g cm, same file) are walkable floor / steps, not obstacles" % STEP},
       "sources": {f: {"path": "Starship-Unreal-Lab/SourceData/" + f, "sha256": sha(os.path.join(SD, f)), "layer": l} for f, l in (("import-manifest.json", "static snapshot (MAIN-124 export): visual parts + colliders at import"),
                   ("runtime-cabin-bindings.json", "installed hardware bindings (racks, cassettes, controllers, upper berths)"), ("runtime-bindings.json", "runtime actor / motion bindings (doors, boarding, freight) - motion ids only, no swept volumes"))},
       "notCovered": ["collision the Unreal runtime adds after import (not in these files)", "full travel of doors / boarding stair / freight lift (only their parts at rest are used)", "NPC pathfinding, avoidance timing, animation"],
       "candidates": {}}
for wid, term, c in (("W1", "engineering", (-835.0, 125.0)), ("W2", "pump C-02", (-835.0, -125.0))):
    obj, prot = capsule(c)
    if wid == "W2" and obj:                                                               # r1 centre touches the low ledge in front of the pump bay
        rep.setdefault("w2Adjust", {"r1CentreCm": list(c), "touches": obj}); c = (-835.0, -122.0); obj, prot = capsule(c)
    rep["candidates"][wid] = {"centreCm": c, "use": "work position at the %s terminal" % term, "objectsHit": obj, "protectedZones": prot,
                              "sharesPlayerTerminalSpace": ("terminal standing space: " + term) in prot, "walkwayKeptClear": "main walkway |y|<45" not in prot,
                              "verdict": "SHARED / turn-taking with the player's terminal standing space - not a permanent NPC post"}
s2c = (62.5, -137.5); obj, prot = capsule(s2c)
rep["candidates"]["S2"] = {"r1BoxCm": [[35, -165], [90, -110]], "r1BoxSideCm": 55, "capsuleDiameterCm": 2 * R, "boxSmallerThanCapsule": 55 < 2 * R, "centreCm": s2c, "objectsHit": obj, "protectedZones": prot,
                           "verdict": "the r1 box cannot hold the current 64 cm player capsule" + (" and the capsule at its centre touches: " + ", ".join(prot) if prot else "")}
def search(x0, x1, y0, y1, near, n=3, step=5.0):
    out = []
    x = x0
    while x <= x1:
        y = y0
        while y <= y1:
            o, p = capsule((x, y))
            if not o and not p: out.append(((x, y), math.hypot(x - near[0], y - near[1])))
            y += step
        x += step
    out.sort(key=lambda t: t[1]); keep = []
    for c, dd in out:
        if all(math.hypot(c[0] - k[0][0], c[1] - k[0][1]) > 2 * R for k in keep): keep.append((c, dd))
        if len(keep) >= n: break
    return [{"centreCm": [round(c[0], 1), round(c[1], 1)], "distanceFromCm": round(dd, 1), "clearanceCm": clearance(c)} for c, dd in keep]
def clearance(c):                                                                         # smallest gap from the capsule to any object / zone
    g = [seg_gap(c, b0, b1) for k, p, b0, b1 in OBJ if b1[2] > STEP] + [d2(c, lo, hi) - R for lo, hi in PROT.values()]
    return round(min(g), 1)
rep["candidates"]["S2"]["nearestClearCapsuleSpots"] = search(-140, 400, -300, 300, s2c)
rep["candidates"]["W1"]["yieldSpots"] = search(-946, -745, 45, 330, (-835.0, 125.0))
rep["candidates"]["W2"]["yieldSpots"] = search(-946, -745, -330, -45, (-835.0, -125.0))
rep["serviceBayAnyClearSpot"] = bool(rep["candidates"]["W1"]["yieldSpots"] or rep["candidates"]["W2"]["yieldSpots"])
rep["cargoYieldSpots"] = search(-740, -200, -330, 330, (-740.0, 0.0))                       # outside the service bay, nearest to the x -740 opening
def roomiest(x0, x1, y0, y1, n=3, step=5.0):                                               # clear capsule spots ranked by clearance
    pts = []
    x = x0
    while x <= x1:
        y = y0
        while y <= y1:
            o, p = capsule((x, y))
            if not o and not p: pts.append(((x, y), clearance((x, y))))
            y += step
        x += step
    pts.sort(key=lambda t: -t[1]); keep = []
    for c, g in pts:
        if all(math.hypot(c[0] - k[0][0], c[1] - k[0][1]) > 2 * R for k in keep): keep.append((c, g))
        if len(keep) >= n: break
    return [{"centreCm": [round(c[0], 1), round(c[1], 1)], "clearanceCm": g} for c, g in keep]
rep["habitatRoomiestSpots"] = roomiest(-140, 400, -300, 300)
rep["cargoRoomiestSpots"] = roomiest(-740, -200, -330, 330)
rep["layoutConditions"] = [
    "W1 / W2 are the player's own terminal standing spaces: the NPC uses them in turn, never as a fixed post.",
    "When the player approaches a terminal the NPC is using, the NPC leaves to a yield spot that keeps the walkway (|y| < 45 cm + capsule radius), every terminal front, the bulkhead opening and the mechanisms clear; if none exists (see yieldSpots) it must leave the service bay through the opening before the player arrives.",
    "After the work step the NPC returns to its standby spot by the main walkway; it does not wait inside any terminal front.",
    "No standby spot is approved until the NPC capsule, avoidance rules and full door / stair travel are frozen by engineering; this study only uses the 64 cm player capsule as a reference."]
rep["bunks"] = "B1 / B2 / B3 stay unreleased (user decision 2026-10-26: bunk deferred); no bunk geometry, no moving the captain's bed or terminals, no use of the service clearance, no cargo slot taken"
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
circles = [{"c": list(rep["candidates"][w]["centreCm"]), "r": R, "tag": w, "rgba": (40, 140, 60, 120) if w.startswith("W") else (200, 40, 40, 120)} for w in ("W1", "W2", "S2")]
for key, tag, col in (("cargoYieldSpots", "Y", (210, 110, 20, 110)), ("cargoRoomiestSpots", "Yr", (210, 110, 20, 70)), ("habitatRoomiestSpots", "S3", (30, 110, 200, 110))):
    for i, s in enumerate(rep[key][:2]): circles.append({"c": s["centreCm"], "r": R, "tag": "%s%d" % (tag, i + 1), "rgba": col})
boxes = [{"min": [lo[0], lo[1], 0], "max": [hi[0], hi[1], 200], "tag": "", "rgba": (200, 40, 40, 26)} for k, (lo, hi) in PROT.items()]
ZHZ = lambda z: z.replace("terminal standing space: ", "终端站位：").replace("cartridge service space: ", "检修模块：").replace("captain bunk access side", "船长铺位上下侧")
leg = ["淡红 = 保护区 / 交互空间；圆 = 现行玩家胶囊 Ø%d cm（参照体；NPC 胶囊未冻结，以下全是候选，不批准）。绿 = W1/W2 工作位，红 = S2 原位置，橙 = 维修区外让位点，蓝 = 生活区待机候选" % (2 * R)]
for w in ("W1", "W2"):
    c = rep["candidates"][w]; leg.append("%s（%.0f, %.0f）：与玩家轮流使用，占用 %s；主通道%s；维修区内没有不占交互空间的让位点" % (w, c["centreCm"][0], c["centreCm"][1], "、".join(ZHZ(z) for z in c["protectedZones"]), "保持畅通" if c["walkwayKeptClear"] else "被挡"))
leg.append("让位：货舱隔壁开口外 Y1/Y2 %s；靠通道一侧 Yr %s" % (", ".join("(%.0f, %.0f) 余量 %.1f cm" % (s["centreCm"][0], s["centreCm"][1], s["clearanceCm"]) for s in rep["cargoYieldSpots"][:2]),
                                                       ", ".join("(%.0f, %.0f) 余量 %.1f cm" % (s["centreCm"][0], s["centreCm"][1], s["clearanceCm"]) for s in rep["cargoRoomiestSpots"][:2])))
c = rep["candidates"]["S2"]; leg.append("S2：r1 框 55 cm < 胶囊 %d cm，胶囊在原中心碰到 %s；就近替代点余量仅 %s cm；生活区待机候选 S3 %s" % (2 * R, "、".join(ZHZ(z) for z in c["protectedZones"]) or "无",
        " / ".join("%.1f" % s["clearanceCm"] for s in c["nearestClearCapsuleSpots"][:3]), ", ".join("(%.0f, %.0f) 余量 %.1f cm" % (s["centreCm"][0], s["centreCm"][1], s["clearanceCm"]) for s in rep["habitatRoomiestSpots"][:2])))
json.dump({"boxes": boxes, "circles": circles, "legend": leg}, open(OVJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("MOD01_R2_OK", json.dumps({w: {k: rep["candidates"][w].get(k) for k in ("protectedZones", "yieldSpots", "nearestClearCapsuleSpots") if k in rep["candidates"][w]} for w in ("W1", "W2", "S2")}, ensure_ascii=False))
