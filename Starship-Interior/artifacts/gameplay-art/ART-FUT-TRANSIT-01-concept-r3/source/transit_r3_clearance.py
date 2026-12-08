# ART-FUT-TRANSIT-01 r3 (Claude): hardware-POSITION concept revision of the stage-6 jump-core pod - measurement table with units and sources,
# candidate comparison and the impact notes (hull outline, pilot view, drive exits, heat rejection, maintenance, mechanism space). Read-only,
# CPU, numpy. Not a model, not an effect, not a sign that stage 6 has started; every size / position / envelope here is a CANDIDATE.
# Geometry: the r1 read-only triangle dump of KestrelExterior.blend (SHAs in the manifest)
#   E  export hull: "02 Exterior P2 - export" + "05 Drives P4a - export"
#   U  conservative union: E + "01 Reference - current ship" + "01b Reference - current exterior" (which reference parts the runtime ship
#      carries is not known here: the 01b antenna n01894 sets the logged runtime top 4.113 m; the 01b armour shells reach z 3.925 / y -11.70)
# Engineering facts READ from Codex's code / logs (not re-run, not verified by Claude): the logged SURFACE_HULL bound with deployed gear and
# stowed boarding cassette, and the surface-pad floor rule of WayfarerSurfacePort.cpp. They are references, not a verified landed pose.
# Usage: python transit_r3_clearance.py <k01_tris.npz> <k01.json> <k01-inspect.json> <r1 hardware.json> <gp007-spec.json> <runtime log> <out dir>
import sys, os, json, re, math, csv
import numpy as np
NPZ, JS, INS, HJ, G7, LOG, OUT = sys.argv[1:8]; os.makedirs(OUT, exist_ok=True); TBD = "待Codex工程验证"
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; INSP = json.load(open(INS, encoding="utf-8"))
def pick(pred):
    sel, k = [], 0
    for o in OB:
        if pred(o): sel.append(np.arange(k, k + o["triangles"]))
        k += o["triangles"]
    return T[np.concatenate(sel)]
EXP = ("02 Exterior P2 - export", "05 Drives P4a - export"); REF = ("01 Reference - current ship", "01b Reference - current exterior (do not export)")
E = pick(lambda o: o["collections"][0] in EXP); U = np.concatenate([E, pick(lambda o: o["collections"][0] in REF)])
def dense(tris, n=7):
    a, b = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); m = (a + b) <= 1; a, b = a[m], b[m]
    return (tris[:, None, 0] * (1 - a - b)[None, :, None] + tris[:, None, 1] * a[None, :, None] + tris[:, None, 2] * b[None, :, None]).reshape(-1, 3)
DE, DU = dense(E), dense(U); lo, hi = E.reshape(-1, 3).min(0), E.reshape(-1, 3).max(0)
m_ = re.search(r"SURFACE_HULL min=X=(\S+) Y=(\S+) Z=(\S+) max=X=(\S+) Y=(\S+) Z=(\S+)", open(LOG, encoding="utf-8", errors="replace").read()); RT = [float(v) for v in m_.groups()]
RTmin, RTmax = RT[2] / 100, RT[5] / 100; FLOOR = min(-1.65, RTmin - .02)
GEAR = {k: v["lowestZ"] for k, v in INSP["legs"].items()}; GZ = min(GEAR.values())
H1 = json.load(open(HJ, encoding="utf-8"))["pods"]; T7 = json.load(open(G7, encoding="utf-8"))["k01Turret"]
TUR = {k: {"pivot": (0.0, v["yM"], v["pivotZM"]), "barrel": T7["assumption"]["barrelM"]} for k, v in T7["candidates"].items()}
def objbox(pred):
    xs = [o for o in OB if pred(o)]; return {"x": (min(o["boundsMin"][0] for o in xs), max(o["boundsMax"][0] for o in xs)), "y": (min(o["boundsMin"][1] for o in xs), max(o["boundsMax"][1] for o in xs)),
                                             "z": (min(o["boundsMin"][2] for o in xs), max(o["boundsMax"][2] for o in xs))}
REFBOX = {"cockpit (01 CabinDetail/CockpitMesh)": objbox(lambda o: "CabinDetail/CockpitMesh" in o["name"]), "nozzle S": objbox(lambda o: o["name"] == "Drive_Nozzle_S"), "nozzle P": objbox(lambda o: o["name"] == "Drive_Nozzle_P"),
          "aft radiator ribs": objbox(lambda o: o["name"].startswith("Hull_AftRadiator")), "shoulder radiator S": objbox(lambda o: o["name"] == "Hull_ShoulderRadiator_S"),   # aft = panel + ribs, y -10.05 .. -8.70
          "shoulder radiator P": objbox(lambda o: o["name"] == "Hull_ShoulderRadiator_P"), "01b dorsal panel n01763 (purpose unknown)": objbox(lambda o: o["name"].startswith("n01763 "))}
def box(x, y, z): return {"x": tuple(map(float, x)), "y": tuple(map(float, y)), "z": tuple(map(float, z))}
def gap(a, b): return round(math.sqrt(sum(max(b[k][0] - a[k][1], a[k][0] - b[k][1], 0) ** 2 for k in "xyz")), 3)
def overlap(a, b, axes="xyz"): return all(a[k][0] < b[k][1] and b[k][0] < a[k][1] for k in axes)
def inside(D, b, pad=.02): return int(((D[:, 0] > b["x"][0] - pad) & (D[:, 0] < b["x"][1] + pad) & (D[:, 1] > b["y"][0] - pad) & (D[:, 1] < b["y"][1] + pad) & (D[:, 2] > b["z"][0] - pad) & (D[:, 2] < b["z"][1] + pad)).sum())
def ftop(D, x, y): m = (D[:, 0] >= x[0]) & (D[:, 0] <= x[1]) & (D[:, 1] >= y[0]) & (D[:, 1] <= y[1]); return float(D[m, 2].max()) if m.any() else None
def fbot(D, x, y): m = (D[:, 0] >= x[0]) & (D[:, 0] <= x[1]) & (D[:, 1] >= y[0]) & (D[:, 1] <= y[1]); return float(D[m, 2].min()) if m.any() else None
def aft_face(D, x, z): m = (D[:, 0] >= x[0]) & (D[:, 0] <= x[1]) & (D[:, 2] >= z[0]) & (D[:, 2] <= z[1]); return float(D[m, 1].min()) if m.any() else None   # None: no hull in that band
# ---------------------------------------------------------------- candidates (r1 boxes as delivered; r3 boxes seated 2 cm clear of E and U)
C = {"JC-B 腹部龙骨（r1）": box(*[H1["JC-B 腹部龙骨"][a] for a in "xyz"]), "JC-A1 背脊（r1）": box(*[H1["JC-A 背脊"][a] for a in "xyz"]), "JC-C1 尾部（r1）": box(*[H1["JC-C 尾部双推进之间"][a] for a in "xyz"])}
xa, ya = (-.8, .8), (-8.35, -4.95)                              # 0.35 m forward of the aft radiator panel (y -8.70), 1.95 m aft of the GP-007 T2 pivot
#                                                                 (r3 tries at -9.25 / -9.0 measured against the ribs only and still sat over the radiator panel)
seatA = max(ftop(DE, xa, ya), ftop(DU, xa, ya)) + .02
C["JC-A2 低矮背脊整流罩"] = box(xa, ya, (seatA, seatA + .45)); C["JC-A2f 背脊贴合（不超运行时整船高度）"] = box(xa, ya, (seatA, RTmax))
xc, zc = (-1.1, 1.1), (.30, 2.10); faceC = min(aft_face(DE, xc, zc), aft_face(DU, xc, zc)) - .02; C["JC-C2 尾部收纳（不加长）"] = box(xc, (lo[1] + .02, faceC), zc)
STATUS = {"JC-B 腹部龙骨（r1）": "notRecommendedHistory", "JC-A1 背脊（r1）": "notRecommended", "JC-C1 尾部（r1）": "notRecommended", "JC-A2 低矮背脊整流罩": "conditional",
          "JC-A2f 背脊贴合（不超运行时整船高度）": "fallbackFlat", "JC-C2 尾部收纳（不加长）": "recommended"}
MECH = {"前起落架舱": box((-2.2, 2.2), (3.8, 5.6), (-1.7, -.5)), "后起落架舱": box((-4.1, 4.1), (-8.9, -7.1), (-1.7, -.8)), "登船梯（+x 侧）": box((3.4, 5.6), (-1.0, 3.5), (-1.7, 1.0)),
        "货梯平台（+x 侧）": box((5.6, 7.3), (-1.0, 1.0), (-1.7, .1)), "登船机构舱（+x 侧下方）": box((2.17, 4.43), (-1.53, 1.52), (-1.57, 0.0))}
def turret(b):
    out = {}
    for k, t in TUR.items():
        p = t["pivot"]; q = tuple(np.clip(p[i], *b["xyz"[i]]) for i in range(3)); dist = math.dist(p, q)
        out[k] = {"distanceToPivotM": round(dist, 3), "barrelM": t["barrel"], "withinBarrelReach": dist < t["barrel"]}
    return out
ROWS, CAND = [], {}
def row(item, val, unit, src, note=""): ROWS.append({"item": item, "value": None if val is None else round(val, 4), "unit": unit, "source": src, "note": note})
row("单位", None, "m（Blender 1 单位 = 1 m）；Unreal 本地 = cm（× 100）", "KestrelExterior.blend 场景单位 METRIC / 比例 1.0 / METERS（只读）")
row("坐标", None, "-", "Blender：Z 向上，机头 +Y；Unreal 本地：X = 机头方向（= Blender y × 100），Z 向上（= Blender z × 100）", "运行时 SURFACE_HULL 的 X 范围 −1243..1067.8 cm 与导出 y −12.43..10.678 m 一致")
row("导出外壳最低点 z（全船最低点，导出集合）", lo[2], "m", "02 + 05 导出集合三角形"); row("导出外壳最高点 z", hi[2], "m", "02 + 05 导出集合三角形"); row("导出外壳最尾 y", lo[1], "m", "02 + 05 导出集合三角形")
row("运行时整船包围盒最低点 z（起落架放下、登船梯收起）", RTmin, "m", "Codex 日志 %s：SURFACE_HULL min Z %.3f cm" % (os.path.basename(os.path.dirname(LOG)), RT[2]), "静态包围盒，不是着陆动态或机构全行程；" + TBD)
row("运行时整船包围盒最高点 z", RTmax, "m", "同上 max Z %.3f cm" % RT[5], "由 01b 参考集合的细天线 n01894 决定")
row("地表坪面 z（按运行时规则推算）", FLOOR, "m", "WayfarerSurfacePort.cpp：Floor = min(−165 cm, 整船最低 − 2 cm)", "只读源码推算；空间站泊位地面另有规则；实际着陆面" + TBD)
for k, v in GEAR.items(): row("起落架 %s 最低点 z" % k, v, "m", "01b 参考集合 LandingMechanisms（文件内无动画、无约束，是静态姿态）", "与 Unreal LandingPose() 驱动的 n0%s 同名；该姿态是否就是着陆接地姿态：%s" % (k[-4:], TBD))
row("降下的货梯平台最低点 z", -1.645, "m", "01 参考集合 n00521 CargoLift/Platform", "运行时测量时登船机构收起；降下状态与地面关系：" + TBD)
row("01b 参考装甲壳最高点 z", 3.925, "m", "01b HullArmor/Finish_blue", "是否在运行时船上：" + TBD); row("01b 参考壳最尾 y", -11.70, "m", "01b Node_1828 Finish_blue / Finish_blue_dark", "同上")
for k, b in REFBOX.items(): row("参考位置 %s" % k, None, "m", "包围盒 x %.2f..%.2f, y %.2f..%.2f, z %.2f..%.2f" % (b["x"] + b["y"] + b["z"]), "导出 / 参考集合对象包围盒")
for name, b in C.items():
    c = {"status": STATUS[name], "boxM": b, "sizeM": [round(b[a][1] - b[a][0], 3) for a in "xyz"], "pointsInsideExportHull": inside(DE, b), "pointsInsideUnion": inside(DU, b)}
    c["datums"] = {"vsExportAabb": {"aboveMaxZ": round(b["z"][1] - hi[2], 3), "belowMinZ": round(lo[2] - b["z"][0], 3), "behindMinY": round(lo[1] - b["y"][0], 3)},
                   "vsLocalHull": {"exportTop": ftop(DE, b["x"], b["y"]), "unionTop": ftop(DU, b["x"], b["y"]), "exportBottom": fbot(DE, b["x"], b["y"]), "unionBottom": fbot(DU, b["x"], b["y"]),
                                   "aftFaceExportY": aft_face(DE, b["x"], b["z"]),                                   # aft candidates: nothing under them
                                   "gapBehindAftFaceExportM": None if aft_face(DE, b["x"], b["z"]) is None else round(aft_face(DE, b["x"], b["z"]) - b["y"][1], 3)},
                   "vsLandingGround": {"value": None, "status": TBD, "reference_podBottomMinusLoggedHullMin": round(b["z"][0] - RTmin, 4), "reference_podBottomMinusPadFloorRule": round(b["z"][0] - FLOOR, 4),
                                       "note": "the two reference numbers use Codex's logged bound and the pad-floor rule; they are NOT a verified landing clearance"}}
    c["vsRuntimeHull"] = {"aboveMaxZ": round(b["z"][1] - RTmax, 3)}
    c["impacts"] = {"hullOutline": "adds %.3f m above the logged runtime top / %.3f m above the export top; length +%.3f m" % (max(b["z"][1] - RTmax, 0), max(b["z"][1] - hi[2], 0), max(lo[1] - b["y"][0], 0)),
                    "pilotView": "pod %.1f m aft of the cockpit interior (static geometry); forward pilot view not crossed - cockpit camera FOV %s" % (REFBOX["cockpit (01 CabinDetail/CockpitMesh)"]["y"][0] - b["y"][1], TBD),
                    "driveExits": {"gapToNozzleSM": gap(b, REFBOX["nozzle S"]), "gapToNozzlePM": gap(b, REFBOX["nozzle P"]), "plume": "no plume / heat data - " + TBD},
                    "heatRejection": {"gapToAftRadiatorRibsM": gap(b, REFBOX["aft radiator ribs"]), "gapToShoulderRadiatorsM": min(gap(b, REFBOX["shoulder radiator S"]), gap(b, REFBOX["shoulder radiator P"])), "viewFactor": TBD},
                    "maintenance": {"podBottomAbovePadFloorRuleM": round(b["z"][0] - FLOOR, 3), "coversDorsalPanel_n01763": overlap(b, REFBOX["01b dorsal panel n01763 (purpose unknown)"], "xy"), "access": TBD},
                    "mechanismSpace": {"staticOverlaps": [k for k, mb in MECH.items() if overlap(b, mb)], "sweeps": TBD}, "interior": "no hull penetration in the static boxes = %s; services / mounts through the hull %s" % (inside(DE, b) == 0 and inside(DU, b) == 0, TBD),
                    "turrets (ART-GP-007 candidates)": turret(b)}
    CAND[name] = c
    for item, v in (("舱底 z", b["z"][0]), ("舱顶 z", b["z"][1]), ("最尾 y", b["y"][0])): row("%s %s" % (name, item), v, "m", "候选示意框（未冻结）")
    row("%s 舱底 − 全船最低点（导出）" % name, -c["datums"]["vsExportAabb"]["belowMinZ"], "m", "相对全船最低点"); row("%s 舱底 − 本处壳面底（导出 / 并集）" % name, b["z"][0] - (c["datums"]["vsLocalHull"]["exportBottom"] or 0), "m", "相对安装处局部壳面", "背脊 / 尾部候选为舱底在壳面之上")
    row("%s 相对实际着陆地面的净空" % name, None, "m", TBD, "参考：舱底 − 日志整船最低点 = %+.3f m；舱底 − 坪面规则 = %+.3f m（均非着陆验证）" % (c["datums"]["vsLandingGround"]["reference_podBottomMinusLoggedHullMin"], c["datums"]["vsLandingGround"]["reference_podBottomMinusPadFloorRule"]))
    row("%s 穿入导出外壳 / 保守并集的采样点" % name, None, "个", "致密采样，2 cm 余量", "%d / %d（0 = 不穿入）" % (c["pointsInsideExportHull"], c["pointsInsideUnion"]))
B_ = CAND["JC-B 腹部龙骨（r1）"]; A1 = CAND["JC-A1 背脊（r1）"]; A2 = C["JC-A2 低矮背脊整流罩"]; C1 = C["JC-C1 尾部（r1）"]
WHY = {"JC-B 腹部龙骨（r1）": ["不推荐（保留历史记录）：舱底 z %.3f m" % C["JC-B 腹部龙骨（r1）"]["z"][0],
                               "参考 Codex 日志的整船最低点（起落架放下 %.3f m）：舱底比它低 %.3f m，装上后可能成为整船最低点；参考坪面规则（%.3f m）：只高出 %.3f m，小于规则的 2 cm 余量" % (RTmin, -B_["datums"]["vsLandingGround"]["reference_podBottomMinusLoggedHullMin"], FLOOR, B_["datums"]["vsLandingGround"]["reference_podBottomMinusPadFloorRule"]),
                               "以上都基于静态包围盒和源码规则，实际着陆面与姿态：" + TBD, "不得靠抬高整船、修改起落架或门梯来迁就；常用外部视角几乎看不到（见可见度）"],
       "JC-A1 背脊（r1）": ["舱顶比日志运行时最高点高 %.3f m（比导出外壳高 %.3f m）；r1 示意框下沉 0.2 m 进壳" % (A1["vsRuntimeHull"]["aboveMaxZ"], A1["datums"]["vsExportAabb"]["aboveMaxZ"]),
                           "离 ART-GP-007 T2 炮塔枢轴 %.2f m（< 炮管 1.8 m）且与枢轴同高：挡炮塔后向射界" % A1["impacts"]["turrets (ART-GP-007 candidates)"]["T2 中背"]["distanceToPivotM"],
                           "紧邻尾部散热器（间距 %.2f m），1.1 m 高的舱体挡散热器前方视角" % A1["impacts"]["heatRejection"]["gapToAftRadiatorRibsM"]],
       "JC-C1 尾部（r1）": ["总长增加 %.3f m" % CAND["JC-C1 尾部（r1）"]["datums"]["vsExportAabb"]["behindMinY"], "示意框伸进导出外壳尾面 %.2f m，需切船壳 / 占内舱，违反“保留船体与内饰”" % (C1["y"][1] - aft_face(DE, xc, zc))],
       "JC-A2 低矮背脊整流罩": ["坐在背脊上（高出导出外壳与参考装甲壳 2 cm），高 0.45 m，舱顶 z %.3f m" % A2["z"][1], "比日志运行时最高点高 %.3f m（比导出外壳高 %.3f m）：泊位 / 机库净高 %s" % (A2["z"][1] - RTmax, A2["z"][1] - hi[2], TBD),
                              "离尾部散热肋 %.2f m、离 T2 枢轴 %.2f m；盖住 01b 背脊板 n01763（用途不明）：%s" % (CAND["JC-A2 低矮背脊整流罩"]["impacts"]["heatRejection"]["gapToAftRadiatorRibsM"], CAND["JC-A2 低矮背脊整流罩"]["impacts"]["turrets (ART-GP-007 candidates)"]["T2 中背"]["distanceToPivotM"], TBD),
                              "斜上方外部视角最显眼（见可见度）"],
       "JC-A2f 背脊贴合（不超运行时整船高度）": ["舱顶等于日志运行时最高点 %.3f m，包围盒高度不变" % RTmax, "若参考装甲壳在船上只剩 %.3f m 高；若不在可到 %.3f m" % (RTmax - seatA, RTmax - ftop(DE, xa, ya) - .02), "偏扁，难读成一个设备；作包络内退路"],
       "JC-C2 尾部收纳（不加长）": ["在两台主推进之间、尾面后方空档，不超过全船最尾：总长、高度不变", "与导出外壳和保守并集都不穿插；离两侧喷口 %.2f m、出口面平齐：热防护 / 尾流 %s" % (CAND["JC-C2 尾部收纳（不加长）"]["impacts"]["driveExits"]["gapToNozzleSM"], TBD),
                                 "进深只有 %.2f m；正后 / 追尾视角最好认，斜前上方较小；舱底离坪面约 %.2f m，地面检修需平台" % (C["JC-C2 尾部收纳（不加长）"]["y"][1] - C["JC-C2 尾部收纳（不加长）"]["y"][0], C["JC-C2 尾部收纳（不加长）"]["z"][0] - FLOOR)]}
for k in CAND: CAND[k]["why"] = WHY[k]
REQ = [{"id": "D1", "need": "实际着陆姿态与接地点：地表坪与各空间站泊位的地面 z、起落架接地点、着陆时整船最低点（含登船梯 / 货梯放下）", "why": "腹部候选与任何下方挂件的真实离地净空"},
       {"id": "D2", "need": "起落架收放、舱门、登船梯、货梯的扫掠体积（或代理网格）", "why": "确认候选不进入机构空间"},
       {"id": "D3", "need": "运行时船上实际存在的 01 / 01b 参考件清单（尤其 01b 装甲壳 n01815–n01831、天线 n01894、背脊板 n01763 的用途）", "why": "决定按导出外壳还是保守并集取安装面与包络"},
       {"id": "D4", "need": "泊位 / 机库 / 地表港的净高与长度包络", "why": "背脊方案加高 0.28–0.59 m 是否可接受"},
       {"id": "D5", "need": "主推进尾流与热区（哪怕是粗略锥体）", "why": "尾部收纳方案的热防护与位置"},
       {"id": "D6", "need": "外部追尾 / 驾驶座相机的预设位置与视场", "why": "把本包的正交可见度估算换成实际视角"},
       {"id": "D7", "need": "背脊下方与尾面之后的内舱 / 管线 / 检修口位置", "why": "确认外挂件的固定与检修不进内舱"}]
json.dump({"conceptOnly": True, "unrealVerified": False, "units": "metres (Blender) unless stated; Unreal local cm = 100 x m", "tbd": TBD,
           "runtimeReference": {"surfaceHullCm": {"min": RT[:3], "max": RT[3:]}, "log": LOG.split("Evidence")[-1].replace("\\", "/"), "padFloorRuleM": FLOOR, "gearLowestZM": GEAR, "note": "read from Codex's evidence / source; not re-run, not a verified landed pose"},
           "exportAabbM": {"min": lo.round(4).tolist(), "max": hi.round(4).tolist()}, "geometrySets": {"E": list(EXP), "U": list(EXP + REF)}, "referenceBoxesM": REFBOX, "mechanismBoxesM (coarse, static)": MECH,
           "candidates": CAND, "codexDataRequest": REQ},
          open(os.path.join(OUT, "clearance-r3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "measurements-r3.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["item", "value", "unit", "source", "note"]); w.writeheader(); w.writerows(ROWS)
print("CLEAR_OK", json.dumps({k: (v["status"], [round(z, 3) for z in v["boxM"]["z"]], v["pointsInsideUnion"], v["impacts"]["mechanismSpace"]["staticOverlaps"], v["impacts"]["maintenance"]["coversDorsalPanel_n01763"]) for k, v in CAND.items()}, ensure_ascii=False))
