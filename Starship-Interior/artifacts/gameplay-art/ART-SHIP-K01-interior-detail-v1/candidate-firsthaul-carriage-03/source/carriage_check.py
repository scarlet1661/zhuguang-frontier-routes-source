"""ZG-K01-FIRSTHAUL-CARRIAGE-03 包围盒核验（只读，纯 CPU，标准库）。

读交付的 WayfarerCargoPresentation.cpp 里 K01Cradle / K01Carriage 常量，按 C++ 的 Seat/Fit 算出每个件的盒子，
与真实数据（SourceData/runtime-cargo-bindings.json、runtime-cabin-bindings.json、Tools/K01LiftDeck960）逐项比对，
并用底本 cpp 的常量跑同一套算法作改前对照。单位一律厘米。只能证明包围盒层面的空位、遮挡和接点，不能代替实机画面。

用法（任意目录）：
  python -B -X utf8 carriage_check.py [--lab <Starship-Unreal-Lab>] [--cpp <cpp>] [--base <底本 cpp>] [--out <json>]
"""
import argparse, hashlib, itertools, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EPS = 1e-4
BASE_SHA = "ad685c6106d4e68b3cd7eb2110025b3158e7c2354e8f7b6398ee57e2ee0788a5"

# 舱内 C02 固定件，托盘局部。来源：交付包/Antigravity-逐光美术/K01-CARGO-RESTRAINT-FIT/results.json（bay0 实网格包围盒减货位原点）。
C02_STRAP_X = (44.35, 51.15)
C02_STRAP_FACE = 55.75
C02_STRAP_FOOT = (78.2, 88.25)
C02_STRAP_Z0 = -14.3
C02_JAW = [((54.0, -33.0, 3.6), (62.2, 33.0, 11.5)), ((-62.2, -33.0, 3.6), (-54.0, 33.0, 11.5))]
BAY0 = (-380.0, -222.0, 30.0)
CARRY = 12.0                          # WayfarerCargo.cpp At/Base：托起 .12 m
BERTH_LIFT = 30.0                     # 下层货位原点高 .30 m
CRADLE_NEED = ("DeckTop CaseBase LayerGap Inset BandOffset BandHalf BandTopGap BandThick BandSpanY BandInnerY BandOuterY FootHalf FootHigh FootThick "
               "DeckHalfX DeckHalfY ChockInner ChockHigh RailInnerY RailOuterY RailHigh RailHalfX RailHalfXBerth")
CARRIAGE_NEED = ("BeamHalfY BeamInner BeamOuter BeamLow BeamHigh CapInner CapHigh LampHalfY LampOuter LampLow LampHigh "
                 "TieNear TieFar TieHalfY TieLow TieHigh WearNear WearFar WearHigh DrivePadInset DrivePadHalfY DrivePadHigh DriveLampNear DriveLampFar DriveLampInnerY DriveLampOuterY")
BRIDGE_DEFAULT = dict(GroundStopCm=-154.45, DockCm=-163.5, BridgeLength=56.0, ExtendedPivotY=82.14, HeelTop=.74, Drop=9.53, PinY=1.3, PinZ=-.9)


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
    """C++ Seat()/Fit：缩放、可选绕 Z 转 90 度、平移；把原包围盒八角变换回来，确认正落在目标盒上。"""
    o, b0, b1 = model["origin"], model["boundsMin"], model["boundsMax"]
    size = [b1[i] - b0[i] for i in range(3)]; want = [hi[i] - lo[i] for i in range(3)]
    scale = [want[1] / size[0], want[0] / size[1], want[2] / size[2]] if turned else [want[i] / size[i] for i in range(3)]
    rot = (lambda v: (-v[1], v[0], v[2])) if turned else (lambda v: tuple(v))
    c = rot([scale[i] * ((b0[i] + b1[i]) * .5 - o[i]) for i in range(3)])
    loc = [(lo[i] + hi[i]) * .5 - c[i] for i in range(3)]
    pts = [[loc[i] + rot([scale[k] * (p[k] - o[k]) for k in range(3)])[i] for i in range(3)] for p in itertools.product(*zip(b0, b1))]
    got = tuple(min(p[i] for p in pts) for i in range(3)), tuple(max(p[i] for p in pts) for i in range(3))
    if not (all(s > 0 for s in scale) and all(abs(got[k][i] - (lo, hi)[k][i]) < 1e-6 for k in range(2) for i in range(3))):
        raise ValueError("Seat 盒不成立 %s %s" % (lo, hi))
    return got, scale


def profile(cells, upper, spread=True):
    """wake44 的 FWayfarerCargo::ProfileFor（含红隼四角单层）；返回 UE 托盘局部的箱位。"""
    cases, j = [], 0
    packed = [c for c in cells if c]
    while j < len(packed):
        kind, role = packed[j]
        large = (not upper) and j % 4 == 0 and kind == "equipment" and j + 4 <= len(packed) and all(packed[k] == packed[j] for k in range(j, j + 4))
        single = upper or (spread and not large and len(packed) == 4)
        n = 4 if large else 1
        col, level, row = j % 2, (0 if single else (j // 2) % 2), (j // 2 if single else j // 4)
        ux, uy, uz = (0.0 if large else (col - .5) * .575), .18 + level * .535, -(row - .5) * .525
        size = (1.115 if large else .54, 1.035 if large else .50, .50)
        cases.append({"kind": kind, "role": role, "units": n, "at": (uz * 100, ux * 100, uy * 100), "half": (size[2] * 50, size[0] * 50), "high": size[1] * 100})
        j += n
    return cases


def pallet_parts(cases, secured, ship_strap, K, parts):
    """cpp 里 Visual() 的 K01 段：垫、带、压板、端挡、系固轨。底本和交付版走同一段，只差常量。"""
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
    seat_z = K["DeckTop"] + K["RailHigh"]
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
            add("band_side", "cpart_00515", (x - K["BandHalf"], -K["BandOuterY"], seat_z), (x + K["BandHalf"], -K["BandInnerY"], top + K["BandTopGap"] + K["BandThick"] * .5), **tag)
            add("band_side", "cpart_00516", (x - K["BandHalf"], K["BandInnerY"], seat_z), (x + K["BandHalf"], K["BandOuterY"], top + K["BandTopGap"] + K["BandThick"] * .5), **tag)
            add("foot", "cpart_00510", (x - K["FootHalf"], -K["BandOuterY"] - K["FootThick"], seat_z), (x + K["FootHalf"], -K["BandOuterY"], K["DeckTop"] + K["FootHigh"]), **tag)
            add("foot", "cpart_00512", (x - K["FootHalf"], K["BandOuterY"], seat_z), (x + K["FootHalf"], K["BandOuterY"] + K["FootThick"], K["DeckTop"] + K["FootHigh"]), **tag)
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
        # WayfarerCargoMounts.cpp ForCase：P2 贴 ±Y 面 26x9，P3 贴 ±X 面 30x20。
        large = c["units"] == 4
        half_y, side_z, end_z = (55.75, 51.858, 51.75) if large else (27.0, 25.375, 25.0)
        shell = (c["at"][0] - c["half"][0], c["at"][1] - c["half"][1], c["at"][2]), (c["at"][0] + c["half"][0], c["at"][1] + c["half"][1], c["at"][2] + c["high"])
        c["shell"] = shell
        for s in (1, -1):
            y = s * (half_y + .1); x = s * 25.1
            labels.append(dict(face="Y", sign=s, case=n, box=shift(box((-13, y, side_z - 4.5), (13, y, side_z + 4.5)), c["at"])))
            labels.append(dict(face="X", sign=s, case=n, box=shift(box((x, -15, end_z - 10), (x, 15, end_z + 10)), c["at"])))
    # 被相邻箱子贴住的面不算可见标签。
    seen = []
    for lab in labels:
        axis = 1 if lab["face"] == "Y" else 0
        lo, hi = list(lab["box"][0]), list(lab["box"][1])
        if lab["sign"] > 0:
            hi[axis] += 6
        else:
            lo[axis] -= 6
        if not any(k != lab["case"] and depth((tuple(lo), tuple(hi)), cases[k]["shell"]) > EPS for k in range(len(cases))):
            seen.append(lab)
    return out, seen


def covered(rect, rects):
    """矩形 rect=(a0,b0,a1,b1) 是否被 rects 的并集盖住。"""
    a0, b0, a1, b1 = rect
    if a1 - a0 <= EPS or b1 - b0 <= EPS:
        return True
    for r in rects:
        c0, d0, c1, d1 = max(a0, r[0]), max(b0, r[1]), min(a1, r[2]), min(b1, r[3])
        if c1 - c0 > EPS and d1 - d0 > EPS:
            rest = [(a0, b0, c0, b1), (c1, b0, a1, b1), (c0, b0, c1, d0), (c0, d1, c1, b1)]
            return all(covered(p, rects) for p in rest)
    return False


def strap_state(strap, added, gaps):
    """原箱带相对托盘带：untouched 没碰到；hidden 整条包在托盘带里（四周留 >=0.05）；gap 在层间缝；否则 partial。"""
    b = strap["box"]
    near = [a for a in added if a["name"] in ("band_top", "band_side") and depth(a["box"], b) > EPS]
    if not near:
        return "untouched"
    if any(b[0][2] >= g0 - EPS and b[1][2] <= g1 + EPS for g0, g1 in gaps):
        return "gap"
    m = .05
    x0, x1 = min(a["box"][0][0] for a in near), max(a["box"][1][0] for a in near)
    if b[0][0] - x0 < m - EPS or x1 - b[1][0] < m - EPS:
        return "partial"
    line = [a["box"] for a in added if a["name"] in ("band_top", "band_side") and abs(a["box"][0][0] - x0) < EPS]
    floor = min(r[0][2] for r in line)
    rect = (b[0][1] - m, max(b[0][2] - m, floor), b[1][1] + m, b[1][2] + m)
    return "hidden" if covered(rect, [(r[0][1], r[0][2], r[1][1], r[1][2]) for r in line]) else "partial"


def stripes(added, old, states, sign):
    """从 ±Y 侧面正看，看得见的竖向带线有几条（重叠的并成一条）。"""
    spans = [(a["box"][0][0], a["box"][1][0]) for a in added if a["name"] == "band_side" and a["box"][0][1] * sign > 0]
    for o in old:
        b = o["box"]
        if o["name"] == "case_strap" and b[1][2] - b[0][2] > 10 and b[0][1] * sign > 0 and states[id(o)] != "hidden" and max(abs(b[0][1]), abs(b[1][1])) > 57:
            spans.append((b[0][0], b[1][0]))
    spans.sort(); merged = []
    for s in spans:
        if merged and s[0] <= merged[-1][1] + EPS:
            merged[-1] = (merged[-1][0], max(merged[-1][1], s[1]))
        else:
            merged.append(s)
    return len(merged)


def label_view(labels, added, old, states):
    """每张可见标签：正前方有没有东西；旁边最近的凸起件从偏离正视多少度起开始压到标签边。"""
    fails, worst = [], None
    solids = [(a["name"], a["box"]) for a in added] + [(o["name"], o["box"]) for o in old if o["name"] == "case_strap" and states[id(o)] != "hidden"]
    for lab in labels:
        axis, along = (1, 0) if lab["face"] == "Y" else (0, 1)
        plane = lab["box"][0][axis]
        for name, b in solids:
            proud = (b[1][axis] - plane) if lab["sign"] > 0 else (plane - b[0][axis])
            if proud <= EPS or min(b[1][2], lab["box"][1][2]) - max(b[0][2], lab["box"][0][2]) <= EPS:
                continue
            gap = max(b[0][along] - lab["box"][1][along], lab["box"][0][along] - b[1][along])
            if gap < -EPS:
                fails.append("%s 挡在 %s 面标签正前方" % (name, lab["face"]))
                continue
            angle = math.degrees(math.atan2(gap, proud))
            if worst is None or angle < worst[0]:
                worst = (angle, name, round(gap, 3), round(proud, 3), lab["face"])
    return fails, worst


def carriage_parts(C, parts, full=True):
    """cpp 里 Apply() 的 K01 段。车体空间。02 的端梁六件加本单的两根横档、耐磨条、驱动端垫和两只琥珀钉。"""
    out = []

    def put(name, pid, lo, hi, turned, new):
        b, s = seat(parts[pid], lo, hi, turned)
        out.append(dict(name=name, part=pid, box=b, scale=s, new=new))

    for end in (-1.0, 1.0):
        def lay(name, pid, x0, x1, half_y, z0, z1, turned, new=False):
            put(name, pid, (x0 if end > 0 else -x1, -half_y, z0), (x1 if end > 0 else -x0, half_y, z1), turned, new)
        lay("beam", "cpart_00566", C["BeamInner"], C["BeamOuter"], C["BeamHalfY"], C["BeamLow"], C["BeamHigh"], True)
        lay("cap", "cpart_00569", C["CapInner"], C["BeamOuter"], C["BeamHalfY"], C["BeamHigh"], C["CapHigh"], True)
        lay("lamp", "cpart_00578", C["BeamOuter"], C["LampOuter"], C["LampHalfY"], C["LampLow"], C["LampHigh"], False)
        if full:
            lay("tie", "cpart_00566", C["TieNear"], C["TieFar"], C["TieHalfY"], C["TieLow"], C["TieHigh"], True, True)
    if full:
        put("wear", "cpart_00569", (C["WearNear"], -C["DrivePadHalfY"], C["TieHigh"]), (C["WearFar"], C["DrivePadHalfY"], C["WearHigh"]), True, True)
        put("drive_pad", "cpart_00569", (-C["TieFar"] + C["DrivePadInset"], -C["DrivePadHalfY"], C["TieHigh"]), (-C["TieNear"] - C["DrivePadInset"], C["DrivePadHalfY"], C["DrivePadHigh"]), True, True)
        for side in (-1.0, 1.0):
            put("drive_stud", "cpart_00578", (-C["DriveLampFar"], C["DriveLampInnerY"] if side > 0 else -C["DriveLampOuterY"], C["TieHigh"]),
                (-C["DriveLampNear"], C["DriveLampOuterY"] if side > 0 else -C["DriveLampInnerY"], C["DrivePadHigh"]), False, True)
    return out


def bridge_offset(B, x, y, demand):
    """Tools/K01LiftDeck960/K01LiftDeck960.h 的 CargoOffsetCm。"""
    def height(d):
        if d <= -131.:
            return B["GroundStopCm"]
        if d >= -110.:
            return d
        return B["GroundStopCm"] + (-110. - B["GroundStopCm"]) * (d + 131.) / 21.
    if abs(x) > 95. or y < 562.:
        return 0.
    if y <= 726.:
        return height(demand) + 1. - demand
    deploy = min(1., max(0., (-133.5 - demand) / 30.))
    if deploy < .999 or abs(x) > 70.:
        return 0.
    arm = B["BridgeLength"] - B["PinY"]
    a = math.asin((B["Drop"] + B["PinZ"]) / math.hypot(arm, B["PinZ"])) + math.atan2(-B["PinZ"], arm)
    local = y - 644. - B["ExtendedPivotY"] - B["PinY"]
    if local > arm * math.cos(a) - B["PinZ"] * math.sin(a):
        return 0.
    return B["GroundStopCm"] + B["HeelTop"] + B["PinZ"] - local * math.tan(a) - B["PinZ"] / math.cos(a) - B["DockCm"]


def crest_clearance(B, wheels, boxes):
    """车横着过登船桥（PoseRover 的四轮取平面），每个盒底离桥面/甲板最少还剩多少。"""
    # 车心从升降台中心 644 起向外走；更靠里的 Y<562 在坞面高度不会出现（那一段车已随升降台升到舱面）。
    demand, best = B["DockCm"], {}
    y = 644.
    while y <= 1000.:
        rise = [bridge_offset(B, w[0], y + w[1], demand) for w in wheels]
        mean = sum(rise) / 4; ymean = sum(w[1] for w in wheels) / 4
        yy = sum((w[1] - ymean) ** 2 for w in wheels)
        grade = sum((w[1] - ymean) * (r - mean) for w, r in zip(wheels, rise)) / yy if yy else 0.
        base = mean - grade * ymean
        for name, b in boxes:
            for px in (b[0][0], (b[0][0] + b[1][0]) * .5, b[1][0]):
                py = b[0][1]
                while py <= b[1][1] + EPS:
                    gap = b[0][2] + base + grade * py - bridge_offset(B, px, y + py, demand)
                    if name not in best or gap < best[name]:
                        best[name] = gap
                    py += 1.
        y += .5
    return {k: round(v, 3) for k, v in best.items()}


def check(name, cells, upper, secured, berth, K, KB, models, parts, trim, pods, rails):
    cases = profile(cells, upper)
    ship_strap = berth and not upper
    added, rows, scales = pallet_parts(cases, secured, ship_strap, K, parts)
    before, _, _ = pallet_parts(cases, secured, ship_strap, KB, parts)
    old, labels = existing(cases, secured, models)
    fails, seated = [], 0
    high = max([.18] + [(c["at"][2] + c["high"]) / 100 for c in cases])
    envelope = box((-55, -60, 0), (55, 60, (high + .02) * 100))
    layer_gaps = [(c["at"][2] - K["LayerGap"], c["at"][2]) for c in cases if c["at"][2] > K["CaseBase"] + 1]
    states = {id(o): strap_state(o, added, layer_gaps) for o in old if o["name"] == "case_strap"}
    states_before = {id(o): strap_state(o, before, layer_gaps) for o in old if o["name"] == "case_strap"}
    for a in added:
        b = a["box"]
        if any(b[0][i] < envelope[0][i] - EPS or b[1][i] > envelope[1][i] + EPS for i in range(3)):
            fails.append("%s 超出原碰撞盒" % a["name"])
        for o in old:
            d = depth(b, o["box"])
            if d <= EPS:
                continue
            if o["name"] == "case_strap":
                if a["name"] in ("band_top", "band_side") and states[id(o)] in ("hidden", "gap"):
                    continue                      # 本单：原箱带整条在托盘带里，或是层间缝里那条顶带
                if a["name"] == "pad" and o["box"][1][2] <= b[1][2] + EPS and o["box"][0][2] >= b[0][2] - EPS:
                    continue                      # 01 已说明：下层箱顶带本来就在层间缝里
            fails.append("%s 嵌入 %s %s %.3f cm" % (a["name"], o["name"], o["part"], d))
    for o in old:
        if o["name"] == "case_strap" and states[id(o)] == "partial":
            fails.append("原箱带 %s 只被托盘带盖住一部分" % o["part"])
    for a, b in itertools.combinations(added, 2):
        d = depth(a["box"], b["box"])
        if d <= EPS:
            continue
        if {a["name"], b["name"]} == {"band_top", "band_side"} and a.get("x") == b.get("x"):
            continue                              # 主开发的顶角搭入
        fails.append("新增件互嵌 %s / %s %.3f cm" % (a["name"], b["name"], d))
    # 四处轨顶连接：每条侧带、每块压板的底都正落在系固轨顶面，并且整只在轨的平面范围内。
    rail_boxes = [a["box"] for a in added if a["name"] == "rail"]
    for a in added:
        if a["name"] in ("band_side", "foot"):
            b = a["box"]
            on = [r for r in rail_boxes if r[0][0] <= b[0][0] + EPS and r[1][0] >= b[1][0] - EPS and r[0][1] <= b[0][1] + EPS and r[1][1] >= b[1][1] - EPS and abs(r[1][2] - b[0][2]) <= EPS]
            if on:
                seated += 1
            else:
                fails.append("%s 没有整只落在系固轨顶" % a["name"])
        if a["name"] in ("chock", "rail") and abs(a["box"][0][2] - K["DeckTop"]) > EPS:
            fails.append("%s 没有落在托盘面" % a["name"])
    label_fails, worst = label_view(labels, added, old, states)
    _, worst_before = label_view(labels, before, old, states_before)
    fails += label_fails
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
        # 车上：落地 0、托起 12、举到货位高度 30 三个姿态，托盘在两侧舱、两端梁之间，横档在托盘底下。
        everything = [a["box"] for a in added] + [o["box"] for o in old]
        for lift in (0.0, CARRY, BERTH_LIFT):
            for t in trim:
                for b in everything:
                    if depth(shift(b, (0, 0, lift)), t["box"]) > EPS:
                        fails.append("托盘件在抬高 %g cm 时与车体 %s 相交" % (lift, t["name"]))
        ends = [t["box"] for t in trim if t["name"] in ("beam", "cap", "lamp")]
        gaps["endBeam"] = round(min(abs(b[0][0]) if b[0][0] > 0 else abs(b[1][0]) for b in ends) - max(max(abs(b[0][0]), abs(b[1][0])) for b in everything), 3)
        for lift in (0.0, CARRY):
            for pod in pods:
                for a in added:
                    if depth(shift(a["box"], (0, 0, lift)), pod) > EPS:
                        fails.append("%s 在抬高 %g cm 时与搬运车侧舱相交" % (a["name"], lift))
        side = [min(abs(p[0][1]), abs(p[1][1])) - max(abs(b[0][1]), abs(b[1][1])) for lift in (0.0, CARRY) for p in pods for b in everything
                if all(min(b[1][i] + (lift if i == 2 else 0), p[1][i]) - max(b[0][i] + (lift if i == 2 else 0), p[0][i]) > EPS for i in (0, 2))]
        gaps["sidePod"] = round(min(side), 3)
    count, count_before = {}, {}
    for a in added:
        count[a["name"]] = count.get(a["name"], 0) + 1
    for a in before:
        count_before[a["name"]] = count_before.get(a["name"], 0) + 1
    if count != count_before:
        fails.append("托盘件数与底本不同 %s / %s" % (count, count_before))
    tally = {}
    for v in states.values():
        tally[v] = tally.get(v, 0) + 1
    return dict(id=name, units=sum(c["units"] for c in cases), cases=len(cases), state="berth" if berth else "carrier", upper=upper, secured=secured,
                loadTop=round(max([0.] + [r["top"] for r in rows]), 3), added=count, addedComponents=len(added), railSeats=seated,
                pads=count.get("pad", 0), caseStraps=tally,
                stripes=dict(before=[stripes(before, old, states_before, s) for s in (1, -1)], after=[stripes(added, old, states, s) for s in (1, -1)]),
                labels=len(labels), labelEdge=dict(before=worst_before and dict(deg=round(worst_before[0], 1), by=worst_before[1], gap=worst_before[2], proud=worst_before[3], face=worst_before[4]),
                                                   after=worst and dict(deg=round(worst[0], 1), by=worst[1], gap=worst[2], proud=worst[3], face=worst[4])),
                scaleRange=[round(min(min(s) for s in scales), 4), round(max(max(s) for s in scales), 4)], gapsCm=gaps, fails=sorted(set(fails)))


def run(text, base_text, lab):
    K = constants(text, "K01Cradle", CRADLE_NEED)
    KB = constants(base_text, "K01Cradle", CRADLE_NEED)
    C = constants(text, "K01Carriage", CARRIAGE_NEED)
    data = json.loads((lab / "SourceData/runtime-cargo-bindings.json").read_text(encoding="utf-8"))
    models = data["models"]; parts = {m["id"]: m for m in models}
    for pid, mat in (("cpart_00002", "cmat_0000"), ("cpart_00456", "cmat_0000"), ("cpart_00510", "cmat_0001"), ("cpart_00512", "cmat_0001"), ("cpart_00514", "cmat_0004"),
                     ("cpart_00515", "cmat_0004"), ("cpart_00516", "cmat_0004"), ("cpart_00566", "cmat_0005"), ("cpart_00569", "cmat_0003"), ("cpart_00578", "cmat_0008")):
        assert parts[pid]["slots"] == [mat] and parts[pid]["triangles"] == 12 and parts[pid]["kind"] == "visual", pid
    fails = []
    for n in data["nodes"]:
        if n["sourceId"] in ("rover/.", "rover/PoweredChassis"):
            assert all(abs(v - (1.0 if i % 5 == 0 else 0.0)) < 1e-9 for i, v in enumerate(n["matrix"])), n["sourceId"]

    rover = [m for m in models if m["sourcePath"].startswith("CargoRover/") and m["kind"] == "visual"]
    hull = box([min(m["boundsMin"][i] for m in rover) for i in range(3)], [max(m["boundsMax"][i] for m in rover) for i in range(3)])
    try:
        trim = carriage_parts(C, parts)
    except ValueError as e:
        return dict(fatal=str(e), failed=1, carriageFails=[str(e)], scenarios=[])
    touching = {}
    for t in trim:
        b = t["box"]
        if any(b[0][i] < hull[0][i] - EPS or b[1][i] > hull[1][i] + EPS for i in range(3)):
            fails.append("%s 超出车体原包络" % t["name"])
        for m in rover:
            d = depth(b, box(m["boundsMin"], m["boundsMax"]))
            if d > EPS:
                fails.append("%s 嵌入车体件 %s %.3f cm" % (t["name"], m["id"], d))
            elif abs(d) <= EPS:
                touching.setdefault(t["name"], set()).add(m["id"])
    for a, b in itertools.combinations(trim, 2):
        if depth(a["box"], b["box"]) > EPS:
            fails.append("车体新件互嵌 %s / %s" % (a["name"], b["name"]))
    for name, ends in (("beam", {"cpart_00566", "cpart_00587"}), ("cap", {"cpart_00566", "cpart_00587"}), ("tie", {"cpart_00570", "cpart_00591"})):
        if not ends <= touching.get(name, set()):
            fails.append("%s 两头没有贴到两侧舱/裙板内面" % name)
    ties = [t["box"] for t in trim if t["name"] == "tie"]
    for t in trim:
        if t["new"] and t["name"] != "tie" and not any(abs(t["box"][0][2] - s[1][2]) <= EPS and s[0][0] <= t["box"][0][0] + EPS and s[1][0] >= t["box"][1][0] - EPS
                                                       and s[0][1] <= t["box"][0][1] + EPS and s[1][1] >= t["box"][1][1] - EPS for s in ties):
            fails.append("%s 没有坐在横档顶面上" % t["name"])
    new = [t for t in trim if t["new"]]
    # 叉、伸缩臂、导柱只沿 Y 和 Z 动（PoseRover），在 X 上占一条固定的车道；新件必须在 X 上整条错开。
    tool = [m for m in rover if not m["sourcePath"].startswith("CargoRover/PoweredChassis/")]
    lane = (min(abs(v) for m in tool for v in (m["boundsMin"][0], m["boundsMax"][0])), max(abs(v) for m in tool for v in (m["boundsMin"][0], m["boundsMax"][0])))
    runners = [box(parts[i]["boundsMin"], parts[i]["boundsMax"]) for i in ("cpart_00003", "cpart_00004", "cpart_00005")]
    wheels = [m for m in rover if m["triangles"] == 192]
    assert len(wheels) == 4
    centres = [tuple((m["boundsMin"][i] + m["boundsMax"][i]) * .5 for i in range(3)) for m in wheels]
    swing = max(math.hypot((m["boundsMax"][0] - m["boundsMin"][0]) * .5, (m["boundsMax"][1] - m["boundsMin"][1]) * .5) for m in wheels)
    margins = dict(forkLane=1e9, runner=1e9, wheelSwing=1e9, deckAtRest=1e9)
    for t in new:
        b = t["box"]; xs = sorted((abs(b[0][0]), abs(b[1][0])))
        margins["forkLane"] = min(margins["forkLane"], max(lane[0] - xs[1], xs[0] - lane[1]))
        for r in runners:
            margins["runner"] = min(margins["runner"], max(r[0][0] - b[1][0], b[0][0] - r[1][0]))
        margins["deckAtRest"] = min(margins["deckAtRest"], parts["cpart_00002"]["boundsMin"][2] - b[1][2])
        for c in centres:
            dx = max(b[0][0] - c[0], 0, c[0] - b[1][0]); dy = max(b[0][1] - c[1], 0, c[1] - b[1][1])
            margins["wheelSwing"] = min(margins["wheelSwing"], math.hypot(dx, dy) - swing)
    margins = {k: round(v, 3) for k, v in margins.items()}
    for key, text_ in (("forkLane", "叉臂车道"), ("runner", "托盘滑木"), ("wheelSwing", "转向轮扫过的圆"), ("deckAtRest", "落地托盘的面板底")):
        if margins[key] < 1. - EPS:
            fails.append("车底新件离%s不足 1 cm（%.3f）" % (text_, margins[key]))
    header = lab / "Tools/K01LiftDeck960/K01LiftDeck960.h"
    B = dict(BRIDGE_DEFAULT); bridge_source = "embedded"
    if header.exists():
        found = {k: float(v) for k, v in re.findall(r"constexpr double (\w+)\s*=\s*([-\d.]+);", header.read_text(encoding="utf-8"))}
        found.update({k: float(v) for k, v in re.findall(r"(Pin[YZ])=([-\d.]+)", header.read_text(encoding="utf-8"))})
        if all(k in found for k in B):
            B = {k: found[k] for k in B}; bridge_source = "Tools/K01LiftDeck960/K01LiftDeck960.h"
    reference = [("pod", box(parts["cpart_00566"]["boundsMin"], parts["cpart_00566"]["boundsMax"])), ("skirt", box(parts["cpart_00570"]["boundsMin"], parts["cpart_00570"]["boundsMax"])),
                 ("guide", box(parts["cpart_00608"]["boundsMin"], parts["cpart_00608"]["boundsMax"]))]
    crest = crest_clearance(B, [(c[0], c[1]) for c in centres], reference + [(t["name"], t["box"]) for t in new if t["name"] == "tie"])
    if crest["tie"] < 1. - EPS:
        fails.append("横档过登船桥时离桥面不足 1 cm（%.3f）" % crest["tie"])
    pods = [box(parts[i]["boundsMin"], parts[i]["boundsMax"]) for i in ("cpart_00566", "cpart_00569", "cpart_00570", "cpart_00587", "cpart_00590", "cpart_00591")]

    rails = []
    cabin = lab / "SourceData/runtime-cabin-bindings.json"
    if cabin.exists():
        for it in json.loads(cabin.read_text(encoding="utf-8"))["items"]:
            if it["sourcePath"].startswith("MissionFixtures/CargoBerths/Berth0/") and it["id"].startswith("part_"):
                rails.append(shift(box(it["boundsMin"], it["boundsMax"]), tuple(-v for v in BAY0)))

    S, M, E, T = ("supplies", "contract"), ("medical", "contract"), ("equipment", "contract"), ("trade", "trade")
    loads = [("S%d" % n, [S] * n, False) for n in range(1, 9)]
    loads += [("M4", [M] * 4, False), ("M8", [M] * 8, False), ("E4s", [E] * 3 + [S], False), ("L4", [E] * 4, False), ("L4+S2", [E] * 4 + [S] * 2, False),
              ("L4+S4", [E] * 4 + [S] * 4, False), ("L4x2", [E] * 8, False), ("T4", [T] * 4, False), ("T8", [T] * 8, False)]
    loads += [("U%d" % n, [S] * n, True) for n in range(1, 5)]
    results = []
    for name, cells, upper in loads:
        for secured, berth in ((True, True), (False, True), (True, False)):
            results.append(check("%s/%s/%s" % (name, "berth" if berth else "carrier", "secured" if secured else "loose"), cells, upper, secured, berth, K, KB, models, parts, trim, pods, rails))
    failed = [r for r in results if r["fails"]]

    # 未改项的实测：舱内斜拉带对过道面标签的遮挡角（标签半宽 13，行心 26.25，带内沿 44.35）。
    side_gap = C02_STRAP_X[0] - (26.25 + 13)
    occlusion = []
    for label, z, top in (("8U 下层箱", 18 + 25.375, 121.5), ("8U 上层箱", 71.5 + 25.375, 121.5), ("4U 单层箱", 18 + 25.375, 68.0)):
        off = (C02_STRAP_FOOT[0] - C02_STRAP_FACE) * (top - z) / (top - C02_STRAP_Z0) - .1
        occlusion.append(dict(label=label, strapStandOffCm=round(off, 2), sideGapCm=round(side_gap, 2), hidesFromDegOffNormal=round(math.degrees(math.atan2(side_gap, off)), 1)))

    return dict(schema=1, ticket="ZG-K01-FIRSTHAUL-CARRIAGE-03", method="AABB only; not compiled, not a client capture", units="cm",
                cradle=K, cradleBase=KB, carriage=C,
                carriageParts=[dict(name=t["name"], source=t["part"], new=t["new"], min=t["box"][0], max=t["box"][1], scale=[round(v, 4) for v in t["scale"]]) for t in trim],
                carriageFails=sorted(set(fails)), roverHull=hull, forkLaneAbsX=[round(v, 3) for v in lane], wheelSwingRadius=round(swing, 3),
                underbodyMargins=margins, bridge=dict(source=bridge_source, constants=B, minClearance=crest),
                touches={k: sorted(v) for k, v in touching.items()}, scenarios=results, failed=len(failed) + (1 if fails else 0),
                labelOcclusionByShipStrap=occlusion, berthRailsChecked=len(rails),
                addedComponents=dict(carriageTotal=len(trim) + 1, carriageNewThisTicket=len(new), carriageTrianglesNew=12 * len(new), perPalletNewThisTicket=0))


MUTATIONS = [("TieFar=21.;", "TieFar=24.;", "叉臂车道"), ("DrivePadHigh=11.75;", "DrivePadHigh=13.5;", "落地托盘"), ("TieLow=8.;", "TieLow=5.;", "登船桥"),
             ("TieNear=7.;", "TieNear=5.5;", "托盘滑木"), ("BandHalf=1.85;", "BandHalf=1.7;", "只被托盘带盖住一部分"), ("BandOffset=16.;", "BandOffset=14.;", "标签正前方"),
             ("BandOuterY=57.35;", "BandOuterY=57.25;", "只被托盘带盖住一部分"), ("DriveLampOuterY=57.;", "DriveLampOuterY=63.;", "没有坐在横档顶面上"), ("TieHalfY=59.;", "TieHalfY=61.;", "嵌入车体件")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", type=Path, default=HERE.parents[5] / "Starship-Unreal-Lab")
    ap.add_argument("--cpp", type=Path, default=HERE.parent / "WayfarerCargoPresentation.cpp")
    ap.add_argument("--base", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=HERE.parent / "check_results.json")
    args = ap.parse_args()
    base = args.base or args.lab / "Automation/Evidence/K01FirstHaul/wake44-fixture/selection/WayfarerCargoPresentation.cpp"
    base_bytes = base.read_bytes()
    if hashlib.sha256(base_bytes).hexdigest() != BASE_SHA:
        raise SystemExit("底本哈希不符: " + str(base))
    text = args.cpp.read_text(encoding="utf-8"); base_text = base_bytes.decode("utf-8")
    report = run(text, base_text, args.lab)
    report["baseSha256"] = BASE_SHA; report["cppSha256"] = hashlib.sha256(args.cpp.read_bytes()).hexdigest()
    # 自测：故意把常量改坏，核验必须报出对应的失败。
    selftest = []
    for old, new, expect in MUTATIONS:
        assert text.count(old) == 1, old
        bad = run(text.replace(old, new), base_text, args.lab)
        said = bad.get("carriageFails", []) + [f for r in bad.get("scenarios", []) for f in r["fails"]]
        selftest.append(dict(change="%s -> %s" % (old, new), expect=expect, caught=any(expect in s for s in said)))
    report["selfTest"] = selftest
    if not all(s["caught"] for s in selftest):
        report["failed"] += 1
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in report["scenarios"]:
        e = r["labelEdge"]
        print("%-24s %dU %d箱 顶%.1f 件%2d 轨顶接点%d 层垫%d 侧面带线 %s→%s 标签边 %s→%s 间隙 %s%s" % (
            r["id"], r["units"], r["cases"], r["loadTop"], r["addedComponents"], r["railSeats"], r["pads"], r["stripes"]["before"], r["stripes"]["after"],
            e["before"] and e["before"]["deg"], e["after"] and e["after"]["deg"], r["gapsCm"] or "-", "  FAIL " + "; ".join(r["fails"]) if r["fails"] else ""))
    for t in report["carriageParts"]:
        print("车体 %-10s %s%s X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f" % (t["name"], t["source"], " 新" if t["new"] else "   ", t["min"][0], t["max"][0], t["min"][1], t["max"][1], t["min"][2], t["max"][2]))
    print("车底余量：%s；叉臂车道 |X| %s；转向轮扫过半径 %.2f" % (report["underbodyMargins"], report["forkLaneAbsX"], report["wheelSwingRadius"]))
    print("过登船桥最小离地（%s）：%s" % (report["bridge"]["source"], report["bridge"]["minClearance"]))
    print("车体失败：%s" % (report["carriageFails"] or "无"))
    for o in report["labelOcclusionByShipStrap"]:
        print("舱内斜拉带（未改，不在本单两份文件里）遮标签 %s：带离箱面 %.1f cm，侧向余量 %.1f cm，偏离正视 %.0f 度起遮字" % (o["label"], o["strapStandOffCm"], o["sideGapCm"], o["hidesFromDegOffNormal"]))
    for s in selftest:
        print("自测 %-40s 应报“%s”：%s" % (s["change"], s["expect"], "报出" if s["caught"] else "漏报"))
    print("%d 组工况，失败 %d；泊位件 %d 个" % (len(report["scenarios"]), report["failed"], report["berthRailsChecked"]))
    return 1 if report["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
