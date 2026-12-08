# ART-FUT-MOD-01 (Claude, layout study): where could the first engineer work, wait safely and (later) rest inside the EXISTING K-01,
# without moving anything? CPU check of candidate envelopes (UE cm, axis-aligned boxes) against
#   - visual parts and non-trigger colliders of the installed snapshot (SourceData/import-manifest.json + runtime-cabin-bindings items:
#     upgrade racks, insulation cassettes, controllers, upper cargo berths), interior only
#   - protected zones: the main walkway, the front of every [E] terminal, the captain's bunk and its access side, the airlock vestibule,
#     the cockpit door pockets / doorway, cargo bays + the marked "检修留空" service clearance, bulkhead openings
# Every candidate has a stowed and a deployed envelope plus the space a person uses (standing / seated knees / climbing in).
# Writes the conflict report and an overlay for k01_plan.py. Usage: python mod01_study.py <SourceData dir> <out json> <overlay json>
import sys, os, json, re
SD, OUTJ, OVJ = sys.argv[1:4]
jl = lambda f: json.loads(open(os.path.join(SD, f), "rb").read().decode("utf-8-sig"))
im = jl("import-manifest.json"); cb = jl("runtime-cabin-bindings.json")
SKIP = re.compile(r"Exterior|Hull_|HullArmor|Drive|Fairing|FormedSkin|FixedSkin|ContinuousPressureLiner|Calibration|CoverCal|P4aCal|GearCover|RCS_|Cowl_|Glazing|Canopy|Label|label")
LINER = ((-982, -332, -8), (428, 332, 298))
def inside(b0, b1, box=LINER): return all(b1[k] > box[0][k] and b0[k] < box[1][k] for k in range(3))
OBJ = []
for p in im["parts"]:
    if not SKIP.search(p["sourcePath"]) and inside(p["boundsMin"], p["boundsMax"]): OBJ.append(("part", p["sourcePath"], p["boundsMin"], p["boundsMax"]))
for c in im["colliders"]:
    if not c.get("trigger") and not SKIP.search(c["sourcePath"]) and inside(c["boundsMin"], c["boundsMax"]): OBJ.append(("collider", c["sourcePath"], c["boundsMin"], c["boundsMax"]))
for it in cb["items"]:
    sp = it.get("sourcePath") or it.get("path", "")
    if re.search(r"InstalledHardware|CargoBerths/Berth[24]", sp) and inside(it["boundsMin"], it["boundsMax"]): OBJ.append(("hardware", sp, it["boundsMin"], it["boundsMax"]))
def ov(a0, a1, b0, b1):
    d = [min(a1[k], b1[k]) - max(a0[k], b0[k]) for k in range(3)]
    return d if all(x > 0.5 for x in d) else None                                       # > 5 mm on every axis
# ---------------------------------------------------------------- protected zones (UE cm), from the snapshot
TERM = {"engineering": (-835, 177), "pump C-02": (-835, -177), "cargo control": (-310, -77), "spares": (-137, 238), "trade / contracts": (-24, -203),
        "crew journal (bunk)": (230, -177), "life support": (319, 277)}
PROT = {"main walkway |y|<45, bow door to service": ((-946, -45, 0), (428, 45, 200)),
        "captain bunk": ((90, -308, 0), (340, -183, 92)), "captain bunk access side": ((90, -183, 0), (340, -123, 200)),
        "airlock vestibule": ((-90, 180, 0), (90, 330, 230)), "cockpit doorway + pockets": ((399, -320, 0), (460, 320, 250)),
        "cargo bays + upgrade racks (32U)": ((-650, -291, 0), (-293, -139, 245)), "cargo bay P-02 + rack 2": ((-467, 139, 0), (-293, 291, 245)),
        "检修留空 service clearance (marked)": ((-667, 152, 0), (-503, 297, 200)), "bulkhead openings x -200 / -740": ((-760, -101, 0), (-180, 101, 250))}
for k, (x, y) in TERM.items():                                                            # 80 x 80 cm standing zone in front of the terminal, toward the centre line
    s = -1 if y > 0 else 1; y0, y1 = sorted((y + s * 15, y + s * 95)); PROT["front of terminal: " + k] = ((x - 40, y0, 0), (x + 40, y1, 200))
PROT["cargo control front"] = PROT.pop("front of terminal: cargo control")                  # cargo control sits at the aisle edge
# ---------------------------------------------------------------- candidates
CAND = [
 {"id": "W1", "kind": "work position", "title": "工作位：系统诊断终端前", "states": {"use": ((-865, 95, 3), (-805, 155, 190))}, "note": "standing spot facing +Y; shares the player's terminal front"},
 {"id": "W2", "kind": "work position", "title": "工作位：C-02 冷却泵组前", "states": {"use": ((-865, -155, 3), (-805, -95, 190))}, "note": "standing spot facing -Y"},
 {"id": "S1", "kind": "safe standby", "title": "安全待机：维修区前隔壁右舷折叠座", "states": {"stowed": ((-751, 112, 30), (-739, 168, 110)), "deployed": ((-784, 112, 40), (-739, 168, 50)),
   "use": ((-826, 112, 3), (-739, 168, 140))}, "note": "jump seat on the aft face of the x -740 bulkhead beside the opening (|y| < 101), facing aft; knees to x -826"},
 {"id": "S1b", "kind": "safe standby", "title": "安全待机：同一隔壁的货舱侧（左舷）折叠座", "states": {"stowed": ((-721, -150, 30), (-709, -105, 110)), "deployed": ((-721, -150, 40), (-676, -105, 50)),
   "use": ((-721, -150, 3), (-636, -105, 140))}, "note": "jump seat on the forward (cargo) face of the x -740 bulkhead, port of the opening, facing forward; 6 cm inboard of cargo berth P-03 (y -156)"},
 {"id": "S2", "kind": "safe standby", "title": "安全待机：生活区地面待机标记（无家具）", "states": {"use": ((35, -165, 3), (90, -110, 190))}, "note": "floor mark between the trade terminal and the bunk foot; standing only"},
 {"id": "B1", "kind": "folding bunk", "title": "折叠铺位候选 1：船长铺位上方上铺", "states": {"stowed": ((100, -312, 150), (330, -290, 230)), "deployed": ((100, -308, 160), (330, -218, 185)),
   "use": ((100, -308, 185), (330, -218, 245))}, "note": "use = sitting headroom above the upper mattress (needs >= 60 cm)"},
 {"id": "B2", "kind": "folding bunk", "title": "折叠铺位候选 2：生活区顶棚下拉铺（船长铺位内侧）", "states": {"stowed": ((90, -166, 228), (290, -86, 250)), "deployed": ((90, -166, 150), (290, -86, 170)),
   "use": ((90, -166, 170), (290, -86, 255))}, "note": "stows under the 2.55 m habitat ceiling inboard of the bunk headliner (y > -171) and the light tray (|y| < 80); x 90-290 keeps clear of the curtain panel HabitatMesh_0178 at x 292-342; deployed at 1.5-1.7 m"},
 {"id": "B3", "kind": "folding bunk", "title": "折叠铺位候选 3：货舱右舷后部壁挂翻板铺", "states": {"stowed": ((-667, 285, 53), (-467, 307, 143)), "deployed": ((-667, 207, 68), (-467, 287, 88)),
   "use": ((-667, 147, 24), (-467, 207, 200))}, "note": "200 x 80 cm along the starboard wall aft of rack 2, on the 20 cm raised starboard cargo deck (CargoMesh_0244, top z 23); use = getting-in strip"},
]
REQ_HEAD = 60.0
rep = {"frame": "UE cm, X bow (+) / stern (-), Y starboard (+) / port (-), Z up from deck 0", "objectsChecked": len(OBJ), "protectedZones": {k: {"min": v[0], "max": v[1]} for k, v in PROT.items()}, "candidates": []}
for c in CAND:
    row = {k: v for k, v in c.items() if k != "states"}; row["states"] = {}
    for st, (b0, b1) in c["states"].items():
        hits = []
        for kind, path, o0, o1 in OBJ:
            o = ov(b0, b1, o0, o1)
            if o: hits.append({"kind": kind, "path": path, "overlapCm": [round(x, 1) for x in o]})
        prot = [k for k, (p0, p1) in PROT.items() if ov(b0, b1, p0, p1) and not (c["id"].startswith("W") and k.startswith("front of terminal"))]
        row["states"][st] = {"min": list(b0), "max": list(b1), "objectHits": len(hits), "objects": hits[:12], "protectedZones": prot}
    if c["id"] == "B1": row["headroomAboveUpperMattressCm"] = round(236 - 185, 1); row["headroomSource"] = "headliner panel HabitatMesh_1336 underside z 236; reading shelf HabitatMesh_0173 at z 180-186"
    if c["id"] == "B2": row["headroomAboveMattressCm"] = round(255 - 170, 1)
    row["clear"] = all(not s["objectHits"] and not s["protectedZones"] for s in row["states"].values())
    rep["candidates"].append(row); print(c["id"], "clear" if row["clear"] else "CONFLICT", {k: (v["objectHits"], v["protectedZones"]) for k, v in row["states"].items()})
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
COL = {"W": (40, 140, 60, 110), "S": (30, 110, 200, 110), "B": (210, 110, 20, 90)}
boxes = [{"min": v[0], "max": v[1], "tag": "", "rgba": (200, 40, 40, 28)} for k, v in PROT.items()]
for c in CAND:
    st = "deployed" if "deployed" in c["states"] else "use"; b0, b1 = c["states"][st]
    boxes.append({"min": b0, "max": b1, "tag": c["id"], "rgba": COL[c["id"][0]]})
leg = ["淡红 = 保护区（主通道、终端前站位、船长铺位及上下侧、气闸前厅、驾驶舱门袋、货位与升级货架、“检修留空”、隔壁开口）；绿 = 工作位；蓝 = 安全待机；橙 = 折叠铺位候选（展开状态）"]
ZH = {"main walkway": "主通道", "captain bunk access side": "船长铺位上下侧", "captain bunk": "船长铺位", "airlock vestibule": "气闸前厅", "cockpit doorway": "驾驶舱门袋", "cargo bays + upgrade racks": "货位与升级货架", "cargo bay P-02": "P-02 货位", "检修留空": "“检修留空”区", "bulkhead openings": "隔壁开口", "front of terminal: ": "终端前站位：", "cargo control front": "装卸终端前"}
def zh(s):
    for k, v in ZH.items():
        if s.startswith(k): return v + (s[len(k):] if k.endswith(": ") else "")
    return s
for r in rep["candidates"]: leg.append("%s %s：%s" % (r["id"], r["title"], "无冲突" if r["clear"] else "冲突 " + "；".join("%s：%s%s" % ({"stowed": "收起", "deployed": "展开", "use": "使用空间"}[k], ("碰到现有物件 %d 件 " % v["objectHits"]) if v["objectHits"] else "", "、".join(zh(z) for z in v["protectedZones"])) for k, v in r["states"].items() if v["objectHits"] or v["protectedZones"])))
json.dump({"boxes": boxes, "legend": leg}, open(OVJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
