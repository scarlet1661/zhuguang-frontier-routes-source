"""ZG-K01-FIRSTHAUL-CARRIAGE-02 包围盒核验（只读，纯 CPU，标准库）。

读交付的 WayfarerCargoPresentation.cpp 里 K01Cradle / K01Carriage 常量，按 C++ 的 Seat/Fit 算出每个新增件的盒子，
再与原件包围盒（runtime-cargo-bindings.json）、标签位、舱内 C02 束带/钳口、泊位导轨、搬运车各件和托盘的
落地/托起/举升姿态逐项比对。单位一律厘米。只能证明包围盒层面的空位与接点，不能代替实机画面。

用法（任意目录）：
  python -B -X utf8 carriage_check.py [--lab <Starship-Unreal-Lab>] [--cpp <cpp>] [--out <json>]
"""
import argparse, itertools, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EPS = 1e-4

# 舱内 C02 固定件，托盘局部。来源：交付包/Antigravity-逐光美术/K01-CARGO-RESTRAINT-FIT/results.json（bay0 实网格包围盒减货位原点）。
C02_STRAP_X = (44.35, 51.15)
C02_STRAP_FACE = 55.75
C02_STRAP_FOOT = (78.2, 88.25)        # 过道侧斜拉带落地处的内、外沿
C02_STRAP_Z0 = -14.3
C02_JAW = [((54.0, -33.0, 3.6), (62.2, 33.0, 11.5)), ((-62.2, -33.0, 3.6), (-54.0, 33.0, 11.5))]
BAY0 = (-380.0, -222.0, 30.0)
CARRY = 12.0                          # WayfarerCargo.cpp At/Base：托起 .12 m
BERTH_LIFT = 30.0                     # 下层货位原点高 .30 m，托盘在此高度横移过侧舱


def box(lo, hi):
    return tuple(float(v) for v in lo), tuple(float(v) for v in hi)


def depth(a, b):
    return min(min(a[1][i], b[1][i]) - max(a[0][i], b[0][i]) for i in range(3))


def shift(b, d):
    return tuple(b[0][i] + d[i] for i in range(3)), tuple(b[1][i] + d[i] for i in range(3))


def constants(text, name, need):
    block = text[text.index("namespace " + name):]
    block = block[:block.index("\n}\n")]
    found = {k: float(v) for k, v in re.findall(r"constexpr double (\w+)=([-\d.]+);", block)}
    missing = [k for k in need.split() if k not in found]
    if missing:
        raise SystemExit("%s 常量缺失: %s" % (name, missing))
    return found


def seat(model, lo, hi, turned=False):
    """C++ Seat()：缩放、可选绕 Z 转 90 度、平移；把原包围盒八角变换回来，确认正落在目标盒上。"""
    o, b0, b1 = model["origin"], model["boundsMin"], model["boundsMax"]
    size = [b1[i] - b0[i] for i in range(3)]; want = [hi[i] - lo[i] for i in range(3)]
    scale = [want[1] / size[0], want[0] / size[1], want[2] / size[2]] if turned else [want[i] / size[i] for i in range(3)]
    rot = (lambda v: (-v[1], v[0], v[2])) if turned else (lambda v: tuple(v))
    c = rot([scale[i] * ((b0[i] + b1[i]) * .5 - o[i]) for i in range(3)])
    loc = [(lo[i] + hi[i]) * .5 - c[i] for i in range(3)]
    pts = [[loc[i] + rot([scale[k] * (p[k] - o[k]) for k in range(3)])[i] for i in range(3)] for p in itertools.product(*zip(b0, b1))]
    got = tuple(min(p[i] for p in pts) for i in range(3)), tuple(max(p[i] for p in pts) for i in range(3))
    assert all(s > 0 for s in scale) and all(abs(got[k][i] - (lo, hi)[k][i]) < 1e-6 for k in range(2) for i in range(3)), (got, lo, hi)
    return got, scale


def profile(cells, upper):
    """WayfarerCargo.cpp FWayfarerCargo::ProfileFor；返回 UE 托盘局部的箱位。"""
    cases, j = [], 0
    packed = [c for c in cells if c]
    while j < len(packed):
        kind, role = packed[j]
        large = (not upper) and j % 4 == 0 and kind == "equipment" and j + 4 <= len(packed) and all(packed[k] == packed[j] for k in range(j, j + 4))
        n = 4 if large else 1
        col, level, row = j % 2, (0 if upper else (j // 2) % 2), (j // 2 if upper else j // 4)
        ux, uy, uz = (0.0 if large else (col - .5) * .575), .18 + level * .535, -(row - .5) * .525
        size = (1.115 if large else .54, 1.035 if large else .50, .50)
        cases.append({"kind": kind, "role": role, "units": n, "at": (uz * 100, ux * 100, uy * 100), "half": (size[2] * 50, size[0] * 50), "high": size[1] * 100})
        j += n
    return cases


def pallet_parts(cases, secured, ship_strap, K, parts):
    """交付 cpp 里 Visual() 的 K01 段：01 的垫、带、压板（含主开发的顶角搭入）加本单的端挡和系固轨。"""
    out, scales = [], []

    def add(name, pid, lo, hi, turned=False, **extra):
        b, s = seat(parts[pid], lo, hi, turned)
        out.append(dict(name=name, part=pid, box=b, **extra)); scales.append(s)

    rows = [dict(small=0, low=0, large=0, tied=True, x=0.0, top=0.0) for _ in range(2)]
    foot = None
    for c in cases:
        ax, ay, az = c["at"]; hx, hy = c["half"]; stacked = az > K["CaseBase"] + 1
        r = rows[0 if ax > 0 else 1]
        r["x"] = ax; r["top"] = max(r["top"], az + c["high"]); r["tied"] &= secured or c["role"] == "trade"
        if c["units"] == 4:
            r["large"] += 1
        else:
            r["small"] += 1; r["low"] += 0 if stacked else 1
        if stacked:
            add("pad", "cpart_00456", (ax - hx + K["Inset"], ay - hy + K["Inset"], az - K["LayerGap"]), (ax + hx - K["Inset"], ay + hy - K["Inset"], az))
        else:
            lo, hi = (ax - hx, ay - hy), (ax + hx, ay + hy)
            foot = (lo, hi) if foot is None else ((min(foot[0][0], lo[0]), min(foot[0][1], lo[1])), (max(foot[1][0], hi[0]), max(foot[1][1], hi[1])))
    if foot:
        add("mat", "cpart_00002", (foot[0][0] + K["Inset"], foot[0][1] + K["Inset"], K["DeckTop"]), (foot[1][0] - K["Inset"], foot[1][1] - K["Inset"], K["CaseBase"]))
    for index, r in enumerate(rows):
        r["whole"] = (r["small"] == 0) if r["large"] == 1 else (r["large"] == 0 and (r["small"] == 4 or (r["small"] == 2 and r["low"] == 2)))
        if not r["whole"] or not r["tied"]:
            continue
        for side in (-1.0, 1.0):
            if ship_strap and side * r["x"] > 0:
                continue
            x, top = r["x"] + side * K["BandOffset"], r["top"]
            tag = dict(row=index, x=x)
            add("band_top", "cpart_00514", (x - K["BandHalf"], -K["BandSpanY"], top + K["BandTopGap"]), (x + K["BandHalf"], K["BandSpanY"], top + K["BandTopGap"] + K["BandThick"]), **tag)
            add("band_side", "cpart_00515", (x - K["BandHalf"], -K["BandOuterY"], K["DeckTop"]), (x + K["BandHalf"], -K["BandInnerY"], top + K["BandTopGap"] + K["BandThick"] * .5), **tag)
            add("band_side", "cpart_00516", (x - K["BandHalf"], K["BandInnerY"], K["DeckTop"]), (x + K["BandHalf"], K["BandOuterY"], top + K["BandTopGap"] + K["BandThick"] * .5), **tag)
            add("foot", "cpart_00510", (x - K["FootHalf"], -K["BandOuterY"] - K["FootThick"], K["DeckTop"]), (x + K["FootHalf"], -K["BandOuterY"], K["DeckTop"] + K["FootHigh"]), **tag)
            add("foot", "cpart_00512", (x - K["FootHalf"], K["BandOuterY"], K["DeckTop"]), (x + K["FootHalf"], K["BandOuterY"] + K["FootThick"], K["DeckTop"] + K["FootHigh"]), **tag)
    rail_x = K["RailHalfXBerth"] if ship_strap else K["RailHalfX"]
    for side in (-1.0, 1.0):
        add("chock", "cpart_00569", (K["ChockInner"] if side > 0 else -K["DeckHalfX"], -K["DeckHalfY"], K["DeckTop"]),
            (K["DeckHalfX"] if side > 0 else -K["ChockInner"], K["DeckHalfY"], K["DeckTop"] + K["ChockHigh"]), True)
        add("rail", "cpart_00569", (-rail_x, K["RailInnerY"] if side > 0 else -K["RailOuterY"], K["DeckTop"]),
            (rail_x, K["RailOuterY"] if side > 0 else -K["RailInnerY"], K["DeckTop"] + K["RailHigh"]), False)
    return out, rows, scales


def existing(cases, secured, models):
    out = [dict(name="pallet", part=m["id"], box=box(m["boundsMin"], m["boundsMax"])) for m in models if m["id"] in ("cpart_00002", "cpart_00003", "cpart_00004", "cpart_00005")]
    labels = []
    for n, c in enumerate(cases):
        prefix = "CasePrototypes/%s_%s_%s/" % (c["kind"], "L4" if c["units"] == 4 else "S1", "secured" if secured or c["role"] == "trade" else "loose")
        mine = [m for m in models if m["sourcePath"].startswith(prefix) and m["kind"] == "visual" and not m["id"].startswith("text_")]
        if not mine:
            raise SystemExit("缺原型 " + prefix)
        for m in mine:
            out.append(dict(name="case_strap" if "cmat_0004" in m["slots"] else "case", part=m["id"], case=n, box=shift(box(m["boundsMin"], m["boundsMax"]), c["at"])))
        large = c["units"] == 4
        half_y, side_z, end_z = (55.75, 51.858, 51.75) if large else (27.0, 25.375, 25.0)
        for s in (1, -1):
            y = s * (half_y + .1); x = s * 25.1
            labels.append(dict(face="Y", case=n, box=shift(box((-13, y - .05, side_z - 4.5), (13, y + .05, side_z + 4.5)), c["at"])))
            labels.append(dict(face="X", case=n, box=shift(box((x - .05, -15, end_z - 10), (x + .05, 15, end_z + 10)), c["at"])))
    return out, labels


def carriage_parts(C, parts):
    """交付 cpp 里 Apply() 的 K01 端梁段。车体空间。"""
    out = []
    for end in (-1.0, 1.0):
        def lay(name, pid, x0, x1, half_y, z0, z1, turned):
            b, s = seat(parts[pid], (x0 if end > 0 else -x1, -half_y, z0), (x1 if end > 0 else -x0, half_y, z1), turned)
            out.append(dict(name=name, part=pid, box=b, scale=s))
        lay("beam", "cpart_00566", C["BeamInner"], C["BeamOuter"], C["BeamHalfY"], C["BeamLow"], C["BeamHigh"], True)
        lay("cap", "cpart_00569", C["CapInner"], C["BeamOuter"], C["BeamHalfY"], C["BeamHigh"], C["CapHigh"], True)
        lay("lamp", "cpart_00578", C["BeamOuter"], C["LampOuter"], C["LampHalfY"], C["LampLow"], C["LampHigh"], False)
    return out


def check(name, cells, upper, secured, berth, K, models, parts, trim, pods, rails):
    cases = profile(cells, upper)
    ship_strap = berth and not upper
    added, rows, scales = pallet_parts(cases, secured, ship_strap, K, parts)
    old, labels = existing(cases, secured, models)
    fails, notes = [], []
    high = max([.18] + [(c["at"][2] + c["high"]) / 100 for c in cases])
    envelope = box((-55, -60, 0), (55, 60, (high + .02) * 100))
    for a in added:
        b = a["box"]
        if any(b[0][i] < envelope[0][i] - EPS or b[1][i] > envelope[1][i] + EPS for i in range(3)):
            fails.append("%s 超出原碰撞盒" % a["name"])
        for o in old:
            d = depth(b, o["box"])
            if d > EPS:
                if a["name"] == "pad" and o["name"] == "case_strap" and o["box"][1][2] <= b[1][2] + EPS and o["box"][0][2] >= b[0][2] - EPS:
                    continue                      # 01 已说明：下层箱顶带本来就在层间缝里
                fails.append("%s 嵌入 %s %s %.3f cm" % (a["name"], o["name"], o["part"], d))
        for lab in labels:
            axis = 1 if lab["face"] == "Y" else 0
            others = [i for i in range(3) if i != axis]
            plus = lab["box"][0][axis] > cases[lab["case"]]["at"][axis]
            outside = (b[0][axis] >= lab["box"][0][axis] - EPS) if plus else (b[1][axis] <= lab["box"][1][axis] + EPS)
            if a["name"] in ("chock", "rail") and outside and all(min(b[1][i], lab["box"][1][i]) - max(b[0][i], lab["box"][0][i]) > EPS for i in others):
                fails.append("%s 挡在 %s 面标签正前方" % (a["name"], lab["face"]))
    for a, b in itertools.combinations(added, 2):
        d = depth(a["box"], b["box"])
        if d <= EPS:
            continue
        pair = {a["name"], b["name"]}
        if pair == {"band_top", "band_side"} and a.get("x") == b.get("x"):
            continue                              # 主开发的顶角搭入
        if "rail" in pair and pair & {"band_side", "foot"}:
            notes.append("seated"); continue      # 带脚和压板立在系固轨里
        fails.append("新增件互嵌 %s / %s %.3f cm" % (a["name"], b["name"], d))
    # 每条带、每块压板都要落在系固轨的平面范围内。
    rails_added = [a["box"] for a in added if a["name"] == "rail"]
    for a in added:
        if a["name"] in ("band_side", "foot"):
            b = a["box"]
            if not any(r[0][0] <= b[0][0] + EPS and r[1][0] >= b[1][0] - EPS and r[0][1] <= b[0][1] + EPS and r[1][1] >= b[1][1] - EPS for r in rails_added):
                fails.append("%s 没有整只落在系固轨上" % a["name"])
    for a in added:
        if a["name"] in ("chock", "rail") and abs(a["box"][0][2] - K["DeckTop"]) > EPS:
            fails.append("%s 没有落在托盘面" % a["name"])
    gaps = {}
    if ship_strap:
        for r in rows:
            if not r["whole"]:
                continue
            s = 1 if r["x"] > 0 else -1
            xs = sorted((s * C02_STRAP_X[0], s * C02_STRAP_X[1]))
            hoop = [box((xs[0], -C02_STRAP_FOOT[1], r["top"]), (xs[1], C02_STRAP_FOOT[1], r["top"] + .7)),
                    box((xs[0], C02_STRAP_FACE, C02_STRAP_Z0), (xs[1], C02_STRAP_FOOT[1], r["top"] + .7)),
                    box((xs[0], -C02_STRAP_FOOT[1], C02_STRAP_Z0), (xs[1], -C02_STRAP_FACE, r["top"] + .7))]
            for a in added:
                if any(depth(a["box"], h) > EPS for h in hoop):
                    fails.append("%s 与舱内 C02 束带重叠" % a["name"])
        for jaw in C02_JAW + rails:
            for a in added:
                if depth(a["box"], jaw) > EPS:
                    fails.append("%s 与泊位钳口/导轨相交" % a["name"])
    elif not berth:
        # 车上：落地 0、托起 12、举到货位高度 30 三个姿态，托盘在两侧舱和两端梁之间。
        everything = [a["box"] for a in added] + [o["box"] for o in old]
        for lift in (0.0, CARRY, BERTH_LIFT):
            for t in trim:
                for b in everything:
                    if depth(shift(b, (0, 0, lift)), t["box"]) > EPS:
                        fails.append("托盘件在抬高 %g cm 时与 %s 相交" % (lift, t["name"]))
        gaps["endBeam"] = round(min(abs(t["box"][0][0]) if t["box"][0][0] > 0 else abs(t["box"][1][0]) for t in trim) - max(max(abs(b[0][0]), abs(b[1][0])) for b in everything), 3)
        for lift in (0.0, CARRY):
            for pod in pods:
                for a in added:
                    if depth(shift(a["box"], (0, 0, lift)), pod) > EPS:
                        fails.append("%s 在抬高 %g cm 时与搬运车侧舱相交" % (a["name"], lift))
        # 只算高度和前后都重叠的一对，才是真正的侧向间隙。
        side = [min(abs(p[0][1]), abs(p[1][1])) - max(abs(b[0][1]), abs(b[1][1])) for lift in (0.0, CARRY) for p in pods for b in everything
                if all(min(b[1][i] + (lift if i == 2 else 0), p[1][i]) - max(b[0][i] + (lift if i == 2 else 0), p[0][i]) > EPS for i in (0, 2))]
        gaps["sidePod"] = round(min(side), 3)
    count = {}
    for a in added:
        count[a["name"]] = count.get(a["name"], 0) + 1
    return dict(id=name, units=sum(c["units"] for c in cases), state="berth" if berth else "carrier", upper=upper, secured=secured,
                added=count, addedComponents=len(added), newThisTicket=count.get("chock", 0) + count.get("rail", 0),
                scaleRange=[round(min(min(s) for s in scales), 4), round(max(max(s) for s in scales), 4)], gapsCm=gaps,
                seatedOnRail=notes.count("seated"), fails=sorted(set(fails)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", type=Path, default=HERE.parents[5] / "Starship-Unreal-Lab")
    ap.add_argument("--cpp", type=Path, default=HERE.parent / "WayfarerCargoPresentation.cpp")
    ap.add_argument("--out", type=Path, default=HERE.parent / "check_results.json")
    args = ap.parse_args()
    text = args.cpp.read_text(encoding="utf-8")
    K = constants(text, "K01Cradle", "DeckTop CaseBase LayerGap Inset BandOffset BandHalf BandTopGap BandThick BandSpanY BandInnerY BandOuterY FootHalf FootHigh FootThick "
                                     "DeckHalfX DeckHalfY ChockInner ChockHigh RailInnerY RailOuterY RailHigh RailHalfX RailHalfXBerth")
    C = constants(text, "K01Carriage", "BeamHalfY BeamInner BeamOuter BeamLow BeamHigh CapInner CapHigh LampHalfY LampOuter LampLow LampHigh")
    data = json.loads((args.lab / "SourceData/runtime-cargo-bindings.json").read_text(encoding="utf-8"))
    models = data["models"]; parts = {m["id"]: m for m in models}
    for pid, mat in (("cpart_00002", "cmat_0000"), ("cpart_00456", "cmat_0000"), ("cpart_00510", "cmat_0001"), ("cpart_00512", "cmat_0001"), ("cpart_00514", "cmat_0004"),
                     ("cpart_00515", "cmat_0004"), ("cpart_00516", "cmat_0004"), ("cpart_00566", "cmat_0005"), ("cpart_00569", "cmat_0003"), ("cpart_00578", "cmat_0008")):
        assert parts[pid]["slots"] == [mat] and parts[pid]["triangles"] == 12 and parts[pid]["kind"] == "visual", pid
    fails = []

    # 车体节点必须是单位矩阵，端梁才能直接用车体坐标。
    for n in data["nodes"]:
        if n["sourceId"] in ("rover/.", "rover/PoweredChassis"):
            assert all(abs(v - (1.0 if i % 5 == 0 else 0.0)) < 1e-9 for i, v in enumerate(n["matrix"])), n["sourceId"]

    rover = [m for m in models if m["sourcePath"].startswith("CargoRover/") and m["kind"] == "visual"]
    hull = box([min(m["boundsMin"][i] for m in rover) for i in range(3)], [max(m["boundsMax"][i] for m in rover) for i in range(3)])
    trim = carriage_parts(C, parts)
    touching = {}
    for t in trim:
        b = t["box"]
        if any(b[0][i] < hull[0][i] - EPS or b[1][i] > hull[1][i] + EPS for i in range(3)):
            fails.append("%s 超出车体原包络 %s" % (t["name"], hull))
        for m in rover:
            d = depth(b, box(m["boundsMin"], m["boundsMax"]))
            if d > EPS:
                fails.append("%s 嵌入车体件 %s %.3f cm" % (t["name"], m["id"], d))
            elif abs(d) <= EPS:
                touching.setdefault(t["name"], set()).add(m["id"])
    for a, b in itertools.combinations(trim, 2):
        if depth(a["box"], b["box"]) > EPS:
            fails.append("端梁件互嵌 %s / %s" % (a["name"], b["name"]))
    for name in ("beam", "cap"):
        if not {"cpart_00566", "cpart_00587"} <= touching.get(name, set()):
            fails.append("%s 两头没有贴到两侧舱内面" % name)
    # 叉、伸缩臂、导柱的车道（|X|）与端梁错开多少。
    lane = max(max(abs(m["boundsMin"][0]), abs(m["boundsMax"][0])) for m in rover if not m["sourcePath"].startswith("CargoRover/PoweredChassis/"))
    beam_in = min(abs(t["box"][0][0]) if t["box"][0][0] > 0 else abs(t["box"][1][0]) for t in trim)
    pods = [box(parts[i]["boundsMin"], parts[i]["boundsMax"]) for i in ("cpart_00566", "cpart_00569", "cpart_00570", "cpart_00587", "cpart_00590", "cpart_00591")]

    rails = []
    cabin = args.lab / "SourceData/runtime-cabin-bindings.json"
    if cabin.exists():
        for it in json.loads(cabin.read_text(encoding="utf-8"))["items"]:
            if it["sourcePath"].startswith("MissionFixtures/CargoBerths/Berth0/") and it["id"].startswith("part_"):
                rails.append(shift(box(it["boundsMin"], it["boundsMax"]), tuple(-v for v in BAY0)))

    S, E, T = ("supplies", "contract"), ("equipment", "contract"), ("trade", "trade")
    loads = [("S%d" % n, [S] * n, False) for n in range(1, 9)]
    loads += [("L4", [E] * 4, False), ("L4+S2", [E] * 4 + [S] * 2, False), ("L4+S4", [E] * 4 + [S] * 4, False), ("L4x2", [E] * 8, False), ("T4", [T] * 4, False)]
    loads += [("U%d" % n, [S] * n, True) for n in range(1, 5)]
    results = []
    for name, cells, upper in loads:
        for secured, berth in ((True, True), (False, True), (True, False)):
            results.append(check("%s/%s/%s" % (name, "berth" if berth else "carrier", "secured" if secured else "loose"), cells, upper, secured, berth, K, models, parts, trim, pods, rails))
    failed = [r for r in results if r["fails"]]

    # 未改项的实测：舱内斜拉带对过道面标签的遮挡角（标签半宽 13，行心 26.25，带内沿 44.35）。
    side_gap = C02_STRAP_X[0] - (26.25 + 13)
    occlusion = []
    for label, z, top in (("8U 下层箱", 18 + 25.375, 121.5), ("8U 上层箱", 71.5 + 25.375, 121.5), ("4U 下层箱", 18 + 25.375, 68.0)):
        off = (C02_STRAP_FOOT[0] - C02_STRAP_FACE) * (top - z) / (top - C02_STRAP_Z0) - .1
        occlusion.append(dict(label=label, strapStandOffCm=round(off, 2), sideGapCm=round(side_gap, 2), hidesFromDegOffNormal=round(math.degrees(math.atan2(side_gap, off)), 1)))

    report = dict(schema=1, ticket="ZG-K01-FIRSTHAUL-CARRIAGE-02", method="AABB only; not compiled, not a client capture", units="cm",
                  cradle=K, carriage=C, carriageParts=[dict(name=t["name"], source=t["part"], min=t["box"][0], max=t["box"][1], scale=[round(v, 4) for v in t["scale"]]) for t in trim],
                  carriageFails=sorted(set(fails)), roverHull=hull, beamInnerX=beam_in, toolLaneOuterX=round(lane, 3), beamToToolLane=round(beam_in - lane, 3),
                  beamTouches={k: sorted(v) for k, v in touching.items()}, scenarios=results, failed=len(failed) + (1 if fails else 0),
                  labelOcclusionByShipStrap=occlusion, berthRailsChecked=len(rails),
                  addedComponents=dict(carriage=len(trim) + 1, perPallet=4, maxPerPalletWithCradle01=max(r["addedComponents"] for r in results)))
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in results:
        print("%-22s %dU 托盘新增 %2d 件（本单 %d） 间隙 %s%s" % (r["id"], r["units"], r["addedComponents"], r["newThisTicket"], r["gapsCm"] or "-", "  FAIL " + "; ".join(r["fails"]) if r["fails"] else ""))
    for t in trim:
        print("车体 %-5s %s  X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f" % (t["name"], t["part"], t["box"][0][0], t["box"][1][0], t["box"][0][1], t["box"][1][1], t["box"][0][2], t["box"][1][2]))
    print("端梁内沿 |X|=%.2f；叉/臂/导柱车道外沿 %.2f，错开 %.2f；车体原包络 %s" % (beam_in, lane, beam_in - lane, hull))
    print("车体失败：%s" % (fails or "无"))
    for o in occlusion:
        print("斜拉带遮标签 %s：带离箱面 %.1f cm，侧向余量 %.1f cm，偏离正视 %.0f 度起遮字" % (o["label"], o["strapStandOffCm"], o["sideGapCm"], o["hidesFromDegOffNormal"]))
    print("%d 组工况，失败 %d；泊位件 %d 个" % (len(results), report["failed"], len(rails)))
    return 1 if report["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
